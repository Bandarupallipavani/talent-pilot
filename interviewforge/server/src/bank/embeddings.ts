import { config } from "../config";

/**
 * Text embeddings for duplicate detection (384-d, cosine).
 *  - "minilm": all-MiniLM-L6-v2 run locally via transformers.js (free, no API calls, ~25 MB model download on first use)
 *  - "hash":   deterministic feature-hashing of word unigrams/bigrams + char trigrams (no download; weaker but fine for near-duplicates)
 * Each stored vector records which model produced it; comparisons only happen within one model.
 */
export const DIM = 384;
type Embedder = { name: string; embed: (texts: string[]) => Promise<number[][]> };

let active: Promise<Embedder> | null = null;

export function normalizeText(t: string) {
  return t
    .toLowerCase()
    .replace(/```[\s\S]*?```/g, " code ")
    .replace(/[^a-z0-9ऀ-෿\s]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function fnv1a(s: string) {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

export function hashEmbed(text: string): number[] {
  const v = new Float64Array(DIM);
  const t = normalizeText(text);
  const words = t.split(" ").filter(Boolean);
  const add = (feat: string, w: number) => {
    const h = fnv1a(feat);
    v[h % DIM] += (h & 0x80000000 ? -1 : 1) * w;
  };
  words.forEach((w, i) => {
    add("w:" + w, 1);
    if (i > 0) add("b:" + words[i - 1] + "_" + w, 1.2);
  });
  for (let i = 0; i + 3 <= t.length; i++) add("c:" + t.slice(i, i + 3), 0.3);
  const n = Math.hypot(...v) || 1;
  return Array.from(v, (x) => x / n);
}

const hashEmbedder: Embedder = { name: "hash-v1", embed: async (ts) => ts.map(hashEmbed) };

async function loadMiniLM(): Promise<Embedder> {
  const { pipeline } = await import("@huggingface/transformers");
  const extractor = await pipeline("feature-extraction", "Xenova/all-MiniLM-L6-v2", { dtype: "q8" } as any);
  return {
    name: "minilm-l6-v2",
    embed: async (texts) => {
      const out: number[][] = [];
      for (const t of texts) {
        const r: any = await extractor(t.slice(0, 2000), { pooling: "mean", normalize: true });
        out.push(Array.from(r.data as Float32Array));
      }
      return out;
    },
  };
}

export function embedder(): Promise<Embedder> {
  if (!active) {
    active =
      config.embeddings === "minilm"
        ? loadMiniLM().catch((e) => {
            console.warn(`[embeddings] MiniLM unavailable (${(e as Error).message}); falling back to hashing embedder`);
            return hashEmbedder;
          })
        : Promise.resolve(hashEmbedder);
  }
  return active;
}

export async function embed(text: string): Promise<{ model: string; vector: number[] }> {
  const e = await embedder();
  const [vector] = await e.embed([text]);
  return { model: e.name, vector };
}

export const cosine = (a: number[], b: number[]) => a.reduce((s, x, i) => s + x * b[i], 0);

/** Similarity above which two questions are treated as the same question. */
export const DUP_THRESHOLD: Record<string, number> = { "minilm-l6-v2": 0.9, "hash-v1": 0.75 };
export const dupThreshold = (model: string) => DUP_THRESHOLD[model] ?? 0.9;
