"""Verifiable skill evidence from InterviewForge assessments.

Flow: TalentPilot asks InterviewForge (server to server, 60-second service token) for the student's completed,
assessed sessions; the student picks one; TalentPilot re-fetches that session (never trusting numbers from the browser),
builds a payload, and signs it with Ed25519. Anyone can verify a badge at /verify/<id>, or offline against the public key
served at /api/evidence/public-key, by checking the signature over the canonical JSON of the payload.

The payload states the conditions honestly (timed or not, how many questions, tab switches, whether an AI graded it):
it is evidence of one result, not a certification.
"""
import base64
import hashlib
import json
import logging
import secrets
from datetime import UTC, datetime, timedelta

import httpx
import jwt
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import settings

log = logging.getLogger("talentpilot.evidence")
PAYLOAD_VERSION = 1
KIND_TITLES = {"diagnostic": "Placement diagnostic", "round": "Interview round", "subject": "Subject test"}
ROUND_TITLES = {"aptitude": "Aptitude", "technical_mcq": "Technical MCQ", "coding": "Coding", "technical_interview": "Technical interview",
                "system_design": "System design", "managerial": "Managerial", "hr": "HR"}


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


_key_cache: tuple[str, Ed25519PrivateKey] | None = None


def _private_key() -> Ed25519PrivateKey:
    global _key_cache
    material = settings.evidence_signing_key or settings.encryption_key or settings.jwt_secret
    if _key_cache and _key_cache[0] == material:
        return _key_cache[1]
    if settings.evidence_signing_key:
        seed = _unb64(settings.evidence_signing_key.strip())
        if len(seed) != 32:
            raise RuntimeError("EVIDENCE_SIGNING_KEY must be a base64url-encoded 32-byte seed")
    else:
        seed = HKDF(algorithm=hashes.SHA256(), length=32, salt=b"talentpilot", info=b"skill-evidence-signing-v1").derive(material.encode())
    key = Ed25519PrivateKey.from_private_bytes(seed)
    _key_cache = (material, key)
    return key


def public_key() -> Ed25519PublicKey:
    return _private_key().public_key()


def public_key_raw() -> bytes:
    return public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def key_id() -> str:
    return hashlib.sha256(public_key_raw()).hexdigest()[:16]


def public_key_pem() -> str:
    return public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


def canonical(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sign(payload: dict) -> str:
    return _b64(_private_key().sign(canonical(payload)))


def verify(payload: dict, signature: str, kid: str) -> bool:
    if kid != key_id():
        return False
    try:
        public_key().verify(_unb64(signature), canonical(payload))
        return True
    except (InvalidSignature, ValueError):
        return False


# ------------------------------------------------------------------ InterviewForge
def _service_token(user_id) -> str:
    now = datetime.now(UTC)
    return jwt.encode({"iss": "talentpilot", "aud": "interviewforge-internal", "sub": str(user_id), "iat": now,
                       "exp": now + timedelta(seconds=60), "jti": secrets.token_urlsafe(12)}, settings.forge_sso_secret, algorithm="HS256")


async def fetch_sessions(user_id, session_id: str | None = None) -> dict | None:
    """{linked, sessions: [...]} for the InterviewForge account linked to this TalentPilot user. None when
    InterviewForge isn't configured or can't be reached."""
    if not settings.forge_sso_secret:
        return None
    params = {"session_id": session_id} if session_id else None
    try:
        async with httpx.AsyncClient(timeout=8) as c:
            r = await c.get(f"{settings.forge_url.rstrip('/')}/api/internal/evidence", params=params,
                            headers={"Authorization": f"Bearer {_service_token(user_id)}"})
        if r.status_code != 200:
            log.warning("evidence: InterviewForge returned %s", r.status_code)
            return None
        return r.json()
    except (httpx.HTTPError, ValueError) as e:
        log.warning("evidence: InterviewForge unreachable: %s", e)
        return None


def title_for(s: dict) -> str:
    if s.get("kind") == "subject" and s.get("subject_label"):
        return s["subject_label"]
    if s.get("kind") == "round":
        return f"{ROUND_TITLES.get(s.get('round_key'), s.get('round_key', ''))} round"
    return KIND_TITLES.get(s.get("kind"), "Assessment")


def build_payload(evidence_id, holder: str, s: dict, issued_at: datetime) -> dict:
    limit = s.get("time_limit_sec")
    return {
        "v": PAYLOAD_VERSION,
        "id": str(evidence_id),
        "issuer": "TalentPilot",
        "source": "InterviewForge",
        "source_ref": str(s["id"]),
        "holder": holder,
        "assessment": {"kind": s.get("kind"), "title": title_for(s), "round": s.get("round_key"), "level": s.get("level_label")},
        "result": {"score": s.get("score"), "pass_mark": s.get("pass_mark"), "passed": s.get("passed"), "verdict": s.get("verdict")},
        "conditions": {
            "timed": bool(limit), "time_limit_minutes": round(limit / 60) if limit else None, "questions": s.get("questions"),
            "ai_graded": bool(s.get("ai_used")), "tab_switches": int(s.get("tab_switches") or 0),
            "paste_blocked": int(s.get("paste_blocked") or 0),
        },
        "topics": [{"topic": t.get("topic"), "score": t.get("score"), "questions": t.get("n")} for t in (s.get("topics") or [])[:8]],
        "completed_at": s.get("ended_at"),
        "issued_at": issued_at.isoformat(),
    }


def public_view(ev) -> dict:
    """What an employer or a verifier sees."""
    valid = verify(ev.payload, ev.signature, ev.key_id)
    return {"id": str(ev.id), "payload": ev.payload, "signature": ev.signature, "key_id": ev.key_id,
            "signature_valid": valid, "revoked": ev.revoked_at is not None,
            "revoked_at": ev.revoked_at.isoformat() if ev.revoked_at else None,
            "status": "revoked" if ev.revoked_at else ("verified" if valid else "invalid")}
