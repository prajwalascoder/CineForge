"""Timed coverage and water entry must survive partial renders and cache reuse."""

import pytest

from engine.core import config
from engine.core.models import Render, Scene, Settings
from engine.core.semantic import Beat, Board, Entity
from engine.renderer.frames import frames
from engine.scene_compiler.plan import compile_plan
from engine.scene_compiler.storyboard import compile_board


def crossing():
    boat = Entity(
        id="launch",
        subject="ship",
        kind="vehicle",
        position=(-4, 0, 3),
        tracks=[
            {
                "target": "launch",
                "channel": "location",
                "keys": [
                    {"time": 0, "value": (-4, 0, 3)},
                    {"time": 1, "value": (0, 0, 0)},
                    {"time": 2, "value": (4, 0, 0)},
                ],
            }
        ],
    )
    beat = Beat(
        id="river",
        purpose="Cross the river",
        environment="estuary",
        subjects=[boat.id],
        duration=2,
        cameras=[
            {"target": boat.id, "position": (4, -12, 3)},
            {"target": boat.id, "position": (-8, -18, 4)},
        ],
        camera_times=[0, 0.75],
        water_entry={"target": boat.id, "time": 1, "beam": 2},
    )
    return Board(objective="Water entry", entities=[boat], beats=[beat])


def compile_crossing(board):
    return compile_board(
        board, Settings(profile="Preview", viewport=True, fps=12), {"launch": "ship"}
    )[0]


@pytest.mark.parametrize("times", [[0], [1, 1.5], [0, 0], [0, 2], [0, -0.1]])
def test_cut_times_must_cover_beat(times):
    data = crossing().beats[0].model_dump()
    with pytest.raises(ValueError, match="Camera times"):
        Beat.model_validate({**data, "camera_times": times})


def test_old_coverage_and_optional_fields():
    board = crossing()
    beat = board.beats[0]
    beat.camera_times = []
    beat.water_entry = None
    beat.environment = "ocean"
    assert "camera_times" not in beat.model_dump()
    scene = compile_crossing(board).scenes[0]
    assert "water_entry" not in scene.environment.model_dump()
    assert [shot.start for shot in scene.shots] == [0, 1]


def test_entry_requires_visible_tracked_actor_and_valid_onset():
    beat = crossing().beats[0].model_dump()
    for patch in ({"environment": "ocean"}, {"duration": 1}, {"subjects": ["other"]}):
        with pytest.raises(ValueError, match="Water entry"):
            Beat.model_validate({**beat, **patch})
    scene = compile_crossing(crossing()).scenes[0].model_dump()
    with pytest.raises(ValueError, match="Water entry"):
        Scene.model_validate({**scene, "tracks": []})


def test_range_keeps_absolute_cut_and_event_clock():
    project = compile_crossing(crossing())

    def segment(**bounds):
        return compile_plan(Render(project=project, **bounds))[0][0]

    full, partial = segment(), segment(first=11, last=14)
    assert (partial.start, partial.stop, partial.length) == (11, 15, 24)
    assert partial.plate == full.plate
    assert [shot.start for shot in partial.scene.shots] == [0, 0.75]
    assert partial.scene.environment.water_entry.time == 1
    project.scenes[0].environment.water_entry.time = 1.5
    edited = segment()
    assert edited.plate != full.plate
    project.scenes[0].shots[1].start = 0.5
    assert segment().plate != edited.plate


@pytest.mark.skipif(
    not config.BLENDER
    or not (config.ROOT / "engine/renderer/stage/raster.bin").is_file(),
    reason="Native Blender stage unavailable",
)
def test_native_water_entry_resumes_in_place():
    project = compile_crossing(crossing())
    segments, files = compile_plan(Render(project=project, first=11, last=13))
    hits = []

    def draw():
        return frames(
            segments[0],
            project,
            files,
            lambda hit, path: hits.append(hit),
            lambda: None,
        )

    paths = draw()
    assert hits == [False] * 3
    assert len({path.read_bytes() for path in paths}) == 3
    original = paths[1].read_bytes()
    paths[1].unlink()
    assert draw()[1].read_bytes() == original
    # Missing grade/overlay output can be restored from the clean plate.
    assert hits[3:] == [True, True, True]
    plate = config.DATA / "render_cache" / segments[0].plate / paths[1].name
    plate.unlink()
    assert draw()[1].read_bytes() == original
    assert hits[6:] == [True, True, False]
