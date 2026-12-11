"""GitHub: OAuth (read:user, so only public repositories are ever read), repository analysis and example search.

The analysis only reports what it can point to: every detected framework, practice or architecture pattern carries the
repository and file path that shows it. It never claims skill levels.
"""
import asyncio
import base64
import json
import re
import tomllib
from collections import Counter, defaultdict
from datetime import UTC, datetime
from urllib.parse import urlencode

import httpx

from app.core.config import settings

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
API = "https://api.github.com"
SCOPES = ["read:user"]
MAX_REPOS = 30          # most recently pushed, non-fork repositories
DEEP_REPOS = 8          # of those, how many get languages + file tree + manifests (about 5 API calls each)
MANIFESTS_PER_REPO = 4
# In priority order: compose files first (service count), then dependency manifests.
MANIFESTS = ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml", "package.json", "requirements.txt",
             "pyproject.toml", "pom.xml", "build.gradle", "build.gradle.kts", "go.mod", "Cargo.toml", "Gemfile", "composer.json")


class GitHubNotConfigured(RuntimeError):
    pass


class GitHubError(RuntimeError):
    pass


def configured() -> bool:
    return bool(settings.github_client_id and settings.github_client_secret)


def auth_url(state: str) -> str:
    if not configured():
        raise GitHubNotConfigured("GitHub sign-in is not configured (GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET).")
    return AUTHORIZE_URL + "?" + urlencode({"client_id": settings.github_client_id, "redirect_uri": settings.github_redirect_uri,
                                            "scope": " ".join(SCOPES), "state": state, "allow_signup": "false"})


async def exchange_code(code: str) -> dict:
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(TOKEN_URL, headers={"Accept": "application/json"},
                         data={"client_id": settings.github_client_id, "client_secret": settings.github_client_secret,
                               "code": code, "redirect_uri": settings.github_redirect_uri})
        r.raise_for_status()
        tok = r.json()
        if "access_token" not in tok:
            raise GitHubError(tok.get("error_description") or "GitHub did not return a token")
        u = await c.get(f"{API}/user", headers=_headers(tok["access_token"]))
        u.raise_for_status()
    user = u.json()
    return {"id": str(user["id"]), "login": user["login"], "name": user.get("name"), "avatar_url": user.get("avatar_url"),
            "html_url": user.get("html_url"), "email": user.get("email"), "access_token": tok["access_token"],
            "scopes": [s for s in (tok.get("scope") or "").split(",") if s]}


def _headers(token: str | None) -> dict:
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "TalentPilot"}
    tok = token or settings.github_token
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


class Client:
    def __init__(self, token: str | None = None):
        self.http = httpx.AsyncClient(base_url=API, headers=_headers(token), timeout=20)
        self.calls = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        await self.http.aclose()

    async def get(self, path: str, **params):
        self.calls += 1
        r = await self.http.get(path, params=params or None)
        if r.status_code == 403 and r.headers.get("x-ratelimit-remaining") == "0":
            raise GitHubError("GitHub's API rate limit was reached; try again later (or set GITHUB_TOKEN on the server).")
        if r.status_code in (404, 409):  # missing, or an empty repository
            return None
        r.raise_for_status()
        return r.json()

    async def text(self, owner: str, repo: str, path: str) -> str | None:
        d = await self.get(f"/repos/{owner}/{repo}/contents/{path}")
        if not d or d.get("encoding") != "base64" or d.get("size", 0) > 200_000:
            return None
        return base64.b64decode(d["content"]).decode("utf-8", errors="replace")


# ------------------------------------------------------------------ detection rules
# Dependency name (lowercase, as in manifests) -> framework / library label.
FRAMEWORKS = {
    "react": "React", "next": "Next.js", "vue": "Vue", "nuxt": "Nuxt", "@angular/core": "Angular", "svelte": "Svelte",
    "express": "Express", "@nestjs/core": "NestJS", "fastify": "Fastify", "koa": "Koa", "hono": "Hono",
    "fastapi": "FastAPI", "django": "Django", "flask": "Flask", "spring-boot-starter-web": "Spring Boot",
    "spring-boot-starter": "Spring Boot", "github.com/gin-gonic/gin": "Gin", "github.com/gofiber/fiber": "Fiber",
    "actix-web": "Actix", "axum": "Axum", "rails": "Rails", "laravel/framework": "Laravel",
    "prisma": "Prisma", "@prisma/client": "Prisma", "sqlalchemy": "SQLAlchemy", "mongoose": "Mongoose", "typeorm": "TypeORM",
    "sequelize": "Sequelize", "tensorflow": "TensorFlow", "torch": "PyTorch", "scikit-learn": "scikit-learn", "pandas": "pandas",
}
# Dependency -> engineering signal.
DEP_SIGNALS = {
    "kafkajs": "messaging", "kafka-python": "messaging", "confluent-kafka": "messaging", "amqplib": "messaging", "pika": "messaging",
    "celery": "messaging", "bullmq": "messaging", "bull": "messaging", "rq": "messaging", "nats": "messaging", "aio-pika": "messaging",
    "spring-kafka": "messaging", "spring-boot-starter-amqp": "messaging", "github.com/segmentio/kafka-go": "messaging",
    "graphql": "graphql", "@apollo/server": "graphql", "apollo-server": "graphql", "strawberry-graphql": "graphql", "graphene": "graphql",
    "socket.io": "realtime", "ws": "realtime", "channels": "realtime", "websockets": "realtime", "socket.io-client": "realtime",
    "redis": "caching", "ioredis": "caching", "django-redis": "caching", "spring-boot-starter-data-redis": "caching",
    "@opentelemetry/api": "observability", "opentelemetry-api": "observability", "opentelemetry-sdk": "observability",
    "prom-client": "observability", "prometheus-client": "observability", "@sentry/node": "observability", "sentry-sdk": "observability",
    "jest": "testing", "vitest": "testing", "mocha": "testing", "pytest": "testing", "@playwright/test": "testing",
    "cypress": "testing", "junit-jupiter": "testing", "@pact-foundation/pact": "contract_testing", "pact-python": "contract_testing",
    "@module-federation/enhanced": "micro_frontends", "@originjs/vite-plugin-federation": "micro_frontends",
    "eventstore": "event_sourcing", "@eventstore/db-client": "event_sourcing", "esdbclient": "event_sourcing",
    "axon-spring-boot-starter": "event_sourcing", "@nestjs/cqrs": "cqrs", "mediatr": "cqrs",
    "serverless": "serverless", "aws-lambda": "serverless", "@aws-cdk/core": "iac", "aws-cdk-lib": "iac", "pulumi": "iac",
}


def _deps(path: str, content: str) -> set[str]:
    name = path.rsplit("/", 1)[-1]
    try:
        if name in ("package.json", "composer.json"):
            d = json.loads(content)
            keys = ("dependencies", "devDependencies") if name == "package.json" else ("require", "require-dev")
            return {k.lower() for sect in keys for k in (d.get(sect) or {})}
        if name == "requirements.txt":
            return {re.split(r"[\s<>=!~\[;]", ln.strip(), maxsplit=1)[0].lower() for ln in content.splitlines()
                    if ln.strip() and not ln.lstrip().startswith(("#", "-"))}
        if name == "pyproject.toml":
            d = tomllib.loads(content)
            reqs = list((d.get("project") or {}).get("dependencies") or [])
            reqs += list(((d.get("tool") or {}).get("poetry") or {}).get("dependencies") or {})
            return {re.split(r"[\s<>=!~\[;]", r.strip(), maxsplit=1)[0].lower() for r in reqs if r}
        if name in ("pom.xml", "build.gradle", "build.gradle.kts"):
            return {m.lower() for m in re.findall(r"(?:<artifactId>|[\"':])([a-zA-Z0-9_.-]+)(?:</artifactId>|:[\d$]|[\"'])", content)}
        if name == "go.mod":
            return {m.split()[0].lower() for m in re.findall(r"^\s*(?:require\s+)?([a-z0-9.\-]+/[^\s]+)\s+v", content, re.M)}
        if name == "Cargo.toml":
            return {k.lower() for k in (tomllib.loads(content).get("dependencies") or {})}
        if name == "Gemfile":
            return {m.lower() for m in re.findall(r"^\s*gem\s+['\"]([^'\"]+)", content, re.M)}
    except (ValueError, tomllib.TOMLDecodeError):
        return set()
    return set()


def _compose_services(content: str) -> int:
    m = re.search(r"^services:\s*$(.*?)(?=^\S|\Z)", content, re.M | re.S)
    return len(re.findall(r"^  [A-Za-z0-9_.-]+:\s*$", m.group(1), re.M)) if m else 0


def scan_tree(paths: list[str]) -> dict[str, str]:
    """Structural signals from a repository's file paths -> {signal: evidence path}."""
    found: dict[str, str] = {}
    lower = [p.lower() for p in paths]

    def first(pred) -> str | None:
        return next((paths[i] for i, p in enumerate(lower) if pred(p)), None)

    rules = {
        "testing": lambda p: bool(re.search(r"(^|/)(tests?|__tests__|spec)/|(_test\.go|\.spec\.[jt]sx?|\.test\.[jt]sx?|(^|/)test_[^/]+\.py)$", p)),
        "ci": lambda p: p.startswith(".github/workflows/") or p in (".gitlab-ci.yml", "jenkinsfile", ".circleci/config.yml"),
        "containers": lambda p: p.rsplit("/", 1)[-1] in ("dockerfile", "containerfile"),
        "iac": lambda p: p.endswith(".tf") or p.rsplit("/", 1)[-1] in ("pulumi.yaml", "cdk.json"),
        "kubernetes": lambda p: p.rsplit("/", 1)[-1] in ("chart.yaml", "kustomization.yaml", "skaffold.yaml") or p.startswith(("k8s/", "kubernetes/", "manifests/")),
        "serverless": lambda p: p.rsplit("/", 1)[-1] in ("serverless.yml", "serverless.yaml", "samconfig.toml") or p.startswith("netlify/functions/"),
        "monorepo": lambda p: bool(re.match(r"(packages|apps|services|libs)/[^/]+/(package\.json|pyproject\.toml|go\.mod|pom\.xml)$", p)),
        "hexagonal": lambda p: bool(re.search(r"(^|/)(ports|adapters)/", p)),
        "event_driven": lambda p: bool(re.search(r"(^|/)(events|consumers|producers|subscribers|listeners)/[^/]+\.\w+$", p)),
        "api_spec": lambda p: p.rsplit("/", 1)[-1] in ("openapi.yaml", "openapi.yml", "openapi.json", "swagger.yaml", "swagger.json") or p.endswith(".proto"),
    }
    for sig, pred in rules.items():
        if (hit := first(pred)):
            found[sig] = hit
    # CQRS: separate command and query sides (a lone commands/ folder is usually CLI tooling, e.g. Django management).
    cmd = first(lambda p: bool(re.search(r"(^|/)commands/[^/]+\.\w+$", p)) and "management/commands/" not in p)
    qry = first(lambda p: bool(re.search(r"(^|/)queries/[^/]+\.\w+$", p)))
    if cmd and qry:
        found["cqrs"] = f"{cmd} + {qry}"
    # Layered: a web/controller layer plus a separate service or data-access layer.
    # Both layers must sit under the same parent folder (app/controllers + app/services), so a top-level services/
    # folder of a microservices repository doesn't count.
    for i, p in enumerate(lower):
        m = re.search(r"(?:^|/)(controllers?|routes|handlers|views)/", p)
        if not m:
            continue
        base = p[: m.start(1)]
        logic = first(lambda q, b=base: q.startswith(b) and bool(re.match(r"(services|repositories|repository|dao|models)/", q[len(b):])))
        if logic:
            found["layered"] = f"{paths[i]} + {logic}"
            break
    # Clean architecture: a domain layer kept apart from infrastructure / application layers.
    dom = first(lambda p: bool(re.search(r"(^|/)domain/", p)))
    infra = first(lambda p: bool(re.search(r"(^|/)(infrastructure|application|usecases|use_cases)/", p)))
    if dom and infra:
        found.setdefault("hexagonal", f"{dom} + {infra}")
    # Several independently built services in one repository.
    svc = {p.rsplit("/", 1)[0] for p in lower if re.match(r"(services|apps)/[^/]+/(dockerfile|package\.json|go\.mod|pom\.xml|pyproject\.toml)$", p)}
    if len(svc) >= 2:
        found["microservices"] = f"{len(svc)} services under {sorted(svc)[0].split('/')[0]}/"
    return found


async def analyze(login: str, token: str | None = None) -> dict:
    """Analyse a user's public, non-fork repositories. Bounded: MAX_REPOS listed, DEEP_REPOS scanned in depth."""
    async with Client(token) as gh:
        repos = await gh.get(f"/users/{login}/repos", type="owner", sort="pushed", per_page=100) or []
        repos = [r for r in repos if not r.get("fork") and not r.get("archived")][:MAX_REPOS]
        sem = asyncio.Semaphore(4)

        async def one(r: dict, deep: bool) -> dict:
            async with sem:
                owner, name = r["owner"]["login"], r["name"]
                # Exact byte counts for scanned repositories; elsewhere the primary language weighted by repo size.
                if deep:
                    langs = await gh.get(f"/repos/{owner}/{name}/languages") or {}
                else:
                    langs = {r["language"]: max(1, r.get("size", 0)) * 1024} if r.get("language") else {}
                item = {"name": name, "url": r["html_url"], "description": (r.get("description") or "")[:300],
                        "language": r.get("language"), "languages": langs, "stars": r.get("stargazers_count", 0),
                        "topics": r.get("topics") or [], "pushed_at": r.get("pushed_at"), "frameworks": [], "signals": {}}
                if not deep or not r.get("default_branch"):
                    return item
                tree = await gh.get(f"/repos/{owner}/{name}/git/trees/{r['default_branch']}", recursive=1) or {}
                paths = [t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"][:20_000]
                signals = scan_tree(paths)
                frameworks: set[str] = set()
                manifests = sorted((p for p in paths if p.rsplit("/", 1)[-1] in MANIFESTS and p.count("/") <= 2),
                                   key=lambda p: (p.count("/"), MANIFESTS.index(p.rsplit("/", 1)[-1])))[:MANIFESTS_PER_REPO]
                for p in manifests:
                    content = await gh.text(owner, name, p)
                    if not content:
                        continue
                    if p.rsplit("/", 1)[-1] in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
                        n = _compose_services(content)
                        signals.setdefault("containers", p)
                        if n >= 3:
                            signals.setdefault("multi_service", f"{p} ({n} services)")
                        continue
                    for dep in _deps(p, content):
                        if dep in FRAMEWORKS:
                            frameworks.add(FRAMEWORKS[dep])
                        if dep in DEP_SIGNALS:
                            signals.setdefault(DEP_SIGNALS[dep], f"{p}: {dep}")
                item["frameworks"] = sorted(frameworks)
                item["signals"] = signals
                return item

        items = await asyncio.gather(*[one(r, i < DEEP_REPOS) for i, r in enumerate(repos)])
    languages: Counter = Counter()
    frameworks: dict[str, list[str]] = defaultdict(list)
    signals: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        languages.update(it["languages"])
        for f in it["frameworks"]:
            frameworks[f].append(it["name"])
        for s, ev in it["signals"].items():
            signals[s].append({"repo": it["name"], "url": it["url"], "evidence": ev})
    total = sum(languages.values()) or 1
    return {
        "login": login, "analyzed_at": datetime.now(UTC).isoformat(), "repos_listed": len(repos),
        "repos_scanned": min(len(repos), DEEP_REPOS), "api_calls": gh.calls,
        "languages": [{"name": k, "share": round(v * 100 / total, 1)} for k, v in languages.most_common(12)],
        "frameworks": {k: sorted(v) for k, v in sorted(frameworks.items(), key=lambda kv: -len(kv[1]))},
        "signals": dict(signals), "repos": items,
    }


async def search_examples(query: str, limit: int = 6) -> list[dict]:
    """Live GitHub repository search (public data). Results are real repositories, never generated."""
    async with Client() as gh:
        d = await gh.get("/search/repositories", q=query, sort="stars", order="desc", per_page=limit) or {}
    return [{"full_name": r["full_name"], "url": r["html_url"], "description": (r.get("description") or "")[:240],
             "stars": r.get("stargazers_count", 0), "language": r.get("language"), "topics": (r.get("topics") or [])[:6],
             "pushed_at": r.get("pushed_at")} for r in d.get("items", [])]
