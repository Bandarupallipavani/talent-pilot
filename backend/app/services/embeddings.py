"""Local CPU sentence embeddings (fastembed / ONNX). No external API, no data leaves the server."""
import asyncio
import logging
from functools import lru_cache

from app.core.config import settings

log = logging.getLogger("talentpilot.embeddings")


@lru_cache
def _model():
    if not settings.embedding_model:
        return None
    try:
        from fastembed import TextEmbedding

        return TextEmbedding(settings.embedding_model, cache_dir=settings.embedding_cache_dir)
    except Exception as e:  # model download failure etc. — semantic scoring is optional
        log.warning("Embedding model unavailable: %s", e)
        return None


def embed_sync(texts: list[str]) -> list[list[float]] | None:
    m = _model()
    if m is None:
        return None
    return [v.tolist() for v in m.embed([t[:4000] for t in texts], batch_size=32)]


async def embed(texts: list[str]) -> list[list[float]] | None:
    if not texts:
        return []
    return await asyncio.to_thread(embed_sync, texts)


def profile_text(profile: dict) -> str:
    parts = [profile.get("headline") or "", profile.get("summary") or "",
             "Skills: " + ", ".join(s["skill"] if isinstance(s, dict) else s for s in profile.get("skills", [])),
             "Titles: " + ", ".join(profile.get("preferred_titles", []))]
    for e in profile.get("experience", [])[:4]:
        parts.append(f"{e.get('title') or ''} {' '.join(e.get('bullets', [])[:3])}")
    for p in profile.get("projects", [])[:4]:
        parts.append(f"{p.get('name')}: {p.get('description') or ''}")
    return "\n".join(x for x in parts if x.strip())


def job_text(title: str, description: str) -> str:
    return f"{title}\n{description[:3000]}"
