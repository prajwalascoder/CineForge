"""Explicit, inspectable capability providers. No modules are loaded from project data."""

from engine.core.semantic import Capability, Finding


class Registry:
    def __init__(self):
        self.providers = {}

    def register(self, spec: Capability):
        if spec.id in self.providers:
            raise ValueError(f"Duplicate provider {spec.id}")
        self.providers[spec.id] = spec

    def match(self, entity, actions):
        candidates = [
            spec
            for spec in self.providers.values()
            if entity.kind == spec.kind and entity.subject.casefold() in spec.subjects
        ]
        priority = [
            "Available",
            "Experimental",
            "Partial",
            "Requires assets",
            "Planned",
            "Unsupported",
        ]
        return min(
            candidates,
            key=lambda spec: (
                len(set(actions) - set(spec.actions)),
                priority.index(spec.status),
            ),
            default=None,
        )

    def resolve(self, entity, actions):
        spec = self.match(entity, actions)
        if not spec:
            return None, Finding(
                subject=entity.id,
                state="Unsupported",
                detail=f"Register a provider for {entity.kind} / {entity.subject}.",
            )
        missing = set(actions) - set(spec.actions)
        if missing:
            return spec, Finding(
                subject=entity.id,
                state="Requires implementation",
                detail="Missing behavior: " + ", ".join(sorted(missing)),
            )
        state = {
            "Requires assets": "Requires asset",
            "Unsupported": "Unsupported",
            "Planned": "Requires implementation",
        }.get(spec.status, "Ready")
        return spec, Finding(
            subject=entity.id,
            state=state,
            detail=f"{spec.id} · {spec.status}. {spec.limits}",
        )


registry = Registry()


def register(key, kind, names, verbs, asset, limits, status="Experimental", **kw):
    registry.register(
        Capability(
            id=key,
            kind=kind,
            subjects=names.split("|"),
            actions=verbs.split(),
            assets=[asset],
            limits=limits,
            status=status,
            **kw,
        )
    )


register(
    "atlas",
    "human",
    "human|engineer|scientist|person|inhabitant|villager|boarding traveller|baggage handler",
    "walk run stand point look nod look_down wave listen sit rise reach pickup read carry type turn",
    "atlas",
    "Stylized Atlas adults. Seated contacts and pickup need the calibrated office.",
    "Partial",
)
register(
    "maritime",
    "vehicle",
    "research vessel|vessel|ship",
    "sail stop",
    "ship",
    "Wave-responsive survey hull and wake. No hydrodynamic force solver.",
    "Partial",
)
register(
    "automobile",
    "vehicle",
    "car|automobile",
    "drive stop",
    "vehicle",
    "Illustrative car on a level road. No tyre-force solver.",
    "Partial",
)
register(
    "road",
    "vehicle",
    "truck|lorry",
    "drive stop",
    "truck",
    "Flat road. Steering follows the planned path.",
    "Partial",
)
register(
    "aerial",
    "vehicle",
    "aircraft|plane|passenger aircraft",
    "fly",
    "aircraft",
    "Illustrative flight only.",
    "Partial",
)
register(
    "fan",
    "machine",
    "turbine|fan",
    "rotate explode",
    "turbine",
    "Sectioned fan module.",
    "Available",
)
register(
    "marine_animal",
    "animal",
    "marine animal|whale|dolphin|shark|fish|turtle",
    "swim",
    "swim",
    "Supply a licensed species rig and swim cycle. Species retargeting is unavailable.",
    "Requires assets",
    rules=("Require species and skeleton match",),
)
register(
    "map",
    "environment",
    "route|map",
    "trace",
    "land",
    "Provide two or more longitude/latitude pairs.",
    "Available",
    dependencies=("pyproj", "Natural Earth"),
    parameters=("route",),
)
for key, names in [
    ("planet", "planet|world"),
    ("star", "star|sun"),
    ("moon", "moon|natural satellite"),
    ("asteroid", "asteroid"),
]:
    register(
        key,
        "scientific",
        names,
        "orbit rotate",
        "cf_" + key,
        "Illustrative circular paths, exaggerated radii and compressed time.",
    )
register(
    "motor",
    "machine",
    "electric motor|motor|mechanical assembly",
    "rotate explode",
    "cf_motor",
    "Conceptual motor with keyed rotor, stator and bearings.",
)
register(
    "rov",
    "machine",
    "rov|submersible",
    "dive",
    "cf_rov",
    "Tetherless illustrative survey vehicle.",
)
register(
    "geometry",
    "abstract",
    "torus|abstract sculpture",
    "rotate",
    "cf_sculpture",
    "Linked rings, no physical constraints.",
)
register(
    "prop",
    "object",
    "model|object",
    "rotate",
    "uploaded",
    "Requires a reviewed licensed model.",
    "Requires assets",
)
register(
    "bearing",
    "object",
    "bearing",
    "drop",
    "cf_bearing",
    "Baked studio drops with assumed contact properties. No material validation.",
    parameters=("position", "mass"),
    rules=("Spherical bearing and static floor",),
)

register(
    "submarine",
    "vehicle",
    "research submarine|submarine|research submersible",
    "dive",
    "cf_submarine",
    "Procedural survey sub with working lamps. Approximate propulsion.",
)
register(
    "wreck",
    "object",
    "shipwreck|wreck",
    "inspect",
    "cf_wreck",
    "Procedural corroded ship hull resting on a seabed.",
)


register(
    "lamp",
    "object",
    "desk lamp|task lamp",
    "rotate",
    "uploaded",
    "Reviewed desk lamp, rigid turntable only.",
    "Requires assets",
)

register(
    "spacecraft",
    "vehicle",
    "spacecraft|space probe|orbiter",
    "fly stop",
    "cf_spacecraft",
    "Illustrative bus with articulated photovoltaic arrays.",
)
register(
    "train",
    "vehicle",
    "train|passenger train|railcar",
    "drive stop",
    "cf_train",
    "Straight, level track. Linked coaches and wheel rotation.",
)
register(
    "settlement",
    "object",
    "settlement|village|stone building|stone house",
    "inspect",
    "cf_settlement",
    "Illustrative masonry, pitched roofs and wood framing. No surveyed dimensions.",
)

for key, names in (
    ("arcade", "arcade|colonnade|cloister"),
    ("tower", "tower|skyscraper|office block"),
    ("bridge", "bridge|viaduct"),
    ("bench", "bench"),
    ("suite", "connected rooms|room suite|apartment suite"),
    ("helix", "dna double helix|double helix|dna"),
):
    register(
        key,
        "scientific" if key == "helix" else "object",
        names,
        "rotate" if key == "helix" else "",
        "cf_" + key,
        "Illustrative metric model. Review evidence, dimensions, materials and placement.",
        parameters=("width_cm", "depth_cm", "height_cm", "seed", "finish", "detail"),
    )
register(
    "diver",
    "object",
    "diver|cave diver",
    "",
    "cf_diver",
    "Articulated adult swimmer on a flooded guide route. Illustrative motion only.",
)
register(
    "survey",
    "object",
    "cavern survey",
    "",
    "cf_survey",
    "Invisible camera anchor for a flooded karst survey.",
)

register(
    "luggage_belt",
    "machine",
    "luggage conveyor",
    "convey",
    "cf_belt",
    "Straight conveyor with a matched right-hand contact window.",
    "Partial",
)
register(
    "cartography",
    "object",
    "route line",
    "trace",
    "cf_route_line",
    "Animated Natural Earth vector land and illustrative city link.",
    "Partial",
)
