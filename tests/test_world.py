import pytest

from engine.core.semantic import Beat, Entity, Event
from engine.scene_compiler.world import World, route


def event(name, action, start, end, **kw):
    return Event(id=name, actor="lead", action=action, start=start, end=end, **kw)


def setup(*events):
    cast = [
        Entity(id=id, subject="human", kind="human", position=(0, y, 0))
        for id, y in [("lead", 0), ("second", 1)]
    ]
    beat = Beat(
        id="a",
        duration=10,
        purpose="team",
        environment="office",
        subjects=[c.id for c in cast],
        events=events,
    )
    return World(entities={c.id: c for c in cast}), beat


def test_navigation_and_persistence():
    world, beat = setup(event("walk", "walk", 0, 9, destination=(6, 0, 0)))
    beat.obstacles = [(2, -1, 4, 1)]
    new, paths, clips = world.advance(beat)
    assert len(paths["walk"]) == 4 and clips[-1].end == 9
    assert new.entities["lead"].position == (6, 0, 0) and world.time == 0
    assert World.model_validate_json(new.model_dump_json()) == new
    with pytest.raises(ValueError, match="inside"):
        route((0, 0, 0), (3, 0, 0), beat.obstacles, 0.3)


def test_queue_reservations_and_ownership():
    world, beat = setup(
        event("get", "pickup", 0, 2, target="second"),
        event(
            "pass", "handover", 2, 4, target="second", recipient="second", after=["get"]
        ),
    )
    # Use a distinct transferable document.
    world.entities["file"] = Entity(id="file", kind="object", subject="document")
    beat.subjects.append("file")
    for e in beat.events:
        e.target = "file"
    new, _, _ = world.advance(beat)
    assert new.owners == {"file": "second"} and new.time == 10
    beat.events[-1].start = 1
    with pytest.raises(ValueError, match="prerequisite"):
        world.advance(beat)
    assert not world.owners
    beat.events[-1] = event("busy", "look", 0, 3)
    with pytest.raises(ValueError, match="reservation"):
        world.advance(beat)
