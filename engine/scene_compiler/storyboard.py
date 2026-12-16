"""Translate a validated board to ordinary CineForge scenes. No executable payloads."""

from collections import defaultdict
from itertools import pairwise
from math import ceil, cos, dist, sin, tau

from engine.core.models import (
    Action,
    Direction,
    Environment,
    Film,
    Graphic,
    Lighting,
    Object,
    Project,
    Scene,
    Swell,
)
from engine.director.coverage import coverage
from engine.director.humans import cast
from engine.director.shots import track
from engine.director.simulation import describe
from engine.renderer.stage.recipes import parameters
from engine.scene_compiler.world import World


def orbital_tracks(beat, before, after):
    events = {e.actor: e for e in beat.events if e.action == "orbit"}

    def position(k, t, seen):
        entity = before.entities[k]
        if k not in events:
            return entity.position
        event = events[k]
        source = event.target
        if not source or source in seen or source == k or source != entity.parent:
            raise ValueError("Orbit requires the parent as its center")
        origin = before.entities[source].position
        if dist(origin, entity.position) < 0.01:
            raise ValueError("Specify a non-zero orbital radius")
        x, y, z = [a - b for a, b in zip(entity.position, origin, strict=True)]
        a, b, c = position(source, t, seen | {k})
        angle = (
            tau
            * event.amount
            * min(1, max(0, (t - event.start) / (event.end - event.start)))
        )
        return (
            a + x * cos(angle) - y * sin(angle),
            b + x * sin(angle) + y * cos(angle),
            c + z,
        )

    for k, e in events.items():
        count = max(24, ceil(48 * max(abs(event.amount) for event in events.values())))
        if count > 4090:
            raise ValueError("Split this orbit across shorter beats")
        times = sorted(
            {beat.duration * i / count for i in range(count + 1)} | {e.start, e.end}
        )
        after.entities[k].position = position(k, beat.duration, set())
        yield track(
            k, "location", *((t, position(k, t, set()), "spline") for t in times)
        )


def stage(beat, items, world, after, paths, actions, settings, scene):
    duration = beat.duration
    subjects = [world.entities[k] for k in beat.subjects]
    cuts, graphics = coverage(beat, world.entities, settings.vertical)
    objects = []
    tracks = list(orbital_tracks(beat, world, after))
    channels = defaultdict(dict)
    for actor in subjects:
        if actor.id in after.travel:
            after.entities[actor.id].physics.velocity = (0, 0, 0)
        items_for_actor = sorted(
            (e for e in beat.events if e.actor == actor.id), key=lambda e: e.start
        )
        fitted = (
            beat.environment == "cave"
            and actor.subject in ("diver", "cave diver")
            and items[actor.id] != "cf_diver"
        )
        if fitted and (actor.scale != 1 or any(actor.rotation) or items_for_actor):
            raise ValueError("The fitted swim owns its scale, orientation and action.")
        obj = Object(
            id=actor.id,
            asset_id=items[actor.id],
            parameters=parameters(items[actor.id], actor.metadata),
            position=(0, 0, 0) if fitted else actor.position,
            performance="swim" if fitted else None,
            rotation=actor.rotation,
            scale=actor.scale,
            color=actor.material,
            travel_m=world.travel.get(actor.id, 0),
            contact_material=actor.physics.contact_material,
            mass_kg=actor.physics.mass if actor.physics.mode == "rigid" else None,
        )
        if actor.kind == "human":
            obj.interaction = {
                "concourse": "roller",
                "sorting": "guide",
                "cabin": "seated",
            }.get(beat.environment)
            if obj.interaction == "seated":
                seat = beat.subjects.index(actor.id)
                obj.position = (-(seat // 2) * 1.04, 0.69 * (-1) ** seat, 0)
        if obj.asset_id == "cf_route_line":
            scene["route"] = beat.route
            if not all(actor.metadata.get(k) for k in ("from", "to")):
                raise ValueError("Label both endpoints of the route.")
            scene["labels"] = [actor.metadata["from"], actor.metadata["to"]]
        objects.append(obj)
        if fitted:
            # Immersion keys the root and hand in the same water-space frame.
            # The old linear traverse would double the displacement.
            continue
        tracks.extend(actor.tracks)
        for authored in actor.tracks:
            if authored.channel in ("location", "rotation"):
                setattr(
                    after.entities[actor.id],
                    "position" if authored.channel == "location" else "rotation",
                    authored.keys[-1].value,
                )
        start_angle = actor.rotation[2]
        if obj.asset_id in ("cf_motor", "turbine"):
            # The rotor spins inside its housing. Never rotate the assembly at a cut.
            start_angle = float(actor.metadata.get("spin_angle", "0"))
        for e in items_for_actor:
            span = e.end - e.start
            if actor.kind == "human":
                if e.id in paths:
                    continue
                if (
                    e.action in ("sit", "pickup", "carry", "read", "rise")
                    and beat.environment != "office"
                ):
                    raise ValueError(
                        "Contact performance requires the calibrated office"
                    )
                contact = None
                if e.action == "reach" and e.anchor and e.target:
                    other = world.entities[e.target]
                    contact = tuple(
                        a + b
                        for a, b in zip(
                            other.position, other.anchors[e.anchor], strict=True
                        )
                    )
                    if dist(actor.position, contact) > 2:
                        raise ValueError("Interaction anchor outside reach")
                actions.append(
                    Action(
                        target=e.actor,
                        kind=e.action,
                        start=e.start,
                        end=e.end,
                        angle=e.amount if e.action == "turn" else 0,
                        blend=min(span * 0.36, 0.38),
                        contact=contact,
                    )
                )
            elif e.id in paths:
                path = paths[e.id]
                if len(path) > 2 and e.action == "drive":
                    raise ValueError(
                        "Vehicle path crosses an obstacle. Specify clear waypoints."
                    )
                obj.follow_path = True
                after.travel[actor.id] = after.travel.get(actor.id, 0) + sum(
                    dist(a, b) for a, b in pairwise(path)
                )
                cruise = (
                    e.start == 0
                    and e.end == duration
                    and len(path) == 2
                    and e.action in ("drive", "sail", "fly", "dive")
                )
                if cruise:
                    after.entities[e.actor].physics.velocity = tuple(
                        (b - a) / span for a, b in zip(path[0], path[-1])
                    )
                else:
                    after.entities[e.actor].physics.velocity = (0, 0, 0)
                rows = channels[e.actor, "location"]
                for i, point in enumerate(path):
                    rows[e.start + i * span / (len(path) - 1)] = (
                        point,
                        "linear" if cruise else "ease",
                    )
            elif e.action in ("rotate", "explode"):
                mechanical = obj.asset_id in ("cf_motor", "turbine")
                channel = "spin" if mechanical else "rotation"

                def value(angle, mechanical=mechanical, actor=actor):
                    return angle if mechanical else (*actor.rotation[:2], angle)

                rows = channels[e.actor, channel]
                rows[e.start] = (value(start_angle), "linear")
                start_angle += e.amount * tau
                rows[e.end] = (value(start_angle), "hold")
                if mechanical:
                    after.entities[e.actor].metadata["spin_angle"] = str(start_angle)
                else:
                    after.entities[e.actor].rotation = (
                        *actor.rotation[:2],
                        start_angle,
                    )
                if e.action == "explode":
                    out = channels[e.actor, "explode"]
                    for u, d in [(0, 0), (0.43, 1), (0.81, 1), (1, 0)]:
                        out[e.start + u * span] = (d, "ease")
        if (
            obj.asset_id == "aircraft"
            and obj.follow_path
            and actor.position[2] > 10
            and not any(t.target == actor.id and t.channel == "gear" for t in tracks)
        ):
            tracks.append(track(actor.id, "gear", (0, 1), (duration, 1)))
        if obj.asset_id == "ship" and obj.follow_path and beat.environment == "ocean":
            obj.wave_response = (
                actor.physics.wave_response
                if actor.physics.wave_response is not None
                else 0.87
            )
    tracks.extend(
        track(k, channel, *[(t, *values[t]) for t in sorted(values)])
        for (k, channel), values in channels.items()
    )
    human = any(e.kind == "human" for e in subjects)
    vehicle = any(e.kind == "vehicle" for e in subjects)
    env = beat.environment
    rig = {
        "estuary": "airfield",
        "ocean": "sunset" if beat.lighting == "Golden hour" else "airfield",
        "road": "airfield",
        "valley": "airfield",
        "settlement": "airfield",
        "airport": "airfield",
        "underwater": "underground",
        "space": "product",
        "laboratory": "corporate",
        "control_room": "factory",
        "office": "investigation",
    }.get(env, "product")
    natural = (
        env in ("airport", "road", "settlement", "valley", "desert", "district")
        and beat.lighting == "Daylight"
        and beat.weather == "clear"
        and beat.time_of_day in ("day", None)
    )
    if env == "boulevard":
        natural = True
    if natural:
        rig = "natural"
    scene["direction"].graphics = graphics
    return Scene(
        **scene,
        cinematic=True,
        objects=objects,
        template="character" if human else "vehicle" if vehicle else "engineering",
        environment=Environment(
            preset=env,
            water_entry=beat.water_entry,
            weather=beat.weather if beat.weather in ("clouds", "fog") else "clear",
            time_of_day=beat.time_of_day
            or ("sunset" if beat.lighting == "Golden hour" else "day"),
        ),
        lighting=Lighting(preset=beat.lighting),
        film=Film(
            rig=rig,
            weather=beat.weather
            if beat.weather in ("rain", "snow", "dust")
            else "clear",
            wind=min(1, scene["simulation"].ocean.wind / 16)
            if env == "ocean"
            else 0.6
            if beat.weather in ("rain", "snow", "dust")
            else 0,
            clouds=0.23 if natural else 0.94
            if beat.lighting == "Overcast" or beat.weather in ("rain", "snow")
            else 0.55
            if beat.weather == "clouds"
            else 0.18
            if env == "ocean"
            else 0,
            theme="engineering" if not human else "investigative",
            glow=0.09 if env == "space" else 0.03,
            exposure=0.1 if env == "ocean" else 0.36 if env == "settlement" else 0,
            vignette=0.1,
            haze=0.00082 if natural else 0.018
            if env == "underwater"
            else 0.018
            if beat.weather == "fog"
            else 0.002
            if env == "valley"
            else 0.003
            if env == "settlement"
            else 0,
        ),
        shots=cuts,
        camera=cuts[0].camera,
        tracks=tracks,
        actions=sorted(actions, key=lambda a: a.start),
    )


def compile_board(board, settings, assets, matched=None, model_plan=None):
    world = World(entities={e.id: e for e in board.entities})
    scenes = []
    changes = []
    previous = {}
    actors = []
    for e in board.entities:
        if e.kind == "human":
            index = len(actors)
            char = cast()[index % 3]
            char.id = "cast_" + str(index)
            char.name = e.subject.title() + f" {index + 1}"
            char.persona.collection = {
                "engineer": "industrial",
                "scientist": "medical",
            }.get(e.subject, "business")
            if any(
                e.id in b.subjects and b.environment == "settlement"
                for b in board.beats
            ):
                char.persona.collection = "jacket"
                char.persona.trousers = "#50382c"
                char.persona.accessories = []
                char.coat = ("#80402b", "#34534b", "#856538")[index % 3]
            if e.subject == "baggage handler":
                char.persona.collection = "industrial"
                char.persona.accessories = ["badge", "helmet"]
                char.coat = "#d48330"
                char.height = 1.8
            if e.subject == "boarding traveller":
                char.coat = (
                    "#15736d",
                    "#c6884a",
                    "#384763",
                    "#8e4557",
                    "#69573b",
                    "#515c43",
                    "#465867",
                    "#754950",
                )[index % 8]
                char.persona.accessories = ["watch"]
                char.height = 1.67 + 0.035 * (index % 6)
                char.persona.collection = ("casual", "jacket", "business", "formal")[
                    index % 4
                ]
            actors.append(char)
            assets[e.id] = char.id
    ocean = Swell()
    for beat in board.beats:
        ocean = beat.ocean or ocean
        after, paths, actions = world.advance(beat)
        links = sorted({previous[k] for k in beat.subjects if k in previous})
        previous.update(dict.fromkeys(beat.subjects, beat.id))
        role = world.entities[beat.subjects[0]]
        visual = {
            "human": "human",
            "vehicle": "vehicle",
            "machine": "technical",
            "environment": "geography",
        }.get(role.kind, "reconstruction")
        direction = Direction(
            subject=role.subject,
            action=", ".join(dict.fromkeys(e.action for e in beat.events))[:120]
            or "observe",
            visual=visual,
            fictional=board.classification == "Fictional",
            links=links,
        )
        scene = {
            "world": model_plan.model_copy(
                update={
                    "objects": [o for o in model_plan.objects if o.id in beat.subjects]
                }
            )
            if model_plan
            else None,
            "scene_id": beat.id,
            "chapter": beat.chapter,
            "title": beat.purpose,
            "purpose": beat.purpose,
            "duration_seconds": beat.duration,
            "direction": direction,
            "classification": "Illustrative"
            if direction.fictional
            else board.classification,
            "sources": [s.id for s in board.sources],
            "continuity": ", ".join(beat.subjects),
            "seed": beat.seed,
        }
        if beat.environment == "map":
            direction.graphics = (
                [
                    Graphic(
                        kind="label",
                        text="Survey route",
                        detail="Illustrative track"
                        if not direction.fictional
                        else "Fictional expedition",
                        start=0.3,
                        end=beat.duration - 0.3,
                        position=(0.06, 0.72),
                    )
                ]
                if beat.duration > 1.5
                else []
            )
            result = Scene(**scene, template="route", asset_id="land", route=beat.route)
        else:
            scene["simulation"] = describe(
                beat, world.entities, world.time, ocean, assets
            )
            result = stage(beat, assets, world, after, paths, actions, settings, scene)
        if matched:
            for obj in result.objects:
                if (beat.id, obj.id) in matched:
                    obj.clip_id, obj.motion = matched[beat.id, obj.id]
                    result.actions = [a for a in result.actions if a.target != obj.id]
        for transition in after.history:
            k = transition["actor"]
            if after.entities[k].physics.mode == "rigid":
                transition.pop("position", None)
            if any(
                e.id == transition["event"] and e.action == "orbit" for e in beat.events
            ):
                transition["position"] = list(after.entities[k].position)
        changes.append(
            {
                "beat": beat.id,
                "time": after.time,
                "travel_m": after.travel.copy(),
                "seed": beat.seed,
                "velocities": {
                    k: after.entities[k].physics.velocity
                    for k in beat.subjects
                    if k in after.travel
                },
                "events": after.history,
                "positions": {
                    k: after.entities[k].position
                    for k in beat.subjects
                    if after.entities[k].physics.mode != "rigid"
                },
                "bake_required": [
                    k
                    for k in beat.subjects
                    if after.entities[k].physics.mode == "rigid"
                ],
                "environment": beat.environment,
                "lighting": after.lighting,
                "weather": after.weather,
                "owners": after.owners,
            }
        )
        world = after
        scenes.append(result)
    return Project(
        name=board.objective,
        category="Cinematic study",
        scenes=scenes,
        characters=actors,
        settings=settings,
        style=board.style,
        sources=board.sources,
    ), changes
