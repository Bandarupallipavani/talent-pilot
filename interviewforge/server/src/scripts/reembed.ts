// Re-compute embeddings for every question with the currently configured embedder
// (run after switching EMBEDDINGS between "hash" and "minilm").
import { pool, q, vec } from "../db";
import { embedder } from "../bank/embeddings";

const e = await embedder();
const rows = await q<{ id: string; prompt: string }>(`SELECT id, prompt FROM questions WHERE embedding_model IS DISTINCT FROM $1`, [e.name]);
console.log(`[reembed] ${rows.length} questions → ${e.name}`);
for (const r of rows) {
  const [v] = await e.embed([r.prompt]);
  await q(`UPDATE questions SET embedding = $2::vector, embedding_model = $3 WHERE id = $1`, [r.id, vec(v), e.name]);
}
await pool.end();
process.exit(0);
