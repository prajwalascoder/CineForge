"""C15 approach. Near-field variant of the DXB aerial stage."""

from math import sin, cos, pi, radians
import bpy
from kit import add, mat, key, pivot, scene, ramp
import airport_site
from narrowbody import airframe


def math_node(t, op, x, y=None):
    node = t.nodes.new("ShaderNodeMath")
    node.operation = op
    for i, v in enumerate((x, y)):
        if isinstance(v, (float, int)):
            node.inputs[i].default_value = v
        elif v is not None:
            t.links.new(v, node.inputs[i])
    return node.outputs[0]


def frontage(m, j, high):
    """Window courses anchored in surveyed metres, with a solid perimeter between bays."""
    t = m.node_tree
    bs = t.nodes["Principled BSDF"]
    position = t.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sep = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(position, sep.inputs[0])

    def period(coord, step, start):
        frac = math_node(t, "FRACT", math_node(t, "DIVIDE", coord, step))
        return math_node(t, "GREATER_THAN", frac, start)

    floor = period(sep.outputs[2], 3.55 + 0.14 * (j % 3), 0.17 if high else 0.46)
    along = math_node(
        t, "ADD", sep.outputs[0], math_node(t, "MULTIPLY", sep.outputs[1], 0.82)
    )
    bay = period(along, 2.8 + 0.33 * (j % 4), 0.13 if high else 0.38)
    panes = t.nodes.new("ShaderNodeMixRGB")
    t.links.new(math_node(t, "MULTIPLY", floor, bay), panes.inputs[0])
    panes.inputs[1].default_value = bs.inputs[0].default_value
    panes.inputs[2].default_value = (
        0.075 + 0.015 * (j % 4),
        0.115 + 0.016 * (j % 3),
        0.145 + 0.02 * (j % 4),
        1,
    )
    t.links.new(panes.outputs[0], bs.inputs[0])


def camera():
    data = bpy.data.cameras.new("Apron glide • 43 mm")
    data.sensor_width = 36
    data.lens = 43
    data.clip_start = 1
    data.clip_end = 23800
    cam = add("01 • Concourse C and Downtown Dubai", data)
    scene.camera = cam
    bearing = radians(29)
    for frame in range(-1, 241):
        t = frame / 239
        u = t * t * (3 - 2 * t)
        distance = 685 - 178 * t
        cam.location = (
            16 + distance * sin(bearing),
            15 + distance * cos(bearing),
            75 - 15 * u,
        )
        cam.rotation_euler = (pi / 2 - radians(3.84 + 0.10 * u), 0, pi - bearing)
        key(cam, frame, "location", "rotation_euler")
    scene.frame_set(0)
    return cam


def sky(mist, comp, haze, layers, v2=False):
    mist.start = 310
    mist.depth = 25500
    # The world already illuminates the set from Nishita and the OMDB sun.
    # Keep the distant city blue-grey and retain the open sky above the horizon.
    haze.inputs[2].default_value = (0.72, 0.82, 0.94, 1)
    fall = comp.nodes.new("CompositorNodeValToRGB")
    cr = fall.color_ramp
    cr.elements[1].color = (0, 0, 0, 1)
    for x, v in [
        (0.07, 0.14),
        (0.46, 0.43),
        (0.82, 0.79),
        (0.965, 0.99),
        (0.985, 0.99),
    ]:
        cr.elements.new(x).color = (v, v, v, 1)
    if v2:
        # The mist pass clips to 1 on both sky and geometry beyond its range.
        # Keep the full camera frustum inside that range.
        mist.depth = 38000
        for e, x, v in zip(
            list(cr.elements)[1:-1],
            [0.048, 0.302, 0.424, 0.934],
            [0.096, 0.355, 0.97, 0.99],
        ):
            e.position = x
            e.color = (v, v, v, 1)
    comp.links.new(layers.outputs["Mist"], fall.inputs[0])
    comp.links.new(fall.outputs[0], haze.inputs[0])
    tree = scene.world.node_tree
    vec = tree.nodes.new("ShaderNodeTexCoord").outputs["Normal"]
    axes = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(vec, axes.inputs[0])
    z = math_node(tree, "MULTIPLY", axes.outputs[2], -1)
    sky = ramp(
        tree,
        z,
        [
            (0, (1.12, 1.17, 1.25)),
            (0.055, (0.35, 0.60, 1.02)),
            (0.167, (0.060, 0.19, 0.51)),
            (0.34, (0.07, 0.21, 0.49)),
        ],
    )
    # Project directional noise into a curved atmospheric layer. Elevation
    # compression avoids near-horizontal streaks at the vanishing point.
    plane = tree.nodes.new("ShaderNodeVectorMath")
    plane.operation = "SCALE"
    tree.links.new(vec, plane.inputs[0])
    tree.links.new(
        math_node(
            tree,
            "DIVIDE",
            1,
            math_node(tree, "ADD", 0.52, math_node(tree, "MAXIMUM", z, 0.015)),
        ),
        plane.inputs["Scale"],
    )
    texture = tree.nodes.new("ShaderNodeTexNoise")
    texture.inputs["Scale"].default_value = 6.5
    texture.inputs["Detail"].default_value = 6
    texture.inputs["Roughness"].default_value = 0.61
    tree.links.new(plane.outputs[0], texture.inputs[0])
    clouds = ramp(
        tree,
        texture.outputs[0],
        [(0.49, (0, 0, 0)), (0.575, (0.46, 0.46, 0.46)), (0.63, (1, 1, 1))],
    )
    density = ramp(
        tree, z, [(0.025, (0, 0, 0)), (0.092, (1, 1, 1)), (0.17, (0.42, 0.42, 0.42))]
    )
    mix = tree.nodes.new("ShaderNodeMixRGB")
    cover = math_node(tree, "MULTIPLY", clouds, density)
    tree.links.new(
        math_node(tree, "MULTIPLY", cover, 0.28) if v2 else cover, mix.inputs[0]
    )
    tree.links.new(sky, mix.inputs[1])
    mix.inputs[2].default_value = (2.1, 2.12, 2.18, 1)
    bg = tree.nodes.new("ShaderNodeBackground")
    tree.links.new(mix.outputs[0], bg.inputs[0])
    switch = tree.nodes.new("ShaderNodeMixShader")
    rays = tree.nodes.new("ShaderNodeLightPath")
    tree.links.new(rays.outputs["Is Camera Ray"], switch.inputs[0])
    tree.links.new(tree.nodes["Background"].outputs[0], switch.inputs[1])
    tree.links.new(bg.outputs[0], switch.inputs[2])
    tree.links.new(switch.outputs[0], tree.nodes["World Output"].inputs[0])


def build(site, airport, maps, revision=None):
    site["geometry"] = airport
    apron_finish(bool(revision))
    site["all_bays"] = True
    # The airframe origin is the nose. Each mapped stand anchors its own L1 door.
    neighbors = [
        *site["neighbors"],
        (-168.88, 15.23),
        (180.04, 29.78),
        (-259.82, 28.28),
    ]
    bridges = ["1270873083", "1270873086", "1270873080", "1270873088", "1270873078"]
    site["profile"]["features"]["adjacent_bridges"] = bridges
    site["door_targets"] = {
        way: (a + 1.829, b - 4.09 + 5.03, 4.13)
        for way, (a, b) in zip(bridges, neighbors, strict=True)
    }
    if revision:
        import dxb_v2

        dxb_v2.prepare(site, revision)
    airport_site.concourse(site)
    airport_site.surface(site, maps)
    # Lighter dry aggregate for the long, low-angle view, preserving the
    # CC0 slab texture, normal and roughness variation under the paint.
    for m in scene.objects["Expansion joints · apron"].data.materials:
        t = m.node_tree
        color = t.nodes["Principled BSDF"].inputs[0]
        mix = t.nodes.new("ShaderNodeMixRGB")
        mix.inputs[0].default_value = 0.38
        mix.inputs[2].default_value = (0.61, 0.58, 0.54, 1)
        t.links.new(color.links[0].from_socket, mix.inputs[1])
        t.links.new(mix.outputs[0], color)
    x, y = site["stand"]
    if revision:
        return dxb_v2.build(site, revision)
    airframe("FlyDubai • C15", (x, y - 4.09, 0), "")
    airport_site.jetway(site, (x + 1.829, y - 4.09 + 5.03, 4.13))
    airport_site.operations(site, 239)
    frame = airframe("FlyDubai • approach", (0, 0, 0), "")
    group = bpy.data.collections.new("FlyDubai • linked 737-8")
    for o in [frame, *frame.children_recursive]:
        group.objects.link(o)
        scene.collection.objects.unlink(o)
    for px, py in neighbors:
        inst = pivot("FlyDubai • apron", (px, py - 4.09, 0))
        inst.instance_type = "COLLECTION"
        inst.instance_collection = group
    taxi = pivot("FlyDubai • illustrative Z")
    taxi.instance_type = "COLLECTION"
    taxi.instance_collection = group
    taxi.rotation_euler.z = pi / 2 + 0.0038
    for i in (-1, 240):
        taxi.location = (58 + i * 7.2 / 24, 165.5 + 0.0038 * i * 7.2 / 24, -0.05)
        key(taxi, i, "location")
    for fc in taxi.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    scene["stands_occupied"] = (
        sum(o.name.startswith("Stand ") for o in scene.objects) + 1 + len(neighbors)
    )
    return camera()


def apron_finish(wide=False):
    from dxb_aerial import surface
    from airport_site import Panels

    b = Panels()
    base = surface("90826c", "cbbc9b", 0.054)
    t = base.node_tree
    color = t.nodes["Principled BSDF"].inputs[0]
    fine = t.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 0.8
    fine.inputs["Detail"].default_value = 5
    t.links.new(
        t.nodes.new("ShaderNodeNewGeometry").outputs["Position"], fine.inputs[0]
    )
    mix = t.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.77
    t.links.new(color.links[0].from_socket, mix.inputs[1])
    t.links.new(
        ramp(t, fine.outputs[0], [(0.25, "71675a"), (0.72, "fcefd5")]), mix.inputs[2]
    )
    t.links.new(mix.outputs[0], color)
    if wide:
        b.rect(base, 650, 535, -0.16, 4850, 1090)
    else:
        b.rect(base, 120, 250, -0.16, 1810, 560)
    b.rect(surface("988e81", "c0b8ab", 0.059), 0, 117, -0.135, 960, 54)
    edge = mat("ece2d1")
    tar = mat("43413e")
    for y in (105.8, 113.8):
        b.rect(edge, 0, y, 0.021, 820, 0.23)
    for x in range(-400, 400, 9):
        b.rect(edge, x, 110, 0.021, 4, 0.23)
    for x in range(-400, 400, 6):
        b.rect(tar, x, 125, -0.114, 0.07, 18)
    for y in (118, 124, 130):
        b.rect(tar, 0, y, -0.113, 800, 0.07)
    b.finish("Apron • shoulders and service lane")
