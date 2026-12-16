import time

import sqlalchemy as sql
from alembic import command
from alembic.config import Config

from engine.core.config import DATA, ROOT
from engine.core.models import Project

db = sql.create_engine(
    "sqlite:///" + str(DATA / "studio.sqlite3"),
    connect_args={"check_same_thread": False, "timeout": 20},
)


def migrate():
    cfg = Config()
    cfg.set_main_option("script_location", str(ROOT / "apps/api/migrations"))
    with db.begin() as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")


migrate()
meta = sql.MetaData()
projects = sql.Table("projects", meta, autoload_with=db)
jobs = sql.Table("jobs", meta, autoload_with=db)


def write(q):
    with db.begin() as conn:
        return conn.execute(q).rowcount


def rows(q):
    with db.connect() as conn:
        return [dict(row) for row in conn.execute(q).mappings()]


def read(key, rev=None):
    q = sql.select(projects.c.body).where(projects.c.id == key)
    if rev is not None:
        q = q.where(projects.c.revision == rev)
    data = rows(q.order_by(projects.c.revision.desc()).limit(1))
    if data:
        return Project.model_validate_json(data[0]["body"])


def save(p):
    with db.begin() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        current = (
            conn.scalar(
                sql.select(sql.func.max(projects.c.revision)).where(
                    projects.c.id == p.id
                )
            )
            or 0
        )
        if current != p.revision:
            return None
        p = p.model_copy(update={"revision": current + 1})
        conn.execute(
            projects.insert().values(
                id=p.id,
                revision=p.revision,
                body=p.model_dump_json(),
                updated=time.time(),
            )
        )
        return p


def history():
    return rows(
        sql.select(
            *(c for c in jobs.c if c.name != "spec"),
            sql.case(
                (
                    jobs.c.id.startswith("model_"),
                    sql.func.json_extract(jobs.c.spec, "$.asset_id"),
                ),
            ).label("asset_id"),
        )
        .order_by(jobs.c.created.desc())
        .limit(100)
    )
