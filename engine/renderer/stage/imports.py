"""Blender model import and bind-pose measurement, shared by inspection and shooting."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def skeletal_action(action, armature):
    """Ignore unrelated actions in a model, including material and shape animation."""
    if action.frame_range[1] <= action.frame_range[0]:
        return False
    for curve in action.fcurves:
        if curve.mute or not curve.data_path.startswith("pose.bones["):
            continue
        try:
            armature.path_resolve(curve.data_path)
        except ValueError:
            continue
        return True
    return False


def read(path, axis="AUTO", scale_time=False):
    old = set(bpy.data.objects)
    ext = Path(path).suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".dae":
        if not hasattr(bpy.ops.wm, "collada_import"):
            raise ValueError("COLLADA requires a Blender build with the legacy importer")
        bpy.ops.wm.collada_import(filepath=path, import_units=False)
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


def place_character(path, root, axis, clip, length, options=None, height=1.78, *, clips=None):
    """Bind a clip to a reviewed, skinned FK export. Preserve its materials and rig."""
    from kit import pivot
    from retarget import bake, humanoid
    from skin_audit import skin_report

    objects = read(path, axis)
    arms = [o for o in objects if o.type == "ARMATURE"]
    if len(arms) != 1:
        raise ValueError("A character requires one armature")
    rig = arms[0]
    audit, _, issues = skin_report(objects)
    if issues or audit.get("status") not in ("pass", "review"):
        raise ValueError(
            "Cannot bind character. " + ", ".join(issues or ["Missing skin"])
        )
    for o in objects:
        o.animation_data_clear()
        if o.type == "MESH":
            for material in o.data.materials:
                if material:
                    material["cineforge_source_material"] = True
    for bone in rig.pose.bones:
        if any(not c.mute and c.influence for c in bone.constraints):
            raise ValueError(
                "Export a baked deform armature without active control constraints"
            )
        bone.matrix_basis.identity()
    bpy.context.view_layer.update()
    roles = humanoid(rig)
    lo, hi = measure(objects)
    if hi.z - lo.z < 1e-6 or not 1 <= height <= 2.5:
        raise ValueError("Invalid character height")
    # Align anatomical left with local +Y, so all imported performers face +X.
    sideways = rig.matrix_world.to_3x3() @ (
        roles["Thigh.L"].bone.head_local - roles["Thigh.R"].bone.head_local
    )
    group = pivot("Metric performer", parent=root)
    group.rotation_euler.z = math.atan2(sideways.x, sideways.y)
    scale = height / (hi.z - lo.z)
    group.scale = (scale,) * 3
    centre = Vector(((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, lo.z))
    group.location = -scale * (group.rotation_euler.to_matrix() @ centre)
    for o in objects:
        if not o.parent:
            o.parent = group
    bpy.context.view_layer.update()
    rig["skeleton"] = "humanoid"
    if options and options.get("layers"):
        from nla_performance import sequence
        sequence(rig,root,clip,length,options,clips or {})
    else:
        bake(rig, root, clip, length, options)
    return (0, 0, height * 0.53), height * 3.01


def inspect_uv(objects, *, distortion=True):
    """Inspect per-corner UVs in the source transform before preview normalization."""
    import numpy as np

    # Blender runs this file as a standalone script with its own module path.
    root = str(Path(__file__).resolve().parents[3])
    if root not in sys.path:
        sys.path.insert(0, root)
    from engine.renderer.uv_metrics import measure_uv

    def read_array(collection, property_name, width, dtype):
        values = np.empty((len(collection), width), dtype=dtype)
        collection.foreach_get(property_name, values.ravel())
        return values

    issues = []
    state = "unchecked"
    instances = {}
    for obj in sorted(objects, key=lambda o: o.name):
        if obj.type != "MESH" or not obj.data.polygons:
            continue
        matrix = np.asarray(obj.matrix_world.to_3x3(), dtype=np.float64)
        metric = matrix.T @ matrix
        if not np.isfinite(metric).all() or metric.trace() <= 0:
            raise ValueError("Invalid mesh transform")
        # Rotation, translation and uniform scale leave these relative
        # measurements unchanged. Nonuniform instances need separate checks.
        signature = (metric / metric.trace()).round(8).tobytes()
        instances.setdefault(obj.data, {}).setdefault(signature, (obj.name, matrix))
    for data, transforms in instances.items():
        layer = next((v for v in data.uv_layers if v.active_render), data.uv_layers.active)
        if not layer:
            state = "missing"
            continue
        if state == "unchecked":
            state = "valid"
        data.calc_loop_triangles()
        triangles = data.loop_triangles
        xyz = read_array(data.vertices, "co", 3, np.float32)
        uv = read_array(layer.data, "uv", 2, np.float32)
        vertices = read_array(triangles, "vertices", 3, np.int32)
        loops = read_array(triangles, "loops", 3, np.int32)
        slots = read_array(triangles, "material_index", 1, np.int32).ravel()
        for name, matrix in transforms.values():
            report = measure_uv(xyz, uv, vertices, loops, slots, matrix)
            if report.degenerate and state != "missing":
                state = "degenerate"
            if issue := report.issue(name, distortion=distortion):
                issues.append(issue)
    return state, issues


def inspect(input_path, out, thumb, axis, profile="asset"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0, str(Path(__file__).parent))
    from kit import add, aim, box, light, mat, pivot, scene

    root = pivot("Inspection")
    objs = read(input_path, axis, scale_time=True)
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
    uv_state, geometry_issues = inspect_uv(objs, distortion=profile != "study")
    for data in sorted(meshes, key=lambda m: m.name):
        if not data.materials or any(not m for m in data.materials):
            geometry_issues.append(f"{data.name}: unassigned source material")
        if any(p.area <= 1e-14 for p in data.polygons):
            geometry_issues.append(f"{data.name}: zero-area faces")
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
    from skin_audit import skin_report

    rig_type, missing_bones = recognize(hierarchy)
    issues.extend(missing_bones)
    skin_audit, shape_keys, skin_issues = skin_report(objs)
    actions = list(bpy.data.actions)
    if armatures:
        skin_audit["native_actions"] = len(actions)
        skin_audit["control_constraints"] = sum(
            not c.mute and c.influence > 0
            for arm in armatures
            for bone in arm.pose.bones
            for c in bone.constraints
        )
        if len(armatures) == 1:
            arm = armatures[0]
            skin_audit["fit"] = str(arm.get("cineforge_fit", ""))[:64]
            actions = [a for a in actions if skeletal_action(a, arm)]
        else:
            issues.append("Expected a single armature for retargeting")
        if skeleton_only and not actions:
            raise ValueError("No skeletal action addresses this armature")
    if rig_type == "humanoid":
        issues.extend(skin_issues)
    metadata = {
        "skin_audit": skin_audit,
        "shape_keys": shape_keys,
        "skeleton": rig_type,
        "hierarchy": hierarchy,
        "bone_axes": axes,
        "rig_issues": issues,
        "clip_seconds": {
            a.name: float(a.frame_range[1] - a.frame_range[0])
            * scene.render.fps_base
            / scene.render.fps
            for a in actions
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
        "material_quality": "bare"
        if any("unassigned" in i for i in geometry_issues)
        else "mapped"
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
        "animations": sorted(a.name for a in actions),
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
    # Tall static studies need the seamless floor to reach above the silhouette.
    study = profile == "study"
    size = 1000 if study else 60
    box("Plinth", (0, 0, -0.051), (size, size, 0.1), mat("24344a"))
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 8 if study else 4
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = study
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 480
    scene.render.resolution_y = 270
    scene.render.image_settings.file_format = "JPEG"
    scene.render.filepath = thumb
    bpy.ops.render.render(write_still=True)
    Path(out).write_text(json.dumps(metadata))


if __name__ == "__main__":
    inspect(*sys.argv[sys.argv.index("--") + 1 :])
