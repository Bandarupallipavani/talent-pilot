"""Release-time database step: apply migrations, then the idempotent seed.

    python -m app.migrate

Run once per deploy, before the API starts (the `migrate` service in deploy/compose.yml). If the database is already at
a revision this release does not know (a rollback to an older image after a newer release migrated the schema), the
migrations are skipped with a warning instead of failing, so the older release can still start. Migrations are written
expand-then-contract, so the previous release keeps working on the newer schema.
"""
import asyncio
import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic.util.exc import CommandError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings

log = logging.getLogger("talentpilot.migrate")
INI = Path(__file__).resolve().parents[1] / "alembic.ini"


async def _db_revisions() -> set[str]:
    engine = create_async_engine(settings.database_url)
    try:
        async with engine.connect() as c:
            exists = (await c.execute(text("select to_regclass('alembic_version') is not null"))).scalar_one()
            if not exists:
                return set()
            return {r[0] for r in await c.execute(text("select version_num from alembic_version"))}
    finally:
        await engine.dispose()


def _unknown(revisions: set[str], script: ScriptDirectory) -> set[str]:
    unknown = set()
    for rev in revisions:
        try:
            if script.get_revision(rev) is None:
                unknown.add(rev)
        except CommandError:
            unknown.add(rev)
    return unknown


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    cfg = Config(str(INI))
    cfg.set_main_option("script_location", str(INI.parent / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    current = asyncio.run(_db_revisions())
    unknown = _unknown(current, script)
    if unknown:
        log.warning("database is at revision %s, which is newer than this release (head %s); skipping migrations. "
                    "This is expected right after a rollback.", ", ".join(sorted(unknown)), script.get_current_head())
    else:
        log.info("migrating database from %s to %s", ", ".join(sorted(current)) or "empty", script.get_current_head())
        command.upgrade(cfg, "head")

    from app.seed import seed

    asyncio.run(seed())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
