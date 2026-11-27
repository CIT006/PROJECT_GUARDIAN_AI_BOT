import { Env, ConversationMessage } from "./types";

// In-memory fallback map if KV is not bound
const inMemoryCache = new Map<string, { data: string; expiresAt: number }>();
const inMemorySeenUpdates = new Set<number>();

export class ContextManager {
  private userId: number;
  private env: Env;
  private maxHistory: number;

  constructor(userId: number, env: Env) {
    this.userId = userId;
    this.env = env;
    this.maxHistory = parseInt(env.MAX_HISTORY_MESSAGES || "6", 10);
  }

  private getKey(): string {
    return `context:${this.userId}`;
  }

  async getHistory(): Promise<ConversationMessage[]> {
    try {
      if (this.env.GUARDIAN_KV) {
        const raw = await this.env.GUARDIAN_KV.get(this.getKey());
        return raw ? JSON.parse(raw) : [];
      } else {
        const item = inMemoryCache.get(this.getKey());
        if (item && item.expiresAt > Date.now()) {
          return JSON.parse(item.data);
        }
        return [];
      }
    } catch {
      return [];
    }
  }

  async addInteraction(userText: string, modelText: string): Promise<void> {
    const history = await this.getHistory();
    history.push({ role: "user", parts: [{ text: userText }] });
    history.push({ role: "model", parts: [{ text: modelText }] });

    // Keep only the most recent N messages (rolling window)
    const trimmed = history.slice(-this.maxHistory);
    const ttlSeconds = 60 * 60 * 24; // 24 hours TTL

    try {
      if (this.env.GUARDIAN_KV) {
        await this.env.GUARDIAN_KV.put(this.getKey(), JSON.stringify(trimmed), { expirationTtl: ttlSeconds });
      } else {
        inMemoryCache.set(this.getKey(), {
          data: JSON.stringify(trimmed),
          expiresAt: Date.now() + ttlSeconds * 1000,
        });
      }
    } catch {}
  }

  async reset(): Promise<void> {
    try {
      if (this.env.GUARDIAN_KV) {
        await this.env.GUARDIAN_KV.delete(this.getKey());
      } else {
        inMemoryCache.delete(this.getKey());
      }
    } catch {}
  }

  static async isDuplicateUpdate(updateId: number, env: Env): Promise<boolean> {
    const key = `update:${updateId}`;
    try {
      if (env.GUARDIAN_KV) {
        const exists = await env.GUARDIAN_KV.get(key);
        if (exists) return true;
        await env.GUARDIAN_KV.put(key, "1", { expirationTtl: 300 }); // 5 minutes deduplication
        return false;
      } else {
        if (inMemorySeenUpdates.has(updateId)) return true;
        inMemorySeenUpdates.add(updateId);
        if (inMemorySeenUpdates.size > 2000) {
          inMemorySeenUpdates.clear();
        }
        return false;
      }
    } catch {
      return false;
    }
  }
}
