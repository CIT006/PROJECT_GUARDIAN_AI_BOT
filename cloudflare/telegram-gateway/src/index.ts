import { Env, TelegramUpdate } from "./types";
import { validateWebhookRequest, authorizeTelegramUser } from "./auth";
import { ContextManager } from "./context";
import { GitHubClient } from "./github";
import { GeminiClient } from "./ai";
import { TelegramClient } from "./telegram";
import { sanitizeText } from "./security";

// Simple per-user in-memory rate limiter (15 requests/minute)
const userRateLimits = new Map<number, { count: number; resetAt: number }>();

function isRateLimited(userId: number): boolean {
  const now = Date.now();
  const record = userRateLimits.get(userId);
  if (!record || now > record.resetAt) {
    userRateLimits.set(userId, { count: 1, resetAt: now + 60000 });
    return false;
  }
  record.count++;
  return record.count > 15;
}

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    // 1. Validate Webhook Request (Method, Content-Type, Secret Token)
    const reqAuth = validateWebhookRequest(request, env);
    if (!reqAuth.authorized) {
      return new Response(JSON.stringify({ error: reqAuth.reason }), {
        status: reqAuth.statusCode,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 2. Parse payload safely
    let update: TelegramUpdate;
    try {
      update = await request.json();
    } catch {
      return new Response(JSON.stringify({ error: "Malformed JSON" }), { status: 400 });
    }

    // 3. Duplicate update deduplication
    if (update.update_id) {
      const isDup = await ContextManager.isDuplicateUpdate(update.update_id, env);
      if (isDup) {
        return new Response(JSON.stringify({ ok: true, status: "duplicate_ignored" }), { status: 200 });
      }
    }

    // 4. Validate Telegram User ID against TELEGRAM_ALLOWED_USER_ID
    const userAuth = authorizeTelegramUser(update, env);
    if (!userAuth.authorized) {
      if (userAuth.statusCode === 403) {
        // Drop message from unauthorized users immediately without calling AI
        return new Response(JSON.stringify({ error: "Forbidden: Unauthorized Telegram User ID" }), { status: 403 });
      }
      return new Response(JSON.stringify({ ok: true, ignored: userAuth.reason }), { status: 200 });
    }

    const message = update.message;
    if (!message || !message.text) {
      return new Response(JSON.stringify({ ok: true, status: "non_text_message_ignored" }), { status: 200 });
    }

    const userId = userAuth.userId!;
    const chatId = message.chat.id;
    const rawText = message.text.trim();

    // 5. Rate limit check
    if (isRateLimited(userId)) {
      const tg = new TelegramClient(env);
      await tg.sendMessage(chatId, "⚠️ Rate limit exceeded (max 15 messages/minute). Please slow down.");
      return new Response(JSON.stringify({ ok: true, status: "rate_limited" }), { status: 200 });
    }

    // Initialize services
    const tg = new TelegramClient(env);
    const context = new ContextManager(userId, env);
    const ai = new GeminiClient(env);
    const gh = new GitHubClient(env);

    // 6. Route System Commands
    if (rawText.startsWith("/")) {
      const command = rawText.split(" ")[0].toLowerCase();

      if (command === "/start") {
        const welcome =
          `🛡️ **Welcome to Project Guardian AI Gateway!**\n\n` +
          `You are authenticated as the authorized developer.\n` +
          `Guardian is running 24/7 in the cloud on Cloudflare Workers & Google Gemini.\n\n` +
          `**Available Commands:**\n` +
          `• \`/status\` — View live repository commits, PRs, and CI health\n` +
          `• \`/next\` — Get AI-prioritized next recommendations\n` +
          `• \`/recent\` — View recent commits summary\n` +
          `• \`/reset\` — Clear conversation memory\n` +
          `• \`/help\` — Usage instructions\n\n` +
          `Or ask me any programming or project question directly!`;
        await tg.sendMessage(chatId, welcome);
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }

      if (command === "/help") {
        const help =
          `📖 **Guardian AI Chatbot Guide:**\n\n` +
          `• **General Chat:** Ask anything (e.g., *"Explain Docker multi-stage builds"*).\n` +
          `• **Project Chat:** Ask about your repo (e.g., *"What changed recently?"*, *"Are any tests failing?"*).\n` +
          `• \`/status\`: Direct project telemetry overview.\n` +
          `• \`/reset\`: Clears active chat context.\n\n` +
          `*All interactions are securely verified against your Telegram User ID.*`;
        await tg.sendMessage(chatId, help);
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }

      if (command === "/reset") {
        await context.reset();
        await tg.sendMessage(chatId, "🧹 Conversation context has been reset.");
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }

      if (command === "/status" || command === "/recent" || command === "/next") {
        const monitoredRepo = (env.MONITORED_REPOSITORIES || "owner/project-guardian-ai").split(",")[0].trim();
        const summary = await gh.fetchRepoSummary(monitoredRepo);
        if (!summary) {
          await tg.sendMessage(chatId, `⚠️ Could not fetch GitHub metadata for repository \`${monitoredRepo}\`.`);
          return new Response(JSON.stringify({ ok: true }), { status: 200 });
        }

        const projectContext = gh.formatContextPrompt(summary);
        let prompt = rawText;
        if (command === "/status") {
          prompt = "Provide a concise summary of the repository health, recent commits, open issues, and CI status.";
        } else if (command === "/recent") {
          prompt = "Summarize the recent commits and achievements in this repository.";
        } else if (command === "/next") {
          prompt = "Based on open issues and recent commits, recommend the prioritized next tasks.";
        }

        const aiReply = await ai.generateChatResponse(prompt, [], projectContext);
        await tg.sendMessage(chatId, aiReply);
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }
    }

    // 7. Route Natural Language Messages (Conversational AI)
    // Check if user is asking about the project
    const projectKeywords = ["project", "commit", "status", "build", "ci", "test", "repo", "issue", "pr", "next", "yesterday", "progress"];
    const lowerText = rawText.toLowerCase();
    const isProjectQuery = projectKeywords.some((kw) => lowerText.includes(kw));

    let projectContext: string | undefined;
    if (isProjectQuery) {
      const monitoredRepo = (env.MONITORED_REPOSITORIES || "owner/project-guardian-ai").split(",")[0].trim();
      const summary = await gh.fetchRepoSummary(monitoredRepo);
      if (summary) {
        projectContext = gh.formatContextPrompt(summary);
      }
    }

    // Retrieve rolling context
    const history = await context.getHistory();

    // Call Gemini
    const reply = await ai.generateChatResponse(rawText, history, projectContext);

    // Save interaction to rolling context
    await context.addInteraction(rawText, reply);

    // Send reply to Telegram
    await tg.sendMessage(chatId, reply);

    return new Response(JSON.stringify({ ok: true }), { status: 200 });
  },
};
