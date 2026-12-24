from pathlib import Path
import json
import pytest
from engine.renderer.stage.fleet import plan_airport, clearance


def catalog():
    return json.loads(Path("templates/fleets/omdb_fleet.json").read_text())


def test_aircraft_families():
    c = catalog()
    assert len(c["types"]) == 6 and len(c["paint"]) == 8
    assert len(set((s["span"], s["length"]) for s in c["types"].values())) == 6
    a = c["types"]["A380-800"]
    assert (a["engines"], a["decks"], a["wheels"]) == (4, 2, 22)
    assert sum(v[0] == "EK" for v in c["stands"].values()) > len(c["stands"]) / 2


def pair(x=95):
    return {
        "a": dict(kind="parking_position", ref="F8", points=[[0, 25], [0, 260]]),
        "b": dict(kind="parking_position", ref="F7", points=[[x, 25], [x, 260]]),
    }


def test_clearance_and_identity_guards():
    c = catalog()
    c["taxi"] = []
    c["stands"] = {k: c["stands"][k] for k in ["F8", "F7"]}
    safe = clearance(c, plan_airport(c, pair()))
    assert safe["minimum_rectangle_gap_m"] > 30
    with pytest.raises(ValueError, match="separation"):
        clearance(c, plan_airport(c, pair(53)))
    c["stands"]["F7"].append("A6-FKF")
    with pytest.raises(ValueError, match="Repeated"):
        plan_airport(c, pair())


def test_conflict_after_taxi_start():
    c = catalog()
    c["stands"] = {"F8": c["stands"]["F8"]}
    c["taxi"] = [dict(way="z", ref="Z", x=-120, speed=13, type="A320neo", airline="6E")]
    path = pair()
    path["z"] = dict(kind="taxiway", ref="Z", points=[[-200, 50], [100, 50]])
    plan = plan_airport(c, path)
    assert len(plan[1]["track"]) == 240
    with pytest.raises(ValueError, match="separation"):
        clearance(c, plan)
