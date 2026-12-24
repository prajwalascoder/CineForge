"""Shot 01. Aerial distance geometry, from the projected CineForge DXB survey."""

import gzip
import json
import random
from itertools import pairwise
from math import atan2, cos, dist, hypot, pi, sin

import bpy
from mathutils import Vector
from kit import steel
from mathutils.geometry import tessellate_polygon
from kit import add, aim, cyl, key, mat, ramp, scene
from airport_site import Panels, daylight


def surface(a, b, frequency, rough=0.76):
    m = mat(a, rough=rough)
    t = m.node_tree
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = frequency
    n.inputs["Detail"].default_value = 4
    t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Position"], n.inputs[0])
    t.links.new(
        ramp(t, n.outputs[0], [(0.24, a), (0.76, b)]),
        t.nodes["Principled BSDF"].inputs[0],
    )
    return m


def cap(batch, m, p, z):
    if len(p) < 3:
        return
    if len(p) <= 4:
        batch.face(m, *[(x, y, z) for x, y in p])
        return
    for a, b, c in tessellate_polygon([[Vector(x) for x in p]]):
        batch.face(m, (*p[a], z), (*p[b], z), (*p[c], z))


def extrude(batch, points, z, wall, top=None, base=-0.5):
    p = points[:-1] if points[0] == points[-1] else points
    if len(p) < 3:
        return
    if wall:
        for a, b in pairwise(p + [p[0]]):
            batch.face(wall, (*a, base), (*b, base), (*b, z), (*a, z))
    cap(batch, top or wall, p, z)


def block(b, m, x, y, z, w, h, d, roof=None):
    extrude(
        b,
        [
            (x - w / 2, y - h / 2),
            (x + w / 2, y - h / 2),
            (x + w / 2, y + h / 2),
            (x - w / 2, y + h / 2),
        ],
        z + d,
        m,
        roof,
        z,
    )


def roads_skyline(data, close=False, v2=False):
    rng = random.Random(611)
    b = Panels()
    b.rect(surface("917e6c", "d9bb92", 0.003), 0, 0, -1, 65000, 65000)
    street = surface("4a4843", "837973", 0.021)
    shoulder = mat("ad9e89")
    marking = mat("bbb5a4")
    fields = {
        "water": (mat("245863", 0.18, 0.26), -0.67),
        "park": (surface("374028", "878953", 0.024), -0.59),
        "parking": (mat("887e71"), -0.49),
        "district": (surface("907963", "cdb79d", 0.013), -0.81),
        "commercial": (mat("a89785"), -0.76),
        "industrial": (mat("ae9e87"), -0.74),
    }
    walls = [mat(c) for c in "ecd4b2 aa927d b4a490 deccbb 918579 c5b196 9b9b94".split()]
    roofs = [mat(c) for c in "c8bbab aea193 d0bfa7 d7cfc1 a88d74 868281 c3b39e".split()]
    facades = [mat(c, 0.28, 0.32) for c in "456070 72838b 9b998b 6b7372".split()]
    if close:
        import dxb_approach

        for j, m in enumerate(walls + facades):
            dxb_approach.frontage(m, j, j >= len(walls))
    if v2:
        import dxb_v2

        utility = mat("aaaca8", 0.14, 0.62)
        greens = [mat(i) for i in ("485b2a", "79773f", "536736")]
    tree = mat("475432")
    routes = []
    for index, (i, k, v, p) in enumerate(data):
        if index and index % 12000 == 0:
            b.finish("Dubai • district")
            b = Panels()
        x, y = p[0]
        near = hypot(x - 4100, y - 4300) < 6200
        if k in fields:
            m, z = fields[k]
            extrude(b, p, z, None, m)
            if near and k == "park":
                for tx, ty in p[::3]:
                    b.face(tree, (tx - 4, ty, 0), (tx, ty + 3, 2), (tx, ty, 7))
                    b.face(tree, (tx, ty, 7), (tx, ty + 3, 2), (tx + 4, ty, 0))
        elif k == "road":
            for a, c in pairwise(p):
                if v >= 9:
                    b.strip(shoulder, a, c, v + 4, -0.4)
                b.strip(street, a, c, v, -0.32 + v * 0.002)
                if v2 and v >= 10:
                    dxb_v2.median_palms(b, a, c, greens, i)
                if v >= 10:
                    b.strip(marking, a, c, 0.42, -0.21)
                    if near and dist(a, c) > 227:
                        routes.append((a, c))
        elif k == "building":
            h = v or (
                rng.choice([4, 6.5, 8, 10, 13, 16, 21, 24])
                if near
                else rng.choice([6, 9, 12, 19, 26])
            )
            if i in (98425235, 117084859, 249217154):
                h = 26
            if v2 and i == 446646206:
                import dxb_v2

                dxb_v2.burj(b, p, facades)
                continue
            if i == 446646206:
                # Mapped Burj footprint. Setback massing and needle are approximate.
                cx, cy = -3601, -9468
                for j in range(12):
                    pp = [
                        (
                            cx + (a - cx) * (1 - 0.074 * j),
                            cy + (d - cy) * (1 - 0.074 * j),
                        )
                        for a, d in p
                    ]
                    extrude(b, pp, (j + 1) * 51, facades[1], roofs[1], j * 51)
                cyl("Spire", (cx, cy, 717), 3, 222, facades[1], n=8)
                continue
            roof = rng.choice(roofs)
            wall = rng.choice(facades if h > 32 else walls)
            if v2 and -600 < x < 1300 and -150 < y < 700 and v is None:
                # Small unsurveyed airside enclosures must never inherit a
                # residential façade, balconies or guessed high-rise heights.
                dxb_v2.service_building(b, p, utility, roof)
                continue
            extrude(b, p, h, wall, roof)
            if near and len(p) <= 12:
                a, c = max(pairwise(p), key=lambda ac: dist(*ac))
                if dist(a, c) > 24:
                    cx = sum(q[0] for q in p[:-1]) / (len(p) - 1)
                    cy = sum(q[1] for q in p[:-1]) / (len(p) - 1)
                    block(b, walls[2], cx, cy, h, 6, 4, 2.1, roofs[3])
            if v2 and h > 22 and len(p) < 20 and hypot(x, y) < 2900:
                import dxb_v2

                dxb_v2.balconies(b, p, h, roof)
            if close and h > 60:
                # A setback for mechanical plant at the roof, inside its footprint.
                cx = sum(a for a, d in p[:-1]) / (len(p) - 1)
                cy = sum(d for a, d in p[:-1]) / (len(p) - 1)
                ratio = 0.54 + 0.08 * (i % 4)
                top = [(cx + ratio * (a - cx), cy + ratio * (d - cy)) for a, d in p]
                extrude(b, top, h + 3 + (i % 4), wall, roof, h)
            if h > 55 and not close:
                for a, c in pairwise(p):
                    for j in range(8, int(h), 13):
                        b.face(roof, (*a, j), (*c, j), (*c, j + 1.8), (*a, j + 1.8))
    b.finish("Dubai • district")
    return routes


def runway(b, start, end, asphalt, paint):
    x, y = start
    u, v = end

    def point(t, offset):
        return (t, y + (v - y) * (t - x) / (u - x) + offset)

    def stripe(m, a, c, w, dy=0, z=0.28):
        b.strip(m, point(a, dy), point(c, dy), w, z)

    stripe(surface("282828", "484747", 0.014), x, u, 60, 0, 0.16)
    for side in [-1, 1]:
        stripe(paint, x, u, 1.5, side * 29)
    for a in range(int(x) + 120, int(u) - 120, 60):
        stripe(paint, a, a + 29, 1.6)
    skid = surface("272623", "58544c", 0.032)
    for t, d in [(x, 1), (u, -1)]:
        for s in [-1, 1]:
            for j in range(8):
                stripe(paint, t + d * 9, t + d * 46, 1.9, s * (2 + j * 3.55))
            for j in [140, 290, 450, 600, 750, 900]:
                stripe(paint, t + d * j, t + d * (j + 37), 7 if j == 290 else 4, s * 12)
            stripe(skid, t + d * 190, t + d * 880, 5.5, s * 4.7, 0.21)


def concourse(b, name, p, glass, alloy, white):
    xs, ys = zip(*p)
    a, c = min(xs), max(xs)
    y = (min(ys) + max(ys)) / 2
    w = {"A": 50, "B": 46, "C": 31}[name]
    extrude(b, p, 13, glass, alloy)
    panels = [white, alloy, mat("c2cccb", 0.42, 0.29), mat("aab7ba", 0.5, 0.32)]
    count = round((c - a) / 14)

    def section(i, j):
        u = i / count
        r = 0.77 + 0.23 * min(1, u * 9, (1 - u) * 9)
        return (
            a + (c - a) * u,
            y + w * r * sin(j * pi / 16),
            13 + (13 if name == "C" else 21) * r * cos(j * pi / 16),
        )

    for i in range(count):
        for j in range(-8, 8):
            m = (
                glass
                if (i % 9 == 4 or abs(j + 0.5) == 4.5)
                else panels[(i // 4 + j // 6) % 4]
            )
            b.face(
                m,
                section(i, j),
                section(i + 1, j),
                section(i + 1, j + 1),
                section(i, j + 1),
            )
    for i in (0, count):
        b.face(alloy, *[section(i, j) for j in range(-8, 9)])


def airfield(airport, tower, paved=None, v2=False):
    b = Panels()
    white = mat("e6e1d4")
    alloy = mat("b2bec1", 0.38, 0.35)
    glass = mat("375669", 0.4, 0.28)
    concrete = surface("978f84", "d3d1c6", 0.019)
    asphalt = surface("434440", "797871", 0.024)
    shoulder = surface("6a645b", "938374", 0.017)
    yellow = mat("ebbe5a")
    if v2:
        import dxb_v2

        dxb_v2.worn(concrete, "apron")
        dxb_v2.worn(asphalt, "road")
    stands = []
    sockets = []
    runways = {}
    routes = []
    if paved:
        import dxb_approach

        dxb_approach.frontage(glass, 3, True)
        for k, m, z in [
            ("apron", concrete, -0.11),
            ("taxi", asphalt, -0.05),
            ("shoulder", shoulder, -0.14),
            ("paint", yellow, -0.026),
        ]:
            for tri in paved[k]:
                b.face(m, *[(*pt, z) for pt in tri])
    for k, g in airport.items():
        p = g["points"]
        kind = g["kind"]
        if paved and (kind in ("apron", "taxiway") or g.get("name") == "Concourse C"):
            continue
        if kind == "apron":
            extrude(b, p, -0.1, None, concrete)
        elif kind == "runway":
            runways.setdefault(g["ref"], []).extend(p)
        elif kind == "taxiway":
            if p[0] == p[-1]:
                extrude(b, p, 0.01, None, asphalt)
            else:
                for a, c in pairwise(p):
                    b.strip(shoulder, a, c, 43, -0.12)
                    b.strip(asphalt, a, c, g.get("width") or 26, 0.03)
                    b.strip(yellow, a, c, 0.56, 0.085)
        elif kind == "gse-road":
            for a, c in pairwise(p):
                b.strip(shoulder, a, c, 9, 0.07)
                if dist(a, c) > 43:
                    routes.append((a, c))
        elif kind == "parking_position":
            stands.append((g["ref"], p))
            for a, c in pairwise(p):
                b.strip(
                    yellow, a, c, 0.35 if paved else 0.65, -0.019 if paved else 0.11
                )
        elif kind == "jet_bridge":
            if (
                paved
                and ((-380 < p[0][0] < 410) if v2 else (-287 < p[0][0] < 290))
                and max(q[1] for q in p) > 0
            ):
                sockets.extend([p[0], p[-1]])
                continue
            for a, c in pairwise(p):
                b.strip(white, a, c, 4.5, 7.8)
                for side in [-1, 1]:
                    b.face(
                        glass,
                        (a[0], a[1] + side * 2, 4),
                        (c[0], c[1] + side * 2, 4),
                        (c[0], c[1] + side * 2, 7.8),
                        (a[0], a[1] + side * 2, 7.8),
                    )
            sockets.extend([p[0], p[-1]])
            block(b, alloy, *p[-1], 0, 5, 5, 8, white)
        elif kind in ("terminal", "hangar"):
            name = g.get("name") or ""
            if name in ("Concourse A", "Concourse B", "Concourse C"):
                concourse(b, name[-1], p, glass, alloy, white)
            else:
                extrude(b, p, 19, glass, white)
                if v2:
                    dxb_v2.roof_plant(b, p, steel, glass, alloy)
                for a, c in pairwise(p):
                    b.strip(alloy, a, c, 2.6, 19.4)
    for p in runways.values():
        runway(b, min(p), max(p), asphalt, white)
    for h, r, d, m in [
        (30, 6, 60, alloy),
        (61, 11, 6, glass),
        (66, 13, 4, white),
        (72, 2, 10, alloy),
    ]:
        cyl("ATC • indicative profile", (*tower, h), r, d, m)
    b.finish("OMDB • airfield")
    return stands, sockets, routes


def prototype(name, b):
    verts, faces, indices = [], [], []
    for i, (v, f) in enumerate(b.groups.values()):
        start = len(verts)
        verts.extend(v)
        faces.extend([tuple(x + start for x in face) for face in f])
        indices.extend([i] * len(f))
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    for m in b.groups:
        data.materials.append(m)
    data.polygons.foreach_set("material_index", indices)
    return data


def airliner(wide):
    """Linked aerial LOD in metres, nose at origin, facing local +X."""
    b = Panels()
    paint = mat("fafbf8", 0.14, 0.26)
    dark = mat("1c2832")
    wing = mat("bdc4c8", 0.21, 0.34)
    blue = mat("047ac5" if not wide else "bb1b30")
    accent = mat("ff952c" if not wide else "137c44")

    def body(x, y, z, profile, m):
        def point(u, r, j):
            return x - u, y + r * cos(j * pi / 6), z + r * sin(j * pi / 6)

        for (u, r), (v, s) in pairwise(profile):
            for j in range(12):
                b.face(
                    m,
                    point(u, r, j),
                    point(v, s, j),
                    point(v, s, j + 1),
                    point(u, r, j + 1),
                )

    body(
        0,
        0,
        3.98,
        [
            (0, 0.14),
            (1, 1.1),
            (3, 1.73),
            (5, 1.89),
            (29, 1.89),
            (33, 1.55),
            (37, 0.8),
            (39.47, 0.18),
        ],
        paint,
    )
    for sign in (-1, 1):

        def foil(m, *pts):
            b.face(m, *[(x, y * sign, z) for x, y, z in pts])

        foil(wing, (-12, 1, 3.2), (-21, 1, 3.2), (-25, 17.95, 4.8), (-23.6, 17.95, 4.8))
        foil(blue, (-23.6, 17.95, 4.8), (-25, 17.95, 4.8), (-25.6, 18, 7))
        if not wide:
            foil(accent, (-24, 17.95, 4.8), (-25, 17.95, 4.8), (-25.4, 18.5, 3.7))
        foil(wing, (-32, 1, 4), (-36, 1, 4), (-39, 7.1, 5), (-37, 7.1, 5))
        foil(
            dark,
            (-1.15, 0, 4.97),
            (-2.5, 0, 5.64),
            (-3, 1.64, 4.94),
            (-1.85, 1.39, 4.58),
        )
        body(
            -10.3,
            sign * 5.3,
            2,
            [(0, 1.06), (0.4, 1.25), (3.1, 1.08), (4, 0.62)],
            paint if wide else blue,
        )
        body(-10.33, sign * 5.3, 2, [(0, 1.055), (0.1, 0)], dark)
        block(b, dark, -18, sign * 3, 0.12, 1.6, 0.92, 2.9)
        foil(accent, (-32, 1.6, 4.6), (-24, 1.9, 3.6), (-29, 1.86, 3), (-34, 1.43, 4))
    block(b, dark, -4, 0, 0.12, 0.75, 0.56, 2.5)
    b.face(blue, (-29, 0, 5), (-35, 0, 12.2), (-37, 0, 12.2), (-38, 0, 4))
    b.face(accent, (-31, 0.1, 6), (-36, 0.1, 11.7), (-37, 0.1, 11.6), (-34, 0.1, 6))
    if wide:
        for v, _ in b.groups.values():
            v[:] = [(a * 1.87, c * 1.8, d * 1.53) for a, c, d in v]
    return prototype(
        "Emirates palette • widebody" if wide else "flydubai palette • 737-8", b
    )


def vehicle(length, shade):
    b = Panels()
    window = mat("243644")
    block(b, shade, 0, 0, 0, length, 2, 1.4)
    block(b, window, 0.05 * length, 0, 1.4, 0.74 * length, 1.98, 0.93, shade)
    return prototype("Ground transport", b)


def move(obj, delta):
    key(obj, 0, "location")
    obj.location += Vector((*delta, 0))
    key(obj, 239, "location")
    for fc in obj.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def activity(routes, stands, sockets, service, airport, close=False, v2=False):
    rng = random.Random(730)
    jets = [airliner(False), airliner(True)]
    vans = [
        vehicle(l, mat(m))
        for l, m in [(4, "ece2c8"), (5, "596c83"), (11, "f7f5f1"), (3, "feba34")]
    ]
    if v2:
        return traffic_runs(routes, service, vans, rng)
    placed = []
    # Prefer the end of each parking line nearest a mapped bridge.
    for ref, p in stands:
        if not ref or rng.random() < 0.22:
            continue
        a, c = p[0], p[-1]
        if dist(a, c) < 45:
            continue
        if min(dist(c, q) for q in sockets) < min(dist(a, q) for q in sockets):
            a, c = c, a
        if min(dist(a, q) for q in sockets) > 70 and abs(a[1] - 260) < 62:
            continue
        wide = ref[0] in "AB" and dist(a, c) > 94 and rng.random() < 0.77
        u, v = (a[0] - c[0]) / dist(a, c), (a[1] - c[1]) / dist(a, c)
        x, y = a[0] - u * 4, a[1] - v * 4
        if any(dist((x, y), q) < (34 if wide else 21) + w for q, w in placed):
            continue
        placed.append(((x, y), 34 if wide else 21))
        if close and -290 < x < 300 and 0 < y < 120:
            continue
        add("Stand " + ref, jets[int(wide)], (x, y, 0), rot=(0, 0, atan2(v, u)))
        add(
            "Parked loader",
            vans[0],
            (x - 8 * u + 7 * v, y - 8 * v - 7 * u, 0.14),
            rot=(0, 0, atan2(v, u)),
        )
    for x, speed in [(-730, 6.9), (2780, 8.7)]:
        p = airport["87183240"]["points"]
        a, c = next((a, c) for a, c in pairwise(p) if a[0] <= x < c[0])
        slope = (c[1] - a[1]) / (c[0] - a[0])
        jet = add(
            "Taxi K • flydubai illustration",
            jets[0],
            (x, a[1] + (x - a[0]) * slope, 0),
            rot=(0, 0, atan2(slope, 1)),
        )
        move(jet, (speed * 239 / 24, speed * 239 / 24 * slope))
    scene["stands_occupied"] = len(placed)
    traffic_runs(routes, service, vans, rng)


def traffic_runs(routes, service, vans, rng):
    for road, traffic in [(True, routes), (False, service)]:
        rng.shuffle(traffic)
        for j, (a, c) in enumerate(traffic[: 190 if road else 36]):
            d = dist(a, c)
            u, v = (c[0] - a[0]) / d, (c[1] - a[1]) / d
            travel = min(d - 17, rng.uniform(120, 218) if road else rng.uniform(35, 75))
            shift = rng.uniform(6, d - travel - 6)
            bus = add(
                "Highway" if road else "Apron service",
                vans[j % 2 if road else j % 4],
                (
                    a[0] + shift * u + v * 2,
                    a[1] + shift * v - u * 2,
                    -0.22 if road else 0.08,
                ),
                rot=(0, 0, atan2(v, u)),
            )
            move(bus, (u * travel, v * travel))
    scene["service_runs"] = min(len(service), 36)


def camera():
    data = bpy.data.cameras.new("Fixed 27 mm • full frame")
    data.lens = 27
    data.sensor_width = 36
    data.clip_start = 25
    data.clip_end = 52000
    cam = add("01 • approach over OMDB", data)
    scene.camera = cam
    for frame in range(-1, 241):
        t = frame / 239
        u = t * t * (3 - 2 * t)
        drop = max(0, (t - 0.23) / 0.77)
        cam.location = (
            4310 - 231 * t,
            4730 - 350 * t,
            2780 - 120 * drop**2 * (3 - 2 * drop),
        )
        aim(cam, (1750 - 165 * u, -365 - 15 * u, 0))
        key(cam, frame, "location", "rotation_euler")
    scene.frame_set(0)
    return cam


def build(job):
    with gzip.open(job["aerial"], "rt") as file:
        survey = json.load(file)
    near = survey.get("near")
    v2 = bool(job.get("fleet"))
    routes = roads_skyline(survey.pop("district"), bool(near), v2)
    airport = survey["airport"]
    activity(
        routes,
        *airfield(airport, survey["tower"], survey.get("paved"), v2),
        airport,
        bool(near),
        v2,
    )
    if near:
        import dxb_approach

        cam = dxb_approach.build(near, airport, job["maps"], job if v2 else None)
    else:
        cam = camera()
    daylight(
        {
            "profile": {
                "light": dict(
                    survey["light"],
                    haze=0,
                    sky_strength=0.18,
                    strength=7.0,
                    exposure=-0.22,
                )
            },
            "sun": survey["sun"],
        }
    )
    # Mist is evaluated per shaded sample. Keep nearby aprons crisp and
    # recede across the Creek without an expensive participating volume.
    mist = scene.world.mist_settings
    mist.start = 3100
    mist.depth = 21600
    mist.falloff = "LINEAR"
    scene.view_layers[0].use_pass_mist = True
    scene.use_nodes = True
    t = scene.node_tree
    layers = t.nodes.get("Render Layers")
    haze = t.nodes.new("CompositorNodeMixRGB")
    haze.inputs[2].default_value = (0.48, 0.61, 0.77, 1)
    t.links.new(layers.outputs["Mist"], haze.inputs[0])
    t.links.new(layers.outputs["Image"], haze.inputs[1])
    t.links.new(haze.outputs[0], t.nodes["Composite"].inputs[0])
    if near:
        dxb_approach.sky(mist, t, haze, layers, v2)
    scene["survey"] = "© OpenStreetMap contributors • ODbL 1.0 • see accompanying data"
    scene["description"] = (
        "Illustrative aerial reconstruction • 2026-09-30 07:05 GST lighting"
    )
    c = scene.cycles
    c.max_bounces = 3
    c.diffuse_bounces = 1
    c.glossy_bounces = 2
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.01
    c.adaptive_min_samples = min(32, c.samples)
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_prefilter = "FAST"
    c.use_animated_seed = False
    scene.render.motion_blur_shutter = 0.44
    return cam
