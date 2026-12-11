import { Redis } from "ioredis";
import { config } from "./config";

/**
 * Thin KV facade over Redis with an in-process fallback, so rate limiting and
 * caching degrade gracefully (per-instance) instead of failing requests when Redis is down.
 */
let redis: Redis | null = null;
let healthy = false;

try {
  redis = new Redis(config.redisUrl, { lazyConnect: false, maxRetriesPerRequest: 1, enableOfflineQueue: false });
  redis.on("ready", () => (healthy = true));
  redis.on("error", () => (healthy = false));
  redis.on("end", () => (healthy = false));
} catch {
  redis = null;
}

const mem = new Map<string, { v: string; exp: number }>();
const memGet = (k: string) => {
  const e = mem.get(k);
  if (!e) return null;
  if (e.exp && e.exp < Date.now()) {
    mem.delete(k);
    return null;
  }
  return e.v;
};

export const kv = {
  get healthy() {
    return healthy;
  },
  async get(k: string): Promise<string | null> {
    if (healthy && redis) {
      try {
        return await redis.get(k);
      } catch {}
    }
    return memGet(k);
  },
  async set(k: string, v: string, ttlSec?: number) {
    if (healthy && redis) {
      try {
        if (ttlSec) await redis.set(k, v, "EX", ttlSec);
        else await redis.set(k, v);
        return;
      } catch {}
    }
    mem.set(k, { v, exp: ttlSec ? Date.now() + ttlSec * 1000 : 0 });
  },
  /** Atomic increment with expiry set on first write. Returns new value. */
  async incrBy(k: string, by: number, ttlSec: number): Promise<number> {
    if (healthy && redis) {
      try {
        const r = await redis.multi().incrby(k, by).expire(k, ttlSec, "NX").exec();
        return Number(r?.[0]?.[1] ?? 0);
      } catch {}
    }
    const cur = Number(memGet(k) ?? 0) + by;
    const prev = mem.get(k);
    mem.set(k, { v: String(cur), exp: prev?.exp || Date.now() + ttlSec * 1000 });
    return cur;
  },
  async del(k: string) {
    if (healthy && redis) {
      try {
        await redis.del(k);
      } catch {}
    }
    mem.delete(k);
  },
};

export async function cached<T>(key: string, ttlSec: number, fn: () => Promise<T>): Promise<T> {
  const hit = await kv.get(key);
  if (hit) return JSON.parse(hit) as T;
  const v = await fn();
  await kv.set(key, JSON.stringify(v), ttlSec);
  return v;
}
