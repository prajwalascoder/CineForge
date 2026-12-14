"""Blender model import and bind-pose measurement, shared by inspection and shooting."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def read(path, axis="AUTO", scale_time=False):
    old = set(bpy.data.objects)
    ext = Path(path).suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(
            filepath=path,
            up_axis="Y" if axis == "AUTO" else axis,
            forward_axis="NEGATIVE_Z" if axis != "Z" else "NEGATIVE_Y",
        )
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path, use_anim=True)
    elif ext == ".bvh":
        bpy.ops.import_anim.bvh(
            use_fps_scale=scale_time,
            filepath=path,
            axis_up="Z" if axis == "Z" else "Y",
            axis_forward="-Y" if axis == "Z" else "-Z",
        )
    elif ext == ".blend":
        with bpy.data.libraries.load(path, link=False) as (source, dest):
            dest.objects = source.objects
            dest.actions = source.actions
        for obj in dest.objects:
            if obj:
                bpy.context.scene.collection.objects.link(obj)
    else:
        raise ValueError("Unsupported 3D input")
    objects = set(bpy.data.objects) - old
    for o in list(objects):
        if o.type in ("LIGHT", "CAMERA", "SPEAKER"):
            objects.remove(o)
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    return objects


def measure(objects):
    bounds = [
        o.matrix_world @ Vector(v)
        for o in objects
        if o.type == "MESH" and o.data.vertices
        for v in o.bound_box
    ]
    if not bounds:
        raise ValueError("No nonempty mesh available")
    lo, hi = [Vector([op(p[i] for p in bounds) for i in range(3)]) for op in (min, max)]
    if not math.isfinite((hi - lo).length) or max(hi - lo) <= 1e-7:
        raise ValueError("Degenerate model bounds")
    return lo, hi


def import_scene(path, holder, axis, imported=None):
    from kit import mat, pivot

    imported = read(path, axis) if imported is None else imported
    materials = set()
    for o in imported:
        if o.type == "MESH":
            for source in o.data.materials:
                if source:
                    source["cineforge_source_material"] = True
            if not o.data.materials:
                o.data.materials.append(mat("a6b2b7", 0.32, 0.42))
            materials.update(m.name for m in o.data.materials if m)
    lo, hi = measure(imported)
    group = pivot("Normalized model", parent=holder)
    factor = 3 / max(hi - lo)
    group.scale = (factor,) * 3
    group.location = -factor * Vector(((hi.x + lo.x) * 0.5, (hi.y + lo.y) * 0.5, lo.z))
    for o in imported:
        if not o.parent:
            o.parent = group
    return imported, hi - lo, factor, sorted(materials)


def place(path, root, axis):
    _imported, dims, factor, _ = import_scene(path, root, axis)
    return (0, 0, dims.z * factor * 0.5), 8.9


def inspect(input_path, out, thumb, axis):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0, str(Path(__file__).parent))
    from kit import add, aim, box, light, mat, pivot, scene

    root = pivot("Inspection")
    objs = read(input_path, axis)
    if (
        len(objs) > 8000
        or sum(len(o.data.polygons) for o in objs if o.type == "MESH") > 3000000
    ):
        raise ValueError("Model exceeds geometry budget")
    if (
        # Appending local objects leaves a source library record in Blender 4.5.
        any(
            Path(lib.filepath).resolve() != Path(input_path).resolve()
            for lib in bpy.data.libraries
        )
        or any(o.library for o in objs)
        or bpy.data.texts
        or any(o.animation_data and o.animation_data.drivers for o in objs)
    ):
        raise ValueError(
            "Remove external libraries, embedded scripts and drivers before importing"
        )
    # Preserve source evidence before import_scene inserts preview materials.
    meshes = {o.data for o in objs if o.type == "MESH" and o.data.polygons}
    geometry_issues = []
    uv_state = "valid" if meshes else "unchecked"
    for data in sorted(meshes, key=lambda m: m.name):
        if not data.materials or any(not m for m in data.materials):
            geometry_issues.append(f"{data.name}: unassigned source material")
        if any(p.area <= 1e-14 for p in data.polygons):
            geometry_issues.append(f"{data.name}: zero-area faces")
        if not data.uv_layers.active:
            uv_state = "missing"
        elif uv_state == "valid":
            import numpy as np

            uv = np.empty(len(data.loops) * 2, dtype=np.float32)
            data.uv_layers.active.data.foreach_get("uv", uv)
            data.calc_loop_triangles()
            indices = np.empty(3 * len(data.loop_triangles), dtype=np.int32)
            data.loop_triangles.foreach_get("loops", indices)
            tri = uv.reshape(-1, 2)[indices.reshape(-1, 3)]
            u = tri[:, 1] - tri[:, 0]
            v = tri[:, 2] - tri[:, 0]
            if not np.isfinite(uv).all() or (
                abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) < 1e-12
            ).any():
                uv_state = "degenerate"
    skeleton_only = not any(o.type == "MESH" and o.data.vertices for o in objs)
    if skeleton_only:
        if not any(o.type == "ARMATURE" for o in objs) or not bpy.data.actions:
            raise ValueError("No geometry or animated skeleton")
        dims = Vector((0, 0, 0))
        factor = 1
        materials = []
        for obj in objs:
            if obj.type != "ARMATURE":
                continue
            from kit import beam, steel

            size = max(0.1, max(b.head_local.length for b in obj.data.bones))
            for b in obj.data.bones:
                beam(
                    b.name,
                    b.head_local * 1.8 / size,
                    b.tail_local * 1.8 / size,
                    0.025,
                    steel,
                )
    else:
        objs, dims, factor, materials = import_scene(input_path, root, axis, objs)
    missing = []
    textures = []
    for im in bpy.data.images:
        if im.source != "FILE":
            continue
        textures.append(im.name)
        if not im.packed_file and not im.packed_files:
            missing.append(im.filepath or im.name)
    if missing:
        raise ValueError(
            "Missing or unpacked texture dependencies. Pack inside GLB, glTF, FBX or BLEND: "
            + str(missing[:5])
        )
    armatures = [o for o in objs if o.type == "ARMATURE"]
    count = sum(len(o.data.polygons) for o in objs if o.type == "MESH")
    bones = [b for arm in armatures for b in arm.data.bones]
    hierarchy = {b.name: b.parent.name if b.parent else "" for b in bones}
    axes = {b.name: list((b.tail_local - b.head_local).normalized()) for b in bones}
    issues = []
    if len(hierarchy) != len(bones):
        issues.append("Ambiguous bone names")
    if any(
        abs(o.matrix_world.determinant()) < 1e-10
        or not all(math.isfinite(x) for row in o.matrix_world for x in row)
        for o in objs
    ):
        raise ValueError("Invalid object transform")
    if any(b.length < 1e-7 for b in bones):
        issues.append("Degenerate bones")
    if bones and list(hierarchy.values()).count("") != 1:
        issues.append("Expected one root")
    from skeleton import recognize

    rig_type, missing_bones = recognize(hierarchy)
    issues.extend(missing_bones)
    metadata = {
        "skeleton": rig_type,
        "hierarchy": hierarchy,
        "bone_axes": axes,
        "rig_issues": issues,
        "clip_seconds": {
            a.name: float(a.frame_range[1] - a.frame_range[0]) / scene.render.fps
            for a in bpy.data.actions
        },
        "normal_map": any(
            n.type == "NORMAL_MAP"
            for m in bpy.data.materials
            if m.node_tree
            for n in m.node_tree.nodes
        ),
        "geometry_issues": geometry_issues[:50],
        "uv_status": uv_state,
        "polygons": count,
        "texture_sizes": {
            im.name: list(im.size) for im in bpy.data.images if im.name in textures
        },
        "quality": "placeholder" if 0 < count <= 12 else "unrated",
        "material_quality": "bare" if any("unassigned" in i for i in geometry_issues) else "mapped"
        if textures
        else "assigned"
        if materials
        else "bare",
        "rig_quality": "unreviewed armature" if armatures else "static",
        "dimensions": list(dims),
        "scale": factor,
        "materials": materials,
        "textures": textures,
        "missing": missing,
        "rig": ", ".join(sorted(o.name for o in armatures)),
        "bones": sorted({b.name for o in armatures for b in o.data.bones}),
        "animations": sorted(a.name for a in bpy.data.actions),
    }
    target = (0, 0, max(0.4, dims.z * factor * 0.47))
    data = bpy.data.cameras.new("Preview")
    data.lens = 48
    cam = scene.camera = add("Preview", data, (5.3, -6.8, 3.47))
    aim(cam, target)
    scene.world = bpy.data.worlds.new("Softbox")
    scene.world.color = (0.28, 0.36, 0.5)
    light("Key", "AREA", (3, -4, 6), "fff0ce", 740, 4)
    light("Fill", "AREA", (-2, 1, 4), "93ceff", 460, 4)
    box("Plinth", (0, 0, -0.051), (60, 60, 0.1), mat("24344a"))
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = False
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 480
    scene.render.resolution_y = 270
    scene.render.image_settings.file_format = "JPEG"
    scene.render.filepath = thumb
    bpy.ops.render.render(write_still=True)
    Path(out).write_text(json.dumps(metadata))


if __name__ == "__main__":
    inspect(*sys.argv[sys.argv.index("--") + 1 :])
