"""Expand shorthand motion into ordinary validated tracks. Author keys always win."""

import math

from engine.core.models import Cue, Track


def stage_data(scene):
    data = scene.model_dump()
    d = scene.duration_seconds
    for o in scene.objects:
        x, y, z = o.position

        def add(channel, *rows, mode="smooth", o=o):
            if any(t.target == o.id and t.channel == channel for t in scene.tracks):
                return
            keys = [
                Cue(
                    time=t * d,
                    value=v if isinstance(v, tuple) else (v, 0, 0),
                    interpolation=mode,
                )
                for t, v in rows
            ]
            data["tracks"].append(
                Track(target=o.id, channel=channel, keys=keys).model_dump()
            )

        if o.animation == "explode":
            add("explode", (0, 0), (0.5, 1), (0.67, 1), (1, 0))
        if o.animation == "orbit":
            add(
                "rotation",
                (0, o.rotation),
                (1, (0, 0, math.tau + o.rotation[2])),
                mode="linear",
            )
        if o.asset_id in ("truck", "ship", "vehicle") and o.animation in (
            "drive",
            "cruise",
        ):
            add(
                "location",
                (0, o.position),
                (1, (x + d * (3 if o.asset_id == "ship" else 9), y, z)),
                mode="linear",
            )
        if o.asset_id == "aircraft" and o.animation != "static":
            lift = o.animation == "takeoff"
            flying = o.animation in ("bank", "cruise")
            base = max(z, 3.5 * o.scale + (39 if flying else 0))
            travel = d * (14 if o.animation == "taxi" else 54)
            add(
                "location",
                *(
                    (
                        t,
                        (
                            x + t * travel,
                            y,
                            base
                            + (max(0, t - 0.4) ** 2 * travel * 0.38 if lift else 0),
                        ),
                    )
                    for t in [i / 40 for i in range(41)]
                ),
                mode="linear",
            )
            add(
                "rotation",
                (0, o.rotation),
                (0.5, (0.32 if o.animation == "bank" else 0, -0.1 if lift else 0, 0)),
                (1, (0, -0.14 if lift else 0, 0)),
            )
            add("gear", (0, int(flying)), (0.62, int(flying)), (1, int(flying or lift)))
            add("power", (0, 0), (1, travel * 2 if not flying else 0), mode="linear")
    return data
