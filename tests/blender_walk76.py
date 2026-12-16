"""Offline CMU 07_01 retarget review. Supply the fitted model and local motion yourself."""

import hashlib
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine/renderer/stage"))
bpy.ops.wm.read_factory_settings(use_empty=True)

from imports import place_character
from kit import add, aim, box, light, mat, pivot, scene
from skin_audit import skin_report

arguments = sys.argv[sys.argv.index("--") + 1 :]
actor, clip, dest = map(Path, arguments[:3])
if (
    clip.stat().st_size != 241649
    or hashlib.sha256(clip.read_bytes()).hexdigest()
    != "f8d82ea6ed1aab0cb7d9ee680f476b65471e2322e1da84add8a8527a2cb0b9a2"
):
    raise ValueError("Use the reviewed CMU 07_01 BVH specified in docs/PHASE76_RIGS.md")
dest.mkdir(exist_ok=True, parents=True)
scene.render.fps = 24
root = pivot("performer")
place_character(
    str(actor),
    root,
    "AUTO",
    [str(clip), "AUTO"],
    36,
    {"category": "locomotion", "speed": 1, "start": 0.5},
)
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
audit, _, issues = skin_report(bpy.data.objects)
report = {
    "actor_sha256": hashlib.sha256(actor.read_bytes()).hexdigest(),
    "motion": dict(rig.items()),
    "skin": audit,
}
(dest / "metrics.json").write_text(json.dumps(report, indent=2))
print(report)
if issues or rig["motion_contact_review"]:
    raise ValueError("Inspect the imported skin and contact report before rendering")
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (0.23, 0.3, 0.4)
light("Key", "AREA", (2, -2, 4), "fff5e3", 310, 2.3)
light("Fill", "AREA", (-1, -2, 2), "85aced", 145, 3)
light("Edge", "AREA", (0, 1.5, 3), "aadbff", 670, 2)
box("Floor", (0, 0, -0.025), (1000, 1000, 0.05), mat("464e59", 0.08, 0.5))
camera = scene.camera = add("Review", bpy.data.cameras.new("Review"))
camera.data.lens = 58
scene.render.engine = "CYCLES"
scene.cycles.samples = 4
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.render.resolution_x = 480
scene.render.resolution_y = 384
scene.render.image_settings.file_format = "PNG"
for f in range(0 if "--measure-only" in arguments else 36):
    scene.frame_set(f)
    camera.location = (root.location.x + 1.85, -3.9, 1.15)
    aim(camera, (root.location.x, 0.0, 0.93))
    scene.render.filepath = str(dest / f"walk-{f:02}.png")
    bpy.ops.render.render(write_still=True)
