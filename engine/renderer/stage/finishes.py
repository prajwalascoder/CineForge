"""Shared airside finishes. Distances in metres, roughness maps in linear space."""

from functools import lru_cache

from kit import mat, rgb, texture_image

# base sRGB, metallic fraction, roughness, clearcoat, transmission, bump height
SURFACES = {
    "enamel": ("f3f4f1", 0.025, 0.244, 0.42, 0, 0.000027),
    "cabin glass": ("21354b", 0.1, 0.112, 0.27, 0.24, 0),
    "alloy": ("b5b6b4", 0.85, 0.292, 0.05, 0, 0.00008),
    "tyre": ("242323", 0, 0.74, 0, 0, 0.00058),
    "gasket": ("24282b", 0, 0.57, 0, 0, 0),
    "curtain": ("174456", 0.29, 0.151, 0.43, 0.37, 0),
    "paving": ("a39888", 0, 0.74, 0, 0, 0.0014),
    "bitumen": ("484746", 0, 0.81, 0, 0, 0.0018),
    "zinc": ("919698", 0.78, 0.401, 0, 0, 0.00028),
    "powder": ("c1c4bf", 0.21, 0.405, 0.14, 0, 0.00009),
    "fleet": ("f1f0e9", 0.09, 0.32, 0.21, 0, 0.00005),
    "vinyl": ("303538", 0, 0.48, 0, 0, 0.00011),
    "canvas": ("36424c", 0, 0.77, 0, 0, 0.00037),
    "retroreflective": ("e1e5cc", 0.18, 0.27, 0.22, 0, 0.00015),
}


@lru_cache(None)
def finish(role, tint=None):
    base, metal, rough, coat, trans, depth = SURFACES[role]
    m = mat(tint or base, metal, rough).copy()
    m.name = role + " · " + (tint or base)
    tree = m.node_tree
    b = tree.nodes["Principled BSDF"].inputs
    b["Coat Weight"].default_value = coat
    b["Coat Roughness"].default_value = 0.176
    b["Emission Strength"].default_value = 0
    b["Transmission Weight"].default_value = trans
    if role == "alloy":
        b["Anisotropic"].default_value = 0.32
    if depth:
        variation(m, depth, rough, 1.85 if role in ("bitumen", "paving") else 49.0)
    return m


def variation(material, depth, roughness, frequency):
    tree = material.node_tree
    make = tree.nodes.new
    link = tree.links.new
    b = tree.nodes["Principled BSDF"].inputs
    coord = make("ShaderNodeTexCoord")
    noise = make("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = frequency
    noise.inputs["Detail"].default_value = 2
    link(coord.outputs["Object"], noise.inputs[0])
    strength = make("ShaderNodeMapRange")
    strength.inputs["To Min"].default_value = roughness - 0.094
    strength.inputs["To Max"].default_value = roughness + 0.094
    link(noise.outputs[0], strength.inputs[0])
    link(strength.outputs[0], b["Roughness"])
    bump = make("ShaderNodeBump")
    bump.inputs["Distance"].default_value = depth
    bump.inputs["Strength"].default_value = 0.27
    link(noise.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], b["Normal"])


def slab(material, height):
    """Weather the slab perimeter from its own corner coordinates, independent of texture rotation."""
    tree = material.node_tree
    make = tree.nodes.new
    link = tree.links.new
    bs = tree.nodes["Principled BSDF"].inputs

    def op(kind, a, b=0):
        n = make("ShaderNodeMath")
        n.operation = kind
        for socket, source in zip(n.inputs, (a, b)):
            if isinstance(source, (float, int)):
                socket.default_value = source
            else:
                link(source, socket)
        return n.outputs[0]

    split = make("ShaderNodeSeparateXYZ")
    uv = make("ShaderNodeUVMap")
    uv.uv_map = "Slab"
    link(uv.outputs[0], split.inputs[0])
    x, y = split.outputs[:2]
    edge = op("MINIMUM", op("MINIMUM", x, y), op("SUBTRACT", 1, op("MAXIMUM", x, y)))
    rim = op("EXPONENT", op("MULTIPLY", edge, -48))
    noise = make("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.39
    noise.inputs["Detail"].default_value = 5
    link(make("ShaderNodeTexCoord").outputs["Object"], noise.inputs[0])
    mask = op("ADD", op("MULTIPLY", rim, 0.46), op("MULTIPLY", noise.outputs[0], 0.59))
    tint = make("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[2].default_value = rgb("594b3a")
    link(mask, tint.inputs[0])
    link(bs["Base Color"].links[0].from_socket, tint.inputs[1])
    link(tint.outputs[0], bs["Base Color"])
    if height:
        img = make("ShaderNodeTexImage")
        img.image = texture_image(height, True)
        bump = make("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.0022
        bump.inputs["Strength"].default_value = 0.24
        link(img.outputs[0], bump.inputs["Height"])
        link(bs["Normal"].links[0].from_socket, bump.inputs["Normal"])
        link(bump.outputs[0], bs["Normal"])
