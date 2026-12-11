import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";

// "/" when InterviewForge is served on its own origin; "/forge/" when it is served under TalentPilot's origin.
const BASE = (process.env.VITE_BASE || "/").replace(/\/?$/, "/");
const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");

export default defineConfig({
  base: BASE,
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["favicon.png", "apple-touch-icon.png"],
      manifest: {
        name: "InterviewForge — AI interview prep",
        short_name: "InterviewForge",
        description: "Free AI interview preparation: diagnostic, study plan, multi-round mock interviews and feedback.",
        theme_color: "#264a70",
        background_color: "#f7f7f4",
        display: "standalone",
        start_url: BASE,
        scope: BASE,
        icons: [
          { src: "icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      workbox: {
        // Pyodide (~13 MB) and the DSA problem files are cached at runtime on first use, not precached.
        globIgnores: ["pyodide/**", "dsa-data/**"],
        navigateFallback: `${BASE}index.html`,
        navigateFallbackDenylist: [new RegExp(`^${esc(BASE)}api/`)],
        runtimeCaching: [
          {
            urlPattern: ({ url }) => url.pathname.startsWith(`${BASE}pyodide/`),
            handler: "CacheFirst",
            options: { cacheName: "pyodide", expiration: { maxEntries: 12 } },
          },
          {
            urlPattern: ({ url }) => url.pathname.startsWith(`${BASE}dsa-data/`),
            handler: "StaleWhileRevalidate",
            options: { cacheName: "dsa-data", expiration: { maxEntries: 40 } },
          },
          {
            // Read-only views stay usable on flaky connections: fresh when online, last copy when offline.
            urlPattern: ({ url, request }) =>
              request.method === "GET" &&
              new RegExp(`^${esc(BASE)}api/(catalog|goals(/[^/]+(/(plan|dashboard))?)?|sessions/[^/]+|jd(/[^/]+)?)$`).test(url.pathname),
            handler: "NetworkFirst",
            options: { cacheName: "api-reads", networkTimeoutSeconds: 6, expiration: { maxEntries: 80, maxAgeSeconds: 7 * 86400 } },
          },
        ],
      },
    }),
  ],
  server: {
    port: 5600,
    proxy: { "/api": "http://127.0.0.1:4600" },
  },
  preview: { port: 5600, proxy: { "/api": "http://127.0.0.1:4600" } },
  build: { target: "es2020", sourcemap: false, chunkSizeWarningLimit: 400 },
  worker: { format: "es" },
});
