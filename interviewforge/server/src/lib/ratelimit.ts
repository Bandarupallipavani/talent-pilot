import type { NextFunction, Request, Response } from "express";
import { config } from "../config";
import { kv } from "../redis";
import { HttpError } from "./http";

/** Fixed-window per-user (or per-IP when signed out) limiter backed by Redis. */
export function rateLimit(limit = config.limits.perMinute, bucket = "api") {
  const perMinute = Math.ceil(limit * config.limits.multiplier);
  return async (req: Request, res: Response, next: NextFunction) => {
    const who = req.user?.id ?? req.ip ?? "anon";
    const win = Math.floor(Date.now() / 60_000);
    try {
      const n = await kv.incrBy(`rl:${bucket}:${who}:${win}`, 1, 70);
      res.setHeader("X-RateLimit-Limit", String(perMinute));
      res.setHeader("X-RateLimit-Remaining", String(Math.max(0, perMinute - n)));
      if (n > perMinute) {
        res.setHeader("Retry-After", String(60 - (Math.floor(Date.now() / 1000) % 60)));
        return next(new HttpError(429, "You're going a bit fast — please wait a moment and try again.", "rate_limited"));
      }
    } catch {
      /* limiter must never take the API down */
    }
    next();
  };
}
