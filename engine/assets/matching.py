"""Only a solitary, reviewed full-beat gesture may replace Atlas staging automatically."""

from engine.assets import library
from engine.assets.intelligence import classification, rights, terms
from engine.core.models import MotionOptions
from engine.renderer.stage.skeleton import CORE, assignments, problems

# Every exact joint addressed by the fitted performance module. Ordinary FK
# clips use canonical names and have no dependency on this particular suit.
FIELD_JOINTS = {"root", "head", "neck02", *(f"spine0{i}" for i in range(1, 6))}
for side in (".L", ".R"):
    FIELD_JOINTS.update(("wrist" + side, "foot" + side))
    FIELD_JOINTS.update(
        f"{name}0{i}{side}"
        for name in ("upperleg", "lowerleg", "upperarm", "lowerarm")
        for i in (1, 2)
    )
    FIELD_JOINTS.update(
        f"finger{i}-{j}{side}" for i in range(2, 6) for j in range(1, 4)
    )


def checked_roles(asset, manual=None):
    """Preflight the same roles and ancestry that the Blender transfer requires."""
    if not asset.hierarchy or set(asset.bones) != set(asset.hierarchy):
        raise ValueError(f"Reimport {asset.name} to inspect its bone hierarchy.")
    roles = assignments(asset.hierarchy, manual)
    issues = problems(asset.hierarchy, roles)
    if issues:
        raise ValueError(f"{asset.name} has an incompatible rig. " + ". ".join(issues))
    return roles


def actor_roles(actor, performance):
    if (
        not actor
        or actor.category != "model"
        or actor.skeleton != "humanoid"
        or not actor.polygons
        or not actor.bones
        or actor.rig_issues
        or actor.skin_audit.get("status") not in ("pass", "review")
        or not actor.skin_audit.get("skinned_meshes")
        or actor.skin_audit.get("control_constraints")
    ):
        raise ValueError(
            "Choose an imported humanoid model with a verified, deformable FK rig for this motion."
        )
    if performance and (
        "field-suit" not in actor.tags
        or len(actor.bones) != 163
        or not FIELD_JOINTS.issubset(actor.bones)
        or actor.skin_audit.get("fit", "field-1") != "field-1"
    ):
        raise ValueError(
            "Fitted performance requires the compatible 163-bone field-suit rig."
        )
    return checked_roles(actor)


def check_transfer(clip, options, target, scene_seconds, settings):
    if (
        not clip.animations
        or not clip.bones
        or clip.category not in ("model", "animation")
        or (target and (clip.skeleton != "humanoid" or clip.rig_issues))
    ):
        raise ValueError("Expected a skeletal motion asset")
    if not options:
        if not target and clip.location.casefold().endswith(".bvh"):
            # The legacy preview mannequin permits partial BVH transfers.
            roles = assignments(clip.bones)
            if "Pelvis" not in roles or len(roles) < 2:
                raise ValueError("Need Hips/Pelvis and at least one mapped joint")
            return
        checked_roles(clip)
        return
    if options.action and options.action not in clip.animations:
        raise ValueError("Unknown motion action")
    if len(clip.animations) > 1 and not options.action:
        raise ValueError("Choose the skeletal action to transfer.")
    name = options.action or clip.animations[0]
    duration = clip.clip_seconds.get(name, 0)
    stop = options.stop if options.stop is not None else duration
    if duration <= 0 or options.start >= duration or stop > duration + 0.0001:
        raise ValueError("Trim must be within the inspected motion action.")
    if (
        settings.delivery in ("study", "production")
        and not options.loop
        and (stop - options.start) / options.speed + 1 / settings.fps < scene_seconds
    ):
        raise ValueError(
            "Motion ends before the last frame. Trim the shot or explicitly loop the action."
        )
    names = {raw: role for role, raws in (target or {}).items() for raw in raws}
    manual = {}
    for src, dst in options.mapping.items():
        role = names.get(dst, dst)
        if target and role not in target:
            raise ValueError(f"Unknown mapping {src} to {dst}")
        manual[src] = role
    if not target and not clip.hierarchy and not manual:
        # Atlas catalogues predating hierarchy evidence can still supply
        # canonical clips. Blender validates ancestry on the actual file.
        roles = assignments(clip.bones)
        if CORE.issubset(roles) and all(len(names) == 1 for names in roles.values()):
            return
    checked_roles(clip, manual)


def candidates(entity, beat, event, available):
    rows = []
    for a in available:
        if not (
            a.approved
            and rights(a)
            and classification(a) not in ("rejected", "placeholder")
            and a.skin_audit.get("status") != "failed"
            and a.skeleton == "humanoid"
            and not a.rig_issues
            and entity.kind == "human"
        ):
            continue
        mapped = assignments(a.bones)
        if any(len(names) != 1 for names in mapped.values()) or not CORE.issubset(
            mapped
        ):
            continue
        if a.hierarchy and (
            set(a.hierarchy) != set(a.bones) or problems(a.hierarchy, mapped)
        ):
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
