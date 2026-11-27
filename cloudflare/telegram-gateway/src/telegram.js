export class TelegramClient {
  constructor(env) {
    this.env = env;
    this.apiBase = "https://api.telegram.org";
  }

  async sendMessage(chatId, text, parseMode) {
    if (!this.env.TELEGRAM_BOT_TOKEN) return false;
    const url = `${this.apiBase}/bot${this.env.TELEGRAM_BOT_TOKEN}/sendMessage`;
    const chunks = this.splitMessage(text, 3800);

    for (let i = 0; i < chunks.length; i++) {
      const chunk = chunks[i];
      const header = chunks.length > 1 ? `*(ตอนที่ ${i + 1}/${chunks.length})*\n\n` : "";
      const payload = {
        chat_id: chatId,
        text: `${header}${chunk}`,
      };
      if (parseMode) {
        payload.parse_mode = parseMode;
      }

      try {
        const resp = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        if (!resp.ok && parseMode) {
          delete payload.parse_mode;
          await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          });
        }
      } catch {
        return false;
      }
    }
    return true;
  }

  splitMessage(text, maxChars = 3800) {
    if (!text) return [];
    if (text.length <= maxChars) return [text];

    const chunks = [];
    const paragraphs = text.split("\n\n");
    let currentChunk = [];
    let currentLen = 0;

    for (const p of paragraphs) {
      if (currentLen + p.length + 2 <= maxChars) {
        currentChunk.push(p);
        currentLen += p.length + 2;
      } else {
        if (currentChunk.length) {
          chunks.push(currentChunk.join("\n\n"));
          currentChunk = [];
          currentLen = 0;
        }
        if (p.length > maxChars) {
          for (let i = 0; i < p.length; i += maxChars) {
            chunks.push(p.slice(i, i + maxChars));
          }
        } else {
          currentChunk.push(p);
          currentLen = p.length + 2;
        }
      }
    }
    if (currentChunk.length) {
      chunks.push(currentChunk.join("\n\n"));
    }
    return chunks;
  }
}
