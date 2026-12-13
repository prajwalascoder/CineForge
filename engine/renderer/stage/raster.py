"""Feed evaluated Blender geometry into the optional local CPU viewport."""

import ctypes as c
import struct
import zlib
from pathlib import Path

import bpy
import numpy as np


def save(path, pixels):
    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))

    h, w, _ = pixels.shape
    data = b"".join(b"\0" + row.tobytes() for row in pixels)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(data, 1))
        + chunk(b"IEND", b"")
    )


def material(m):
    fallback = (0.4, 0.4, 0.4, 0, 0.5, 0, 0)
    if not m or not m.use_nodes:
        return fallback
    bs = m.node_tree.nodes.get("Principled BSDF")
    if not bs:
        return fallback
    inputs = bs.inputs
    noise = m.node_tree.nodes.get("Noise Texture")
    grain = noise.inputs["Scale"].default_value if noise else 0
    return (
        *inputs["Base Color"].default_value[:3],
        inputs["Metallic"].default_value,
        inputs["Roughness"].default_value,
        inputs["Emission Strength"].default_value,
        grain if grain < 18 else 0,
    )


def fetch(items, key, count, dtype=np.float32):
    a = np.empty(len(items) * count, dtype)
    items.foreach_get(key, a)
    return a.reshape(-1, count)


def geometry(o, dg, mats):
    evaluated = o.evaluated_get(dg)
    data = evaluated.to_mesh()
    try:
        data.calc_loop_triangles()
        v = data.vertices
        vertices = np.concatenate([fetch(v, "co", 3), fetch(v, "normal", 3)], axis=1)
        tri = data.loop_triangles
        idx = fetch(tri, "vertices", 3, np.int32)
        lookup = np.array(
            [mats.get(slot.material, 0) for slot in o.material_slots] or [0], np.int32
        )
        mi = lookup[fetch(tri, "material_index", 1, np.int32).clip(0, len(lookup) - 1)]
        smooth = fetch(tri, "use_smooth", 1, np.bool_)
        faces = np.concatenate([idx, mi, smooth], axis=1)
        return vertices, faces
    finally:
        evaluated.to_mesh_clear()


def matrix(o):
    return np.asarray(o.matrix_world, dtype=np.float32)[:3].copy()


def array(a):
    return np.ascontiguousarray(a, dtype=np.float32)


def moving(o):
    while o:
        if o.animation_data:
            return True
        o = o.parent
    return False


class Viewport:
    def __init__(self, scene, film, size, aa=2, environment=None, time_of_day=None):
        self.scene = scene
        self.film = film
        self.size = size
        self.aa = aa
        self.lib = lib = c.CDLL(str(Path(__file__).resolve().with_name("raster.bin")))
        I, P, F = c.c_int, c.c_void_p, c.c_float
        lib.begin.argtypes = [I, I, P, I, P]
        lib.reset.argtypes = [I, I, P]
        lib.append.argtypes = [I, P, I, P, P]
        lib.render.argtypes = [I, I, I, P, F, F, F, F, F, P]
        self.dg = bpy.context.evaluated_depsgraph_get()
        self.mats = {m: i + 1 for i, m in enumerate(bpy.data.materials)}
        table = array([material(None)] + [material(m) for m in self.mats])
        self.spots = [
            o
            for o in scene.objects
            if o.type == "LIGHT"
            and o.data.type == "SPOT"
            and o.name.startswith("Survey searchlight")
        ]
        if self.spots:
            if not hasattr(lib, "set_spots"):
                raise ValueError(
                    "Rebuild the native renderer with python -m scripts.build_viewport"
                )
            lib.set_spots.argtypes = [I, P]
        lamps = []
        for o in scene.objects:
            if (
                o not in self.spots
                and o.type == "LIGHT"
                and o.data.type in ("AREA", "POINT", "SPOT")
            ):
                lamps.append(
                    (*o.matrix_world.translation, *o.data.color, o.data.energy * 0.016)
                )
        lights = array(lamps)
        rig = {"airfield": 1, "factory": 2}.get(film["rig"], 0)
        rig = {"space": 3, "underwater": 4}.get(environment, rig)
        if environment == "ocean" and film["rig"] == "sunset":
            rig = 5
        if environment in ("valley", "settlement") and time_of_day == "sunrise":
            rig = 6
        self.distance = (4, 66, 7, 15, 8, 21, 66)[rig]
        lib.begin(rig, len(table), table.ctypes.data, len(lamps), lights.ctypes.data)
        self.dynamic = []
        self.count = 0
        for o in scene.objects:
            if (
                o.type not in ("MESH", "FONT", "CURVE", "SURFACE")
                or o.hide_render
                or not o.visible_camera
            ):
                continue
            if any(mod.type == "ARMATURE" for mod in o.modifiers) or o.data.shape_keys:
                self.dynamic.append((o, None))
            elif moving(o):
                self.dynamic.append((o, geometry(o, self.dg, self.mats)))
            else:
                self.count = self.push(o, geometry(o, self.dg, self.mats))

    def push(self, o, mesh):
        v, f = mesh
        transform = matrix(o)
        return self.lib.append(
            len(v), v.ctypes.data, len(f), f.ctypes.data, transform.ctypes.data
        )

    def draw(self, path):
        scene = self.scene
        feet = array(
            [
                tuple(o.matrix_world @ b.head.lerp(b.tail, 0.35))
                for o in scene.objects
                if o.type == "ARMATURE"
                for b in o.pose.bones
                if b.name in ("Foot.L", "Foot.R")
            ]
        )
        if self.spots:
            beams = array(
                [
                    (
                        *o.matrix_world.translation,
                        *(-o.matrix_world.col[2].xyz.normalized()),
                        np.tan(o.data.spot_size / 2),
                    )
                    for o in self.spots
                ]
            )
            self.lib.set_spots(len(beams), beams.ctypes.data)
        self.lib.reset(self.count, len(feet), feet.ctypes.data)
        for o, data in self.dynamic:
            self.push(o, data or geometry(o, self.dg, self.mats))
        w, h = self.size
        cam = scene.camera
        camera = matrix(cam)
        image = np.empty((h, w, 3), dtype=np.uint8)
        self.lib.render(
            w,
            h,
            self.aa,
            camera.ctypes.data,
            cam.data.lens / cam.data.sensor_width * max(1, h / w),
            self.distance,
            self.film["haze"],
            scene.frame_current / scene.render.fps,
            0.71 * 2 ** self.film["exposure"],
            image.ctypes.data,
        )
        save(path, image)
