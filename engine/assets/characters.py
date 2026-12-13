"""Immutable character revisions. Projects keep snapshots and stay portable."""

from threading import Lock

from engine.core.config import DATA
from engine.core.models import Character
from engine.director.humans import cast

_guard = Lock()


def history():
    versions = cast()
    for p in (DATA / "characters").glob("*.json"):
        versions.append(Character.model_validate_json(p.read_bytes()))
    return sorted(versions, key=lambda c: (c.name, c.id, -c.persona.version))


def save(actor: Character):
    if not actor.persona:
        raise ValueError("Versioned identity required")
    with _guard:
        current = max(
            (c.persona.version for c in history() if c.id == actor.id), default=0
        )
        if current and current != actor.persona.version:
            raise ValueError(
                "This identity has a newer revision. Select it or save a copy."
            )
        doc = actor.model_copy(deep=True)
        doc.persona.version = current + 1
        folder = DATA / "characters"
        folder.mkdir(exist_ok=True)
        path = folder / f"{actor.id}.{doc.persona.version}.json"
        tmp = path.with_suffix(".partial")
        tmp.write_text(doc.model_dump_json(indent=2), encoding="utf-8")
        tmp.replace(path)
        return doc
