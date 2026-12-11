/** Local open-source model support in the AI client, against a stubbed Ollama server. */
import { afterEach, describe, expect, it, vi } from "vitest";
import { z } from "zod";

process.env.AI_PROVIDER = "ollama";
process.env.LOCAL_LLM_URL = "http://llm.test";
process.env.LOCAL_LLM_MODEL = "qwen2.5:14b";
process.env.LOCAL_LLM_CONTEXT = "4096";

const { aiJSON, aiStatus, AIUnavailable } = await import("../src/ai/client");

const Schema = z.object({ verdict: z.enum(["correct", "incorrect"]), score: z.number() });
const call = (user = "Grade this.") => aiJSON({ task: "test", userId: null, system: "You grade answers.", user, schema: Schema });

function stub(reply: unknown, status = 200) {
  const fetchMock = vi.fn(async () => new Response(JSON.stringify(reply), { status, headers: { "content-type": "application/json" } }));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

describe("local model (Ollama)", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("is configured without an Anthropic key and constrains output to the zod schema", async () => {
    expect(aiStatus()).toMatchObject({ configured: true, model: "ollama:qwen2.5:14b" });
    const f = stub({ message: { content: '{"verdict":"correct","score":8}' }, done_reason: "stop", prompt_eval_count: 20, eval_count: 6 });
    expect(await call()).toEqual({ verdict: "correct", score: 8 });
    const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit];
    const body = JSON.parse(String(init.body));
    expect(url).toBe("http://llm.test/api/chat");
    expect(body.format.properties.verdict.enum).toEqual(["correct", "incorrect"]);
    expect(body.format.$schema).toBeUndefined();
    expect(body.options.num_ctx).toBe(4096);
  });

  it("rejects output that doesn't match the schema, truncated output and oversized prompts", async () => {
    stub({ message: { content: '{"verdict":"maybe","score":8}' }, done_reason: "stop" });
    await expect(call()).rejects.toBeInstanceOf(AIUnavailable);
    stub({ message: { content: '{"verdict":"corr' }, done_reason: "length" });
    await expect(call()).rejects.toMatchObject({ reason: "truncated" });
    const f = stub({});
    await expect(call("x".repeat(20000))).rejects.toMatchObject({ reason: "truncated" });
    expect(f).not.toHaveBeenCalled();
  });

  it("treats a server error as unavailable so callers fall back to the question bank", async () => {
    stub({ error: "model not found" }, 404);
    await expect(call()).rejects.toMatchObject({ reason: "api_error" });
  });
});
