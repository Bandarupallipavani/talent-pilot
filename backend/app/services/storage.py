"""Object storage abstraction. Local filesystem backend (encrypted at rest via Fernet) by default;
an S3-compatible backend can be added by implementing the same three functions."""
import os
import uuid
from pathlib import Path

from app.core.config import settings
from app.core.security import _fernet


def _root() -> Path:
    p = Path(settings.storage_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _safe_path(key: str) -> Path:
    root = _root().resolve()
    path = (root / key).resolve()
    if not str(path).startswith(str(root) + os.sep):
        raise ValueError("invalid storage key")
    return path


def put(prefix: str, data: bytes, ext: str) -> str:
    key = f"{prefix}/{uuid.uuid4().hex}{ext}"
    path = _safe_path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_fernet().encrypt(data))
    return key


def get(key: str) -> bytes:
    return _fernet().decrypt(_safe_path(key).read_bytes())


def delete(key: str) -> None:
    try:
        _safe_path(key).unlink()
    except FileNotFoundError:
        pass
