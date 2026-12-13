import subprocess
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from apps.api.main import app
from engine.assets.library import ingest
from engine.compositor.movie import render
from engine.core.config import BLENDER, DATA, ROOT
from engine.core.models import Graphic, Project, Render
from engine.director.story import Story, continuity, direct_story
from engine.scene_compiler.plan import compile_plan
from scripts.northwell import build


def plan(**fields):
    beat = {
        "id": "demo",
        "purpose": "Inspect",
        "subject": "Test",
        "action": "show",
        "seconds": 1,
    }
    return direct_story(
        Story(
            id="direction", name="Direction", fictional=True, beats=[{**beat, **fields}]
        )
    )


def photo(color, source="Original"):
    f = BytesIO()
    im = Image.new("RGB", (122, 65), color)
    im.paste("black", (35, 0, 66, 54))
    im.save(f, format="PNG")
    f.seek(0)
    return ingest(f, "original.png", "Own", source, [], "allowed").id


def test_story_to_api_and_continuity():
    story = Story.model_validate_json(
        (ROOT / "templates/northwell/story.json").read_bytes()
    )
    p = direct_story(story)
    assert [s.direction.visual for s in p.scenes] == [
        "geography",
        "human",
        "technical",
        "data",
    ]
    assert direct_story(story) == p
    assert not any(continuity(p).values())
    p.scenes[1].direction.links = ["absent"]
    assert "Missing" in continuity(p)["inside"][0]
    with TestClient(app) as client:
        assert client.post(
            "/api/story", json=story.model_dump(mode="json")
        ).json() == direct_story(story).model_dump(mode="json")
        res = client.get("/api/studies/northwell")
        assert res.json() == build().model_dump(mode="json")
        rows = client.post("/api/review", json=res.json()).json()
        assert len(rows) == 11 and sum(r["frames"] for r in rows) == 720


def test_editorial_and_3d_cache():
    p = build()

    def keys(project):
        return [(s.plate, s.key) for s in compile_plan(Render(project=project))[0]]

    first = keys(p)
    assert first == keys(Project.model_validate_json(p.model_dump_json()))
    d = p.scenes[1].direction
    d.review = "Approved"
    d.note = "Keep"
    assert first == keys(p)
    d.graphics[0].text = "Two below"
    after = keys(p)
    assert first[1][0] == after[1][0] and first[1][1] != after[1][1]
    p.scenes[1].camera.focal_length_mm += 1
    assert keys(p)[1][0] != first[1][0] and keys(p)[2:] == first[2:]
    p.scenes[1].direction.graphics[0].target = "missing"
    with pytest.raises(ValueError, match="tracking target"):
        Project.model_validate_json(p.model_dump_json())


@pytest.mark.parametrize("minutes", [10, 20, 30])
def test_longform_planning(minutes):
    p = build()
    p.scenes = [
        s.model_copy(update={"scene_id": f"{n}_{s.scene_id}", "seed": s.seed + n})
        for n in range(minutes)
        for s in p.scenes
    ]
    segments, _ = compile_plan(Render(project=p))
    assert len(segments) == 11 * minutes
    assert sum(s.length for s in segments) == minutes * 720
    assert len({s.key for s in segments}) == len(segments)
    shot = compile_plan(
        Render(
            project=p, scene_id=p.scenes[-1].scene_id, first=5, last=13, refresh=True
        )
    )[0]
    assert (
        len(shot) == 1 and shot[0].refresh and (shot[0].start, shot[0].stop) == (5, 14)
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"subject": "unidentified"},
        {"visual": "document"},
        {"visual": "reconstruction"},
        {"subject": "crew", "action": "swim"},
        {"visual": "vehicle", "subject": "helicopter"},
        {"visual": "archive", "asset": "missing"},
        {"visual": "technical"},
        {"visual": "data", "values": [1]},
        {"visual": "parallax", "asset": "alpine"},
        {
            "visual": "timeline",
            "graphics": [{"kind": "label", "text": "late", "end": 3}],
        },
    ],
)
def test_no_automatic_substitute(kwargs):
    with pytest.raises(ValueError):
        plan(**kwargs)


def test_defaults_and_auto_movement():
    assert (
        plan(subject="Aircraft", action="Bank").scenes[0].objects[0].animation == "bank"
    )
    assert plan(subject="Facility").scenes[0].tracks[0].channel == "spin"
    assert (
        plan(asset="lift", visual="technical").scenes[0].tracks[0].channel == "explode"
    )
    assert (
        plan(action="Trace a route", route=[[1, 2], [4, 5]]).scenes[0].template
        == "route"
    )


@pytest.mark.parametrize("visual", ["parallax", "document", "timeline", "data"])
def test_finish_non_3d_visual(visual, tmp_path):
    options = {"visual": visual}
    if visual == "document":
        options.update(
            asset=photo("navy"),
            graphics=[
                Graphic(
                    kind="document",
                    points=[(0.2, 0.3), (0.55, 0.45)],
                    end=1,
                    text="Log",
                )
            ],
        )
    elif visual == "parallax":
        options.update(asset=photo("teal"), depth_mask=photo("white"))
    elif visual == "data":
        options.update(values=[6, 3])
    p = plan(**options)
    req = Render(project=p)
    render(req, tmp_path / "editorial.mp4")
    seg = compile_plan(req)[0][0]
    paths = sorted((DATA / "render_cache" / seg.key).glob("*.jpg"))
    assert len(paths) == 12 and len({f.read_bytes() for f in paths}) > 6


def test_media_rights_and_length(tmp_path):
    with pytest.raises(ValueError, match="rights"):
        plan(
            visual="parallax",
            asset=photo("red", "Google Images"),
            depth_mask=photo("white"),
        )
    movie = tmp_path / "test.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=128x72:rate=12",
            "-t",
            "1",
            str(movie),
        ],
        check=True,
    )
    with movie.open("rb") as f:
        asset = ingest(f, "test.mp4", "Own", "Generated", [], "allowed").id
    with pytest.raises(ValueError, match="Looping"):
        plan(visual="archive", asset=asset, seconds=2)
    render(
        Render(project=plan(visual="archive", asset=asset)), tmp_path / "licensed.mp4"
    )


@pytest.mark.skipif(not BLENDER, reason="Requires Blender")
def test_projected_tracking_and_recovery(tmp_path):
    p = build()
    req = Render(project=p, scene_id="couple", first=15, last=16)
    seg = compile_plan(req)[0][0]
    cache = DATA / "render_cache"
    render(req, tmp_path / "proof.mp4")
    assert (cache / seg.plate / "scene.blend").exists()
    assert (cache / seg.plate / "camera.json").exists()
    log = cache / seg.plate / "runs.jsonl"
    before = log.read_bytes()
    (cache / seg.key / "0000015.jpg").write_bytes(b"bad")
    render(req, tmp_path / "proof.mp4")
    assert log.read_bytes() == before
    assert (cache / seg.key / "0000015.jpg").stat().st_size > 100
    (cache / seg.plate / "0000016.jpg").unlink()
    render(req, tmp_path / "proof.mp4")
    assert log.read_bytes() != before


@pytest.mark.skipif(not BLENDER, reason="Requires Blender")
def test_world_space_photo_layers(tmp_path):
    p = plan(
        visual="parallax",
        asset="turbine",
        depth_mask=photo("white"),
        projection={
            "foreground": photo("orange"),
            "background": photo("blue"),
            "near": 2,
            "far": 25,
        },
    )
    req = Render(project=p, first=0, last=1)
    seg = compile_plan(req)[0][0]
    render(req, tmp_path / "layered.mp4")
    assert (DATA / "render_cache" / seg.plate / "scene.blend").is_file()
    with Image.open(DATA / "render_cache" / seg.plate / "0000000.jpg") as frame:
        # Saturated orange on the near plane and blue/geometry through the hole.
        r, g, b = frame.getpixel((95, 180))
        assert r > b + 45 and frame.getpixel((320, 180)) != (r, g, b)


def test_rescue_brief_roundtrip_and_selection():
    brief = Story.model_validate_json(
        (ROOT / "templates/northwell/rescue.json").read_bytes()
    )
    p = direct_story(brief)
    assert p == build()
    p.scenes.append(
        plan(
            visual="document",
            asset=photo("pink"),
            graphics=[
                Graphic(
                    kind="document",
                    text="Extract",
                    points=[(0.1, 0.1), (0.2, 0.2)],
                    end=1,
                )
            ],
        ).scenes[0]
    )
    p.scenes[-1].asset_id = "missing"
    assert len(compile_plan(Render(project=p, scene_id="inlet"))[0]) == 1
    with pytest.raises(ValueError, match="Missing asset"):
        compile_plan(Render(project=p))


def test_graphic_coordinates_and_styles():
    from engine.motion_graphics.editorial import PALETTES, paint

    scene = build().scenes[0]
    scene.direction.graphics = [
        Graphic(kind="label", text="Launch", target="launch", end=6),
        Graphic(
            kind="region",
            text="Area",
            end=6,
            points=[(0.1, 0.4), (0.2, 0.2), (0.3, 0.4)],
        ),
        Graphic(kind="route", text="Route", end=6, points=[(0.33, 0.6), (0.6, 0.4)]),
        Graphic(kind="counter", text="Count", end=6, values=[0, 5]),
    ]
    canvas = Image.new("RGB", (640, 360))

    def mark(x, style="Aviation"):
        return paint(canvas, scene, style, 2, {"launch": [x, 0.4]}).tobytes()

    assert mark(0.42) != mark(0.74)
    assert len({mark(0.6, s) for s in PALETTES}) == 4
    with pytest.raises(ValueError):
        Graphic(kind="region", text="Bad", end=4, points=[(1, 2)])


@pytest.mark.skipif(not BLENDER, reason="Requires Blender")
@pytest.mark.parametrize("name", ["inlet", "crest", "dispatch", "cutaway", "fault"])
def test_cold_blender_set(name, tmp_path):
    request = Render(project=build(), scene_id=name, first=13, last=13)
    segment = compile_plan(request)[0][0]
    render(request, tmp_path / (name + ".mp4"))
    assert (DATA / "render_cache" / segment.plate / "scene.blend").exists()
    assert (DATA / "render_cache" / segment.key / "0000013.jpg").exists()
