"""Deterministic staging on a flat walkable surface with serializable stop states."""

from heapq import heappop, heappush
from itertools import pairwise
from math import atan2, degrees, dist, pi, radians

from pydantic import Field
from shapely.geometry import LineString, Point, box

from engine.core.models import ID, Model
from engine.core.semantic import Beat, Entity
from engine.director.blocking import Performance


def route(a, b, obstacles, radius):
    """Shortest visible polyline around expanded footprints. Reject blocked endpoints."""
    if a[2] != b[2]:
        raise ValueError("Ground navigation needs level endpoints")
    walls = []
    points = [a, b]
    for x, y, u, v in obstacles:
        if u <= x or v <= y:
            raise ValueError("Invalid obstacle bounds")
        wall = box(x - radius, y - radius, u + radius, v + radius)
        if any(wall.covers(Point(p[:2])) for p in (a, b)):
            raise ValueError("Path endpoint inside obstacle clearance")
        walls.append(wall)
        points.extend((i, j, a[2]) for i, j in wall.exterior.coords[:-1])
    queue = [(0, 0, [a])]
    seen = set()
    while queue:
        length, i, path = heappop(queue)
        if i == 1:
            return path
        if i in seen:
            continue
        seen.add(i)
        for j, p in enumerate(points):
            if j in seen:
                continue
            line = LineString([points[i][:2], p[:2]])
            if not any(line.relate_pattern(w, "T********") for w in walls):
                heappush(queue, (length + dist(points[i], p), j, [*path, p]))
    raise ValueError("No walkable route")


def locomotion(actor, event, path):
    performance = Performance(actor.id, actor.position)
    performance.heading = actor.rotation[2]
    turns = []
    legs = []
    heading = performance.heading
    for a, b in pairwise(path):
        angle = atan2(b[1] - a[1], b[0] - a[0])
        delta = (angle - heading + pi) % (2 * pi) - pi
        turns.append(degrees(delta))
        legs.append(dist(a, b))
        heading = angle
    travel = event.end - event.start - sum(0.55 for angle in turns if abs(angle) > 1e-5)
    if travel <= 0 or sum(legs) < 0.01:
        raise ValueError("Allow more travel time or move the destination")
    t = event.start
    for i, (angle, length) in enumerate(zip(turns, legs, strict=True)):
        if abs(angle) > 1e-5:
            performance.add("turn", t, t + 0.55, angle=angle, blend=0.2)
            t += 0.55
        stop = event.end if i == len(legs) - 1 else t + travel * length / sum(legs)
        performance.add(
            event.action,
            t,
            stop,
            distance=length,
            blend=min(0.28, (stop - t) / 3),
            gait="normal",
        )
        t = stop
    actor.rotation = (*actor.rotation[:2], performance.heading)
    return performance.compile()[0]


class World(Model):
    travel: dict[str, float] = Field(default_factory=dict)
    time: float = 0
    entities: dict[ID, Entity]
    owners: dict[ID, ID] = Field(default_factory=dict)
    completed: set[ID] = Field(default_factory=set)
    lighting: str = "Studio"
    weather: str = "clear"
    environment: str = "studio"
    door: float = 0
    history: list[dict] = Field(default_factory=list)

    def advance(self, beat: Beat):
        # Validate the entire queue against a private snapshot before publishing.
        state = self.model_copy(deep=True)
        state.history = []
        state.environment, state.lighting, state.weather = (
            beat.environment,
            beat.lighting,
            beat.weather,
        )
        if state.environment != self.environment:
            state.door = 0
        busy = {}
        paths = {}
        clips = []
        queue = sorted(beat.events, key=lambda e: (e.start, e.id))
        pending = []

        def finish(until):
            while pending and pending[0][0] <= until:
                _, _, event = heappop(pending)
                actor = state.entities[event.actor]
                if event.action == "pickup":
                    state.owners[event.target or "dossier"] = actor.id
                if event.action == "handover":
                    state.owners[event.target] = event.recipient
                if event.action in ("open", "close"):
                    state.door = float(event.action == "open")
                if event.action == "turn":
                    actor.rotation = (
                        *actor.rotation[:2],
                        actor.rotation[2] + radians(event.amount),
                    )
                if event.destination:
                    actor.position = event.destination
                actor.behavior = {
                    "sit": "seated",
                    "pickup": "holding",
                    "carry": "holding",
                    "read": "holding",
                    "rotate": "rotating",
                }.get(event.action, "idle")
                state.completed.add(event.id)
                state.history.append(
                    {
                        "beat": beat.id,
                        "at": state.time + event.end,
                        "event": event.id,
                        "actor": actor.id,
                        "position": list(actor.position),
                        "rotation": list(actor.rotation),
                        "state": actor.behavior,
                        "owners": dict(state.owners),
                        "door": state.door,
                    }
                )

        for e in queue:
            finish(e.start)
            if e.id in state.completed or set(e.after) - state.completed:
                raise ValueError(f"{e.id}: duplicate event or incomplete prerequisite")
            actor = state.entities[e.actor]
            resources = [actor.id]
            if e.target and e.anchor:
                if e.anchor not in state.entities[e.target].anchors:
                    raise ValueError(f"{e.id}: missing {e.anchor} anchor")
                resources.append((e.target, e.anchor))
            if e.action in ("pickup", "handover"):
                resources.append(e.target or "dossier")
            if e.action == "handover":
                if (
                    not e.recipient
                    or e.recipient == e.actor
                    or state.owners.get(e.target) != actor.id
                ):
                    raise ValueError("Handover requires the owner and a recipient")
                receiver = state.entities[e.recipient]
                if (
                    receiver.kind != "human"
                    or dist(actor.position, receiver.position) > 1.35
                    or e.recipient in state.owners.values()
                ):
                    raise ValueError("No free hand in reach")
                resources.append(e.recipient)
            if any(busy.get(k, 0) > e.start for k in resources):
                raise ValueError(f"{e.id}: resource reservation conflict")
            busy.update(dict.fromkeys(resources, e.end))
            if e.action == "pickup" and (
                (e.target or "dossier") in state.owners
                or actor.id in state.owners.values()
            ):
                raise ValueError("Object or hands already occupied")
            if (
                e.action in ("read", "carry")
                and state.owners.get(e.target or "dossier") != actor.id
            ):
                raise ValueError("Pick up the document first")
            if (e.action == "rise") != (actor.behavior == "seated") and e.action in (
                "sit",
                "walk",
                "rise",
                "run",
            ):
                raise ValueError("Invalid seated transition")
            if e.action in ("walk", "run", "drive", "sail", "fly", "dive"):
                if not e.destination:
                    raise ValueError("Specify a destination")
                if e.action in ("walk", "run", "drive"):
                    walls = list(beat.obstacles)
                    for k in beat.subjects:
                        other = state.entities[k]
                        if k == e.actor or other.physics.collision == "none":
                            continue
                        x, y, _ = other.position
                        r = other.physics.radius
                        walls.append((x - r, y - r, x + r, y + r))
                    path = route(
                        actor.position, e.destination, walls, actor.physics.radius
                    )
                else:
                    path = [actor.position, e.destination]
                paths[e.id] = path
                if actor.kind == "human":
                    clips.extend(locomotion(actor, e, path))
                else:
                    a, b = path[-2:]
                    actor.rotation = (0, 0, atan2(b[1] - a[1], b[0] - a[0]))
            elif e.destination:
                raise ValueError("Unexpected destination on a stationary event")
            for _, _, other in pending:
                if e.id in paths and other.id in paths:
                    left, right = paths[e.id], paths[other.id]
                    # The line proxy is planar. Reject disjoint vertical slabs first.
                    clearance = (
                        actor.physics.radius
                        + state.entities[other.actor].physics.radius
                    )
                    if max(p[2] for p in left) + clearance <= min(
                        p[2] for p in right
                    ) or max(p[2] for p in right) + clearance <= min(
                        p[2] for p in left
                    ):
                        continue
                    # The swept paths of a queue can overlap without two travellers
                    # occupying the same point. A leading +X walker starts no later,
                    # finishes together and covers at least as much distance. Reserve
                    # another stride for nonlinear footfall timing.
                    if len(left) == len(right) == 2 and e.action == other.action in (
                        "walk",
                        "drive",
                    ):
                        if (
                            left[0][1:] == left[1][1:]
                            and right[0][1:] == right[1][1:]
                            and e.start >= other.start
                            and e.end == other.end
                            and 0 < left[1][0] - left[0][0] <= right[1][0] - right[0][0]
                            and right[0][0] - left[0][0]
                            >= clearance + (1 if e.action == "walk" else 5)
                            and (e.action == "walk" or not e.start)
                        ):
                            continue
                    if (
                        LineString([p[:2] for p in left]).distance(
                            LineString([p[:2] for p in right])
                        )
                        < actor.physics.radius
                        + state.entities[other.actor].physics.radius
                    ):
                        raise ValueError(
                            "Concurrent paths overlap. Stagger the movement."
                        )
            heappush(pending, (e.end, e.id, e))
        finish(beat.duration)
        state.time += beat.duration
        return state, paths, clips
