import fs from "node:fs";
import path from "node:path";

// Minimal .env loader (no dependency). Real env vars win over the file.
function loadDotEnv() {
  const file = path.resolve(process.cwd(), ".env");
  if (!fs.existsSync(file)) return;
  for (const line of fs.readFileSync(file, "utf8").split("\n")) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
    if (!m || line.trim().startsWith("#")) continue;
    if (process.env[m[1]] === undefined) process.env[m[1]] = m[2].replace(/^["']|["']$/g, "");
  }
}
loadDotEnv();

const env = (k: string, d?: string) => {
  const v = process.env[k];
  if (v === undefined || v === "") {
    if (d === undefined) throw new Error(`Missing required env var ${k}`);
    return d;
  }
  return v;
};
const int = (k: string, d: number) => Number.parseInt(env(k, String(d)), 10);

export const config = {
  port: int("PORT", 4600),
  isProd: env("NODE_ENV", "development") === "production",
  appOrigin: env("APP_ORIGIN", "http://localhost:5600"),
  databaseUrl: env("DATABASE_URL", "postgres://interviewforge:interviewforge_dev@127.0.0.1:55440/interviewforge"),
  redisUrl: env("REDIS_URL", "redis://127.0.0.1:63800"),
  jwtSecret: env("JWT_SECRET"),
  dataKeyHex: env("DATA_ENCRYPTION_KEY"),

  ai: {
    /** "anthropic" (Claude), "ollama" (local open-source model) or "openai_compatible" (llama.cpp server, vLLM, LM Studio…). */
    provider: env("AI_PROVIDER", "anthropic") as "anthropic" | "ollama" | "openai_compatible",
    apiKeyPresent: Boolean(process.env.ANTHROPIC_API_KEY || process.env.ANTHROPIC_AUTH_TOKEN),
    model: env("AI_MODEL", "claude-opus-5-5"),
    refusalFallback: env("AI_REFUSAL_FALLBACK", "true") === "true",
    local: {
      url: env("LOCAL_LLM_URL", "http://127.0.0.1:11434"), // Ollama root, or an OpenAI-compatible base URL ending in /v1
      model: env("LOCAL_LLM_MODEL", "qwen2.5:14b"),
      apiKey: env("LOCAL_LLM_API_KEY", ""),
      context: int("LOCAL_LLM_CONTEXT", 16384),
      timeoutMs: int("LOCAL_LLM_TIMEOUT_MS", 300_000),
    },
  },
  limits: {
    dailyAiTokens: int("FREE_DAILY_AI_TOKENS", 120_000),
    dailyQuestions: int("FREE_DAILY_QUESTIONS", 250),
    globalDailyAiTokens: int("GLOBAL_DAILY_AI_TOKENS", 20_000_000),
    perMinute: int("RATE_LIMIT_PER_MINUTE", 90),
    /** scales every per-route limit (1 in production; raise for load tests) */
    multiplier: Number(env("RATE_LIMIT_MULTIPLIER", "1")),
  },
  embeddings: env("EMBEDDINGS", "minilm") as "minilm" | "hash",
  runner: {
    mode: env("RUNNER", "docker") as "docker" | "disabled",
    nodeImage: env("RUNNER_NODE_IMAGE", "node:24-bookworm-slim"),
    pythonImage: env("RUNNER_PYTHON_IMAGE", "python:3.12-slim"),
    timeoutMs: int("RUNNER_TIMEOUT_MS", 6000),
    maxConcurrency: int("RUNNER_MAX_CONCURRENCY", 4),
    /** optional OCI runtime for stronger isolation, e.g. "runsc" (gVisor) */
    dockerRuntime: env("RUNNER_DOCKER_RUNTIME", ""),
  },
  googleClientId: env("GOOGLE_CLIENT_ID", ""),
  /** Shared with TalentPilot (its FORGE_SSO_SECRET): verifies TalentPilot's single-sign-on tokens. Empty = SSO off. */
  talentpilotSsoSecret: env("TALENTPILOT_SSO_SECRET", ""),
  /** Path the session cookie is scoped to: "/forge" when served under TalentPilot's origin, so it never reaches TalentPilot. */
  cookiePath: env("COOKIE_PATH", "/"),
  smtpUrl: env("SMTP_URL", ""),
  mailFrom: env("MAIL_FROM", "InterviewForge <no-reply@example.com>"),
  adminEmail: env("ADMIN_EMAIL", ""),
  adminPassword: env("ADMIN_PASSWORD", ""),
};

if (config.isProd && (config.jwtSecret.length < 32 || config.dataKeyHex.length !== 64)) {
  throw new Error("JWT_SECRET must be >=32 chars and DATA_ENCRYPTION_KEY must be 64 hex chars in production");
}
