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
      await tg.sendMessage(chatId, "⚠️ คุณส่งข้อความเกินขีดจำกัดความถี่ (สูงสุด 15 ข้อความต่อนาที) กรุณารอสักครู่");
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
          `🛡️ **ยินดีต้อนรับสู่ระบบเกตเวย์ Project Guardian AI!**\n\n` +
          `คุณได้รับการยืนยันตัวตนในฐานะนักพัฒนาผู้ได้รับอนุญาตเรียบร้อยแล้ว\n` +
          `ระบบ Guardian กำลังทำงานตลอด 24 ชั่วโมงแบบไร้เซิร์ฟเวอร์บน Cloudflare Workers และ Google Gemini\n\n` +
          `**คำสั่งที่สามารถใช้งานได้:**\n` +
          `• \`/status\` — ตรวจสอบสถานะคอมมิตล่าสุด, PR และผลการทดสอบ CI\n` +
          `• \`/next\` — รับคำแนะนำขั้นตอนต่อไปที่ AI จัดลำดับความสำคัญ\n` +
          `• \`/recent\` — ดูสรุปการเปลี่ยนแปลงและคอมมิตล่าสุด\n` +
          `• \`/reset\` — ล้างประวัติการสนทนาเพื่อเริ่มบริบทใหม่\n` +
          `• \`/help\` — ดูคู่มือการใช้งานและคำแนะนำ\n\n` +
          `หรือพิมพ์สอบถามข้อสงสัยเกี่ยวกับการเขียนโปรแกรมหรือโปรเจกต์ได้โดยตรงทันที!`;
        await tg.sendMessage(chatId, welcome);
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }

      if (command === "/help") {
        const help =
          `📖 **คู่มือการใช้งาน Guardian AI Chatbot:**\n\n` +
          `• **การสนทนาทั่วไป:** สอบถามหัวข้อทางเทคนิคได้ทุกเรื่อง (เช่น *"อธิบายหลักการทำ Docker multi-stage build"*)\n` +
          `• **การสอบถามเกี่ยวกับโปรเจกต์:** ถามถึงโปรเจกต์ที่ติดตามได้ทันที (เช่น *"มีอะไรเปลี่ยนแปลงบ้างช่วงนี้?"*, *"มีการทดสอบใดไม่ผ่านหรือไม่?"*)\n` +
          `• \`/status\`: สรุปข้อมูลสุขภาพและกิจกรรมของโปรเจกต์\n` +
          `• \`/next\`: แนะนำงานที่ควรทำเป็นลำดับถัดไป\n` +
          `• \`/reset\`: ล้างความจำบริบทการสนทนาปัจจุบัน\n\n` +
          `*ทุกการโต้ตอบได้รับการตรวจสอบความปลอดภัยและจำกัดสิทธิ์เฉพาะรหัสผู้ใช้ Telegram ของคุณเท่านั้น*`;
        await tg.sendMessage(chatId, help);
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }

      if (command === "/reset") {
        await context.reset();
        await tg.sendMessage(chatId, "🧹 ล้างบริบทการสนทนาเรียบร้อยแล้ว พร้อมเริ่มการสนทนาใหม่");
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }

      if (command === "/status" || command === "/recent" || command === "/next") {
        const monitoredRepo = (env.MONITORED_REPOSITORIES || "owner/project-guardian-ai").split(",")[0].trim();
        const summary = await gh.fetchRepoSummary(monitoredRepo);
        if (!summary) {
          await tg.sendMessage(chatId, `⚠️ ไม่สามารถดึงข้อมูลเมทาดาตาของคลังโค้ด \`${monitoredRepo}\` จาก GitHub ได้`);
          return new Response(JSON.stringify({ ok: true }), { status: 200 });
        }

        const projectContext = gh.formatContextPrompt(summary);
        let prompt = rawText;
        if (command === "/status") {
          prompt = "ช่วยสรุปสถานะสุขภาพของคลังโค้ด คอมมิตล่าสุด ประเด็นที่เปิดอยู่ และสถานะการทดสอบ CI อย่างกระชับเป็นภาษาไทย";
        } else if (command === "/recent") {
          prompt = "ช่วยสรุปคอมมิตล่าสุดและงานที่สำเร็จในคลังโค้ดนี้เป็นภาษาไทย";
        } else if (command === "/next") {
          prompt = "วิเคราะห์ประเด็นที่เปิดอยู่และคอมมิตล่าสุด เพื่อแนะนำขั้นตอนการทำงานถัดไปที่ควรทำตามลำดับความสำคัญเป็นภาษาไทย";
        }

        const aiReply = await ai.generateChatResponse(prompt, [], projectContext);
        await tg.sendMessage(chatId, aiReply);
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }
    }

    // 7. Route Natural Language Messages (Conversational AI)
    // Check if user is asking about the project (English + Thai keywords)
    const projectKeywords = [
      "project", "commit", "status", "build", "ci", "test", "repo", "issue", "pr", "next", "yesterday", "progress",
      "โปรเจกต์", "โครงการ", "สถานะ", "คอมมิต", "ทดสอบ", "ปัญหา", "งานที่เหลือ", "ความคืบหน้า", "ล่าสุด", "บั๊ก", "เวิร์กโฟลว์"
    ];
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
