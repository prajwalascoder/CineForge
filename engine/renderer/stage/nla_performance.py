"""Blender NLA tracks for a retargeted performance and one upper-body lane."""

import bpy
from kit import key, scene
from mathutils import Vector
from motion_layers import schedule
from retarget import bake, humanoid


class Take:
    def __init__(self, window):
        self.window = window
        self.travel = []
        self.action = None

    def step(self, frame):
        i = frame - self.window.first
        return self.travel[i] - self.travel[i - 1]


def trajectory(takes, length):
    """Crossfade local displacement increments, preserving distance at clip joins."""
    full = [t for t in takes if not t.window.upper]
    offset = Vector((0, 0, 0))
    yield offset.copy()
    index = 0
    for f in range(1, length):
        if index + 1 < len(full) and f > full[index + 1].window.first:
            index += 1
        current = full[index]
        step = current.step(f)
        fade = current.window.fade
        elapsed = f - current.window.first
        if fade and elapsed <= fade:
            step = full[index - 1].step(f).lerp(step, (elapsed - 0.5) / fade)
        offset += step
        yield offset.copy()


def sequence(rig, root, clip, length, settings, clips):
    """Bake each source in isolation, then mix only target pose channels in NLA."""
    fps = scene.render.fps / scene.render.fps_base
    layers = settings["layers"]
    windows = schedule(layers, length, fps)
    category = settings.get("category", "performance")
    if any(layer["clip_id"] not in clips for layer in layers):
        raise ValueError("Missing a verified motion layer.")
    takes = []
    animation = rig.animation_data_create()
    if animation.action or animation.nla_tracks:
        raise ValueError("Retarget the layers on a clean, baked FK export.")
    for w in windows:
        base = w.index == -1
        cue = settings if base else layers[w.index]
        source = clip if base else clips[cue["clip_id"]]
        take = Take(w)
        bake(rig, root, source, w.count, {**cue, "category": category}, capture=take)
        if base:
            metadata = {
                k: rig[k] for k in ("motion_source", "motion_scale", "motion_joints")
            }
        take.action = animation.action
        if not take.action:
            raise ValueError("No compatible animated pose channels for this layer.")
        lane = "Upper" if w.upper else "Body"
        take.action.name = f"{lane} {w.index + 1} · {rig['motion_source']}"
        animation.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis.identity()
        takes.append(take)
    # Let authored actor placement and heading coexist with accumulated travel.
    locations = []
    for f, displacement in enumerate(trajectory(takes, length)):
        scene.frame_set(f)
        locations.append(
            root.location
            + (root.rotation_euler.to_matrix() @ displacement) * root.scale.x
        )
    for f, location in enumerate(locations):
        root.location = location
        key(root, f, "location")
    animation.use_nla = True
    for take in takes:
        track = animation.nla_tracks.new()
        track.name = take.action.name
        w = take.window
        strip = track.strips.new(take.action.name, w.first, take.action)
        strip.extrapolation = "NOTHING"
        strip.blend_type = "REPLACE"
        strip.use_auto_blend = False
        strip.blend_in = w.fade
        if w.upper:
            strip.blend_out = w.fade
    for k, v in metadata.items():
        rig[k] = v
    rig["motion_strips"] = len(takes)
    rig["motion_upper_strips"] = sum(t.window.upper for t in takes)
    scene.frame_set(0)
    bpy.context.view_layer.update()
    if category == "locomotion":
        from contact_lock import plant

        roles = humanoid(rig, basis=root.matrix_world.inverted() @ rig.matrix_world)
        plant(rig, root, roles, length, fps)
