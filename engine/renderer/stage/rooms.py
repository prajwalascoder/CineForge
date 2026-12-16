"""Two furnished rooms and a linking passage in a metric building envelope."""

from itertools import pairwise

from kit import box, cyl, mat, pivot


def casework(root, y, wood, metal, rng, full):
    """Recessed storage doors and open shelves facing the incoming camera."""
    case = pivot("Library", (0, y, 0.12), root)
    paint = mat("234648", rough=0.56, grain=3)
    cloth = [
        mat(c, rough=0.7) for c in ("a95333", "c39456", "a8b3a3", "375260", "77423a")
    ]
    box("Case back", (0, 0.17, 1.15), (3.64, 0.04, 2.3), paint, case)
    for j in range(5):
        box("Stile", (0.9 * (j - 2), 0, 1.15), (0.04, 0.34, 2.3), wood, case)
    for z in (0.06, 0.69, 1.08, 1.47, 1.86, 2.25):
        box("Shelf", (0, 0, z), (3.65, 0.39, 0.04), wood, case, 0.006)
    for i in range(4):
        x = 0.9 * (i - 1.5)
        for side in (-1, 1):
            box(
                "Inset door",
                (x + 0.213 * side, -0.174, 0.374),
                (0.421, 0.036, 0.58),
                paint,
                case,
                0.009,
            )
            box(
                "Brass pull",
                (x + 0.065 * side, -0.21, 0.476),
                (0.016, 0.034, 0.095),
                metal,
                case,
                0.004,
            )
        for row in range(4):
            z = 0.71 + 0.39 * row
            if (i + row) % 3 == 0:
                box(
                    "Document box",
                    (x, 0, z + 0.114),
                    (0.59, 0.283, 0.228),
                    cloth[2],
                    case,
                    0.009,
                )
                box(
                    "Label holder",
                    (x, -0.147, z + 0.125),
                    (0.146, 0.011, 0.06),
                    metal,
                    case,
                )
            else:
                for j in range(rng.randrange(5, 12)):
                    height = rng.uniform(0.19, 0.31)
                    u = x - 0.39 + j * 0.067
                    box(
                        "Bound volume",
                        (u, 0.012, z + height / 2),
                        (0.062, 0.244, height),
                        rng.choice(cloth),
                        case,
                    )
                    if full:
                        box(
                            "Spine stamp",
                            (u, -0.111, z + height - 0.053),
                            (0.046, 0.003, 0.016),
                            metal,
                            case,
                        )


def worktable(root, x, y, wood, metal, full):
    desk = pivot("Writing desk", (x, y, 0.12), root)
    box("Desk surface", (0, 0, 0.744), (1.64, 0.83, 0.058), wood, desk, 0.018)
    box("Apron", (0, 0, 0.645), (1.48, 0.71, 0.14), wood, desk)
    felt = mat("305956", rough=0.84)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(
                "Desk leg",
                (0.72 * sx, 0.325 * sy, 0.33),
                (0.072, 0.072, 0.66),
                wood,
                desk,
                0.006,
            )
            box(
                "Chair leg",
                (0.21 * sx, 0.83 + 0.195 * sy, 0.222),
                (0.05, 0.05, 0.444),
                wood,
                desk,
                0.004,
            )
        box("Chair back", (0.21 * sx, 1.03, 0.68), (0.048, 0.05, 0.546), wood, desk)
    box("Seat", (0, 0.83, 0.453), (0.51, 0.48, 0.066), felt, desk, 0.026)
    box("Backrest", (0, 1.03, 0.831), (0.46, 0.058, 0.18), felt, desk, 0.021)
    box("Writing pad", (0.15, 0, 0.779), (0.71, 0.55, 0.012), felt, desk)
    if full:
        for i in range(3):
            box(
                "Folio",
                (0.13, 0, 0.788 + 0.006 * i),
                (0.28, 0.38, 0.006),
                mat("e9d9b5"),
                desk,
                rot=(0, 0, 0.08 * i),
            )
        cyl("Pen cup", (-0.57, 0.18, 0.852), 0.054, 0.158, metal, desk, n=20)
        for i in range(4):
            cyl(
                "Pencil",
                (-0.6 + i * 0.019, 0.18, 0.917),
                0.006,
                0.166,
                wood,
                desk,
                rot=(0, (i - 1.5) * 0.15, 0),
                n=8,
            )


def suite(root, w, d, h, surface, rng, full):
    """From the south entry the unobstructed sightline passes through two jambs."""
    plaster = mat("c9bea5", rough=0.83, grain=3.15)
    trim = mat("38615b", rough=0.53, grain=6)
    brass = mat("bf8b51", 0.76, 0.27)
    wood = mat("8c5532", rough=0.49, grain=-1)
    box("Subfloor", (0, 0, 0.043), (w, d, 0.086), wood, root)
    box("Ceiling", (0, 0, h - 0.063), (w, d, 0.126), mat("e8dfc6", grain=8), root)
    palette = [
        mat(c, rough=0.53, grain=-1) for c in ("9f6c46", "865a39", "a8794d", "987047")
    ]
    rows = round(d / (0.18 if full else 0.28))
    for j in range(rows):
        # Stagger the butt joints while preserving a closed outer envelope.
        runs = round(w / 3.4)
        cuts = (
            [-w / 2]
            + [w * ((k + 0.23 * (j % 3 - 1)) / runs - 0.5) for k in range(1, runs)]
            + [w / 2]
        )
        for x0, x1 in pairwise(cuts):
            box(
                "Oak board",
                ((x0 + x1) / 2, d * ((j + 0.5) / rows - 0.5), 0.103),
                (x1 - x0 - 0.003, d / rows - 0.003, 0.034),
                rng.choice(palette),
                root,
            )
    # Header soffit at 2.44 m, two metres clear between the inner jambs.
    for j, y in enumerate((-0.5 * d + 0.1, -0.12 * d, 0.12 * d)):
        span = (w - 0.4) / 2
        thickness = 0.19 if j == 0 else 0.14
        face = surface if j == 0 else plaster
        for side in (-1, 1):
            box(
                "Door return",
                (side * (span + 1.1) / 2, y, h / 2 - 0.003),
                (span - 1.1, thickness, h - 0.246),
                face,
                root,
            )
            box("Jamb", (side * 1.05, y, 1.28), (0.10, 0.2, 2.32), trim, root, 0.004)
            box(
                "Skirting",
                (side * (span + 1.1) / 2, y, 0.196),
                (span - 1.1, 0.2, 0.152),
                trim,
                root,
            )
        box("Lintel", (0, y, 2.49), (2.2, 0.2, 0.10), trim, root, 0.004)
        box(
            "Transom",
            (0, y, (h - 0.126 + 2.54) / 2),
            (2.2, thickness, h - 0.126 - 2.54),
            face,
            root,
        )
        box(
            "Switch plate",
            (1.56, y + thickness / 2 + 0.011, 1.35),
            (0.098, 0.022, 0.15),
            mat("eee5d6"),
            root,
            0.006,
        )
        box(
            "Rocker",
            (1.56, y + thickness / 2 + 0.030, 1.35),
            (0.05, 0.016, 0.074),
            brass,
            root,
        )
    box(
        "Rear wall",
        (0, d / 2 - 0.1, h / 2 - 0.003),
        (w - 0.4, 0.2, h - 0.246),
        plaster,
        root,
    )
    for side in (-1, 1):
        x = side * (w / 2 - 0.1)
        # Full-height piers alternate with physically open casements.
        for centre, extent in ((-0.45375, 0.0925), (0, 0.385), (0.45375, 0.0925)):
            box(
                "Outer pier",
                (x, centre * d, h / 2 - 0.003),
                (0.2, extent * d, h - 0.246),
                surface,
                root,
            )
        for y in (-0.30 * d, 0.30 * d):
            span = 0.215 * d
            box("Apron wall", (x, y, 0.51), (0.2, span, 0.78), plaster, root)
            box(
                "Window head",
                (x, y, (h - 0.126 + 2.46) / 2),
                (0.2, span, h - 0.126 - 2.46),
                plaster,
                root,
            )
            box(
                "Window sill",
                (x - side * 0.046, y, 0.91),
                (0.292, span, 0.065),
                wood,
                root,
                0.005,
            )
            for u in (-0.5, -1 / 6, 1 / 6, 0.5):
                box(
                    "Mullion",
                    (x, y + u * (span - 0.052), 1.68),
                    (0.106, 0.052, 1.56),
                    trim,
                    root,
                )
            for z in (2.04, 2.43):
                box("Sash", (x, y, z), (0.084, span, 0.042), trim, root)
        box(
            "Base moulding",
            (x - side * 0.121, 0, 0.19),
            (0.042, d - 0.4, 0.14),
            trim,
            root,
        )
        box(
            "Crown",
            (x - side * 0.144, 0, h - 0.196),
            (0.088, d - 0.4, 0.14),
            trim,
            root,
            0.008,
        )
        box(
            "Passage wall",
            (side * 1.29, 0, h / 2 - 0.003),
            (0.14, 0.24 * d - 0.14, h - 0.246),
            plaster,
            root,
        )
        box(
            "Dado", (side * 1.206, 0, 1.025), (0.028, 0.24 * d - 0.14, 0.09), trim, root
        )
    for y in (-0.30 * d, 0, 0.30 * d):
        cyl("Mount", (0, y, h - 0.148), 0.12, 0.044, brass, root, n=20)
        cyl("Drop rod", (0, y, h - 0.239), 0.014, 0.167, brass, root, n=12)
        cyl("Pendant rim", (0, y, h - 0.325), 0.29, 0.088, brass, root, n=32)
        cyl(
            "Frosted diffuser",
            (0, y, h - 0.378),
            0.257,
            0.034,
            mat("ffeecc", glow=2),
            root,
            n=32,
        )
    casework(root, d / 2 - 0.402, wood, brass, rng, full)
    for side in (-1, 1):
        worktable(root, side * w * 0.254, side * d * 0.28, wood, brass, full)
    box(
        "Hall runner",
        (0, 0, 0.124),
        (1.42, 0.23 * d, 0.008),
        mat("91402f", grain=61),
        root,
    )
    for side in (-1, 1):
        box(
            "Woven border",
            (0.617 * side, 0, 0.129),
            (0.038, 0.23 * d, 0.002),
            mat("dfb784"),
            root,
        )
