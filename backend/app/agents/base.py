"""Agent base: every agent action is recorded (AgentExecution), respects admin enable/disable switches,
and reports which method (deterministic rules vs LLM) produced the result."""
import functools
import logging
import time
import traceback
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AgentConfig, AgentExecution
from app.services import llm

log = logging.getLogger("talentpilot.agents")


@dataclass
class AgentSpec:
    key: str
    name: str
    description: str
    tools: list[str]
    permissions: list[str]
    human_approval: list[str] = field(default_factory=list)


REGISTRY: dict[str, AgentSpec] = {}


def register(spec: AgentSpec) -> AgentSpec:
    REGISTRY[spec.key] = spec
    return spec


class AgentDisabled(RuntimeError):
    pass


@dataclass
class RunContext:
    db: AsyncSession
    org_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    workflow_run_id: uuid.UUID | None = None
    method: str = "rules"
    tokens_in: int = 0
    tokens_out: int = 0

    def used_llm(self, res: "llm.LLMResult") -> None:
        self.method = "llm" if self.method == "rules" else self.method
        self.tokens_in += res.input_tokens
        self.tokens_out += res.output_tokens


async def agent_config(db: AsyncSession, key: str) -> AgentConfig | None:
    return await db.get(AgentConfig, key)


async def llm_allowed(db: AsyncSession, key: str) -> bool:
    if not llm.available():
        return False
    cfg = await agent_config(db, key)
    return cfg is None or cfg.use_llm


def action(agent_key: str, name: str):
    """Decorator recording an execution row around an agent action. First arg must be RunContext."""

    def deco(fn):
        @functools.wraps(fn)
        async def wrapper(ctx: RunContext, *args, **kwargs):
            cfg = await agent_config(ctx.db, agent_key)
            if cfg is not None and not cfg.enabled:
                raise AgentDisabled(f"Agent '{agent_key}' is disabled by the administrator")
            started = datetime.now(UTC)
            t0 = time.perf_counter()
            ex = AgentExecution(id=uuid.uuid4(), agent=agent_key, action=name, workflow_run_id=ctx.workflow_run_id,
                                org_id=ctx.org_id, user_id=ctx.user_id, status="running",
                                input_summary=_summ(kwargs or {"args": [str(a) for a in args][:3]}), started_at=started)
            ctx.method, ctx.tokens_in, ctx.tokens_out = "rules", 0, 0
            try:
                result = await fn(ctx, *args, **kwargs)
                ex.status = "succeeded"
                ex.output_summary = _summ(result if isinstance(result, dict) else {"result": str(result)[:300]})
                return result
            except Exception as e:
                ex.status = "failed"
                ex.error = f"{type(e).__name__}: {e}"[:2000]
                log.warning("agent %s.%s failed: %s\n%s", agent_key, name, e, traceback.format_exc(limit=4))
                raise
            finally:
                ex.finished_at = datetime.now(UTC)
                ex.duration_ms = int((time.perf_counter() - t0) * 1000)
                ex.method = ctx.method
                ex.llm_input_tokens, ex.llm_output_tokens = ctx.tokens_in, ctx.tokens_out
                # Record in an independent session so failures are logged even if the caller rolls back.
                from app.core.db import SessionLocal

                async with SessionLocal() as s:
                    s.add(ex)
                    await s.commit()

        wrapper.agent_key = agent_key
        return wrapper

    return deco


def _summ(d: dict) -> dict:
    out = {}
    for k, v in list(d.items())[:12]:
        if isinstance(v, (str, int, float, bool)) or v is None:
            out[k] = v if not isinstance(v, str) else v[:200]
        elif isinstance(v, uuid.UUID):
            out[k] = str(v)
        elif isinstance(v, (list, tuple)):
            out[k] = f"[{len(v)} items]"
        elif isinstance(v, dict):
            out[k] = f"{{{len(v)} keys}}"
        else:
            out[k] = type(v).__name__
    return out
