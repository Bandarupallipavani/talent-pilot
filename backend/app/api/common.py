import csv
import io
import uuid
from datetime import date, datetime
from decimal import Decimal

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func, inspect, select
from sqlalchemy.ext.asyncio import AsyncSession

HIDDEN = {"password_hash", "embedding", "access_token_enc", "refresh_token_enc", "storage_key", "pdf_key", "docx_key", "token_version"}


def ser(v):
    if isinstance(v, uuid.UUID):
        return str(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    return v


def row(obj, *, exclude: set[str] | None = None, include: dict | None = None) -> dict:
    if obj is None:
        return None
    ex = HIDDEN | (exclude or set())
    out = {c.key: ser(getattr(obj, c.key)) for c in inspect(obj).mapper.column_attrs if c.key not in ex}
    if include:
        out.update(include)
    return out


def rows(objs, **kw) -> list[dict]:
    return [row(o, **kw) for o in objs]


async def paginate(db: AsyncSession, q, page: int = 1, size: int = 25, mapper=row) -> dict:
    size = max(1, min(size, 200))
    page = max(1, page)
    total = (await db.execute(select(func.count()).select_from(q.order_by(None).subquery()))).scalar_one()
    items = (await db.execute(q.offset((page - 1) * size).limit(size))).unique().scalars().all()
    return {"items": [mapper(i) for i in items], "total": total, "page": page, "size": size,
            "pages": (total + size - 1) // size}


async def get_or_404(db: AsyncSession, model, id_, *, org_id=None, org_field: str = "org_id"):
    obj = await db.get(model, id_)
    if obj is None or (org_id is not None and getattr(obj, org_field) != org_id):
        raise HTTPException(404, f"{model.__name__} not found")
    return obj


def csv_response(filename: str, header: list[str], data: list[list]) -> StreamingResponse:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    for r in data:
        # Neutralize spreadsheet formula injection (OWASP: leading = + - @ tab CR)
        w.writerow([("'" + x) if isinstance(x, str) and x[:1] and x[:1] in "=+-@\t\r" else x for x in r])
    buf.seek(0)
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{filename}"'})
