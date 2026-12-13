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
