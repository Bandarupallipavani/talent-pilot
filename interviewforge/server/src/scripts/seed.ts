import bcrypt from "bcryptjs";
import { migrate, one, pool, q } from "../db";
import { config } from "../config";
import { insertQuestion } from "../bank/questions";
import { QuestionInputSchema } from "../bank/schema";
import { SEED_QUESTIONS } from "../seed";
import { embedder } from "../bank/embeddings";

await migrate();
const e = await embedder();
console.log(`[seed] embeddings: ${e.name}`);

let inserted = 0;
let updated = 0;
const dups: string[] = [];
for (const raw of SEED_QUESTIONS) {
  const input = QuestionInputSchema.parse(raw);
  const existed = await one(`SELECT 1 FROM questions WHERE external_id = $1`, [input.external_id]);
  // curated content is trusted: near-duplicates (e.g. DI questions sharing one data table) are allowed
  const r = await insertQuestion(input, { source: "curated", status: "approved", skipDupCheck: true });
  if (!r.id) dups.push(`${input.external_id} ≈ ${r.duplicateOf} (${r.similarity?.toFixed(2)})`);
  else if (existed) updated++;
  else inserted++;
}
console.log(`[seed] questions: ${inserted} inserted, ${updated} updated, ${dups.length} skipped as duplicates`);
for (const d of dups) console.log(`  dup: ${d}`);

if (config.adminEmail && config.adminPassword && config.adminPassword !== "change-me") {
  const hash = await bcrypt.hash(config.adminPassword, 11);
  await q(
    `INSERT INTO users (email, name, password_hash, role, ai_consent_at) VALUES ($1, 'Platform Admin', $2, 'admin', now())
     ON CONFLICT (email) DO UPDATE SET role = 'admin'`,
    [config.adminEmail.toLowerCase(), hash],
  );
  console.log(`[seed] admin account ready: ${config.adminEmail}`);
}

const counts = await q(`SELECT round_key, count(*)::int n FROM questions WHERE status='approved' GROUP BY 1 ORDER BY 1`);
console.table(counts);
await pool.end();
process.exit(0);
