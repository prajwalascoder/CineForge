"""Shared Blender geometry, optics and material vocabulary. Local +X is forward."""

from functools import lru_cache
from math import cos, pi, sin

import bmesh
import bpy
from mathutils import Vector

scene = bpy.context.scene
zero = (0, 0, 0)
tau = 2 * pi


def rgb(s):
    return tuple(
        (int(s.lstrip("#")[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)
    ) + (1,)


def sat(a):
    return min(1, max(0, a))


def smooth(a):
    u = sat(a)
    return u * u * (3 - 2 * u)


def mix(a, b, u):
    return a + (b - a) * u


def add(name, data, p=zero, parent=None, rot=zero):
    o = bpy.data.objects.new(name, data)
    scene.collection.objects.link(o)
    o.parent = parent
    o.location = p
    o.rotation_euler = rot
    return o


def pivot(name, p=zero, parent=None, *, rot=zero):
    o = add(name, None, p, parent, rot)
    o.empty_display_size = 0.12
    return o


def key(o, f, *attrs):
    for a in attrs:
        o.keyframe_insert(data_path=a, frame=f)


def ramp(tree, source, stops):
    cr = tree.nodes.new("ShaderNodeValToRGB")
    r = cr.color_ramp
    r.elements.remove(r.elements[1])
    for i, (x, c) in enumerate(stops):
        e = r.elements.new(x) if i else r.elements[0]
        e.position = x
        e.color = rgb(c) if isinstance(c, str) else (*c, 1)
    tree.links.new(source, cr.inputs[0])
    return cr.outputs[0]


def channels(tree, out, axis="Z"):
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(out, sep.inputs[0])
    mr = tree.nodes.new("ShaderNodeMapRange")
    tree.links.new(sep.outputs[axis], mr.inputs[0])
    mr.inputs[1].default_value = -1
    return mr.outputs[0]


@lru_cache(None)
def texture_image(filename, data=False):
    # Colour space belongs to the image datablock, not the texture node.
    image = bpy.data.images.load(filename, check_existing=False)
    image.colorspace_settings.name = "Non-Color" if data else "sRGB"
    if not image.packed_file:
        image.pack()
    return image


@lru_cache(None)
def mat(
    color,
    metal=0,
    rough=0.48,
    grain=0,
    glow=0,
    alpha=1,
    texture=None,
    normal=None,
    tiles=1,
):
    m = bpy.data.materials.new(str(color))
    m.use_nodes = True
    t = m.node_tree
    bs = t.nodes["Principled BSDF"]
    b = bs.inputs
    m.diffuse_color = rgb(color)
    b["Base Color"].default_value = rgb(color)
    b["Metallic"].default_value = metal
    b["Roughness"].default_value = rough
    b["Alpha"].default_value = alpha
    b["Emission Color"].default_value = rgb(color)
    b["Emission Strength"].default_value = glow or 0.13
    m.cycles.emission_sampling = "NONE"
    if grain or texture or normal:
        co = t.nodes.new("ShaderNodeTexCoord")
        v = t.nodes.new("ShaderNodeVectorMath")
        v.operation = "MULTIPLY"
        t.links.new(co.outputs["UV" if texture or normal else "Object"], v.inputs[0])
        v.inputs[1].default_value = (tiles, tiles * (12 if grain == -1 else 1), tiles)
        if grain:
            noise = t.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = abs(grain)
            noise.inputs["Detail"].default_value = 2.3
            t.links.new(v.outputs[0], noise.inputs[0])
            a, b1, c = rgb(color)[:3]
            out = ramp(
                t,
                noise.outputs[0],
                [
                    (0.18, (a * 0.46, b1 * 0.46, c * 0.46)),
                    (0.84, (a * 1.38, b1 * 1.38, c * 1.38)),
                ],
            )
            t.links.new(out, b["Base Color"])
            bump = t.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.22
            bump.inputs["Distance"].default_value = 0.07 / max(1, abs(grain))
            t.links.new(noise.outputs[0], bump.inputs["Height"])
            t.links.new(bump.outputs[0], b["Normal"])
        for filename, is_normal in ((texture, False), (normal, True)):
            if not filename:
                continue
            img = t.nodes.new("ShaderNodeTexImage")
            img.image = texture_image(filename, is_normal)
            t.links.new(v.outputs[0], img.inputs[0])
            if is_normal:
                mapping = t.nodes.new("ShaderNodeNormalMap")
                t.links.new(img.outputs[0], mapping.inputs["Color"])
                t.links.new(mapping.outputs[0], b["Normal"])
            else:
                t.links.new(img.outputs[0], b["Base Color"])
    return m


def shader(c):
    return mat(c) if isinstance(c, str) else c


def mesh(name, verts, faces, c, p=zero, parent=None, smooth=False, rot=zero, bevel=0):
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.update()
    if c:
        d.materials.append(shader(c))
    o = add(name, d, p, parent, rot)
    if smooth:
        for f in d.polygons:
            f.use_smooth = True
    if bevel:
        rounding(o, bevel)
    return o


def rounding(o, r):
    mod = o.modifiers.new("Fillet", "BEVEL")
    mod.width = r
    mod.segments = 3
    mod.harden_normals = True
    o.modifiers.new("Machined normals", "WEIGHTED_NORMAL")


def clone(o, p, parent, rot=zero):
    new = o.copy()
    scene.collection.objects.link(new)
    new.parent = parent
    new.location = p
    new.rotation_euler = rot
    return new


@lru_cache(None)
def shape(kind, size, c, n):
    d = bpy.data.meshes.new(kind)
    bm = bmesh.new()
    if kind == "Box":
        bmesh.ops.create_cube(bm, size=1, calc_uvs=True)
    elif kind == "Spindle":
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=n, radius1=1, radius2=1, depth=1, calc_uvs=True
        )
    else:
        bmesh.ops.create_uvsphere(
            bm, u_segments=n, v_segments=n // 2, radius=1, calc_uvs=True
        )
    bmesh.ops.scale(bm, vec=size, verts=bm.verts[:])
    bm.to_mesh(d)
    bm.free()
    if kind != "Box":
        for poly in d.polygons:
            poly.use_smooth = len(poly.vertices) <= 4
    d.materials.append(shader(c))
    return d


def box(name, p, size, c, parent=None, r=0, rot=zero):
    o = add(name, shape("Box", tuple(size), c, 0), p, parent, rot)
    if r:
        rounding(o, r)
    return o


def cyl(name, p, r, h, c, parent=None, rot=zero, n=40, edge=0):
    o = add(name, shape("Spindle", (r, r, h), c, n), p, parent, rot)
    if edge:
        rounding(o, edge)
    return o


def ball(name, p, size, c, parent=None, rot=zero, n=24):
    return add(name, shape("Oval", tuple(size), c, n), p, parent, rot)


def beam(name, start, end, r, c, parent=None, n=16):
    a, b = Vector(start), Vector(end)
    return cyl(
        name,
        (a + b) / 2,
        r,
        (a - b).length,
        c,
        parent,
        (b - a).to_track_quat("Z", "Y").to_euler(),
        n,
    )


def line(name, points, rad, c, parent=None, cyclic=False):
    d = bpy.data.curves.new(name, "CURVE")
    d.dimensions = "3D"
    d.bevel_depth = rad
    d.bevel_resolution = 1
    sp = d.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for pt, v in zip(sp.points, points):
        pt.co = (*v, 1)
    sp.use_cyclic_u = cyclic
    d.materials.append(shader(c))
    return add(name, d, parent=parent)


def loft(name, rings, c, parent=None, n=32, axis="Z", closed=False):
    # Each station is (axial position, horizontal radius, vertical radius, [dx,dy]).
    vs = []
    faces = []
    for station in rings:
        pos, w, h, *center = station
        dx, dy = center or (0, 0)
        for j in range(n):
            a = j * tau / n
            x, y = dx + w * cos(a), dy + h * sin(a)
            vs.append((x, y, pos) if axis == "Z" else (pos, x, y))
    for i in range(len(rings) if closed else len(rings) - 1):
        for j in range(n):
            a = i * n + j
            b = i * n + (j + 1) % n
            faces.append((a, b, (b + n) % len(vs), (a + n) % len(vs)))
    if not closed:
        faces.extend([tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))])
    return mesh(name, vs, faces, c, parent=parent, smooth=True)


def lathe(name, profile, c, parent=None, n=72):
    return loft(name, [(x, r, r) for x, r in profile], c, parent, n, "X", True)


def ring(name, x, r, w, h, c, parent=None, n=72):
    a = min(w, h) * 0.19
    return lathe(
        name,
        [
            (x - w / 2, r - a),
            (x - w / 2 + a, r),
            (x + w / 2 - a, r),
            (x + w / 2, r - a),
            (x + w / 2, r - h),
            (x - w / 2, r - h),
        ],
        c,
        parent,
        n,
    )


def aim(o, at):
    o.rotation_euler = (Vector(at) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(name, kind, p, color, energy, size, at=zero):
    data = bpy.data.lights.new(name, kind)
    data.color = rgb(color)[:3]
    data.energy = energy
    if kind == "AREA":
        data.shape = "DISK"
        data.size = size
    elif kind == "SUN":
        data.angle = size
    else:
        data.shadow_soft_size = size
    o = add(name, data, p)
    aim(o, at)
    return o


def inscription(name, body, p, rot, sz, c, parent=None):
    d = bpy.data.curves.new(name, "FONT")
    d.body = body
    d.align_x = "CENTER"
    d.align_y = "CENTER"
    d.size = sz
    d.space_character = 1.13
    d.extrude = sz * 0.004
    d.materials.append(shader(c))
    return add(name, d, p, parent, rot)


steel = mat("91a6b9", 0.84, 0.24)
silver = mat("d7e4ec", 0.75, 0.24)
navy = mat("193043", 0.47, 0.27)
copper = mat("df7731", 0.65, 0.26)
dark = mat("101b25", 0.53, 0.33)
rubber = mat("121722", 0, 0.75)
glass = mat("103444", 0.6, 0.1)
ivory = mat("dadcd6", 0.18, 0.32)
teal = mat("136c77", 0.37, 0.35)
cyan = mat("54ddff", 0.1, 0.25, 0, 3)
amber = mat("ff9d43", 0, 0.36, 0, 3)
across = (0, pi / 2, 0)


def preview_surface(m, studio=False):
    """Low-variance approximation of strip lights, plus ray-traced key shadows.
    Keep the Principled network intact for switching back to full path tracing."""
    t = m.node_tree
    nodes = t.nodes
    bs = nodes.get("Principled BSDF")
    if (
        not bs
        or bs.inputs["Emission Strength"].default_value > 0.2
        or bs.inputs["Alpha"].default_value < 1
    ):
        return
    b = bs.inputs
    color = b["Base Color"].default_value[:3]
    metal = b["Metallic"].default_value
    rough = b["Roughness"].default_value
    co = nodes.new("ShaderNodeTexCoord")

    def direction(socket, v):
        dot = nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        t.links.new(co.outputs[socket], dot.inputs[0])
        dot.inputs[1].default_value = v
        mr = nodes.new("ShaderNodeMapRange")
        mr.inputs[1].default_value = -1
        t.links.new(dot.outputs["Value"], mr.inputs[0])
        return mr.outputs[0]

    def multiply(source, constant, op="MULTIPLY"):
        node = nodes.new("ShaderNodeVectorMath")
        node.operation = op
        t.links.new(source, node.inputs[0])
        if isinstance(constant, tuple):
            node.inputs[1].default_value = constant
        else:
            t.links.new(constant, node.inputs[1])
        return node.outputs[0]

    spec = ramp(
        t,
        direction("Reflection", (0.23, -0.42, 0.876)),
        [
            (0, (0.13, 0.22, 0.32)),
            (0.09, (0.16, 0.23, 0.29)),
            (0.16, (1.22, 0.73, 0.4)),
            (0.2, (0.16, 0.26, 0.38)),
            (0.33, (0.05, 0.095, 0.14)),
            (0.44, (0.08, 0.16, 0.23)),
            (0.49, (1.6, 2.1, 2.9)),
            (0.51, (1.7, 2.2, 2.9)),
            (0.59, (0.1, 0.15, 0.21)),
            (0.75, (0.15, 0.23, 0.39)),
            (0.89, (2.2, 2.5, 2.8)),
            (1, (0.43, 0.61, 0.88)),
        ],
    )
    tint = tuple(
        (a * metal + 0.16 * (1 - rough) ** 3) * (1.22 if studio else 1.08)
        for a in color
    )
    base = ramp(
        t,
        direction("Normal", (-0.38, -0.25, 0.89)),
        [
            (0, (0.064, 0.082, 0.135)),
            (0.43, (0.21, 0.29, 0.38)),
            (1, (0.61, 0.69, 0.8)),
        ],
    )
    reflection = multiply(spec, tint)
    base_color = (
        b["Base Color"].links[0].from_socket
        if b["Base Color"].is_linked
        else tuple(color)
    )
    ambient = multiply(multiply(base, base_color), (0.68, 0.68, 0.68))
    out = multiply(ambient, reflection, "ADD")
    em = nodes.new("ShaderNodeEmission")
    t.links.new(out, em.inputs[0])
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    if b["Base Color"].is_linked:
        t.links.new(base_color, diffuse.inputs[0])
    else:
        diffuse.inputs[0].default_value = (*color, 1)
    comb = nodes.new("ShaderNodeAddShader")
    t.links.new(em.outputs[0], comb.inputs[0])
    t.links.new(diffuse.outputs[0], comb.inputs[1])
    t.links.new(comb.outputs[0], nodes["Material Output"].inputs[0])
