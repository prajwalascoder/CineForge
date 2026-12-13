"""Only a solitary, reviewed full-beat gesture may replace Atlas staging automatically."""

from engine.assets import library
from engine.assets.intelligence import rights, terms
from engine.core.models import MotionOptions
from engine.renderer.stage.skeleton import CORE, canonical


def candidates(entity, beat, event, available):
    rows = []
    for a in available:
        if not (
            a.approved
            and rights(a)
            and a.skeleton == "humanoid"
            and not a.rig_issues
            and entity.kind == "human"
        ):
            continue
        mapped = [canonical(name) for name in a.bones if canonical(name)]
        if len(set(mapped)) != len(mapped) or not CORE.issubset(mapped):
            continue
        tags = {terms(t) for t in a.tags}
        required = [
            f"{key} {entity.metadata[key]}"
            for key in ("direction", "start_pose", "end_pose", "speed")
            if key in entity.metadata
        ]
        if not all(terms(t) in tags for t in required):
            continue
        if (
            any(tag.startswith("environment ") for tag in tags)
            and terms("environment " + beat.environment) not in tags
        ):
            continue
        if event.anchor and terms("anchor " + event.anchor) not in tags:
            continue
        for clip in a.animations:
            if event.action not in terms(clip).split() and not (
                len(a.animations) == 1 and event.action in tags
            ):
                continue
            rate = a.clip_seconds.get(clip, 0) / (event.end - event.start)
            if 0.75 <= rate <= 1.33 and len(clip) <= 120:
                rows.append((abs(1 - rate), a.id, clip, rate))
    return sorted(rows)


def adapt(board, available, needs):
    matched = {}
    actors = {e.id: e for e in board.entities}
    for beat in board.beats:
        for event in beat.events:
            n = needs[event.actor]
            options = (
                candidates(actors[event.actor], beat, event, available)
                if n.kind == "human"
                else []
            )
            label = f"{beat.id} · {event.action}"
            if n.kind == "animal":
                n.animation.append(label + " · species motion adapter missing")
            elif (
                options
                and event.action in ("wave", "nod", "look")
                and not event.target
                and not event.start
                and event.end == beat.duration
                and sum(e.actor == event.actor for e in beat.events) == 1
            ):
                for _, key, name, rate in options:
                    a, path = library.fetch(key)
                    if path.is_file() and library.sha(path) == a.checksum:
                        matched[beat.id, event.actor] = (
                            key,
                            MotionOptions(action=name, speed=rate, in_place=True),
                        )
                        n.animation.append(
                            f"{label} · Atlas transfer {name} at {rate:.2f}×"
                        )
                        n.dependencies.append(key)
                        break
                else:
                    n.animation.append(label + " · procedural, clip file missing")
            else:
                n.animation.append(
                    label + (" · procedural" if n.selected else " · unresolved")
                )
    return matched
