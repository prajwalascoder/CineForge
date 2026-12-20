"""Evaluate a saved airside study in Blender, independently of the authoring code."""

import json
import sys
from collections import Counter
from itertools import combinations, pairwise
from math import dist
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def vertices(part):
    return [part.matrix_world @ v.co for v in part.data.vertices]


def floor_metrics(floor):
    # Compare both tangent lengths of each physical tile to the authored UV length.
    uv = floor.data.uv_layers[0].data
    ratios = []
    for face in floor.data.polygons:
        lengths = []
        for i, j in ((0, 1), (0, 3)):
            du = (uv[face.loop_indices[i]].uv - uv[face.loop_indices[j]].uv).length
            length = (
                floor.data.vertices[face.vertices[i]].co
                - floor.data.vertices[face.vertices[j]].co
            ).length
            lengths.append(length / max(du, 1e-12))
        ratios.append(max(lengths) / max(min(lengths), 1e-12))
    return max(ratios)


def inspect():
    scene = bpy.context.scene
    scene.frame_set(0)
    people = [
        o for o in scene.objects if o.type == "ARMATURE" and "Shin.L" in o.pose.bones
    ]
    hero = scene.objects["737-8 · study"]
    pieces = [p for p in hero.children_recursive if p.type == "MESH"]
    pts = [v for o in pieces for v in vertices(o)]
    dims = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
    tyres = [
        min(p.z for p in vertices(o))
        for o in pieces
        if o.name.startswith("Radial tread")
    ]
    frame = scene.objects["Cabin hood"]
    hull = scene.objects["Pressure shell"]
    # From the face of the bridge, trace to the actual loft, not a set point.
    start = frame.matrix_world.translation
    world = hull.matrix_world
    inv = world.inverted()
    hit, v, _, _ = hull.ray_cast(inv @ start, inv.to_3x3() @ Vector((-1, 0, 0)))
    gap = (world @ v).x if hit else None
    if hit:
        gap = min(p.x for p in vertices(frame)) - gap
    seal = vertices(scene.objects["Flexible seal"])[::2]
    errors = []
    for point in seal:
        contact, point_on_hull, _, _ = hull.ray_cast(
            inv @ (point + Vector((1, 0, 0))), inv.to_3x3() @ Vector((-1, 0, 0))
        )
        if not contact:
            raise ValueError("Seal outside aircraft")
        errors.append(point.x - (world @ point_on_hull).x)

    movers = [scene.objects[k] for k in ("Service road", "Baggage convoy")]
    soles = [o for o in scene.objects if o.name.startswith("Oxford sole")]
    tracks = {}
    drift = []
    contact_z = []
    uncovered = sorted(
        o.name
        for o in scene.objects
        if o.type == "MESH"
        and (not o.data.materials or any(not m for m in o.data.materials))
    )
    stretch = floor_metrics(scene.objects["Expansion joints · apron"])
    fans = [o for o in hero.children_recursive if o.name.startswith("Fan axis")]
    stopped = [o.rotation_euler.copy() for o in fans]
    obstacles = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and o.name.startswith(
            (
                "Pressure shell",
                "Cabin hood",
                "Torsion frame",
                "Power pack",
                "Roll cage",
                "Acoustic housing",
                "Diesel chassis",
                "Insulated box",
                "Frame rails",
                "Electric tug chassis",
                "Cab skirt",
                "Belt.",
                "Tow deck",
                "Cart curtain",
                "Cowl",
                "Expansion joints",
            )
        )
    ]
    motion = []
    projections = []
    cases = []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        cam = scene.camera
        loc = cam.matrix_world.translation
        dg = bpy.context.evaluated_depsgraph_get()
        for sole in soles:
            points = vertices(sole.evaluated_get(dg))
            z = min(v.z for v in points)
            contact_z.append(z)
            if z < 0.0015:
                centre = sum(points, Vector()) / len(points)
                initial = tracks.setdefault(sole.name, centre)
                drift.append((centre.xy - initial.xy).length)
            else:
                tracks.pop(sole.name, None)
        for fan, rest in zip(fans, stopped):
            if fan.rotation_euler != rest:
                cases.append(f"Fan drift at {f}")
        # Broad-phase contact: evaluate moving OBBs in their own axes.
        for obj in obstacles:
            inv = obj.matrix_world.inverted_safe()
            lower, upper = map(Vector, (obj.bound_box[0], obj.bound_box[6]))

            def inside(pos, inv=inv, lo=lower, hi=upper):
                point = inv @ pos
                return all(lo[i] <= point[i] <= hi[i] for i in range(3))

            if inside(loc):
                cases.append(f"Camera inside {obj.name} at {f}")
            for person in people:
                if inside(person.matrix_world.translation + Vector((0, 0, 1.02))):
                    cases.append(f"Crew inside {obj.name} at {f}")
        motion.append(
            {
                "frame": f,
                "eye": list(loc),
                "focus": cam.data.dof.focus_distance,
                "traffic": [list(o.matrix_world.translation) for o in movers],
                "crew": [list(o.matrix_world.translation) for o in people],
                "legs": [
                    list(o.pose.bones["Shin.L"].matrix_basis.to_quaternion())
                    for o in people
                ],
            }
        )
        coords = [
            world_to_camera_view(scene, cam, hero.matrix_world @ Vector(p))
            for p in (
                (0, 0, 3),
                (-39.12, 0, 4.7),
                (-38, 0, 12.2),
                (-19.69, -2.86, 0),
                (-23.89, -17.96, 2.98),
                (-23.89, 17.96, 5.9),
            )
        ]
        projections.append(
            min(min(p.x, 1 - p.x, p.y, 1 - p.y) if p.z > 0 else -1 for p in coords)
        )
        if loc.z < 10:
            cases.append(f"check low camera at {f}")
        for a, b in combinations(people, 2):
            if (a.matrix_world.translation - b.matrix_world.translation).length < 0.8:
                cases.append(f"crew clearance at {f}")
        for m in movers:
            if m.matrix_world.translation.y > 8:
                cases.append(f"check service lane at {f}")
    duplicate = Counter(
        (o.data.name, tuple(round(x, 4) for row in o.matrix_world for x in row))
        for o in scene.objects
        if o.type == "MESH"
    )
    steps = [dist(a["eye"], b["eye"]) for a, b in pairwise(motion)]
    missing = [
        im.name
        for im in bpy.data.images
        if im.source == "FILE" and (not im.packed_file or not im.size[0])
    ]
    warnings = []
    if uncovered:
        warnings.append("Missing source material")
    if stretch > 1.02:
        warnings.append("Stretch in apron UVs")
    if not drift or max(drift) > 0.03:
        warnings.append("Check foot contacts")
    if contact_z and min(contact_z) < -0.015:
        warnings.append("Ground penetration")
    if not hit or not 0 <= gap <= 0.25 or max(map(abs, errors)) > 0.006:
        warnings.append("Jetway gap")
    if any(abs(v - target) > 0.3 for v, target in zip(dims, [35.92, 39.47, 12.2])):
        warnings.append("Airframe dimensions")
    if len(tyres) != 6 or any(abs(d) > 0.015 for d in tyres):
        warnings.append("Tyre contact")
    if min(projections) < 0:
        warnings.append("Airframe landmarks clipped")
    if missing:
        warnings.append("Unpacked or missing texture")
    if not people or any(
        len({tuple(row["legs"][i]) for row in motion}) < 20 for i in range(len(people))
    ):
        warnings.append("Check gait")
    if any(
        dist(motion[0]["traffic"][i], motion[-1]["traffic"][i]) < 1
        for i in range(len(movers))
    ):
        warnings.append("Frozen traffic")
    if max(duplicate.values()) > 1:
        warnings.append("Coincident mesh instances")
    return {
        "frames": len(motion),
        "fps": scene.render.fps,
        "aircraft_span_length_height_m": dims,
        "tyre_contact_m": tyres,
        "rigid_hood_to_shell_m": gap,
        "flexible_seal_max_gap_m": max(map(abs, errors)),
        "min_landmark_margin": min(projections),
        "max_step_delta_m": max(abs(a - b) for a, b in pairwise(steps)),
        "unpacked": missing,
        "unassigned": uncovered,
        "max_apron_uv_ratio": stretch,
        "sole_contact_samples": len(drift),
        "max_planted_drift_m": max(drift, default=None),
        "sole_min_z_m": min(contact_z, default=None),
        "fan_controls": len(fans),
        "settings": {
            "width": scene.render.resolution_x,
            "height": scene.render.resolution_y,
            "samples_cap": scene.cycles.samples,
            "threshold": scene.cycles.adaptive_threshold,
        },
        "coincident_instances": [key[0] for key, n in duplicate.items() if n > 1],
        "warnings": warnings + cases,
        "trace": motion,
    }


if __name__ == "__main__":
    Path(sys.argv[sys.argv.index("--") + 1]).write_text(
        json.dumps(inspect(), allow_nan=False)
    )
