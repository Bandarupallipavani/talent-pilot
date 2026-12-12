"""Test configuration.

Integration tests run against a dedicated Postgres database (default ``talentpilot_test`` on the dev server; override with
TEST_DATABASE_URL) and Redis DB 15, so they never touch development data. The schema is created with the real Alembic
migrations, then seeded with the standard roles/plans/agent configs.
"""
import asyncio
import os
import secrets
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
TEST_DB_URL = os.environ.get("TEST_DATABASE_URL", "")
if not TEST_DB_URL:
    pytest.exit("Set TEST_DATABASE_URL, e.g. postgresql+asyncpg://talentpilot:<password>@127.0.0.1:55491/talentpilot_test",
                returncode=4)
os.environ.update({
    "JWT_SECRET": secrets.token_urlsafe(48),
    "DATABASE_URL": TEST_DB_URL,
    "REDIS_URL": os.environ.get("TEST_REDIS_URL", "redis://127.0.0.1:63891/15"),
    "STORAGE_DIR": tempfile.mkdtemp(prefix="tp-test-storage-"),
    "ENVIRONMENT": "test",
    "ANTHROPIC_API_KEY": "",  # tests exercise the deterministic engines only
    "LLM_PROVIDER": "anthropic",  # ...even when the developer's .env points at a local model
    "SMTP_HOST": "",
    "AUTH_RATE_LIMIT_PER_MINUTE": "10000",
    "RATE_LIMIT_PER_MINUTE": "10000",
    "SUPERADMIN_EMAIL": "admin@talentpilot.test",
    # Generated per run so no credential-like literal lives in the repo; "Aa1" satisfies the password-strength rule.
    "SUPERADMIN_PASSWORD": "Aa1" + secrets.token_urlsafe(16),
})

PASSWORD = "Aa1" + secrets.token_urlsafe(16)


def _db_ready() -> bool:
    import asyncpg

    async def go():
        dsn = TEST_DB_URL.replace("postgresql+asyncpg://", "postgresql://")
        base, name = dsn.rsplit("/", 1)
        conn = await asyncpg.connect(base + "/postgres")
        try:
            exists = await conn.fetchval("select 1 from pg_database where datname=$1", name)
            if exists:
                await conn.execute(f'DROP DATABASE "{name}" WITH (FORCE)')
            await conn.execute(f'CREATE DATABASE "{name}"')
        finally:
            await conn.close()

    try:
        asyncio.run(go())
    except Exception as e:  # pragma: no cover - environment without Postgres
        print(f"[tests] integration database unavailable: {e}", file=sys.stderr)
        return False
    env = {**os.environ}
    for cmd in ([sys.executable, "-m", "alembic", "upgrade", "head"], [sys.executable, "-m", "app.seed"]):
        r = subprocess.run(cmd, cwd=BACKEND, env=env, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"{' '.join(cmd)} failed:\n{r.stdout}\n{r.stderr}")
    return True


_READY: bool | None = None


def pytest_collection_modifyitems(config, items):
    global _READY
    if any("integration" in item.keywords for item in items):
        _READY = _db_ready()
        if not _READY:
            skip = pytest.mark.skip(reason="Postgres/Redis for integration tests not available")
            for item in items:
                if "integration" in item.keywords:
                    item.add_marker(skip)


def pytest_configure(config):
    config.addinivalue_line("markers", "integration: needs Postgres + Redis (created automatically)")


@pytest.fixture(scope="session")
async def app_client():
    import httpx

    from app.core.redis import get_redis
    from app.main import app

    await get_redis().flushdb()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test/api", timeout=60) as client:
        yield client


@pytest.fixture
def unique():
    return uuid.uuid4().hex[:8]


async def register(client, kind: str = "student", *, tag: str | None = None, org: str | None = None) -> dict:
    tag = tag or uuid.uuid4().hex[:8]
    body = {"email": f"{kind}.{tag}@example.com", "password": PASSWORD, "full_name": f"Test {kind.title()} {tag}",
            "account_type": kind}
    if kind != "student":
        body["organization_name"] = org or f"Test {kind} org {tag}"
    r = await client.post("/auth/register", json=body)
    assert r.status_code == 200, r.text
    data = r.json()
    data["headers"] = {"Authorization": f"Bearer {data['access_token']}"}
    data["email"] = body["email"]
    return data


async def run_workflows(max_runs: int = 50) -> list[str]:
    """Drain the workflow queue in-process (what the worker does), returning final statuses."""
    from app.agents import orchestrator
    from app.core.db import SessionLocal

    out = []
    for _ in range(max_runs):
        async with SessionLocal() as db:
            run = await orchestrator.claim(db)
        if run is None:
            break
        out.append(await orchestrator.execute(run.id))
    return out
