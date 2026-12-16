"""Rig profiles, parent validation and the Blender-only retarget exercise."""

import json
import subprocess

import pytest

from engine.core.config import BLENDER, ROOT
from engine.renderer.stage.skeleton import CORE, assignments, canonical, recognize


def test_names_and_split_segments():
    assert canonical("mixamorig:LeftHandPinky2") == "Little2.L"
    assert canonical("DEF-f_index.02.R") == "Index2.R"
    assert canonical("MCH-upper_arm.L") is None
    assert canonical("root") is None
    names = [
        "root",
        "spine05",
        "wrist.L",
        "upperleg01.L",
        "upperleg02.L",
        "lowerarm01.R",
        "finger2-3.L",
    ]
    assert assignments(names) == {
        "Pelvis": ["root"],
        "Spine": ["spine05"],
        "Hand.L": ["wrist.L"],
        "Thigh.L": ["upperleg01.L"],
        "Forearm.R": ["lowerarm01.R"],
        "Index3.L": ["finger2-3.L"],
    }


def test_baked_rigify_profile():
    hierarchy = {
        "DEF-spine": "",
        "DEF-spine.001": "DEF-spine",
        "DEF-spine.006": "DEF-spine.001",
        "ORG-spine": "",
        "hips": "ORG-spine",
    }
    for side in (".L", ".R"):
        for stems, base in [
            (("upper_arm", "forearm", "hand"), "DEF-spine.001"),
            (("thigh", "shin", "foot"), "DEF-spine"),
        ]:
            for stem in stems:
                key = "DEF-" + stem + side
                hierarchy[key] = base
                base = key
    assert set(assignments(hierarchy)) == CORE
    assert recognize(hierarchy) == ("humanoid", [])
    hierarchy["DEF-hand.L"] = "DEF-forearm.R"
    assert "Invalid parent chain for Hand.L" in recognize(hierarchy)[1]


@pytest.mark.skipif(not BLENDER, reason="Blender needed")
def test_retarget_stance_and_bad_skin(tmp_path):
    for script in (
        "scripts/check_motion.py",
        "tests/blender_rig76.py",
        "tests/blender_layers76.py",
    ):
        subprocess.run(
            [
                BLENDER,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "-t",
                "1",
                "--python-exit-code",
                "1",
                "--python",
                str(ROOT / script),
                "--",
                str(tmp_path),
            ],
            check=True,
            timeout=100,
        )
    motion = json.loads((tmp_path / "report.json").read_text())
    assert set(motion) == {"glb", "fbx", "bvh", "blend"}
    result = json.loads((tmp_path / "transfer.json").read_text())
    assert result["motion"]["motion_slip_after_m"] < 0.005
    assert result["motion"]["motion_contact_review"] is False
    assert "Ambiguous" in result["mismatch"]
    assert len(result["missing_weights"]) == 2
