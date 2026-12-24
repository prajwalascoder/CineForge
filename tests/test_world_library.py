import hashlib
import json
import zipfile
from datetime import UTC, datetime

import pytest

from engine.assets import worlds as library
from engine.director.world import Plan, aliases, direct, geographic, pose
from engine.geospatial import weather
from engine.renderer import world as render
from engine.scene_compiler.world_shot import compile_world

SAMPLE = "OMDB 300300Z 10006KT 7000 NSC 30/24 Q1009 NOSIG"
WHEN = datetime(2026, 12, 1, tzinfo=UTC)


@pytest.fixture
def plan(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "HOME", tmp_path / "store")
    monkeypatch.setattr(weather, "CACHE", tmp_path / "weather")
    digest = hashlib.sha256(b"immutable fixture").hexdigest()
    root = library.folder(digest)
    root.mkdir(parents=True)
    (root / "master.blend").write_bytes(b"immutable fixture")
    library.save(root / "integrity.json", {"master.blend": digest})
    library.save(root / "scene.json", {"aircraft": [], "kind": "dxb", "rate": 24})
    item = library.revise(
        "worlds",
        "Dubai",
        {"digest": digest, "kind": "dxb", "bytes": 17, "redistribute": False},
    )
    return Plan(world=item["id"], digest=digest)


def test_acceptance_and_lock(plan, monkeypatch):
    called = []

    def transport(url):
        called.append(url)
        return f"station,valid,metar\nOMDB,2026-09-30 03:00,{SAMPLE}\nOMDB,2026-09-30 03:30,FUTURE"

    monkeypatch.setattr(weather, "fetch", transport)
    assert all(
        aliases(x)
        for x in ("DXB", "OMDB", "Dubai Airport", "Dubai International Airport")
    )
    p = direct(
        plan,
        "Create a 60-second aerial shot of DXB on 30 September 2026 at 7:05 AM using historical weather.",
    )
    data = weather.get(p, now=WHEN)
    assert data["age_minutes"] == 5 and data["fields"]["visibility"] == 7000
    assert data["requested"] == "2026-09-30T03:05:00+00:00"
    assert data["raw"] == SAMPLE
    p.weather.lock = data["id"]
    a = compile_world(p, True)
    other = direct(
        p,
        "Keep everything identical but change the camera to a 90-degree top-down perspective.",
    )
    b = compile_world(other, True)
    assert a["count"] == b["count"] == 1440
    assert a["weather"] == b["weather"] and a["planes"] == b["planes"]
    assert other.model_dump(exclude={"shots"}) == p.model_dump(exclude={"shots"})
    assert a["shots"][0]["points"][0][1:4] != a["shots"][0]["points"][-1][1:4]
    assert b["shots"][0]["points"][0][-2] == 90
    assert len(called) == 1
    assert weather.get(p, offline=True)["cached"]
    assert geographic(p, *p.origin) == [0, 0]


def test_live_night(plan, monkeypatch):
    p = direct(plan, "Show Dubai Airport at night with live weather.")
    monkeypatch.setattr(
        weather,
        "fetch",
        lambda url: json.dumps(
            [
                {
                    "obsTime": WHEN.timestamp(),
                    "rawOb": "OMDB 010000Z 14008G12KT 2500 -RA BKN023CB 21/15 Q1017",
                    "icaoId": "OMDB",
                }
            ]
        ),
    )
    report = weather.get(p, now=WHEN)
    assert report["fields"]["layers"][0] == {"base": 701, "code": "BKN", "type": "CB"}
    assert report["fields"]["gust"] > 6 and report["render"]["rain"] > 0
    assert weather.astronomy(p)["elevation"] < 0
    assert weather.get(p, offline=True, now=WHEN)["cached"]


def test_offline_missing_never_invents(plan, monkeypatch):
    monkeypatch.setattr(weather, "fetch", lambda *_: pytest.fail("network"))
    p = direct(plan, "Historical weather from September 30, 2026")
    assert not weather.get(p, offline=True)["available"]
    with pytest.raises(ValueError, match="unavailable"):
        render.prepare(render.Request(plan=p, task="scene", offline=True))
    assert (
        weather.get(direct(p, "manual weather"), True)["classification"]
        == "artistic manual"
    )


@pytest.mark.parametrize("fps", [24, 25, 30, 48, 50, 60])
def test_duration_and_edits(plan, fps):
    p = direct(plan, f"30 minutes at {fps} fps")
    assert p.count == 1800 * fps
    higher = direct(p, "Move the camera 300 metres higher")
    assert higher.shots[0].camera.position[2] == 716
    slowed = direct(higher, "Reduce camera speed by 30 percent")
    assert slowed.shots[0].camera.speed == pytest.approx(8.4)
    assert direct(slowed, "Change the time to 6:30 AM").local.hour == 6
    assert direct(slowed, "Add more Emirates A380 aircraft").activity.extra_a380
    assert direct(slowed, "Move closer to Terminal 3").target == "Terminal 3"
    with pytest.raises(ValueError):
        direct(p, "32 minutes")
    with pytest.raises(ValueError):
        direct(p, "100 fps")


def test_version_history_and_corrupt_master(plan, tmp_path):
    clone = library.revise("worlds", "Copy", {"digest": plan.digest})
    assert clone["id"] != plan.world
    library.revise("worlds", "Updated", {"digest": "a" * 64}, plan.world, 1)
    assert library.version("worlds", plan.world, 1)["digest"] == plan.digest
    with pytest.raises(ValueError):
        library.revise("worlds", "Stale", {}, plan.world, 1)
    p = library.resolve(plan.world, plan.digest, True)
    (p / "master.blend").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Integrity"):
        library.resolve(plan.world, plan.digest, True)
    with pytest.raises(ValueError):
        library.folder("../evil")


def test_zip_member_traversal_is_not_extracted(plan, tmp_path, monkeypatch):
    monkeypatch.setattr(library, "BLENDER", "dummy")
    src = tmp_path / "bad.zip"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("../master.blend", b"bad")
    with pytest.raises(ValueError, match="Expected"):
        library.import_world(src, "bad")
    assert not (library.HOME / "blobs/master.blend").exists()


def test_recovery_uses_receipts(plan, tmp_path, monkeypatch):
    from PIL import Image

    monkeypatch.setattr(render, "DATA", tmp_path)
    monkeypatch.setattr(render, "BLENDER", "blender")
    monkeypatch.setattr(
        render.subprocess, "check_output", lambda *args, **kwargs: b"test"
    )
    plan.shots[0].duration = 0.125
    plan.format = "PNG"
    plan.height = 540
    calls = []

    def fake(spec, frames, out, cancel, stage):
        calls.append(list(frames))
        (out.parent / "scene.blend").write_bytes(b"copy")
        for f in frames:
            Image.new("RGB", (960, 540), (f, 0, 0)).save(out / f"{f}.png")
            yield f

    monkeypatch.setattr(render, "background", fake)

    def go():
        render.run(
            "world_fixture",
            render.prepare(render.Request(plan=plan, task="movie")),
            lambda *_: None,
            lambda: None,
            lambda *_: None,
        )

    go()
    go()
    (tmp_path / "outputs/world_fixture/frames/1.png").write_bytes(b"bad")
    go()
    assert calls == [[0, 1, 2], [1]]
    plan.shots[0].duration = 2
    with pytest.raises(ValueError, match="changed"):
        go()


def test_path_and_time_bounds(plan):
    q = plan.shots[0]
    q.camera.keys = [(0, 2, 4, 100), (1, 22, 14, 200)]
    q.camera.motion = "path"
    assert pose(q.camera, 0.5, 10)[:3] == [12, 9, 150]
    q.camera.keys.reverse()
    with pytest.raises(ValueError):
        Plan.model_validate(plan.model_dump())


def test_weather_times_are_not_reclassified(plan, monkeypatch):
    plan.weather.mode = "historical"
    with pytest.raises(ValueError, match="future"):
        weather.remote(plan, WHEN.replace(year=2028), WHEN)
    plan.weather.mode = "forecast"
    monkeypatch.setattr(
        weather,
        "fetch",
        lambda *_: json.dumps(
            {
                "properties": {
                    "timeseries": [
                        {
                            "time": WHEN.isoformat(),
                            "data": {"instant": {"details": {"air_temperature": 28}}},
                        }
                    ]
                }
            }
        ),
    )
    assert weather.remote(plan, WHEN, WHEN)["classification"] == "forecast"


def test_speed_and_waypoints(plan):
    p = direct(plan, "Fly over one minute at 9 m/s")
    assert p.count == 1440
    c = p.shots[0].camera
    assert c.speed == 9 and c.position == plan.shots[0].camera.position
    c.motion = "path"
    c.keys = [(0, 0, 0, 100), (0.4, 100, 20, 200), (1, 130, 70, 100)]
    left, center, right = (pose(c, t, 60) for t in (0.39999, 0.4, 0.40001))
    assert center[:3] == [100, 20, 200]
    assert right[0] > center[0] > left[0]
    assert center[0] - left[0] == pytest.approx(right[0] - center[0], rel=0.001)
    assert 100 <= min(left[2], right[2]) <= max(left[2], right[2]) <= 200


def test_weather_cache_age_and_track_lock(plan, monkeypatch):
    monkeypatch.setattr(
        weather,
        "fetch",
        lambda *_: json.dumps(
            [{"obsTime": WHEN.timestamp(), "rawOb": SAMPLE, "icaoId": "OMDB"}]
        ),
    )
    p = direct(plan, "live weather")
    assert weather.get(p, now=WHEN)["available"]
    stale = weather.get(p, now=WHEN.replace(hour=3), offline=True)
    assert stale["cached"] and stale["warning"] and stale["age_now_minutes"] == 180
    p = direct(p, "clear to overcast")
    p.tracks["Clouds"].locked = True
    with pytest.raises(ValueError, match="Unlock"):
        direct(p, "clear to overcast")


def test_reject_foreign_route_library(plan, tmp_path, monkeypatch):
    monkeypatch.setattr(library, "BLENDER", "dummy")
    src = tmp_path / "broken.zip"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("master.blend", b"immutable fixture")
        z.writestr("approach.gz", b"unrelated")
    with pytest.raises(ValueError, match="route database"):
        library.import_world(src, "world")


def test_solar_clock_uses_selected_day_and_site(plan):
    for event, field in (("sunrise", "sun_rise"), ("sunset", "sun_set")):
        p = direct(plan, f"At {event} on June 8, 2026")
        assert p.local.strftime("%H:%M") == weather.astronomy(p)[field]
    plan.origin = (17.3, 78.2)
    with pytest.raises(ValueError, match="No sunset"):
        direct(plan, "Sunset on June 21, 2026")
