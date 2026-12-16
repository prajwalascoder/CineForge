"""Measure a saved fitted performance in Blender without modifying or rendering it.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
    -P scripts/inspect_performance.py -- /path/to/scene.blend --out /path/to/audit.json
"""

import argparse
import hashlib
import inspect
import json
import sys
from itertools import groupby, pairwise
from pathlib import Path

import numpy as np

SIDES = ("L", "R")
CONTACT_START = 3.35


def extent(data, frames):
    """Also retain extremum frames so an artist can inspect the original take."""
    data = np.asarray(data)
    return {
        "min": float(data.min()),
        "min_frame": int(frames[data.argmin()]),
        "max": float(data.max()),
        "max_frame": int(frames[data.argmax()]),
        "mean": float(data.mean()),
    }


def points(obj):
    verts = obj.data.vertices
    co = np.empty(3 * len(verts), dtype=np.float32)
    verts.foreach_get("co", co)
    mat = np.array(obj.matrix_world)
    return np.einsum("ij,kj->ik", co.reshape(-1, 3), mat[:3, :3]) + mat[:3, 3]


def bvh(obj):
    from mathutils.bvhtree import BVHTree

    return BVHTree.FromPolygons(
        points(obj).tolist(), [tuple(poly.vertices) for poly in obj.data.polygons]
    )


def bone(arm, name):
    return np.asarray(arm.matrix_world @ arm.pose.bones[name].head)


def path_distance(vertices, curve):
    """Distance to actual finite POLY segments in world metres."""
    spline = curve.data.splines[0]
    if spline.type != "POLY" or len(curve.data.splines) != 1:
        raise ValueError("Expected a single polyline handhold.")
    path = [np.asarray(curve.matrix_world @ v.co.xyz) for v in spline.points]
    distances = []
    for a, b in pairwise(path):
        d = b - a
        t = np.clip((vertices - a) @ d / (d @ d), 0, 1)
        distances.append(np.linalg.norm(vertices - a - t[:, None] * d, axis=1))
    return np.minimum.reduce(distances)


def hand_indices(mesh, side):
    groups = {
        g.index
        for g in mesh.vertex_groups
        if g.name.endswith("." + side)
        and g.name.startswith(("finger", "wrist", "metacarpal"))
    }
    indices = [
        v.index
        for v in mesh.data.vertices
        if sum(g.weight for g in v.groups if g.group in groups) > 0.5
    ]
    if not indices:
        raise ValueError("No hand-weighted vertices on side " + side)
    return indices


def angular_coverage(hand, start, end, radius):
    """Largest connected angular extent of near-surface samples around a straight bar."""
    axis = end - start
    unit = axis / np.linalg.norm(axis)
    local = hand - start
    axial = local @ unit
    radial = local - axial[:, None] * unit
    keep = (
        (axial >= 0)
        & (axial <= np.linalg.norm(axis))
        & (np.abs(np.linalg.norm(radial, axis=1) - radius) <= 0.004)
    )
    normal = radial[keep]
    if len(normal) < 2:
        return 0.0
    base = normal[0] / np.linalg.norm(normal[0])
    angles = np.arctan2(normal @ np.cross(unit, base), normal @ base)
    ordered = np.sort(np.mod(np.rad2deg(angles), 360))
    return 360 - np.diff(ordered, append=ordered[0] + 360).max()


def contact(arm, side, hand, curves):
    probes = np.vstack(
        [bone(arm, "wrist." + side), bone(arm, "finger3-1." + side), hand]
    )
    rows = [(path_distance(probes, c), c) for c in curves]
    distances, handle = min(rows, key=lambda row: row[0][1])
    radius = handle.data.bevel_depth
    if any(abs(v - 1) > 1e-5 for v in handle.matrix_world.to_scale()):
        raise ValueError("Recheck grip radius after scaling.")
    coverage = {}
    if handle.name.startswith("Case handhold"):
        a, b = [
            np.asarray(handle.matrix_world @ p.co.xyz)
            for p in handle.data.splines[0].points
        ][1:3]
        coverage["near_bar_angular_span_deg"] = angular_coverage(hand, a, b, radius)
    return {
        **coverage,
        "handle": handle.name,
        "wrist_to_axis_m": distances[0],
        "finger3_1_to_axis_m": distances[1],
        "min_hand_vertex_to_surface_m": distances[2:].min() - radius,
        "hand_vertices_inside": int((distances[2:] < radius).sum()),
    }


def grip_report(rows, indices, limitations):
    frames = list(rows)
    if not frames:
        raise ValueError("No post-contact frames in the take.")
    limitations.append(
        "Grip distances use bone heads and hand vertices with majority wrist, metacarpal or finger weight. Negative surface gaps indicate overlap with a round tube. Tube ends are approximated as rounded. Angular span is the smallest arc containing all hand samples within 4 mm of the straight bar surface. Grip force and load transfer are unmeasured."
    )
    result = {}
    for side, vertices in indices.items():
        readings = [row[side] for row in rows.values()]
        gaps = [r["min_hand_vertex_to_surface_m"] for r in readings]
        result[side] = {
            "hand_vertices": len(vertices),
            "handles": sorted({r["handle"] for r in readings}),
            **{
                k: extent([r[k] for r in readings], frames)
                for k in readings[0]
                if k != "handle"
            },
            "frames_separated_over_5mm": [
                f for f, gap in zip(frames, gaps, strict=True) if gap > 0.005
            ],
            "frames_overlapping_over_5mm": [
                f for f, gap in zip(frames, gaps, strict=True) if gap < -0.005
            ],
        }
    return {
        "first_frame": frames[0],
        "last_frame": frames[-1],
        "sampled_frames": len(frames),
        "hands": result,
    }


def planting(frames, fps, side, steps, treads, ankles, level):
    swings = [
        (t, t + d) for i, (t, d, _, _) in enumerate(steps) if SIDES[i % 2] == side
    ]

    def planted(i):
        return not any(begin < frames[i] / fps < end for begin, end in swings)

    supports = []
    height = np.min(treads[:, :, 2], axis=1) - level
    for fixed, indices in groupby(range(len(frames)), key=planted):
        if not fixed:
            continue
        ids = list(indices)
        first = ids[0]
        delta = treads[ids, :, :2] - treads[first, :, :2]
        drift = np.linalg.norm(delta, axis=2).max(axis=1)
        ankle_motion = np.linalg.norm(ankles[ids, :2] - ankles[first, :2], axis=1)
        supports.append(
            {
                "frames": [frames[first], frames[ids[-1]]],
                "max_ankle_xy_drift_m": float(ankle_motion.max()),
                "max_tread_vertex_xy_drift_m": float(drift.max()),
                "worst_drift_frame": frames[ids[drift.argmax()]],
                "min_sole_gap_m": float(height[ids].min()),
                "max_sole_gap_m": float(height[ids].max()),
            }
        )
    return {
        "supports": supports,
        "sole_gap_m": extent(height, frames),
        "frames_below_floor_over_1mm": [
            f for i, f in enumerate(frames) if height[i] < -0.001
        ],
        "support_frames_above_floor_over_1mm": [
            f for i, f in enumerate(frames) if planted(i) and height[i] > 0.001
        ],
        "max_support_xy_drift_m": max(
            (s["max_tread_vertex_xy_drift_m"] for s in supports), default=None
        ),
    }


def movement(frames, fps, pelvis, headings):
    yaw = np.degrees(np.unwrap(headings))
    vector = np.diff(pelvis, axis=0) * fps
    speed = np.linalg.norm(vector[:, :2], axis=1)
    report = {
        "pelvis_height_m": extent(pelvis[:, 2], frames),
        "horizontal_path_m": float(speed.sum() / fps),
        "net_displacement_xyz_m": (pelvis[-1] - pelvis[0]).tolist(),
        "yaw_change_degrees": float(yaw[-1] - yaw[0]),
    }
    if len(frames) > 2:
        report.update(
            {
                "horizontal_speed_m_s": extent(speed, frames[1:]),
                "speed_3d_m_s": extent(np.linalg.norm(vector, axis=1), frames[1:]),
                "acceleration_3d_m_s2": extent(
                    np.linalg.norm(np.diff(vector, axis=0) * fps, axis=1), frames[2:]
                ),
                "absolute_yaw_rate_deg_s": extent(abs(np.diff(yaw)) * fps, frames[1:]),
                "trajectory": [
                    {
                        "frame": f,
                        "t_s": f / fps,
                        "pelvis_xyz_m": pelvis[i].tolist(),
                        "yaw_deg": float(yaw[i]),
                        "horizontal_speed_m_s": float(speed[i - 1]) if i else None,
                    }
                    for i, f in enumerate(frames)
                    if i % max(1, round(fps / 2)) == 0 or f == frames[-1]
                ],
            }
        )
    return report


def signed_clearance(shell, coords):
    from mathutils import Vector

    minimum = float("inf")
    negative = 0
    for i, p in enumerate(coords.tolist()):
        hit, normal, _, distance = shell.find_nearest(p)
        if normal.dot(Vector(p) - hit) < 0:
            negative += 1
            distance = -distance
        if distance < minimum:
            minimum, vertex = distance, i
    return {
        "min_gap_m": minimum,
        "closest_vertex": vertex,
        "negative_vertices": negative,
    }


def audit(scene):
    import bpy
    from performance import step_plan

    objects = scene.objects
    (rig,) = [
        o
        for o in objects
        if o.type == "ARMATURE" and o.get("cineforge_fit") == "field-1"
    ]
    (mesh,) = [
        o
        for o in objects
        if o.type == "MESH"
        and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)
    ]
    kind = rig["performance"]
    swim = kind == "swim"
    lift = kind == "lift"
    frames = list(range(scene.frame_start, scene.frame_end + 1))
    fps = scene.render.fps / scene.render.fps_base
    graph = bpy.context.evaluated_depsgraph_get()
    scene.frame_set(frames[0])
    sample_frames = set(frames[:: max(1, round(fps))] + [frames[-1]])
    limits = [
        "Integer frame samples only. Measurements cannot certify visual acceptance, weight transfer or subframe continuity. Velocity and acceleration use finite differences at the saved frame rate."
    ]
    report = {
        "performance": kind,
        "visual_approval": "pending",
        "fps": fps,
        "frames": len(frames),
        "frame_range": [frames[0], frames[-1]],
        "weighted_mesh": mesh.name,
        "vertices": len(mesh.data.vertices),
        "saved_goal_residual_m": rig.get("max_goal_residual_m"),
        "limitations": limits,
    }
    pelvis, headings, local_euler = [], [], []
    indices = {}
    if swim or lift:
        handles = [
            o
            for o in objects
            if o.name.split(".")[0] == ("Fixed guideline" if swim else "Case handhold")
        ]
        if len(handles) != (1 if swim else 2):
            raise ValueError("Expected the measured handhold curves.")
        indices = {
            side: hand_indices(mesh, side) for side in (("R",) if swim else SIDES)
        }
        grip = {}
    if swim:
        shell = bvh(objects["Limestone passage"].evaluated_get(graph))
        clearance = {}
    else:
        floor = objects["Contact floor"].evaluated_get(graph)
        floor_z = points(floor)[:, 2].max()
        tread = {
            o.parent.parent_bone[-1]: o
            for o in objects
            if o.name.split(".")[0] == "Tread" and o.parent and o.parent.parent == rig
        }
        if set(tread) != set(SIDES):
            raise ValueError("Expected two bone-mounted treads.")
        soles = {s: [] for s in SIDES}
        ankles = {s: [] for s in SIDES}
        collisions = []
        case_heights = []
    for f in frames:
        scene.frame_set(f)
        actor = rig.evaluated_get(graph)
        pelvis.append(bone(actor, "spine05"))
        headings.append(actor.matrix_world.to_euler().z)
        local_euler.append(actor.rotation_euler.z)
        if swim or (lift and f / fps >= CONTACT_START):
            co = points(mesh.evaluated_get(graph))
            if len(co) != len(mesh.data.vertices):
                raise ValueError("Evaluated topology changed. Check hand indices.")
            grip[f] = {
                s: contact(actor, s, co[ids], [h.evaluated_get(graph) for h in handles])
                for s, ids in indices.items()
            }
            if swim and f in sample_frames:
                clearance[f] = signed_clearance(shell, co)
        if not swim:
            shoe = {s: obj.evaluated_get(graph) for s, obj in tread.items()}
            for side in SIDES:
                soles[side].append(points(shoe[side]))
                ankles[side].append(bone(actor, "foot." + side))
            a, b = (soles[s][-1] for s in SIDES)
            if (
                (a.min(0) <= b.max(0)).all()
                and (b.min(0) <= a.max(0)).all()
                and bvh(shoe["L"]).overlap(bvh(shoe["R"]))
            ):
                collisions.append(f)
            if lift:
                case_heights.append(
                    points(objects["Sealed case"].evaluated_get(graph))[:, 2].min()
                    - floor_z
                )
    report["movement"] = movement(frames, fps, np.array(pelvis), headings)
    report["movement"]["armature_rotation_mode"] = rig.rotation_mode
    report["movement"]["local_euler_z_degrees"] = extent(
        np.degrees(local_euler), frames
    )
    if indices:
        report["contact"] = grip_report(grip, indices, limits)
        report["contact"]["tube_radius_m"] = handles[0].data.bevel_depth
    if swim:
        report["limestone"] = {
            "sampled_frames": clearance,
            "min_signed_gap_m": min(r["min_gap_m"] for r in clearance.values()),
        }
        limits.append(
            "All evaluated weighted mesh vertices at roughly 1 s intervals and last frame against the inward-facing Limestone passage. Signed nearest-face estimate only. No accessory, displaced shader, other cave object or continuous triangle test."
        )
    else:
        steps = step_plan(lift) if kind != "inspect" else []
        if kind == "stride" and steps:
            report["movement"]["planned_turn_degrees"] = float(np.degrees(steps[-1][3]))
            report["movement"]["turn_error_degrees"] = abs(
                abs(report["movement"]["yaw_change_degrees"])
                - abs(report["movement"]["planned_turn_degrees"])
            )
        report["foot_contact"] = {
            "floor_z_m": float(floor_z),
            "support_plan_sha256": hashlib.sha256(
                inspect.getsource(step_plan).encode()
            ).hexdigest(),
            "tread_intersection_frames": collisions,
            **{
                s: planting(
                    frames,
                    fps,
                    s,
                    steps,
                    np.asarray(soles[s]),
                    np.asarray(ankles[s]),
                    floor_z,
                )
                for s in SIDES
            },
        }
        if lift:
            report["case_body_floor_clearance_m"] = extent(case_heights, frames)
            report["contact"]["intended_start_s"] = CONTACT_START
        limits.append(
            "Support windows use the current step_plan, starting with the left swing. Verify these timings against the version used to bake this take. Tread drift uses maximum horizontal vertex displacement from first planted sample. The ground is the top of Contact floor. Only tread surface intersections and sole heights are checked for feet."
        )
    return report


def main():
    import bpy

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blend", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.blend.suffix.lower() != ".blend" or (
        args.out and args.out.suffix.lower() != ".json"
    ):
        parser.error("Use a .blend input and a .json output.")
    sys.path.insert(
        0, str(Path(__file__).resolve().parents[1] / "engine/renderer/stage")
    )
    blend = args.blend.resolve(strict=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False, use_scripts=False)
    report = audit(bpy.context.scene)
    with blend.open("rb") as stream:
        report["blend_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    result = json.dumps(report, indent=2, allow_nan=False)
    if args.out:
        args.out.write_text(result + "\n")
    print(result)


if __name__ == "__main__":
    main()
