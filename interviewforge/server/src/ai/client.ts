import Anthropic from "@anthropic-ai/sdk";
import { betaZodOutputFormat } from "@anthropic-ai/sdk/helpers/beta/zod";
import { z } from "zod";
import { config } from "../config";
import { kv } from "../redis";
import { q } from "../db";

/**
 * Single entry point for every Claude call in the app.
 *  - structured JSON output validated against a zod schema
 *  - per-user daily token budget + global daily ceiling (cost control for the free tier)
 *  - circuit breaker: after repeated failures, skip the API for a cool-down window
 *  - SDK retries transient errors (429/5xx/network) with backoff; callers then fall back
 *    to the curated question bank / rule-based grading when this throws AIUnavailable.
 */

export class AIUnavailable extends Error {
  constructor(public reason: "no_key" | "budget" | "circuit_open" | "refusal" | "truncated" | "invalid" | "api_error", detail?: string) {
    super(detail ? `${reason}: ${detail}` : reason);
  }
}

const local = config.ai.provider !== "anthropic";
const client = !local && config.ai.apiKeyPresent ? new Anthropic({ maxRetries: 2, timeout: 90_000 }) : null;
const modelLabel = local ? `${config.ai.provider}:${config.ai.local.model}` : config.ai.model;

export type Effort = "low" | "medium" | "high";
const today = () => new Date().toISOString().slice(0, 10);

// ---- circuit breaker (per process) ----
let consecutiveFailures = 0;
let openUntil = 0;
const BREAK_AFTER = 4;
const COOL_DOWN_MS = 60_000;

export function aiStatus() {
  return {
    configured: local ? Boolean(config.ai.local.url && config.ai.local.model) : Boolean(client),
    model: modelLabel,
    circuitOpen: Date.now() < openUntil,
  };
}

export async function userTokensUsedToday(userId: string) {
  return Number((await kv.get(`ai:tok:${userId}:${today()}`)) ?? 0);
}

async function checkBudget(userId: string | null) {
  const globalUsed = Number((await kv.get(`ai:tok:global:${today()}`)) ?? 0);
  if (globalUsed >= config.limits.globalDailyAiTokens) throw new AIUnavailable("budget", "global daily ceiling reached");
  if (userId && (await userTokensUsedToday(userId)) >= config.limits.dailyAiTokens) {
    throw new AIUnavailable("budget", "user daily AI budget reached");
  }
}

async function recordUsage(userId: string | null, task: string, inTok: number, outTok: number, ok: boolean, error?: string) {
  const total = inTok + outTok;
  if (total > 0) {
    await kv.incrBy(`ai:tok:global:${today()}`, total, 172800);
    if (userId) await kv.incrBy(`ai:tok:${userId}:${today()}`, total, 172800);
  }
  q(`INSERT INTO ai_usage(user_id, task, model, input_tokens, output_tokens, ok, error) VALUES ($1,$2,$3,$4,$5,$6,$7)`, [
    userId,
    task,
    modelLabel,
    inTok,
    outTok,
    ok,
    error?.slice(0, 300) ?? null,
  ]).catch(() => {});
}

export interface AIJsonOptions<S extends z.ZodType> {
  task: string;
  userId: string | null;
  system: string;
  user: string;
  schema: S;
  maxTokens?: number;
  effort?: Effort;
}

export async function aiJSON<S extends z.ZodType>(o: AIJsonOptions<S>): Promise<z.infer<S>> {
  if (!local && !client) throw new AIUnavailable("no_key");
  if (Date.now() < openUntil) throw new AIUnavailable("circuit_open");
  await checkBudget(o.userId);

  try {
    if (local) return await localJSON(o);
    const res = await client!.beta.messages.parse({
      model: config.ai.model,
      max_tokens: o.maxTokens ?? 4000,
      // Stable instructions first so repeated calls share a cacheable prefix.
      system: [{ type: "text", text: o.system, cache_control: { type: "ephemeral" } }],
      messages: [{ role: "user", content: o.user }],
      output_config: { format: betaZodOutputFormat(o.schema), effort: o.effort ?? "medium" },
      ...(config.ai.refusalFallback ? { betas: ["server-side-fallback-2026-07-01"], fallbacks: "default" as const } : {}),
    });
    await recordUsage(o.userId, o.task, res.usage.input_tokens ?? 0, res.usage.output_tokens ?? 0, true);

    if (res.stop_reason === "refusal") throw new AIUnavailable("refusal");
    if (res.stop_reason === "max_tokens") throw new AIUnavailable("truncated");
    if (res.parsed_output == null) throw new AIUnavailable("invalid", "no parsed output");
    consecutiveFailures = 0;
    return res.parsed_output as z.infer<S>;
  } catch (e) {
    if (e instanceof AIUnavailable) throw e; // budget/refusal/parse issues don't trip the breaker
    let detail = String((e as Error)?.message ?? e);
    if (e instanceof Anthropic.RateLimitError) detail = "rate_limited";
    else if (e instanceof Anthropic.AuthenticationError) detail = "auth_failed";
    else if (e instanceof Anthropic.BadRequestError) detail = `bad_request ${detail}`;
    else if (e instanceof Anthropic.APIConnectionError) detail = "connection";
    consecutiveFailures++;
    if (consecutiveFailures >= BREAK_AFTER) openUntil = Date.now() + COOL_DOWN_MS;
    await recordUsage(o.userId, o.task, 0, 0, false, detail);
    console.warn(`[ai] ${o.task} failed: ${detail}`);
    throw new AIUnavailable("api_error", detail);
  }
}

/** Run an AI call, returning null instead of throwing so callers can fall back inline. */
export async function tryAI<T>(fn: () => Promise<T>): Promise<T | null> {
  try {
    return await fn();
  } catch (e) {
    if (e instanceof AIUnavailable) return null;
    throw e;
  }
}

/** Wrap untrusted text so the model treats it as data. Strips tag look-alikes that could close the wrapper. */
export function untrusted(tag: string, text: string) {
  const clean = String(text ?? "").replace(new RegExp(`</?${tag}[^>]*>`, "gi"), "");
  return `<${tag}>\n${clean}\n</${tag}>`;
}


// ---------------------------------------------------------------- local open-source models
const approxTokens = (s: string) => Math.ceil(s.length / 3); // conservative; real tokenizers average ~4 chars/token

/** JSON Schema for grammar-constrained decoding (Ollama / llama.cpp / vLLM), without the $schema marker. */
function jsonSchemaOf(schema: z.ZodType): Record<string, unknown> {
  const js = z.toJSONSchema(schema, { target: "draft-7", unrepresentable: "any" }) as Record<string, unknown>;
  delete js.$schema;
  return js;
}

async function localJSON<S extends z.ZodType>(o: AIJsonOptions<S>): Promise<z.infer<S>> {
  const { url, model, apiKey, context, timeoutMs } = config.ai.local;
  const system = `${o.system}\n\nReply with a single JSON object that matches the required schema, nothing else.`;
  const outBudget = Math.min(o.maxTokens ?? 4000, Math.max(1024, Math.floor(context / 4)));
  // Ollama would silently drop the start of an oversized prompt (the instructions); fall back instead.
  if (approxTokens(system) + approxTokens(o.user) + outBudget > context) throw new AIUnavailable("truncated", "prompt longer than the local model's context");
  const schema = jsonSchemaOf(o.schema);
  const messages = [{ role: "system", content: system }, { role: "user", content: o.user }];
  const base = url.replace(/\/+$/, "");
  const headers: Record<string, string> = { "content-type": "application/json", ...(apiKey ? { authorization: `Bearer ${apiKey}` } : {}) };
  const ollama = config.ai.provider === "ollama";
  const res = await fetch(ollama ? `${base}/api/chat` : `${base}/chat/completions`, {
    method: "POST",
    headers,
    signal: AbortSignal.timeout(timeoutMs),
    body: JSON.stringify(
      ollama
        ? { model, messages, stream: false, format: schema, keep_alive: "30m", options: { num_ctx: context, num_predict: outBudget, temperature: 0.2 } }
        : { model, messages, max_tokens: outBudget, temperature: 0.2, response_format: { type: "json_schema", json_schema: { name: "result", schema, strict: true } } },
    ),
  });
  if (!res.ok) throw new Error(`local LLM HTTP ${res.status}: ${(await res.text()).slice(0, 200)}`);
  const body = (await res.json()) as any;
  const text: string = ollama ? body?.message?.content ?? "" : body?.choices?.[0]?.message?.content ?? "";
  const finish: string | undefined = ollama ? body?.done_reason : body?.choices?.[0]?.finish_reason;
  const inTok = Number(ollama ? body?.prompt_eval_count : body?.usage?.prompt_tokens) || 0;
  const outTok = Number(ollama ? body?.eval_count : body?.usage?.completion_tokens) || 0;
  await recordUsage(o.userId, o.task, inTok, outTok, true);
  if (finish === "length") throw new AIUnavailable("truncated");
  let parsed: unknown;
  try {
    parsed = JSON.parse(text);
  } catch {
    throw new AIUnavailable("invalid", "local model returned invalid JSON");
  }
  const check = o.schema.safeParse(parsed);
  if (!check.success) throw new AIUnavailable("invalid", `local model output didn't match the schema: ${check.error.issues[0]?.message ?? ""}`);
  consecutiveFailures = 0;
  return check.data as z.infer<S>;
}
