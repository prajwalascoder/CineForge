"""Small portable, non-executable generator contracts shared with background Blender."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Recipe:
    subject: str
    material: str
    channels: tuple
    inputs: dict
    triangles: int
    version: int = 1

    def validate(self, values):
        result = {}
        if unknown := values.keys() - self.inputs.keys():
            raise ValueError(
                f"Unsupported parameters for {self.subject}: {sorted(unknown)}"
            )
        for name, (default, lo, hi) in self.inputs.items():
            raw = values.get(name, default)
            try:
                value = int(str(raw))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"Invalid {name}") from exc
            if not lo <= value <= hi:
                raise ValueError(f"{name} must be between {lo} and {hi}")
            result[name] = value
        return result


RECIPES = {
    "cf_train": Recipe(
        "train",
        "enamel, steel, glass",
        ("drive", "wheel"),
        {"cars": (3, 1, 6), "windows": (8, 4, 12)},
        24000,
    ),
    "cf_spacecraft": Recipe(
        "spacecraft",
        "gold foil, photovoltaic cells",
        ("fly", "panel"),
        {"panels": (3, 1, 5)},
        8700,
    ),
    "cf_settlement": Recipe(
        "settlement",
        "stone, timber, tile",
        ("wind",),
        {
            "houses": (7, 1, 12),
            "floors": (2, 1, 4),
            "width": (5, 4, 7),
            "age": (65, 0, 100),
        },
        38000,
    ),
    "cf_motor": Recipe(
        "electric motor",
        "copper, enamel, steel",
        ("spin", "explode"),
        {"slots": (18, 8, 28), "cutaway": (0, 0, 1)},
        29000,
    ),
    "cf_planet": Recipe(
        "planet",
        "rock or gas, atmosphere",
        ("orbit", "rotate"),
        {"rocky": (0, 0, 1), "rings": (0, 0, 1)},
        22000,
    ),
}


def parameters(asset, metadata):
    if asset not in RECIPES:
        return {}
    return RECIPES[asset].validate(
        {k[4:]: v for k, v in metadata.items() if k.startswith("gen_")}
    )


# Local modelling uses centimetres for immutable generator keys and metres on stage.
FINISHES = ("stone", "timber", "concrete", "metal", "glass")
# subject, x/y/z bounds in cm (nominal, min, max), finish, tint, estimated triangles
STRUCTURES = {
    "cf_arcade": (
        "arcade",
        ((1550, 600, 4500), (500, 250, 1200), (670, 350, 1500)),
        0,
        "#caa16f",
        60000,
    ),
    "cf_tower": (
        "tower",
        ((1400, 500, 4000), (1100, 500, 4000), (3400, 600, 10000)),
        4,
        "#497c92",
        50000,
    ),
    "cf_bridge": (
        "bridge",
        ((2400, 800, 6500), (650, 300, 1600), (520, 270, 1100)),
        2,
        "#b0a895",
        36000,
    ),
    "cf_suite": (
        "connected rooms",
        ((1000, 800, 1500), (1200, 1000, 1800), (360, 300, 500)),
        2,
        "#dbceb2",
        45000,
    ),
    "cf_bench": (
        "bench",
        ((165, 90, 310), (60, 40, 95), (88, 60, 130)),
        1,
        "#92522b",
        6000,
    ),
    "cf_helix": (
        "DNA double helix",
        ((220, 100, 500), (220, 100, 500), (670, 350, 1500)),
        3,
        "#29b3cf",
        48000,
    ),
}
for asset, (subject, limits, finish, tint, estimate) in STRUCTURES.items():
    RECIPES[asset] = Recipe(
        subject,
        FINISHES[finish],
        (),
        {
            **dict(zip(("width_cm", "depth_cm", "height_cm"), limits)),
            "finish": (finish, 0, 4),
            "seed": (42, 0, 2147483647),
            "detail": (1, 0, 1),
        },
        estimate,
        version=2 if asset in ("cf_arcade", "cf_bridge") else 1,
    )
