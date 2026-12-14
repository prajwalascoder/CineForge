"""Plan only the interactions supported by the existing Blender stage."""

from dataclasses import asdict, dataclass
from itertools import combinations
from math import dist, isclose, pi

from engine.core.models import Simulation, Swell


@dataclass(frozen=True)
class Module:
    entities: str
    parameters: str
    geometry: str
    interactions: str
    cost: str
    validation: str
    limitation: str
    dependencies: str = "Headless Blender"


MODULES = {
    "path": Module(
        "air, road, rail and marine vehicles",
        "metres, seconds, radians",
        "root and path",
        "heading, banking or wheel travel",
        "linear in frames",
        "nonempty timed trajectory",
        "Kinematic path. No force balance.",
    ),
    "swell": Module(
        "ocean",
        "height, depth, direction, current, wind, roughness",
        "displaced grid",
        "wave propagation and surface shading",
        "linear in vertices × wave bands",
        "bounded depth and amplitudes",
        "Linear wave dispersion with authored amplitudes. No breaking waves.",
        "Blender and bundled NumPy",
    ),
    "flotation": Module(
        "survey ship",
        "hull scale, wave response",
        "waterline probes",
        "heave, roll, pitch and speed-dependent wake",
        "four samples per pose plus foam",
        "level waterline path, free rotation",
        "Surface following. No pressure, drag or stability calculation.",
    ),
    "gravity": Module(
        "bearing",
        "kg, radius, friction, restitution, damping",
        "sphere and studio deck",
        "gravity, contacts and bounce",
        "about 480 Bullet substeps per second",
        "zero launch speed, single beat and no root tracks",
        "Idealized rigid sphere and deck. No deformation.",
        "Blender Bullet",
    ),
    "weather": Module(
        "terrestrial sets and ocean",
        "wind, rain, dust or snow",
        "seeded particle field",
        "drift and settling",
        "linear in particles × frames",
        "supported environment and preset",
        "Visual particles without accumulation.",
    ),
    "orbital": Module(
        "planets, satellites and asteroids",
        "radius, parent and turns",
        "nested transforms",
        "orbital position",
        "sampled spline",
        "acyclic parent and nonzero offset",
        "Explanatory circular motion. Distances and time are compressed.",
    ),
    "mechanical": Module(
        "motors and turbines",
        "turns and separation",
        "rotor and housing",
        "synchronized shaft, bearings and cuts",
        "linear in animated components",
        "registered assembly",
        "Illustrative component motion. No electromagnetic or load model.",
    ),
    "skeletal": Module(
        "Atlas adults",
        "gait, reach, stance",
        "mapped armature",
        "floor contacts and gestures",
        "baked pose per frame",
        "compatible skeleton and floor",
        "Calibrated contacts on level sets.",
    ),
    "submerged": Module(
        "survey submersibles",
        "depth and path",
        "hull and propulsors",
        "underwater travel and light attenuation",
        "linear in frames",
        "underwater set",
        "Keyed depth without ballast simulation.",
    ),
    "entry": Module(
        "estuary subject",
        "beam and onset",
        "tracked mesh",
        "spray, wake and displacement",
        "per pixel on native viewport",
        "visible location track",
        "Illustrative water entry without structural response.",
    ),
}


def describe(beat, entities, start, ocean, assets):
    actors = [entities[k] for k in beat.subjects]
    actions = {e.action for e in beat.events}
    modules = []
    if actions & {"fly", "drive", "dive", "sail"}:
        modules.append("path")
    if beat.environment == "ocean":
        modules.append("swell")
        if any(
            e.action == "sail" and assets.get(e.actor) == "ship" for e in beat.events
        ):
            modules.append("flotation")
    if beat.environment == "underwater" and "dive" in actions:
        modules.append("submerged")
    if beat.water_entry:
        modules.append("entry")
    if beat.weather in ("snow", "dust", "rain"):
        modules.append("weather")
    if any(e.physics.mode == "rigid" for e in actors):
        modules.append("gravity")
    if "orbit" in actions:
        modules.append("orbital")
    if any(e.kind == "machine" for e in actors) and actions & {"rotate", "explode"}:
        modules.append("mechanical")
    if any(e.kind == "human" for e in actors):
        modules.append("skeletal")
    return Simulation(
        start=start,
        modules=modules,
        accuracy="B" if modules == ["gravity"] else "A",
        assumptions=[MODULES[m].limitation for m in modules]
        or ["Authored illustration."],
        ocean=ocean if beat.environment == "ocean" else None,
    )


def plan(board, issue, assets):
    clock = 0.0
    ocean = Swell()
    actors = {e.id: e for e in board.entities}
    for actor in actors.values():
        props = actor.physics
        rigid = props.mode == "rigid"
        if props.contact_material and not rigid:
            issue(actor.id, "Use contact materials on a rigid bearing.")
        if any(props.center_of_mass + props.angular_velocity + props.acceleration) or (
            not rigid and any(props.velocity)
        ):
            issue(
                actor.id,
                "Free initial motion or an offset mass centre needs a compatible solver. Use an authored trajectory.",
                "Requires implementation",
            )
        if props.density or props.dimensions:
            if not rigid:
                issue(
                    actor.id,
                    "Choose a rigid sphere or specify the mesh scale instead of bulk properties.",
                    "Requires implementation",
                )
            elif props.dimensions and any(
                not isclose(v, 2 * props.radius) for v in props.dimensions
            ):
                issue(actor.id, "Bearing dimensions must equal the collider diameter.")
            elif props.density and not isclose(
                props.mass, 4 * pi * props.radius**3 * props.density / 3, rel_tol=0.001
            ):
                issue(actor.id, "Density and spherical volume disagree with mass.")
    for beat in board.beats:
        ocean = beat.ocean or ocean
        bodies = [actors[k] for k in beat.subjects if actors[k].physics.mode == "rigid"]
        for a, b in combinations(bodies, 2):
            if dist(a.position, b.position) < a.physics.radius + b.physics.radius:
                issue(
                    beat.id,
                    f"Initial contact overlap between {a.id} and {b.id}. Separate the sphere centres.",
                )
        spec = describe(beat, actors, clock, ocean, assets)
        clock += beat.duration
        for key in beat.subjects:
            actor = actors[key]
            operations = {e.action for e in beat.events if e.actor == key}
            if actor.physics.mode == "rigid" and (
                actor.position[2] < actor.physics.radius
                or max(abs(a) for a in actor.position[:2]) + actor.physics.radius > 12
            ):
                issue(
                    key,
                    "Place the bearing above and inside the 24 m square impact deck.",
                )
            if actor.subject in ("truck", "lorry", "car", "automobile") and (
                abs(actor.position[2]) > 0.001
                or any(
                    e.actor == key and e.destination and abs(e.destination[2]) > 0.001
                    for e in beat.events
                )
            ):
                issue(key, "Use a ground-level trajectory on the level road.")
            if actor.physics.wave_response is not None and (
                "sail" not in operations or not spec.ocean
            ):
                issue(key, "Wave response needs a sailing survey vessel in the ocean.")
            if "sail" in operations and any(
                t.channel in ("location", "rotation") for t in actor.tracks
            ):
                issue(
                    key,
                    "Sailing owns the path and orientation. Remove the competing transform track.",
                )
        yield {
            "scene": beat.id,
            **spec.model_dump(),
            "requirements": {m: asdict(MODULES[m]) for m in spec.modules},
        }
