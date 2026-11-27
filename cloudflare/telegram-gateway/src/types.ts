export interface Env {
  TELEGRAM_BOT_TOKEN: string;
  TELEGRAM_ALLOWED_USER_ID: string;
  TELEGRAM_WEBHOOK_SECRET?: string;
  GEMINI_API_KEY: string;
  GEMINI_MODEL?: string;
  GITHUB_TOKEN?: string;
  MONITORED_REPOSITORIES?: string;
  MAX_HISTORY_MESSAGES?: string;
  GUARDIAN_KV?: KVNamespace;
}

export interface TelegramUser {
  id: number;
  is_bot: boolean;
  first_name: string;
  username?: string;
}

export interface TelegramChat {
  id: number;
  type: string;
}

export interface TelegramMessage {
  message_id: number;
  from?: TelegramUser;
  chat: TelegramChat;
  date: number;
  text?: string;
}

export interface TelegramUpdate {
  update_id: number;
  message?: TelegramMessage;
}

export interface ConversationMessage {
  role: "user" | "model";
  parts: { text: string }[];
}
