import pg from "pg";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { config } from "./config";

export const pool = new pg.Pool({ connectionString: config.databaseUrl, max: 20 });

export async function q<T = any>(text: string, params: unknown[] = []): Promise<T[]> {
  const res = await pool.query(text, params as any[]);
  return res.rows as T[];
}
export async function one<T = any>(text: string, params: unknown[] = []): Promise<T | null> {
  const rows = await q<T>(text, params);
  return rows[0] ?? null;
}

export async function tx<T>(fn: (c: pg.PoolClient) => Promise<T>): Promise<T> {
  const c = await pool.connect();
  try {
    await c.query("BEGIN");
    const out = await fn(c);
    await c.query("COMMIT");
    return out;
  } catch (e) {
    await c.query("ROLLBACK");
    throw e;
  } finally {
    c.release();
  }
}

/** pgvector literal: "[0.1,0.2,...]" */
export const vec = (v: number[] | Float32Array) => `[${Array.from(v).map((x) => x.toFixed(6)).join(",")}]`;

export async function migrate() {
  const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), "migrations");
  await q(`CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, applied_at timestamptz DEFAULT now())`);
  const applied = new Set((await q<{ name: string }>(`SELECT name FROM schema_migrations`)).map((r) => r.name));
  for (const f of fs.readdirSync(dir).filter((f) => f.endsWith(".sql")).sort()) {
    if (applied.has(f)) continue;
    const sql = fs.readFileSync(path.join(dir, f), "utf8");
    await tx(async (c) => {
      await c.query(sql);
      await c.query(`INSERT INTO schema_migrations(name) VALUES ($1)`, [f]);
    });
    console.log(`[migrate] applied ${f}`);
  }
}
