"""Serializable, non-executable modelling requests and spatial snapshots."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Key = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")]
Hex = Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
Length = Annotated[float, Field(gt=0, le=100000)]
Coordinate = Annotated[float, Field(ge=-100000, le=100000)]
Point = tuple[Coordinate, Coordinate, Coordinate]
Size = tuple[Length, Length, Length]
Finish = Literal["stone", "timber", "concrete", "metal", "glass"]
Detail = Literal["auto", "full", "proxy"]
References = Annotated[list[Key], Field(max_length=12)]


class Contract(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
        str_strip_whitespace=True,
        str_max_length=400,
    )


class Revision(Contract):
    dimensions: Size | None = None
    position: Point | None = None
    yaw: float | None = Field(None, ge=-360, le=360)
    material: Finish | None = None
    color: Hex | None = None
    asset_id: Key | None = None
    references: References = Field(default_factory=list)


class WorldControls(Contract):
    shore: Literal["river", "lake", "coast"] | None = Field(
        None, exclude_if=lambda v: v is None
    )
    vista: bool = Field(False, exclude_if=lambda v: not v)
    seed: int = Field(42, ge=0, le=2147483647)
    period: str = Field("", max_length=100)
    place: str = Field("", max_length=100)
    water_level: float = Field(1.35, ge=1.15, le=1.5)
    detail: Detail = "auto"
    references: References = Field(default_factory=list)


class WorldRequest(WorldControls):
    edits: dict[Key, Revision] = Field(default_factory=dict, max_length=64)


class ModelSpec(Contract):
    id: Key
    subject: str
    kind: str
    asset_id: Key | None = None
    generator_version: int | None = Field(None, ge=1, exclude_if=lambda v: v is None)
    checksum: str | None = Field(
        None, pattern="^[0-9a-f]{64}$", exclude_if=lambda v: v is None
    )
    dimensions: Size | None = None
    position: Point
    yaw: float
    material: str
    color: Hex
    structure: list[str]
    animations: list[str]
    environments: list[str]
    relationship: str
    triangles_estimate: int = Field(ge=0)
    detail: str
    method: Literal[
        "local",
        "licensed",
        "parametric",
        "procedural",
        "reference-assisted",
        "manual review",
    ]
    confidence: float = Field(ge=0, le=1)
    uncertainty: list[str]
    references: References
    editable: bool


class Region(Contract):
    id: Key
    kind: str
    parent: Key | None = None
    origin: Point
    links: list[Key] = Field(max_length=64)


class WorldPlan(WorldControls):
    version: Literal[1] = 1
    objects: list[ModelSpec] = Field(max_length=1000)
    regions: list[Region] = Field(min_length=1, max_length=1001)
    warnings: list[str]

    @model_validator(mode="after")
    def graph(self):
        regions = {r.id: r for r in self.regions}
        if len(regions) != len(self.regions) or len(
            {o.id for o in self.objects}
        ) != len(self.objects):
            raise ValueError("World identities must be unique.")
        for region in self.regions:
            if region.parent and (
                region.parent not in regions or regions[region.parent].parent
            ):
                raise ValueError("Expected a top-level parent region.")
            if any(
                key == region.id
                or key not in regions
                or region.id not in regions[key].links
                for key in region.links
            ):
                raise ValueError("Passages require reciprocal links to known regions.")
        seen = set()
        pending = [self.regions[0].id]
        while pending:
            k = pending.pop()
            if k not in seen:
                seen.add(k)
                pending.extend(regions[k].links)
        if len(seen) != len(regions):
            raise ValueError("Disconnected world regions.")
        return self
