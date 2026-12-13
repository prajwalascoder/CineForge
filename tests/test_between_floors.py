import pytest

from engine.core.config import ROOT
from engine.core.models import Project, Render
from engine.scene_compiler.plan import compile_plan
from scripts.between_floors import build


def test_between_floors_edit():
    project = build()
    assert (
        Project.model_validate_json(
            (ROOT / "templates/between-floors.json").read_bytes()
        )
        == project
    )
    shots, _ = compile_plan(Render(project=project))
    assert [s.length for s in shots] == [48, 60, 48, 48, 36, 60, 60]
    assert sum(s.length for s in shots) == 30 * project.settings.fps
    assert all(s.scene.direction.fictional for s in shots)
    stall, call, release = [shots[i].scene for i in (1, 3, 6)]
    assert all(s.objects[0].asset_id == "sam" for s in (stall, call, release))

    def keys(scene, channel):
        return next(t.keys for t in scene.tracks if t.channel == channel)

    assert keys(stall, "travel")[-1].value == keys(call, "travel")[0].value
    assert keys(stall, "alarm")[-1].value == keys(call, "alarm")[0].value
    assert call.actions[0].kind == "reach"
    assert keys(release, "travel")[-2].time < keys(release, "door")[-2].time
    assert keys(release, "door")[-2].time < release.actions[-1].end


def test_lift_tracks_need_lift_set():
    scene = build().scenes[1]
    scene.environment.preset = "gallery"
    with pytest.raises(ValueError, match="Lift motion"):
        type(scene).model_validate_json(scene.model_dump_json())
