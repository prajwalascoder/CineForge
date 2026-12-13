"""Compile linked performance beats into the existing flat scene contract."""

from dataclasses import dataclass
from math import cos, dist, radians, sin

from engine.core.models import Action, Cue, Track


@dataclass(frozen=True)
class Link:
    clip: Action
    pose_in: str
    pose_out: str
    origin: tuple
    end: tuple
    needs: tuple
    produces: tuple


class Performance:
    def __init__(self, actor, origin):
        self.actor = actor
        self.point = origin
        self.pose = "standing"
        self.heading = 0
        self.cursor = 0
        self.flags = set()
        self.links = []
        self.holding = False
        self.channels = {}

    def cue(self, target, channel, t, value):
        vector = value if isinstance(value, tuple) else (value, 0, 0)
        self.channels.setdefault((target, channel), []).append(
            Cue(time=t, value=vector, interpolation="ease")
        )

    def add(
        self,
        kind,
        start,
        end,
        *,
        needs=(),
        produces=(),
        contact=None,
        blend=0.39,
        distance=0,
        **opts,
    ):
        if kind == "pickup" and self.holding:
            raise ValueError("Hands already occupied")
        if kind in ("read", "carry") and not self.holding:
            raise ValueError("Hands empty")
        if self.holding and kind in ("reach", "wave", "hold", "point", "type"):
            raise ValueError("File occupies both hands")
        if self.cursor > start or end <= start:
            raise ValueError("Overlapping performance links")
        if set(needs) - self.flags:
            raise ValueError(
                f"Missing conditions for {kind}: {set(needs) - self.flags}"
            )
        if (kind == "rise" and self.pose != "seated") or (
            self.pose == "seated" and kind in ("walk", "run", "turn", "sit")
        ):
            raise ValueError("Incompatible entry pose")
        if end - start < blend * 2:
            raise ValueError("Transition windows overlap")
        clip = Action(
            target=self.actor,
            kind=kind,
            start=start,
            end=end,
            distance=distance,
            blend=blend,
            contact=contact,
            **opts,
        )
        point = self.point
        if kind in ("walk", "run"):
            if distance / (end - start) > (4 if kind == "run" else 2):
                raise ValueError("Walk requires more time")
            point = (
                point[0] + cos(self.heading) * distance,
                point[1] + sin(self.heading) * distance,
                point[2],
            )
        if kind == "turn":
            self.heading += radians(clip.angle or 90)
            if abs(self.heading) < 1e-9:
                self.heading = 0
        if contact == "chair" and dist(point, (0.4, 0, 0)) > 0.025:
            raise ValueError("Unaligned chair")
        if contact == "handle":
            if dist(point, (-3.57, -0.77, 0)) > 0.12:
                raise ValueError("Outside handle reach")
            t = start + blend + 0.18
            self.cue("set", "door", 0, 0)
            self.cue("set", "door", t, 0)
            self.cue("set", "door", t + 1.87, 1)
            self.flags.add("opened")
        pose = {"sit": "seated", "rise": "standing"}.get(kind, self.pose)
        self.links.append(
            Link(clip, self.pose, pose, self.point, point, needs, produces)
        )
        if kind == "pickup":
            self.holding = True
        self.point, self.pose = point, pose
        self.cursor = end
        self.flags.update(produces)
        return self

    def step_aside(self, y, start, end):
        if (
            not self.links
            or self.pose != "standing"
            or start < self.cursor
            or end <= start
            or self.heading
        ):
            raise ValueError("No time for lateral step")
        x0 = self.links[0].origin[0]
        self.cue(self.actor, "location", start, (x0, self.point[1], 0))
        self.cue(self.actor, "location", end, (x0, y, 0))
        self.point = (self.point[0], y, 0)
        self.cursor = end
        return self

    def compile(self):
        return [k.clip for k in self.links], [
            Track(target=k[0], channel=k[1], keys=v) for k, v in self.channels.items()
        ]

    def interrupt(self, at, kind, end, **opts):
        """Brake the latest active clip to rest, preserving its authored mean pace.

        Compile-time interruption only. Contacts and seated transitions must finish.
        """
        if not self.links:
            raise ValueError("Nothing to interrupt")
        last = self.links[-1]
        c = last.clip
        if (
            c.kind
            not in ("walk", "stand", "turn", "look", "wave", "nod", "listen", "point")
            or c.end != self.cursor
            or not c.start < at < c.end
        ):
            raise ValueError("Clip cannot be interrupted here")
        from copy import deepcopy

        candidate = deepcopy(self)
        candidate.links.pop()
        candidate.point = last.origin
        candidate.cursor = c.start
        candidate.pose = last.pose_in
        candidate.flags.difference_update(last.produces)
        ratio = (at - c.start) / (c.end - c.start)
        angle = c.angle
        if c.kind == "turn":
            candidate.heading -= radians(angle or 90)
            angle = (angle or 90) * ratio
        candidate.add(
            c.kind,
            c.start,
            at,
            distance=c.distance * ratio,
            gait=c.gait,
            angle=angle,
            blend=c.blend,
            needs=last.needs,
        )
        candidate.add(kind, at, end, **opts)
        self.__dict__.update(candidate.__dict__)
        return self
