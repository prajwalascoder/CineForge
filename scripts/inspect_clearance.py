"""Measure a fitted swimmer's contact with the saved cave surfaces, without rendering.

nice -n 15 blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 \
  -P scripts/inspect_clearance.py -- path/to/scene.blend --out path/to/clearance.json
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

DEPOSITS = {"Stalactite", "Stalagmite", "Bedding plane", "Weathered calcite", "Talus"}
WALL = "Limestone passage"
SHELF = "Dry shelf"


def mesh_data(obj, mesh):
    coords = np.empty(3 * len(mesh.vertices), dtype=np.float32)
    mesh.vertices.foreach_get("co", coords)
    coords = coords.reshape(-1, 3)
    mat = np.asarray(obj.matrix_world)
    world = np.einsum("ij,kj->ik", coords, mat[:3, :3]) + mat[:3, 3]
    if not np.isfinite(world).all():
        raise ValueError("Non-finite mesh coordinates on " + obj.name)
    return coords, world


def triangles(mesh):
    mesh.calc_loop_triangles()
    indices = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", indices)
    if not indices.size:
        raise ValueError("No triangles in " + mesh.name)
    return indices.reshape(-1, 3)


def tree(coords, faces):
    from mathutils.bvhtree import BVHTree

    return BVHTree.FromPolygons(coords.tolist(), faces.tolist(), all_triangles=True)


class Obstacles:
    """Indexed world-space triangles of fixed objects. Preserve names for hit reports."""

    def __init__(self, objects, graph):
        coords, faces = [], []
        self.names = []
        self.ends = []
        n = total = 0
        for original in objects:
            if (
                original.parent
                or original.animation_data
                or original.modifiers
                or original.data.shape_keys
                or original.constraints
            ):
                raise ValueError(
                    original.name + " requires per-frame obstacle evaluation."
                )
            obj = original.evaluated_get(graph)
            _, xyz = mesh_data(obj, obj.data)
            ids = triangles(obj.data)
            coords.append(xyz)
            faces.append(ids + n)
            n += len(xyz)
            total += len(ids)
            self.names.append(obj.name)
            self.ends.append(total)
        if not self.names:
            raise ValueError("Missing obstacle group")
        self.tree = tree(np.concatenate(coords), np.concatenate(faces))
        self.counts = Counter(s.split(".")[0] for s in self.names)
        self.nearest = {}
        self.vertex_tests = 0
        self.exact = 0
        self.separated = 0

    def owner(self, index):
        return self.names[np.searchsorted(self.ends, index, side="right")]

    def sample(self, group, obj, xyz, frame):
        # Sparse distance witnesses are independent of the all-triangle overlap check.
        stride = max(1, len(xyz) // (1024 if group == "body" else 64))
        prior = self.nearest.get(group)
        closest = prior["distance_m"] if prior else float("inf")
        probes = xyz[::stride].tolist()
        self.vertex_tests += len(probes)
        for i, v in enumerate(probes):
            point, _, index, distance = self.tree.find_nearest(v)
            if distance < closest:
                self.nearest[group] = {
                    "distance_m": distance,
                    "frame": frame,
                    "object": obj.name,
                    "obstacle": self.owner(index),
                    "vertex": i * stride,
                    "vertex_xyz_m": v,
                    "surface_xyz_m": list(point),
                }
                closest = distance

    def report(self):
        return {
            "objects": dict(self.counts),
            "triangles": self.ends[-1],
            "bounds_separated": self.separated,
            "bvh_overlap_tests": self.exact,
            "vertex_probes": self.vertex_tests,
            "nearest_sample": self.nearest,
        }


def attached(obj, rig):
    parent = obj
    while parent.parent:
        if parent.parent == rig and parent.parent_type == "BONE":
            return parent.parent_bone
        parent = parent.parent
    return None


def fin_stats(tips, pelvis, fps, frames):
    report = {}
    heights = {}
    for side in ("L", "R"):
        xyz = np.asarray(tips[side])
        relative = xyz - pelvis
        z = relative[:, 2]
        heights[side] = z
        velocity = np.diff(relative, axis=0) * fps
        speed = np.linalg.norm(velocity, axis=1)
        peaks = np.flatnonzero((z[1:-1] >= z[:-2]) & (z[1:-1] > z[2:])) + 1
        report[side] = {
            "crest_frames": [frames[i] for i in peaks],
            "tip_vertical_range_relative_to_pelvis_m": float(np.ptp(z)),
            "peak_relative_speed_m_s": float(speed.max()),
            "peak_speed_frame": frames[speed.argmax() + 1],
            "relative_vertical_velocity_m_s": [
                float(velocity[:, 2].min()),
                float(velocity[:, 2].max()),
            ],
        }
    if all(np.ptp(row) > 1e-8 for row in heights.values()):
        report["left_right_relative_height_correlation"] = float(
            np.corrcoef(heights["L"], heights["R"])[0, 1]
        )
    vx = np.diff(pelvis[:, 0]) * fps
    report["pelvis_forward_velocity_m_s"] = {
        "min": float(vx.min()),
        "max": float(vx.max()),
        "mean": float(vx.mean()),
    }
    report["trajectory"] = [
        {
            "frame": f,
            "pelvis_x_m": float(pelvis[i, 0]),
            "left_tip_relative_z_m": float(heights["L"][i]),
            "right_tip_relative_z_m": float(heights["R"][i]),
        }
        for i, f in enumerate(frames)
    ]
    return report


def audit(scene):
    import bpy

    frames = list(range(scene.frame_start, scene.frame_end + 1))
    if len(frames) < 3:
        raise ValueError("Expected an animated swim.")
    fps = scene.render.fps / scene.render.fps_base
    scene.frame_set(frames[0])
    graph = bpy.context.evaluated_depsgraph_get()
    (rig,) = [
        o
        for o in scene.objects
        if o.type == "ARMATURE"
        and o.get("performance") == "swim"
        and o.get("cineforge_fit") == "field-1"
    ]
    static = {WALL: [], SHELF: [], "Deposits": []}
    subjects = []
    groups = Counter()
    for obj in scene.objects:
        name = obj.name.split(".")[0]
        if name in static or name in DEPOSITS:
            static["Deposits" if name in DEPOSITS else name].append(obj)
        elif obj.type in ("MESH", "CURVE", "SURFACE"):
            bone = attached(obj, rig)
            if any(m.type == "ARMATURE" and m.object == rig for m in obj.modifiers):
                kind = "body"
            elif bone:
                kind = {"Fin blade": "fins", "Breathing cylinder": "cylinders"}.get(
                    name, "other gear"
                )
            else:
                continue
            groups[kind] += 1
            subjects.append((obj, kind, bone))
    if not groups["body"] or groups["fins"] != 2 or groups["cylinders"] != 2:
        raise ValueError(f"Missing swimmer geometry: {groups}")
    barriers = {key: Obstacles(items, graph) for key, items in static.items()}
    missing = DEPOSITS - set(barriers["Deposits"].counts)
    if missing:
        raise ValueError(f"Missing deposit types: {missing}")
    collisions = []
    pelvis = []
    tips = {"L": [], "R": []}
    for f in frames:
        scene.frame_set(f)
        actor = rig.evaluated_get(graph)
        pelvis.append(list(actor.matrix_world @ actor.pose.bones["spine05"].head))
        for source, kind, bone in subjects:
            obj = source.evaluated_get(graph)
            # Convert evaluated splines so tubing, bands and fin rails participate.
            mesh = obj.data if obj.type == "MESH" else obj.to_mesh()
            try:
                local, xyz = mesh_data(obj, mesh)
                if kind == "fins":
                    tips[bone[-1]].append(
                        xyz[local[:, 2] >= local[:, 2].max() - 0.00001].mean(axis=0)
                    )
                low, high = xyz.min(axis=0), xyz.max(axis=0)
                center = ((low + high) * 0.5).tolist()
                radius = float(np.linalg.norm(high - low) * 0.5)
                collider = None
                for wall in barriers.values():
                    wall.sample(kind, obj, xyz, f)
                    # Every mesh triangle is within its vertex bounding box, hence
                    # within this enclosing sphere. Reject only provably disjoint pairs.
                    if wall.tree.find_nearest(center)[3] > radius + 1e-5:
                        wall.separated += 1
                        continue
                    if collider is None:
                        collider = tree(xyz, triangles(mesh))
                    wall.exact += 1
                    hits = Counter(
                        wall.owner(index) for _, index in collider.overlap(wall.tree)
                    )
                    for other, count in hits.items():
                        collisions.append(
                            {
                                "frame": f,
                                "subject": obj.name,
                                "obstacle": other,
                                "triangle_pairs": count,
                            }
                        )
            finally:
                if obj.type != "MESH":
                    obj.to_mesh_clear()
        if f % 24 == 0:
            print(f"Inspected frame {f} of {frames[-1]}", flush=True)
    return {
        "frames": len(frames),
        "frame_range": [frames[0], frames[-1]],
        "fps": fps,
        "visual_approval": "pending",
        "evaluated_objects_per_frame": dict(groups),
        "surfaces": {label: wall.report() for label, wall in barriers.items()},
        "intersecting_frames": sorted({hit["frame"] for hit in collisions}),
        "intersections": collisions,
        "motion": fin_stats(tips, np.asarray(pelvis), fps, frames),
        "method": "Evaluated world geometry at every saved integer frame. A conservative sphere excludes distant objects. Remaining pairs use Blender triangle BVH overlap. Distance witnesses sample vertices independently of intersection tests. Fin tips are centroids of the distal rings. Velocities are backward differences.",
        "limitations": [
            "Sampled unsigned vertex distances can overestimate the true closest surface gap. No shader displacement, subframe contact, full containment or coplanar contact guarantees.",
            "Only the fitted body and bone-mounted mesh or curve gear versus the named fixed surfaces. Excludes guide, water, other set pieces, self-contact and equipment-to-body checks.",
            "Fin timing and motion quantify the authored animation. They do not measure fluid forces, training validity or artistic realism.",
        ],
    }


def main():
    import bpy

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blend", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    file = args.blend.resolve(strict=True)
    if file.suffix != ".blend" or args.out.suffix != ".json":
        parser.error("Use .blend input and .json output.")
    bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False, use_scripts=False)
    result = audit(bpy.context.scene)
    with file.open("rb") as stream:
        result["blend_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    with args.out.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, allow_nan=False, indent=2) + "\n")
    print("Intersection frames", result["intersecting_frames"], flush=True)


if __name__ == "__main__":
    main()
