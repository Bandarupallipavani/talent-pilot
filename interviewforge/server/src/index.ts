import { config } from "./config";
import { createApp } from "./app";
import { migrate } from "./db";
import { aiStatus } from "./ai/client";
import { embedder } from "./bank/embeddings";

await migrate();
embedder().then((e) => console.log(`[embeddings] using ${e.name}`));

createApp().listen(config.port, () => {
  const ai = aiStatus();
  console.log(`[server] InterviewForge API on http://localhost:${config.port}`);
  console.log(`[server] AI: ${ai.configured ? `enabled (${ai.model})` : "not configured — running on the curated bank with rule-based grading"}`);
});
