"""Verify and register local copies of the Phase 7.6 photographic material pack."""

import hashlib
from collections.abc import Iterable
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Literal

from PIL import ExifTags, Image, ImageCms
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from engine.core.models import Surface

MANIFEST = Path(__file__).resolve().parents[2] / "assets/phase76-materials.json"
PACKS = {
    "rock": "rock_face",
    "mud": "brown_mud_leaves_01",
    "fabric": "fabric_pattern_05",
    "wood": "worn_planks",
    "metal": "rusty_metal",
    "forest": "forest_floor",
}
CHANNELS = {
    "albedo": "diff",
    "height": "disp",
    "roughness": "rough",
    "normal": "nor_gl",
}
TERRAIN_ROLES = ("albedo", "height", "roughness")


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    name: str
    source: str
    bytes: int = Field(gt=0, le=2 * 1024 * 1024)
    sha256: str = Field(pattern="^[0-9a-f]{64}$")
    credit: dict[str, str] = Field(min_length=1)
    license: Literal["CC0-1.0"]
    terms: Literal["https://polyhaven.com/license"]
    page: str


@dataclass(frozen=True)
class VerifiedMap:
    material: str
    role: str
    record: Record
    encoding: str
    profile: str
    data: bytes = field(repr=False)

    @property
    def color_space(self) -> str:
        # Matches film.surface and kit.texture_image. Normal data remains numeric
        # even when the JPEG exporter embedded an sRGB profile.
        return "sRGB" if self.role == "albedo" else "Non-Color"


def _channels(name: str) -> dict[str, str]:
    if name == "fabric":
        return {"albedo": "col_01", "roughness": "rough", "normal": "nor_gl"}
    return CHANNELS


def _catalogue() -> dict[str, Record]:
    records = TypeAdapter(list[Record]).validate_json(MANIFEST.read_bytes())
    expected = {
        f"{slug}_{suffix}_1k.jpg": slug
        for name, slug in PACKS.items()
        for suffix in _channels(name).values()
    }
    by_name = {entry.name: entry for entry in records}
    if len(records) != len(by_name) or by_name.keys() != expected.keys():
        raise ValueError(
            "Material manifest has duplicate, missing or unsupported maps."
        )
    for filename, slug in expected.items():
        entry = by_name[filename]
        if (
            entry.page != f"https://polyhaven.com/a/{slug}"
            or entry.source
            != f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{slug}/{filename}"
            or any(not k.strip() or not v.strip() for k, v in entry.credit.items())
        ):
            raise ValueError(f"Invalid source or credit for {filename}.")
    return by_name


def _verify(folder: Path, material: str, role: str, record: Record) -> VerifiedMap:
    path = folder / record.name
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular local file for {record.name}.")
    # Hash, decode and pass the same immutable bytes to ingest. A subsequent
    # change on disk cannot swap in an unchecked file during registration.
    with path.open("rb") as stream:
        raw = stream.read(record.bytes + 1)
    if len(raw) != record.bytes:
        raise ValueError(f"File size mismatch for {record.name}.")
    if hashlib.sha256(raw).hexdigest() != record.sha256:
        raise ValueError(f"SHA-256 mismatch for {record.name}.")
    with Image.open(BytesIO(raw), formats=("JPEG",)) as image:
        if image.size != (1024, 1024):
            raise ValueError(f"Expected 1024 by 1024 pixels for {record.name}.")
        modes = ("RGB",) if role in ("albedo", "normal") else ("L", "RGB")
        exif = image.getexif()
        color = ExifTags.Base.ColorSpace
        encoding = exif.get_ifd(ExifTags.IFD.Exif).get(color, exif.get(color))
        if image.mode not in modes or encoding not in (None, 1, 65535):
            raise ValueError(f"Unsupported colour encoding for {record.name}.")
        profile = ""
        if "icc_profile" in image.info:
            try:
                icc = ImageCms.ImageCmsProfile(BytesIO(image.info["icc_profile"]))
                profile = ImageCms.getProfileName(icc).strip()
            except (ValueError, OSError, TypeError, ImageCms.PyCMSError) as error:
                raise ValueError(f"Invalid ICC profile for {record.name}.") from error
            if not profile.lower().startswith("srgb") or image.mode != "RGB":
                raise ValueError(f"Unsupported ICC profile for {record.name}.")
        image.load()
        if role in ("height", "roughness") and image.mode == "RGB":
            # Forest Floor stored scalar bands in RGB. Do not silently
            # reinterpret channel-packed maps as a single scalar.
            r, g, b = image.split()
            if r != g or r != b:
                raise ValueError(f"Expected grayscale values in {record.name}.")
        return VerifiedMap(material, role, record, image.mode, profile, raw)


def verify_maps(
    folder: Path, names: Iterable[str] | None = None, roles: Iterable[str] | None = None
) -> tuple[VerifiedMap, ...]:
    """Validate the entire selection before any call to the library."""
    catalogue = _catalogue()
    if isinstance(names, str):
        names = (names,)
    if isinstance(roles, str):
        roles = (roles,)
    aliases = {slug: key for key, slug in PACKS.items()}
    selected = tuple(PACKS if names is None else (aliases.get(n, n) for n in names))
    requested = None if roles is None else tuple(roles)
    if not selected or len(set(selected)) != len(selected):
        raise ValueError("Select at least one material and select each only once.")
    verified = []
    for name in selected:
        if name not in PACKS:
            raise ValueError(
                f"Unknown material {name}. Choose from {', '.join(PACKS)}."
            )
        channels = _channels(name)
        keys = tuple(channels) if requested is None else requested
        if not keys or len(set(keys)) != len(keys) or set(keys) - channels.keys():
            raise ValueError(
                f"Select unique roles for {name} from {', '.join(channels)}."
            )
        for role in keys:
            filename = f"{PACKS[name]}_{channels[role]}_1k.jpg"
            verified.append(_verify(Path(folder), name, role, catalogue[filename]))
    return tuple(verified)


def import_materials(
    folder: Path,
    names: Iterable[str] | None = None,
    roles: Iterable[str] | None = None,
    *,
    ingest=None,
) -> dict[str, Surface]:
    """Return reusable surfaces. Only library.ingest decides asset identity."""
    verified = verify_maps(folder, names, roles)
    if ingest is None:
        from engine.assets.library import ingest

    bindings = {}
    for item in verified:
        source = item.record
        asset = ingest(
            BytesIO(item.data),
            source.name,
            source.license,
            source.page,
            [item.material, item.role],
        )
        bindings.setdefault(item.material, {})[item.role] = asset.id
    return {name: Surface(maps=maps) for name, maps in bindings.items()}
