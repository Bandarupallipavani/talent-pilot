import type { NextConfig } from "next";

// The browser talks to the API through this same origin (/api/*), so the httpOnly refresh cookie works without
// cross-site cookies. BACKEND_URL is read at build/start time (docker: http://api:8491).
const backend = process.env.BACKEND_URL || "http://127.0.0.1:8491";
// InterviewForge (the interview practice area) is served on this same origin under /forge; in production Caddy routes
// /forge/* to it directly, in development Next proxies it. It sets its own security headers (CSP, frame-ancestors 'self').
const forge = process.env.FORGE_URL || "http://127.0.0.1:4600";

const config: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backend}/api/:path*` },
      { source: "/forge", destination: `${forge}/` },
      { source: "/forge/:path*", destination: `${forge}/:path*` },
    ];
  },
  async headers() {
    return [{
      // Everything except /forge, which is InterviewForge's own response (it may be framed by our interview-prep page).
      source: "/((?!forge(?:/|$)).*)",
      headers: [
        { key: "X-Frame-Options", value: "DENY" },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        // Browsers ignore HSTS over plain http, so this is inert in local development and enforced behind TLS.
        { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains" },
      ],
    }, {
      // The embedded practice area offers spoken answers (speech recognition), so this page may delegate the microphone
      // to its same-origin frame. The browser still asks the student before any recording.
      source: "/student/interview-prep",
      headers: [{ key: "Permissions-Policy", value: "camera=(), microphone=(self), geolocation=()" }],
    }];
  },
};

export default config;
