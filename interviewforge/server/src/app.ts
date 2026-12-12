import express from "express";
import cookieParser from "cookie-parser";
import helmet from "helmet";
import path from "node:path";
import fs from "node:fs";
import { config } from "./config";
import { attachUser, csrfGuard } from "./lib/auth";
import { errorMiddleware, h } from "./lib/http";
import { rateLimit } from "./lib/ratelimit";
import { auth } from "./routes/auth";
import { goals } from "./routes/goals";
import { sessions } from "./routes/sessions";
import { subjects } from "./routes/subjects";
import { me } from "./routes/me";
import { admin } from "./routes/admin";
import { focus } from "./routes/focus";
import { integration } from "./routes/integration";
import { learn } from "./routes/learn";
import { pool } from "./db";
import { kv } from "./redis";
import { aiStatus } from "./ai/client";

export function createApp() {
  const app = express();
  app.disable("x-powered-by");
  app.set("trust proxy", 1);
  app.use(
    helmet({
      contentSecurityPolicy: {
        directives: {
          defaultSrc: ["'self'"],
          // 'wasm-unsafe-eval': the DSA practice runner executes Python with Pyodide (WebAssembly) in a Web Worker
          scriptSrc: ["'self'", "'wasm-unsafe-eval'", "https://accounts.google.com"],
          workerSrc: ["'self'", "blob:"],
          frameSrc: ["https://accounts.google.com"],
          connectSrc: ["'self'", "https://accounts.google.com"],
          styleSrc: ["'self'", "'unsafe-inline'", "https://accounts.google.com"],
          imgSrc: ["'self'", "data:", "https://*.googleusercontent.com"],
        },
      },
      crossOriginEmbedderPolicy: false,
    }),
  );

  // Same-origin by default (the web app is served by this process or proxied by Vite in dev).
  const allowedOrigin = new URL(config.appOrigin).origin; // APP_ORIGIN may include a path (e.g. /forge under TalentPilot)
  app.use((req, res, next) => {
    const origin = req.get("origin");
    if (origin && origin === allowedOrigin) {
      res.setHeader("Access-Control-Allow-Origin", origin);
      res.setHeader("Access-Control-Allow-Credentials", "true");
      res.setHeader("Access-Control-Allow-Headers", "Content-Type, X-Requested-With");
      res.setHeader("Access-Control-Allow-Methods", "GET,POST,PUT,PATCH,DELETE,OPTIONS");
      res.setHeader("Vary", "Origin");
    }
    if (req.method === "OPTIONS") return res.sendStatus(204);
    next();
  });

  app.use(express.json({ limit: "512kb" }));
  app.use(cookieParser());

  app.get(
    "/api/health",
    h(async () => {
      let db = false;
      try {
        await pool.query("SELECT 1");
        db = true;
      } catch {}
      return { ok: db, db, redis: kv.healthy, ai: aiStatus() };
    }),
  );

  const api = express.Router();
  api.use(attachUser);
  api.use(csrfGuard);
  api.use(rateLimit());
  api.use("/auth", auth);
  // Before the routers that apply requireAuth router-wide (sessions, subjects, me): its service-token endpoint has no session.
  api.use(focus);
  api.use(integration);
  api.use(goals);
  api.use(sessions);
  api.use(subjects);
  api.use(me);
  api.use(learn);
  api.use(admin);
  api.use((_req, res) => res.status(404).json({ error: "Not found", code: "not_found" }));
  app.use("/api", api);

  // Serve the built PWA in production (single origin, no CORS needed).
  const webDist = path.resolve(process.cwd(), "../web/dist");
  if (fs.existsSync(webDist)) {
    app.use(express.static(webDist, { index: false, maxAge: "7d", setHeaders: (res, p) => p.endsWith("sw.js") || p.endsWith(".html") ? res.setHeader("Cache-Control", "no-cache") : undefined }));
    app.get(/^\/(?!api\/).*/, (_req, res) => res.sendFile(path.join(webDist, "index.html")));
  }

  app.use(errorMiddleware);
  return app;
}
