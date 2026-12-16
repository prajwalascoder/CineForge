"""Bounded, horizon-scale terrain detail for terrestrial vista tiles."""

from itertools import groupby

import bpy
from kit import ramp, texture_image


def daylight(tree):
    """Re-colour only the distant daylight sky seen directly by the camera."""
    bg = tree.nodes.get("Background")
    if (
        not bg
        or not bg.inputs[0].is_linked
        or any(n.type in ("TEX_ENVIRONMENT", "TEX_SKY") for n in tree.nodes)
    ):
        return
    original = bg.inputs[0].links[0].from_socket
    ray = tree.nodes.new("ShaderNodeTexCoord").outputs["Normal"]
    height = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(ray, height.inputs[0])
    z = tree.nodes.new("ShaderNodeMath")
    z.operation = "ABSOLUTE"
    tree.links.new(height.outputs["Z"], z.inputs[0])
    sky = ramp(
        tree,
        z.outputs[0],
        [
            (0, "ffecce"),
            (0.095, "fcdcb6"),
            (0.21, "a4c4d9"),
            (0.34, "5686b3"),
            (0.72, "2e5d9a"),
        ],
    )
    stretch = tree.nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (3, 3, 13)
    tree.links.new(ray, stretch.inputs[0])
    cloud = tree.nodes.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value = 2.9
    cloud.inputs["Detail"].default_value = 7
    cloud.inputs["Roughness"].default_value = 0.67
    tree.links.new(stretch.outputs[0], cloud.inputs[0])
    density = ramp(
        tree, cloud.outputs[0], [(0.42, "000000"), (0.54, "878787"), (0.68, "fafafa")]
    )
    layer = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(density, layer.inputs[0])
    tree.links.new(sky, layer.inputs[1])
    layer.inputs[2].default_value = (1.72, 1.46, 1.28, 1)
    visible = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(
        tree.nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"],
        visible.inputs[0],
    )
    tree.links.new(original, visible.inputs[1])
    tree.links.new(layer.outputs[0], visible.inputs[2])
    tree.links.new(visible.outputs[0], bg.inputs[0])


def escarpments(tree, maps, cliff, haze):
    """Separate vertical rock grain from the coarser, clumped canopy cover."""
    nodes = tree.nodes
    bs = nodes["Principled BSDF"]
    geom = nodes.new("ShaderNodeNewGeometry")
    point = geom.outputs["Position"]

    def mix(a, b, factor, mode="MIX"):
        m = nodes.new("ShaderNodeMixRGB")
        m.blend_type = mode
        if isinstance(factor, float):
            m.inputs[0].default_value = factor
        else:
            tree.links.new(factor, m.inputs[0])
        tree.links.new(a, m.inputs[1])
        tree.links.new(b, m.inputs[2])
        return m.outputs[0]

    def noise(scale):
        coord = nodes.new("ShaderNodeVectorMath")
        coord.operation = "MULTIPLY"
        coord.inputs[1].default_value = scale
        tree.links.new(point, coord.inputs[0])
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 1
        tex.inputs["Detail"].default_value = 5
        tex.inputs["Roughness"].default_value = 0.72
        tree.links.new(coord.outputs[0], tex.inputs[0])
        return tex.outputs[0]

    grain = noise((0.33, 0.32, 0.078))
    rock = ramp(tree, grain, [(0.36, "282927"), (0.5, "62594d"), (0.64, "b8ac94")])
    if maps.get("albedo"):
        scale = nodes.new("ShaderNodeVectorMath")
        scale.operation = "SCALE"
        scale.inputs["Scale"].default_value = 0.072
        tree.links.new(point, scale.inputs[0])
        tex = nodes.new("ShaderNodeTexImage")
        tex.projection = "BOX"
        tex.projection_blend = 0.32
        tex.image = texture_image(maps["albedo"])
        tree.links.new(scale.outputs[0], tex.inputs[0])
        rock = mix(rock, tex.outputs[0], 0.27)
    crown = noise((0.27, 0.27, 0.18))
    foliage = ramp(
        tree,
        crown,
        [(0.37, "0e251b"), (0.5, "294326"), (0.56, "546827"), (0.66, "90a24c")],
    )
    mass = ramp(tree, noise((0.046, 0.049, 0.08)), [(0.36, "314635"), (0.63, "fff7da")])
    foliage = mix(foliage, mass, 0.55, "MULTIPLY")
    tree.links.new(mix(foliage, rock, cliff), bs.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.66
    bump.inputs["Distance"].default_value = 1.48
    tree.links.new(mix(crown, grain, cliff), bump.inputs["Height"])
    tree.links.new(bump.outputs[0], bs.inputs["Normal"])
    altitude = nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(point, altitude.inputs[0])
    depth = nodes.new("ShaderNodeMapRange")
    depth.inputs[1].default_value = 6
    depth.inputs[2].default_value = 78
    tree.links.new(altitude.outputs["Z"], depth.inputs[0])
    colour = ramp(
        tree, depth.outputs[0], [(0, "ddbe92"), (0.44, "7992a1"), (1, "52789b")]
    )
    tree.links.new(colour, haze.inputs["Color"])


def uplift(full):
    """Use a common world-space field on adjacent tiles. Keep the valley fixed."""
    texture = bpy.data.textures.new("Ridge erosion", type="CLOUDS")
    texture.noise_scale = 3.1
    texture.noise_depth = 2
    texture.noise_basis = "IMPROVED_PERLIN"

    def relief(tile, points):
        if points[-1][0] <= 27:
            return
        if full:
            sub = tile.modifiers.new("Ridge samples", "SUBSURF")
            sub.subdivision_type = "SIMPLE"
            sub.levels = sub.render_levels = 1
        dis = tile.modifiers.new("Weathered bedrock", "DISPLACE")
        dis.direction = "Z"
        dis.texture = texture
        dis.texture_coords = "GLOBAL"
        dis.strength = 3.1
        if points[0][0] < 48:
            group = tile.vertex_groups.new(name="Beyond the passage")
            for x, row in groupby(enumerate(points), key=lambda pair: pair[1][0]):
                if x > 27:
                    group.add([idx for idx, _ in row], min(1, (x - 27) / 21), "REPLACE")
            dis.vertex_group = group.name

    return relief
