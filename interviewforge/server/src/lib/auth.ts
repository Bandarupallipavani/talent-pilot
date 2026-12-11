import type { NextFunction, Request, Response } from "express";
import jwt from "jsonwebtoken";
import { config } from "../config";
import { one } from "../db";
import { HttpError } from "./http";

export interface AuthUser {
  id: string;
  email: string;
  name: string;
  role: "student" | "admin" | "college_admin";
  college_id: string | null;
  language: string;
  tier: string;
}

declare global {
  namespace Express {
    interface Request {
      user?: AuthUser;
    }
  }
}

export const COOKIE = "if_session";
const MAX_AGE_DAYS = 30;

export function setSessionCookie(res: Response, userId: string) {
  const token = jwt.sign({ sub: userId }, config.jwtSecret, { expiresIn: `${MAX_AGE_DAYS}d` });
  res.cookie(COOKIE, token, {
    httpOnly: true,
    secure: config.isProd,
    sameSite: "lax",
    maxAge: MAX_AGE_DAYS * 86_400_000,
    path: config.cookiePath,
  });
}
export const clearSessionCookie = (res: Response) => res.clearCookie(COOKIE, { path: config.cookiePath });

export async function loadUser(req: Request): Promise<AuthUser | null> {
  const token = req.cookies?.[COOKIE];
  if (!token) return null;
  try {
    const { sub } = jwt.verify(token, config.jwtSecret) as { sub: string };
    return await one<AuthUser>(`SELECT id, email, name, role, college_id, language, tier FROM users WHERE id = $1`, [sub]);
  } catch {
    return null;
  }
}

export async function attachUser(req: Request, _res: Response, next: NextFunction) {
  req.user = (await loadUser(req)) ?? undefined;
  next();
}

export function requireAuth(req: Request, _res: Response, next: NextFunction) {
  if (!req.user) return next(new HttpError(401, "Please sign in", "unauthenticated"));
  next();
}

export const requireRole =
  (...roles: AuthUser["role"][]) =>
  (req: Request, _res: Response, next: NextFunction) => {
    if (!req.user) return next(new HttpError(401, "Please sign in", "unauthenticated"));
    if (!roles.includes(req.user.role)) return next(new HttpError(403, "You don't have access to this area", "forbidden"));
    next();
  };

/**
 * CSRF defence for cookie auth: state-changing requests must carry a custom header that browsers
 * won't attach cross-site without a CORS preflight (which our CORS policy refuses for foreign origins).
 */
export function csrfGuard(req: Request, _res: Response, next: NextFunction) {
  if (["GET", "HEAD", "OPTIONS"].includes(req.method)) return next();
  if (req.get("x-requested-with") !== "interviewforge") return next(new HttpError(403, "Missing request header", "csrf"));
  next();
}
