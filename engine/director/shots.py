"""Shared constructors for shot lists and scene templates."""

from engine.core.models import Camera, Cue, Environment, Lighting, Scene, Shot, Track


def track(target, channel, *pairs):
    return Track(
        target=target,
        channel=channel,
        keys=[
            Cue(
                time=p[0],
                value=p[1] if isinstance(p[1], tuple) else (p[1], 0, 0),
                interpolation=p[2] if len(p) > 2 else "smooth",
            )
            for p in pairs
        ],
    )


def shots(target, duration, rows):
    result = []
    for index, (t, name, pos, end, lens, offset, *extras) in enumerate(rows):
        stop = rows[index + 1][0] if index + 1 < len(rows) else duration
        result.append(
            Shot(
                id=f"cut{index}",
                start=t,
                duration=stop - t,
                camera=Camera(
                    target=target,
                    preset=name,
                    position=pos,
                    end_position=end,
                    focal_length_mm=lens,
                    offset=offset,
                    **(extras[0] if extras else {}),
                ),
            )
        )
    return result


def scene(
    key, title, duration, template, env, lighting, actor, views, tracks, actions=()
):
    return Scene(
        scene_id=key,
        cinematic=True,
        template=template,
        title=title,
        asset_id=None,
        environment=Environment(preset=env),
        lighting=Lighting(preset=lighting),
        objects=[actor],
        continuity="Meridian / M-07 • fictional commissioning trial",
        shots=shots(actor.id, duration, views),
        tracks=tracks,
        actions=list(actions),
        duration_seconds=duration,
        seed=71,
    )
