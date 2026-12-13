import pytest

from engine.core.semantic import Beat, Board, Entity, Event
from engine.director.capabilities import Registry, registry


def test_registry_and_graph():
    a = Entity(id="lead", subject="scientist", kind="human")
    b = Entity(id="boat", subject="ship", kind="vehicle")
    beat = Beat(
        id="a",
        purpose="test",
        duration=2,
        environment="ocean",
        subjects=["lead", "boat"],
    )
    board = Board(objective="test", entities=[a, b], beats=[beat])
    assert Board.model_validate_json(board.model_dump_json()) == board
    assert registry.resolve(a, ["swim"])[1].state == "Requires implementation"
    assert registry.resolve(b, ["sail"])[1].state == "Ready"
    custom = Registry()
    custom.register(registry.providers["atlas"])
    with pytest.raises(ValueError, match="Duplicate"):
        custom.register(registry.providers["atlas"])
    a.parent = b.id
    b.parent = a.id
    with pytest.raises(ValueError, match="cycle"):
        Board.model_validate_json(board.model_dump_json())


def test_event_contract():
    with pytest.raises(ValueError):
        Event(actor="a", action="walk", end=1, id="one", python="print(1)")
    with pytest.raises(ValueError):
        Entity(id="a", subject="sun", kind="scientific", position=[0, 0, float("nan")])
