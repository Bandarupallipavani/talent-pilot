# Production image: API + built PWA on one origin.
# The code runner launches sibling containers, so the host must provide Docker access
# (see README → "Code runner in production" for the safer options).
FROM node:25-bookworm-slim AS web
# URL path the web app is served under: "/" on its own origin, "/forge/" inside TalentPilot.
ARG VITE_BASE=/
ENV VITE_BASE=$VITE_BASE
WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM node:25-bookworm-slim
ENV NODE_ENV=production
# The server-side code runner (RUNNER=docker) needs the Docker CLI. Build with WITH_DOCKER_CLI=0 when the runner is
# disabled (as inside TalentPilot): the engine packages are large and carry most of the image's CVEs.
ARG WITH_DOCKER_CLI=1
RUN apt-get update && apt-get upgrade -y \
 && apt-get install -y --no-install-recommends ca-certificates $([ "$WITH_DOCKER_CLI" = 1 ] && echo docker.io) \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app/server
COPY server/package*.json ./
# npm, npx and corepack are only needed to install; removing them drops their bundled (and often vulnerable) modules.
RUN npm ci --omit=dev --include=optional && npm i --no-save tsx \
 && rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack /root/.npm
COPY server/ ./
COPY --from=web /app/web/dist /app/web/dist
# Embedding-model cache, writable when the container runs as the unprivileged "node" user (mount a volume here to keep
# the downloaded model across restarts).
RUN mkdir -p node_modules/@huggingface/transformers/.cache && chown node:node node_modules/@huggingface/transformers/.cache
EXPOSE 4600
HEALTHCHECK --interval=30s --timeout=5s CMD node -e "fetch('http://127.0.0.1:4600/api/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node_modules/.bin/tsx", "src/index.ts"]
