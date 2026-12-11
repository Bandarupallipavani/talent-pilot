# TalentPilot web (Next.js standalone output).
FROM node:24-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:24-alpine AS build
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
# The browser calls the API on this same origin (/api/*); Next rewrites those requests to BACKEND_URL.
# Rewrites are fixed at build time, so this must be the address of the API as seen from the web container.
ARG BACKEND_URL=http://api:8000
ENV BACKEND_URL=${BACKEND_URL}
# Realtime websocket goes to wss://<page origin>/api/ws, which the reverse proxy (Caddy) routes to the API.
ENV NEXT_PUBLIC_WS_SAME_ORIGIN=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:24-alpine AS run
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0
# Take the latest Alpine security fixes, and drop npm/yarn/corepack: the standalone server only needs `node`, and the
# package managers bundle their own dependencies (e.g. npm's tar) that the image scan would otherwise flag.
RUN apk upgrade --no-cache \
 && rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack /opt/yarn-* \
           /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack /usr/local/bin/yarn /usr/local/bin/yarnpkg \
 && addgroup -S -g 10001 web && adduser -S -u 10001 -G web web
COPY --from=build --chown=web:web /app/.next/standalone ./
COPY --from=build --chown=web:web /app/.next/static ./.next/static
USER web
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD wget -qO- http://127.0.0.1:3000/login >/dev/null || exit 1
CMD ["node", "server.js"]
