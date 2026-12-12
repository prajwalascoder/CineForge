import json
from io import BytesIO

import pytest
from PIL import Image
from pydantic import ValidationError

from engine.assets.library import dependencies, fetch, ingest
from engine.compositor.movie import render
from engine.core.config import BLENDER, DATA, run
from engine.core.models import Camera, Project, Render, Scene, Settings, Shot
from engine.director.offline import direct, example
from engine.geospatial.route import route_frame
from engine.scene_compiler.plan import compile_plan, subtitle_text


def quick(scene=None):
    return Project(
        name="Smoke",
        settings=Settings(profile="Preview", fps=12),
        scenes=[scene or Scene(title="Still", duration_seconds=0.5)],
    )


def test_validation():
    with pytest.raises(ValidationError):
        Scene(title="Unknown", command="oops")
    with pytest.raises(ValidationError):
        Scene(title="No", duration_seconds=-2)
    with pytest.raises(ValidationError):
        Scene(title="No", asset_id="../sample")
    with pytest.raises(ValidationError):
        Scene(title="No", shots=[Shot(start=10, camera=Camera())])
    with pytest.raises(ValidationError):
        quick(Scene(title="Unsourced", classification="Verified event"))
    with pytest.raises(ValueError):
        compile_plan(Render(project=quick(), first=7))
    with pytest.raises(ValueError):
        compile_plan(Render(project=quick(Scene(title="No", asset_id="missing"))))


def test_director():
    scenes = direct("# Chapter one\nAt the airport.\nNew title.")
    assert scenes[0].chapter == "Chapter one" and scenes[0].asset_id == "airport"
    assert scenes[1].template == "title"
    p = example()
    plan, _ = compile_plan(Render(project=p, first=190, last=194))
    assert len(plan) == 2 and sum(x.stop - x.start for x in plan) == 5
    assert "00:00:00,083" in subtitle_text(plan, 24)


def test_duplicate_and_integrity():
    f = BytesIO()
    Image.new("RGB", (32, 32), "red").save(f, "PNG")
    a, b = [
        ingest(BytesIO(f.getvalue()), "image.png", "Own", "Test", []) for _ in range(2)
    ]
    assert a.id == b.id and a.dimensions == [32, 32]
    fetch(a.id)[1].write_bytes(b"changed")
    with pytest.raises(ValueError):
        dependencies(quick(Scene(title="a", asset_id=a.id)))


def test_map():
    s = Scene(
        title="Route", template="route", asset_id="land", route=[(-5, 45), (9, 49)]
    )
    images = [route_frame(s, fetch("land")[1], (640, 360), u) for u in (0, 1)]
    assert images[0].tobytes() != images[1].tobytes()


@pytest.mark.parametrize("profile", ["Preview", "720p", "1080p", "1440p", "4K"])
def test_profiles(profile):
    a = Settings(profile=profile)
    assert a.size[0] / a.size[1] == 16 / 9
    a.vertical = True
    assert a.size[1] / a.size[0] == 16 / 9


def test_recovery(tmp_path):
    p = quick()
    p.settings.vertical = True
    p.timeline.music = "horizon"
    p.scenes[0].voice = "alpine-vo"
    r = Render(project=p)
    out = tmp_path / "test.mp4"
    count = 0

    def progress(*args):
        nonlocal count
        count += 1
        if count == 2:
            raise InterruptedError()

    with pytest.raises(InterruptedError):
        render(r, out, progress)
    assert not out.exists()
    assert render(r, out) == 2
    assert render(r, out) == 6
    plan, _ = compile_plan(r)
    (DATA / "render_cache" / plan[0].key / "0000003.jpg").write_bytes(b"bad")
    assert render(r, out) == 5
    info = json.loads(
        run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out)])
    )["streams"]
    assert [s["codec_name"] for s in info] == ["h264", "aac"]
    assert (info[0]["width"], info[0]["height"]) == (360, 640)
    p.scenes[0].lighting.intensity = 65
    assert render(r, out) == 0


@pytest.mark.skipif(not BLENDER, reason="Blender not installed")
def test_blender(tmp_path):
    p = quick(
        Scene(template="aircraft", title="Flight", asset_id=None, duration_seconds=0.25)
    )
    p.settings.samples = 1
    r = Render(project=p)

    def pause(*args):
        raise InterruptedError

    out = tmp_path / "blender.mp4"
    with pytest.raises(InterruptedError):
        render(r, out, pause)
    assert render(r, out) == 1


def test_director_is_opt_in_and_constrained(monkeypatch):
    from engine.director import provider

    monkeypatch.delenv("CINEFORGE_DIRECTOR_URL", raising=False)
    with pytest.raises(ValueError):
        provider.suggestions("script")
    monkeypatch.setenv(
        "CINEFORGE_DIRECTOR_URL", "http://localhost:9999/v1/chat/completions"
    )
    monkeypatch.setenv("CINEFORGE_DIRECTOR_MODEL", "test")
    row = {
        "title": "Dusk",
        "visual": "airport",
        "camera": "Dolly in",
        "lighting": "Cool dusk",
        "duration": 6,
        "narration": "Dusk",
        "purpose": "Test",
    }

    class Reply:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [{"message": {"content": json.dumps({"scenes": [row]})}}]
            }

    monkeypatch.setattr(provider.httpx, "post", lambda *a, **kw: Reply())
    assert provider.suggestions("Dusk")[0].asset_id == "airport"
    row["classification"] = "Verified event"
    with pytest.raises(ValueError):
        provider.suggestions("Dusk")


def test_chart_and_audio_analysis(tmp_path):
    from engine.audio.analysis import analyse

    assert float(analyse("airport-vo")["lufs"]) < 0
    p = quick(
        Scene(
            title="Chart",
            template="chart",
            values=[1, 2, 3],
            asset_id=None,
            duration_seconds=0.25,
        )
    )
    render(Render(project=p), tmp_path / "chart.mp4")


def test_half_frame_rounding_and_shot():
    p = quick(
        Scene(title="Title", template="title", asset_id=None, duration_seconds=0.375)
    )
    assert compile_plan(Render(project=p))[0][0].length == 5
