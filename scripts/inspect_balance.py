"""Check projected balance against actual tread support in saved dry performances."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np


def centroid(vertices, triangles, closed):
    """Use signed tetrahedra on a closed oriented shell, surface area otherwise."""
    origin = vertices.mean(axis=0)
    a, b, c = (vertices[triangles[:, i]] - origin for i in range(3))
    if closed:
        weights = np.einsum("ij,ij->i", a, np.cross(b, c))
        divisor = 4.0
    else:
        weights = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        divisor = 3.0
    if abs(weights.sum()) < 1e-9:
        raise ValueError("Degenerate suit")
    return origin + np.average(a + b + c, axis=0, weights=weights) / divisor


def margin(contact, point):
    """Signed minimum distance to a convex support edge in the ground plane."""

    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def chain(points):
        hull = []
        for p in points:
            while len(hull) > 1 and turn(hull[-2], hull[-1], p) <= 0:
                hull.pop()
            hull.append(p)
        return hull[:-1]

    ordered = sorted(set(map(tuple, contact)))
    hull = np.array(chain(ordered) + chain(reversed(ordered)))
    if len(hull) < 3:
        return None
    edges = np.roll(hull, -1, axis=0) - hull
    delta = point - hull
    u = np.clip(np.sum(edges * delta, axis=1) / np.sum(edges * edges, axis=1), 0, 1)
    distance = np.min(np.linalg.norm(delta - edges * u[:, None], axis=1))
    inside = np.all(edges[:, 0] * delta[:, 1] >= edges[:, 1] * delta[:, 0])
    return float(distance if inside else -distance)


def sample(scene):
    import bpy
    from inspect_performance import points

    (actor,) = [
        o
        for o in scene.objects
        if o.type == "ARMATURE" and o.get("cineforge_fit") == "field-1"
    ]
    if actor["performance"] not in {"lift", "stride"}:
        raise ValueError("Select an isolated dry study")
    (suit,) = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and any(m.type == "ARMATURE" and m.object == actor for m in o.modifiers)
    ]
    shoes = [
        o
        for o in scene.objects
        if o.name.split(".")[0] == "Tread" and o.parent and o.parent.parent == actor
    ]
    if len(shoes) != 2:
        raise ValueError("Expected two treads")
    graph = bpy.context.evaluated_depsgraph_get()
    floor = points(scene.objects["Contact floor"].evaluated_get(graph))[:, 2].max()
    case = scene.objects.get("Sealed case")
    case_rest_z = None
    rows = []
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        body = suit.evaluated_get(graph)
        if not rows:
            import bmesh

            bm = bmesh.new()
            bm.from_mesh(body.data)
            open_edges = sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
            bm.free()
            body.data.calc_loop_triangles()
            faces = np.array([t.vertices[:] for t in body.data.loop_triangles])
        projection = centroid(points(body), faces, not open_edges)[:2]
        pads = [points(o.evaluated_get(graph)) for o in shoes]
        contacts = [p[p[:, 2] <= floor + 0.001, :2] for p in pads]
        footprint = np.vstack(contacts)
        row = {
            "frame": frame,
            "support_count": sum(bool(len(p)) for p in contacts),
            "projection_xy_m": projection.tolist(),
            "margin_m": margin(footprint, projection),
        }
        if case:
            box = points(case.evaluated_get(graph))
            # Measure displacement from rest. The case body sits above its gasket.
            if case_rest_z is None:
                case_rest_z = box[:, 2].min()
            if box[:, 2].min() > case_rest_z + 0.001:
                centre = (box[:, :2].max(axis=0) + box[:, :2].min(axis=0)) * 0.5
                row["loaded_margin_m"] = margin(
                    footprint, (projection + 0.10 * centre) / 1.10
                )
        rows.append(row)
    return {
        "open_or_inconsistent_edges": open_edges,
        "weighting": "surface area" if open_edges else "volume",
        "limitations": "Uniform suit proxy. Excludes gear, body composition, inertia and forces. The 10% case sensitivity is hypothetical. Negative margin during motion alone does not imply imbalance. No sign-off.",
        "frames": rows,
    }


def main():
    import bpy

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("blend", type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.blend.suffix != ".blend" or args.out.suffix != ".json":
        p.error("Use a .blend input and .json output")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    bpy.ops.wm.open_mainfile(
        filepath=str(args.blend.resolve(strict=True)), load_ui=False, use_scripts=False
    )
    result = sample(bpy.context.scene)
    with args.blend.open("rb") as f:
        result["blend_sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    with args.out.open("x") as f:
        f.write(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
