"""Dress the reviewed metric MakeHuman mesh offline. Never render the source form."""

import hashlib
import json
import sys
from math import pi, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine/renderer/stage"))
from kit import box, cyl, line, loft, mat, pivot, rgb, texture_image


def textile(label, color, directory):
    material = mat(color, 0, 0.68).copy()
    material.name = label
    tree = material.node_tree
    shader = tree.nodes["Principled BSDF"].inputs
    shader["Emission Strength"].default_value = 0
    shader["Sheen Weight"].default_value = 0.16
    uv = tree.nodes.new("ShaderNodeTexCoord")
    scale = tree.nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 5.5
    tree.links.new(uv.outputs["UV"], scale.inputs[0])
    for kind in ("col_01", "nor_gl", "rough"):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = texture_image(
            str(directory / f"fabric_pattern_05_{kind}_1k.jpg"), kind != "col_01"
        )
        tree.links.new(scale.outputs[0], node.inputs[0])
        if kind == "nor_gl":
            nm = tree.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.36
            tree.links.new(node.outputs[0], nm.inputs["Color"])
            tree.links.new(nm.outputs[0], shader["Normal"])
        elif kind == "rough":
            tree.links.new(node.outputs[0], shader["Roughness"])
        else:
            m = tree.nodes.new("ShaderNodeMixRGB")
            m.blend_type = "MULTIPLY"
            m.inputs[0].default_value = 0.55
            m.inputs[1].default_value = rgb(color)
            tree.links.new(node.outputs[0], m.inputs[2])
            tree.links.new(m.outputs[0], shader["Base Color"])
    return material


def fit(body, directory):
    # Preserve the UV loops while joining glTF normal splits. Construct the
    # entire opaque garment shell before any thumbnail or stage is evaluated.
    data = body.data
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.000001)
    for _ in range(5):
        bmesh.ops.smooth_vert(
            bm,
            verts=[v for v in bm.verts if abs(v.co.x) < 0.4 and 0.16 < v.co.z < 1.54],
            factor=0.57,
            use_axis_x=True,
            use_axis_y=True,
            use_axis_z=True,
        )
    bm.normal_update()
    for v in bm.verts:
        x, y, z = v.co
        fold = sin(78 * z + 5 * sin(y * 20) + x * 17) * (
            0.004 if abs(z - 0.52) < 0.09 or abs(z - 1.1) < 0.13 else 0.0016
        )
        ease = 0.020 + fold if 0.15 < z < 1.52 and abs(x) < 0.48 else 0.003
        v.co += v.normal * ease
        # Broad front fall and over-trouser crotch, with no exposed skin.
        if abs(x) < 0.085 and 0.78 < z < 1.065:
            v.co.y = max(-0.121, v.co.y)
    bm.normal_update()
    bm.to_mesh(data)
    bm.free()
    body.name = "Field suit"
    body.modifiers[0].use_deform_preserve_volume = True
    data.materials.clear()
    # Interpolate the bind-space panel cut over the skin. A triangle material
    # index aliases every diagonal edge at close range, especially the cuffs.
    cloth = textile("Field suit · taped ripstop", "283744", directory)
    data.materials.append(cloth)
    cut = data.attributes.new("Panel cut", "FLOAT", "POINT")
    for v in data.vertices:
        x, y, z = v.co
        # Map the torso and arms at the same fabric stations.
        cut.data[v.index].value = z + 0.036 * sin(x * 17) if 1.22 < z < 1.52 else z
    tree = cloth.node_tree
    attr = tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Panel cut"
    normalize = tree.nodes.new("ShaderNodeMath")
    normalize.operation = "MULTIPLY"
    normalize.inputs[1].default_value = 0.5
    tree.links.new(attr.outputs["Fac"], normalize.inputs[0])
    panel = tree.nodes.new("ShaderNodeValToRGB")
    tree.links.new(normalize.outputs[0], panel.inputs[0])
    r = panel.color_ramp
    r.interpolation = "CONSTANT"
    r.elements.remove(r.elements[1])
    r.elements[0].color = rgb("172127")
    for h, c in [
        (0.18, "263643"),
        (0.239, "b6bbc2"),
        (0.263, "263643"),
        (0.4, "18252d"),
        (0.59, "293c49"),
        (1.11, "1c2830"),
        (1.153, "bdc7c9"),
        (1.18, "21333b"),
        (1.287, "ed6026"),
        (1.504, "152637"),
    ]:
        r.elements.new(h / 2).color = rgb(c)
    mix = next(n for n in tree.nodes if n.type == "MIX_RGB")
    tree.links.new(panel.outputs[0], mix.inputs[1])
    for p in data.polygons:
        p.use_smooth = True
        p.material_index = 0
    data.update()


def anchor(rig, bone):
    carrier = pivot("Mount " + bone)
    carrier.parent = rig
    carrier.parent_type = "BONE"
    carrier.parent_bone = bone
    b = rig.data.bones[bone]
    carrier.matrix_parent_inverse = (
        b.matrix_local @ Matrix.Translation((0, b.length, 0))
    ).inverted()
    return carrier


def outfit(rig):
    web = mat("17252c", 0.05, 0.63, 96)
    rim = mat("0b141a", 0.1, 0.37)
    amber = mat("de4f17", 0.12, 0.42, 69)
    metal = mat("a2a29e", 0.78, 0.31)
    lens = mat("203e49", 0.42, 0.15)
    head = anchor(rig, "head")
    # Helmet shell follows the measured brow and leaves the hood below the ears.
    loft(
        "Rescue helmet",
        [
            (1.686, 0.103, 0.134, 0, -0.04),
            (1.691, 0.117, 0.153, 0, -0.047),
            (1.699, 0.117, 0.154, 0, -0.048),
            (1.708, 0.114, 0.140, 0, -0.035),
            (1.754, 0.104, 0.122, 0, -0.032),
            (1.791, 0.073, 0.089, 0, -0.031),
            (1.809, 0.029, 0.052, 0, -0.028),
            (1.811, 0.01, 0.022, 0, -0.03),
        ],
        amber,
        head,
        64,
    )
    for i in (-1, 1):
        for j in range(3):
            box(
                "Shell vent",
                (i * (0.107 - 0.002 * j), 0.012 - j * 0.041, 1.728),
                (0.012, 0.025, 0.012),
                rim,
                head,
                0.005,
                rot=(0.1, 0.19 * i, 0),
            )
        line(
            "Mask band",
            [
                (0, 0.078, 1.662),
                (0.095 * i, 0.026, 1.658),
                (0.104 * i, -0.06, 1.654),
                (0.077 * i, -0.16, 1.664),
            ],
            0.013,
            web,
            head,
        )
        line(
            "Chin loop",
            [
                (0.104 * i, -0.006, 1.698),
                (0.097 * i, -0.042, 1.59),
                (0.037 * i, -0.133, 1.537),
            ],
            0.009,
            web,
            head,
        )
        for dy, s, c in ((0, 1, rim), (-0.009, 0.84, lens)):
            box(
                "Mask frame" if not dy else "Toughened lens",
                (0.041 * i, -0.159 + dy, 1.661),
                (0.086 * s, 0.047, 0.068 * s),
                c,
                head,
                0.019,
                rot=(0.04, 0, i * 0.2),
            )
    for n, (radius, y, shade) in enumerate(
        (
            (0.057, -0.159, web),
            (0.049, -0.18, rim),
            (0.042, -0.198, metal),
            (0.039, -0.207, rim),
        )
    ):
        cyl(
            "Regulator ring",
            (0, y, 1.584),
            radius,
            0.023,
            shade,
            head,
            (pi / 2, 0, 0),
            48,
            0.003,
        )
    for i in range(-2, 3):
        box(
            "Intake rib",
            (0, -0.221, 1.584 + i * 0.01),
            (0.048 - 0.004 * abs(i), 0.004, 0.004),
            metal,
            head,
            0.001,
        )
    for i in (-1, 1):
        cyl(
            "Headlamp",
            (0.046 * i, -0.169, 1.731),
            0.021,
            0.078,
            rim,
            head,
            (pi / 2, 0, 0),
            32,
            0.004,
        )
        cyl(
            "Headlamp glass",
            (0.046 * i, -0.209, 1.731),
            0.016,
            0.005,
            mat("dce6d7", glow=1.8),
            head,
            (pi / 2, 0, 0),
        )
        foot = anchor(rig, "foot." + ("L" if i > 0 else "R"))
        loft(
            "Overboot",
            [
                (z, w, d, i * 0.202, y)
                for z, w, d, y in [
                    (0.004, 0.067, 0.143, -0.087),
                    (0.022, 0.069, 0.151, -0.09),
                    (0.055, 0.065, 0.149, -0.09),
                    (0.081, 0.061, 0.118, -0.06),
                    (0.121, 0.059, 0.082, -0.026),
                    (0.19, 0.063, 0.071, -0.02),
                ]
            ],
            web,
            foot,
        )
        loft(
            "Tread",
            [
                (z, w, h, i * 0.202, -0.09)
                for z, w, h in [
                    (-0.009, 0.062, 0.146),
                    (-0.005, 0.07, 0.154),
                    (0.018, 0.07, 0.154),
                    (0.025, 0.068, 0.15),
                ]
            ],
            rim,
            foot,
        )
        for a in range(3):
            box(
                "Gaiter strap",
                (0.202 * i, -0.101 + a * 0.008, 0.08 + a * 0.028),
                (0.106, 0.025, 0.016),
                rim,
                foot,
                0.005,
            )
    torso = anchor(rig, "spine02")
    box("Backplate", (0, 0.137, 1.292), (0.278, 0.135, 0.433), web, torso, 0.049)
    box("Pack flap", (0, 0.202, 1.358), (0.235, 0.03, 0.146), rim, torso, 0.013)
    box("Rear tape", (0, 0.22, 1.37), (0.202, 0.005, 0.032), amber, torso, 0.002)
    line(
        "Chest zip",
        [(0, -0.132, 1.063), (0, -0.128, 1.172), (0, -0.15, 1.38), (0, -0.119, 1.494)],
        0.008,
        rim,
        torso,
    )
    for i in (-1, 1):
        box(
            "Pack cinch",
            (i * 0.085, 0.219, 1.265),
            (0.027, 0.015, 0.31),
            web,
            torso,
            0.006,
        )
        box(
            "Waist pouch",
            (i * 0.174, 0.03, 1.028),
            (0.075, 0.154, 0.116),
            web,
            anchor(rig, "spine05"),
            0.022,
        )
        box(
            "Harness",
            (0.113 * i, -0.144, 1.329),
            (0.054, 0.026, 0.345),
            web,
            torso,
            0.01,
            rot=(0.015, -0.09 * i, 0),
        )
        line(
            "Shoulder web",
            [
                (0.098 * i, -0.144, 1.465),
                (0.111 * i, -0.09, 1.505),
                (0.124 * i, -0.018, 1.531),
                (0.121 * i, 0.109, 1.487),
                (0.115 * i, 0.156, 1.25),
            ],
            0.025,
            web,
            torso,
        )
        box(
            "Buckle",
            (0.111 * i, -0.162, 1.318),
            (0.061, 0.012, 0.057),
            metal,
            torso,
            0.005,
        )
        box(
            "Buckle latch",
            (0.111 * i, -0.17, 1.32),
            (0.049, 0.01, 0.04),
            web,
            torso,
            0.005,
        )
        box(
            "Pocket",
            (0.111 * i, -0.146, 1.207),
            (0.102, 0.059, 0.114),
            web,
            torso,
            0.016,
        )
        box(
            "Pocket flap",
            (0.111 * i, -0.177, 1.244),
            (0.097, 0.014, 0.034),
            rim,
            torso,
            0.005,
        )
        box(
            "High visibility seam",
            (0.111 * i, -0.186, 1.24),
            (0.074, 0.004, 0.009),
            amber,
            torso,
            0.001,
        )
    belt = anchor(rig, "spine05")
    loft(
        "Waist webbing",
        [(1.012, 0.179, 0.13, 0, 0.012), (1.085, 0.177, 0.127, 0, 0.012)],
        web,
        belt,
    )
    box("Belt clasp", (0, -0.12, 1.05), (0.075, 0.017, 0.055), metal, belt, 0.007)
    box("Clasp inset", (0, -0.132, 1.05), (0.054, 0.01, 0.04), rim, belt, 0.004)
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH" and not ob.data.uv_layers.active:
            # Box projection per face for untextured rigid accessories.
            uv = ob.data.uv_layers.new(name="Planar")
            for poly in ob.data.polygons:
                axis = max(range(3), key=lambda i: abs(poly.normal[i]))
                for loop in poly.loop_indices:
                    co = ob.data.vertices[ob.data.loops[loop].vertex_index].co
                    uv.data[loop].uv = (co[(axis + 1) % 3], co[(axis + 2) % 3])
    for m in bpy.data.materials:
        if m.use_nodes and (bs := m.node_tree.nodes.get("Principled BSDF")):
            if bs.inputs["Emission Strength"].default_value < 0.15:
                bs.inputs["Emission Strength"].default_value = 0
            m["cineforge_source_material"] = True


def main(directory):
    output = directory / "Field-operator.blend"
    if output.exists() or output.is_symlink():
        raise FileExistsError(
            "Use a fresh fit directory to preserve prior approvals and customizations."
        )
    src = directory / "form.glb"
    if (
        hashlib.sha256(src.read_bytes()).hexdigest()
        != "86c7cdfa989924b45e2e5110c131a4a4e6251ceb4e71246be68e468f3a32ca86"
    ):
        raise ValueError("This fit requires the recorded metric mesh revision")
    for row in json.loads(
        (Path(__file__).parents[1] / "assets/phase76-materials.json").read_text()
    ):
        if (
            row["name"].startswith("fabric_")
            and hashlib.sha256((directory / row["name"]).read_bytes()).hexdigest()
            != row["sha256"]
        ):
            raise ValueError("Fabric changed")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import kit

    kit.scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(src))
    rig = next(o for o in kit.scene.objects if o.type == "ARMATURE")
    rig.name = "Field operator"
    rig["cineforge_fit"] = "field-1"
    body = max(
        (o for o in kit.scene.objects if o.type == "MESH"),
        key=lambda o: len(o.data.vertices),
    )
    for o in list(bpy.data.objects):
        if o not in (body, rig):
            bpy.data.objects.remove(o, do_unlink=True)
    fit(body, directory)
    outfit(rig)
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    bpy.data.libraries.write(
        str(directory / "Field-operator.blend"), set(kit.scene.objects), compress=True
    )
    print(
        "Fitted", len(body.data.polygons), len(rig.data.bones), len(kit.scene.objects)
    )


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
