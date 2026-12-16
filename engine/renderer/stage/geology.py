"""Editable stratified rock and sediment. Optional reviewed terrain maps."""

from math import cos, sin, tau

import bpy
from biome import entrance_grade
from kit import add, mesh, ramp, rgb, texture_image


def stone(kind, water, maps=None):
    """World-space strata, fracture edges and two scales of mineral grain."""
    soil = kind == "Alluvium"
    lime = kind == "Dripstone"
    rock = bpy.data.materials.new(kind)
    rock.diffuse_color = rgb("625341" if soil else "78746a")
    rock.use_nodes = True
    graph = rock.node_tree

    def node(name, **values):
        n = graph.nodes.new("ShaderNode" + name)
        for key, value in values.items():
            setattr(n, key, value)
        return n

    def link(src, dst, index):
        graph.links.new(src, dst.inputs[index])

    def mix(a, b, mode, factor):
        n = node("MixRGB", blend_type=mode)
        if isinstance(factor, (float, int)):
            n.inputs[0].default_value = factor
        else:
            link(factor, n, 0)
        link(a, n, 1)
        link(b, n, 2)
        return n.outputs[0]

    def noise(coord, scale, detail):
        n = node("TexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = 0.74
        link(coord, n, 0)
        return n

    geom = node("NewGeometry")
    pos = geom.outputs["Position"]
    bs = graph.nodes["Principled BSDF"]
    weather = noise(pos, 1.35, 5)
    shift = node("VectorMath", operation="SCALE")
    link(weather.outputs["Color"], shift, 0)
    shift.inputs["Scale"].default_value = 0.42
    skew = node("VectorMath", operation="ADD")
    link(pos, skew, 0)
    link(shift.outputs[0], skew, 1)
    layers = node("VectorMath", operation="MULTIPLY")
    link(skew.outputs[0], layers, 0)
    layers.inputs[1].default_value = (4, 4, 0.55) if lime else (1.08, 1.08, 5.7)
    pigment = noise(layers.outputs[0], 2.2, 5).outputs[0]
    cracks = node("TexVoronoi", feature="DISTANCE_TO_EDGE")
    link(skew.outputs[0], cracks, 0)
    cracks.inputs["Scale"].default_value = 11 if soil else 0.97
    seam = ramp(
        graph,
        cracks.outputs["Distance"],
        [(0.0, "1e1510"), (0.013, "a59b89"), (0.04, "ffffff")],
    )
    tone = (
        ("271d13", "63503a", "836846", "a58e6a")
        if soil
        else ("665343", "b19a70", "d7bd8b", "e2decb")
        if lime
        else ("211e19", "4a4440", "888172", "c0baaa")
    )
    color = ramp(graph, pigment, list(zip((0.25, 0.44, 0.58, 0.78), tone, strict=True)))
    base = mix(color, seam, "MULTIPLY", 0.54 if not soil else 0.33)
    # Project metre-space coordinates through a shared warp to break visible
    # repetition while preserving registration between colour, roughness and relief.
    maps = maps or {}
    if set(maps) - {"albedo", "roughness", "height"}:
        raise ValueError("Use albedo, roughness and height maps for terrain.")

    def triplanar(key):
        image = texture_image(maps[key], key != "albedo")
        tex = node("TexImage", image=image, projection="BOX", projection_blend=0.29)
        link(scale.outputs[0], tex, "Vector")
        rock["source_" + key] = image.name
        return tex.outputs[0]

    scale = node("VectorMath", operation="SCALE")
    scale.inputs["Scale"].default_value = 0.56 if soil else 0.29
    perturb = node("VectorMath", operation="SCALE")
    perturb.inputs["Scale"].default_value = 0.22 if soil else 0.35
    link(noise(pos, 0.42, 2).outputs["Color"], perturb, 0)
    translated = node("VectorMath", operation="ADD")
    link(perturb.outputs[0], translated, 0)
    link(pos, translated, 1)
    link(translated.outputs[0], scale, 0)
    if "albedo" in maps:
        grade = node("HueSaturation")
        grade.inputs["Saturation"].default_value = 0.85 if soil else 0.53
        link(triplanar("albedo"), grade, "Color")
        base = mix(base, grade.outputs[0], "MIX", 0.79)
    height = node("SeparateXYZ")
    link(skew.outputs[0], height, 0)
    wet = node("MapRange")
    link(height.outputs["Z"], wet, 0)
    wet.inputs[1].default_value = water + 0.25
    wet.inputs[2].default_value = water + 1.04
    damp = mix(weather.outputs[0], wet.outputs[0], "MULTIPLY", 0.51)
    dark = ramp(graph, damp, [(0.08, "5c6665"), (0.46, "e8ddd0"), (0.76, "ffffff")])
    finish = mix(base, dark, "MULTIPLY", 0.86)
    if kind == "Escarpment":
        patch = noise(pos, 0.45, 6).outputs[0]
        moss = ramp(
            graph, patch, [(0.31, "263414"), (0.46, "98a25a"), (0.57, "ffffff")]
        )
        finish = mix(finish, moss, "MULTIPLY", 0.81)
    rough = ramp(
        graph, damp, [(0.16, (0.17,) * 3), (0.34, (0.38,) * 3), (0.62, (0.81,) * 3)]
    )
    link(finish, bs, "Base Color")
    if "roughness" in maps:
        rough = mix(rough, triplanar("roughness"), "MIX", 0.43)
    link(rough, bs, "Roughness")
    grit = noise(pos, 54, 3)
    micro = node("Bump")
    micro.inputs["Distance"].default_value = 0.018 if soil else 0.008
    micro.inputs["Strength"].default_value = 0.42
    link(grit.outputs[0], micro, "Height")
    flake = node("Bump")
    flake.inputs["Strength"].default_value = 0.72
    flake.inputs["Distance"].default_value = 0.068 if soil else 0.108
    relief = mix(seam, pigment, "MULTIPLY", 1)
    if "height" in maps:
        relief = mix(relief, triplanar("height"), "MIX", 0.78)
    link(relief, flake, "Height")
    link(micro.outputs[0], flake, "Normal")
    link(flake.outputs[0], bs, "Normal")
    return rock


def fragment(name, material, rng, drip=False):
    """Irregular fracture planes or longitudinal flutes around a shared spine."""
    n = 19 if drip else 9
    vertices, faces = [], []
    deviation = [rng.uniform(0.72, 1.09) for _ in range(n)]
    rings = 14 if drip else 5
    for row in range(rings + 1):
        t = row / rings
        z = 1.15 * t if drip else 1.65 * t - 0.83
        radius = (
            (0.12 + 0.9 * (1 - t) ** 0.8) * (1 + 0.14 * sin(18 * t))
            if name == "Stalagmite"
            else 0.045 + (1 - t) ** 1.45
            if drip
            else (0.58, 0.92, 1, 0.88, 0.65, 0.26)[row]
        )
        for j in range(n):
            a = tau * j / n + 0.13 * t
            r = radius * deviation[j] * rng.uniform(0.93, 1.06)
            x, y = cos(a) * r, sin(a) * r
            h = z + (
                0.03 * sin(7 * a) * (1 - t)
                if drip
                else -0.17 * x + 0.09 * y + rng.uniform(-0.09, 0.09)
            )
            vertices.append((x + 0.14 * sin(t * 3), y + 0.05 * sin(t * 7), h))
            if row:
                k = (row - 1) * n + j
                v = (row - 1) * n + (j + 1) % n
                faces.append((k, v, v + n, k + n))
    for i, z in ((0, -0.08 if drip else -0.84), (rings, 1.18 if drip else 0.91)):
        k = len(vertices)
        vertices.append((0, 0, z))
        for j in range(n):
            tri = (i * n + j, i * n + (j + 1) % n, k)
            faces.append(tri if i else tri[::-1])
    rock = mesh(name, vertices, faces, material, smooth=True)
    # Per-face orthogonal projections for fractured, non-developable pieces.
    uv = rock.data.uv_layers.new(name="Planar cuts")
    for poly in rock.data.polygons:
        a, b = sorted(range(3), key=lambda i: abs(poly.normal[i]))[:2]
        for index in poly.loop_indices:
            p = vertices[rock.data.loops[index].vertex_index]
            uv.data[index].uv = (p[a], p[b])
    return rock


def deposits(vertices, sides, rng, rock, calcite, full, seed):
    library = {}

    def place(name, point, size, drip=False, down=False):
        idx = name, rng.randrange(7)
        if idx not in library:
            obj = fragment(name, calcite if drip else rock, rng, drip)
            library[idx] = obj.data
        else:
            obj = add(name, library[idx])
        obj.location = point
        obj.scale = size
        obj.rotation_euler.z = rng.uniform(0, tau)
        if down:
            obj.rotation_euler.x = tau / 2
        return obj

    for _ in range(22 if full else 12):
        row = rng.randrange(len(vertices) // sides)
        j = rng.randrange(-sides // 9, sides // 9)
        x, y, z = vertices[row * sides + j % sides]
        if 10 < x < 20 or x < 0.45:
            continue
        h = rng.uniform(0.29, 1.47)
        # Vary neighbouring length and thickness. Freeze their attachment to the roof.
        for k in range(rng.randrange(3, 10)):
            x, y, z = vertices[row * sides + (j + k // 3) % sides]
            w = rng.uniform(0.055, 0.27)
            place(
                "Stalactite",
                (x + rng.uniform(-0.096, 0.096), y, z + 0.061),
                (w, 0.81 * w, h * rng.uniform(0.38, 1)),
                True,
                True,
            )
    for cx in (6.3, 22.4):
        for _ in range(45 if full else 23):
            x, y = cx + rng.uniform(-2.75, 2.75), rng.uniform(2.48, 3.9)
            w = rng.uniform(0.12, 0.66)
            place("Weathered calcite", (x, y, 1.75), (w, w * 0.94, w * 0.51))
        for _ in range(16 if full else 6):
            x, y = cx + rng.uniform(-2.45, 2.45), rng.uniform(3.25, 3.9)
            w = rng.uniform(0.16, 0.42)
            place("Stalagmite", (x, y, 1.62), (w, w, rng.uniform(0.41, 1.18)), True)
    # Bed and cliff breakdown, outside the swimmer's route.
    for i in range(170 if full else 82):
        x, y, z = vertices[
            rng.randrange(len(vertices) // sides) * sides
            + rng.choice((-1, 1)) * rng.randint(sides // 6, sides // 3)
        ]
        if x < 11 or x > 20:
            w = rng.uniform(0.28, 1.1)
            o = place(
                "Bedding plane", (x, y * 1.031, z), (w * 1.21, w * 0.42, w * 0.81)
            )
            o.rotation_euler.z *= 0.064
            o.rotation_euler.x = 0.19 * sin(x * 0.86)
    for i in range(325 if full else 133):
        x = rng.uniform(-17, -0.17)
        y = rng.choice((-1, 1)) * rng.uniform(1.78, 6.4)
        r = min((abs(y) - 1.47) * 0.57, rng.uniform(0.31, 1.16) ** 3 * 0.38)
        place(
            "Talus", (x, y, entrance_grade(x, y, seed) - 0.023), (r, r * 0.87, r * 0.67)
        )
