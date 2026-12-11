import type { NextFunction, Request, Response } from "express";
import { z } from "zod";

export class HttpError extends Error {
  constructor(public status: number, message: string, public code = "error", public extra?: Record<string, unknown>) {
    super(message);
  }
}

export const bad = (msg: string, code = "bad_request") => new HttpError(400, msg, code);
export const notFound = (msg = "Not found") => new HttpError(404, msg, "not_found");
export const forbidden = (msg = "Forbidden") => new HttpError(403, msg, "forbidden");

/** Parse + validate a request body (or query) with zod; throws 400 with field details. */
export function parse<T extends z.ZodType>(schema: T, data: unknown): z.infer<T> {
  const r = schema.safeParse(data);
  if (!r.success) {
    throw new HttpError(400, "Invalid input", "validation", {
      issues: r.error.issues.map((i) => ({ path: i.path.join("."), message: i.message })),
    });
  }
  return r.data;
}

type Handler = (req: Request, res: Response, next: NextFunction) => Promise<unknown>;
/** Wrap async route handlers so rejections reach the error middleware. Returned values are sent as JSON. */
export const h = (fn: Handler) => (req: Request, res: Response, next: NextFunction) => {
  fn(req, res, next)
    .then((out) => {
      if (out !== undefined && !res.headersSent) res.json(out);
    })
    .catch(next);
};

export function errorMiddleware(err: any, _req: Request, res: Response, _next: NextFunction) {
  if (err instanceof HttpError) {
    return res.status(err.status).json({ error: err.message, code: err.code, ...err.extra });
  }
  if (err?.type === "entity.too.large") return res.status(413).json({ error: "Payload too large", code: "too_large" });
  if (err?.code === "LIMIT_FILE_SIZE") return res.status(413).json({ error: "File too large (max 5 MB)", code: "too_large" });
  console.error("[error]", err);
  res.status(500).json({ error: "Something went wrong. Your progress is saved — please retry.", code: "internal" });
}
