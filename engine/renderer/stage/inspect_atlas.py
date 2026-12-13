"""Audit an evaluated performance and its contact geometry, not the encoded pixels."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

project, dest = sys.argv[-2:]
s = bpy.context.scene
cfg = json.loads(Path(project).read_bytes())["scenes"][0]
(actor,) = [o for o in s.objects if o.type == "ARMATURE"]
soles = [o for o in s.objects if o.name.startswith("Oxford sole")]
assert len(soles) == 2
fps = s.render.fps
boundaries = {round(c[k] * fps) for c in cfg["actions"] for k in ("start", "end")}
prev = {}
contacts = {}
distances = []
drift = []
walk = []
depth = []
elev = []
joints = []
pops = []
vel = []
turn = []
speed = []
paper = []
hands = []
frames = s.frame_end + 1
cuts = set()
root = actor.parent
file = s.objects.get("File 07")


def collision_proxy(obj, graph):
    evaluated = obj.evaluated_get(graph)
    points = [evaluated.matrix_world @ v.co for v in evaluated.data.vertices]
    return BVHTree.FromPolygons(
        points, [tuple(p.vertices) for p in evaluated.data.polygons]
    )


# Check cross-body contact, excluding intentional wrist and shoulder seams.
hazards = {}
checks = 0
palms = [
    o for o in s.objects if o.name.startswith(("Thenar", "Palm")) and o.type == "MESH"
]
obstacles = [
    o
    for o in s.objects
    if o.name.startswith(("Tailored coat", "Wool trousers", "Writing surface"))
    and o.type == "MESH"
]
lastpos = lastv = yaw = None
for i in range(frames):
    s.frame_set(i)
    cuts.add(s.camera.name)
    t = i / fps
    dg = bpy.context.evaluated_depsgraph_get()
    if i % max(1, fps // 4) == 0:
        checks += 1
        proxies = [(o, collision_proxy(o, dg)) for o in obstacles]
        for obj in palms:
            palm = collision_proxy(obj, dg)
            for obstacle, shape in proxies:
                if palm.overlap(shape):
                    hazards.setdefault(obj.name + " / " + obstacle.name, []).append(i)
    pos = root.matrix_world.translation.copy()
    if i:
        v = (pos - lastpos) * fps
        speed.append(v.length)
        if i > 1:
            vel.append(((v - lastv).length, i))
        lastv = v
        turn.append(abs(root.rotation_euler.z - yaw))
    yaw = root.rotation_euler.z
    lastpos = pos
    for b in actor.pose.bones:
        if b.name.startswith("IK."):
            continue
        q = b.matrix_basis.to_quaternion()
        if i:
            angle = math.degrees(2 * math.acos(min(1, abs(q.dot(prev[b.name])))))
            joints.append((angle, i, b.name))
            if i in boundaries or i - 1 in boundaries:
                pops.append(joints[-1])
        prev[b.name] = q
    heights = []
    for sole in soles:
        ev = sole.evaluated_get(dg)
        xyz = [ev.matrix_world @ v.co for v in ev.data.vertices]
        z = min(v.z for v in xyz)
        heights.append(z)
        center = sum(xyz, Vector()) / len(xyz)
        name = sole.name
        if z < 0.0015:
            if name in contacts:
                a, b = contacts[name]
                d = (center.xy - b.xy).length
                distances.append(d)
                if any(
                    c["kind"] == "walk" and c["start"] < t < c["end"]
                    for c in cfg["actions"]
                ):
                    walk.append(d)
                drift.append((center.xy - a.xy).length)
            else:
                a = center
            contacts[name] = (a, center)
        else:
            contacts.pop(name, None)
    depth.append(max(0, -min(heights)))
    elev.append(max(heights))
    if file:
        paper.append(file.matrix_world.translation.z)
        pick = next(c for c in cfg["actions"] if c["kind"] == "pickup")
        if t >= pick["start"] + 0.46 * (pick["end"] - pick["start"]):
            for side, tag in [(1, ".L"), (-1, ".R")]:
                b = actor.pose.bones["Hand" + tag]
                pt = actor.matrix_world @ b.head.lerp(b.tail, 0.106 / 0.172)
                u = (t - pick["start"]) / (pick["end"] - pick["start"])
                lift = min(1, max(0, (u - 0.53) / 0.47))
                edge = -0.047 + 0.055 * lift**2 * (3 - 2 * lift)
                delta = (
                    file.matrix_world @ Vector((edge, 0.127 * side, 0.006)) - pt
                ).length
                hands.append((delta, i, tag))
stats = {
    "frames": frames,
    "mesh_samples": checks,
    "possible_intersections": hazards,
    "fps": fps,
    "seconds": frames / fps,
    "cameras": len(cuts),
    "bones": len(actor.pose.bones),
    "peak_root_m_s": max(speed),
    "peak_root_change_m_s": max(vel),
    "peak_heading_deg": math.degrees(max(turn)),
    "peak_joint_deg": max(joints),
    "boundary_joint_deg": max(pops, default=None),
    "stance_path_mm": 1000 * sum(distances),
    "max_stance_drift_mm": 1000 * max(drift),
    "walking_stance_max_step_mm": 1000 * max(walk, default=0),
    "max_ground_penetration_mm": 1000 * max(depth),
    "swing_mm": 1000 * max(elev),
}
if file:
    stats.update(
        max_grasp_mm=1000 * max(hands)[0],
        worst_grasp=max(hands),
        lift_m=max(paper) - min(paper),
    )
Path(dest).write_text(json.dumps(stats, indent=2) + "\n")
print(stats)
