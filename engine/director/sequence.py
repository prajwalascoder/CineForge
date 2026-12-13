"""Editorial beats expressed in seconds. The scene owns all persistent motion."""

from dataclasses import dataclass

from engine.core.models import Camera, Scene, Shot


@dataclass(frozen=True)
class Beat:
    role: str
    subject: str
    framing: str
    movement: float = 0.5
    detail: float = 0.5
    emphasis: float = 0.5
    override: Camera | None = None


def sequence(scene: Scene, beats: list[Beat], pace=1.0, fps=24):
    if not beats or not 0.5 <= pace <= 2:
        raise ValueError("Provide beats and pace in [0.5,2]")
    weights = []
    sizes = {
        "Establishing": 0,
        "Wide": 1,
        "Tracking shot": 2,
        "Medium": 2,
        "Over shoulder": 3,
        "Close-up": 4,
        "Detail": 5,
        "Extreme close-up": 6,
    }
    base = {
        "establish": 4.5,
        "introduction": 3.2,
        "action": 3.4,
        "insert": 1.5,
        "reaction": 2.1,
        "explanation": 5.7,
        "conclusion": 4.1,
    }
    previous = None
    for b in beats:
        if b.subject not in {o.id for o in scene.objects} or b.role not in base:
            raise ValueError("Unknown beat or subject")
        if any(not 0 <= v <= 1 for v in (b.emphasis, b.movement, b.detail)):
            raise ValueError("Use normalized pacing factors")
        if b.override and b.override.target != b.subject:
            raise ValueError("Override changes subject")
        if previous and b.subject == previous.subject:
            if b.framing == previous.framing and not b.override:
                raise ValueError(
                    "Potential jump cut. Vary subject size or specify a new angle."
                )
            if (
                b.override
                and previous.override
                and b.override.position
                and previous.override.position
                and b.override.follow
                and previous.override.follow
                and b.override.position[1] * previous.override.position[1] < 0
            ):
                raise ValueError("Reversed screen direction across cut")
        previous = b
        weights.append(
            base[b.role]
            * (0.65 + b.emphasis + 0.8 * b.detail + 0.4 * b.movement) ** pace
        )
    n = round(scene.duration_seconds * fps)
    bounds = [
        round(n * sum(weights[:i]) / sum(weights)) for i in range(len(weights) + 1)
    ]
    cuts = []
    for i, b in enumerate(beats):
        if bounds[i + 1] - bounds[i] < fps * 0.5:
            raise ValueError("Not enough time for readable cuts")
        lens = 32 + sizes.get(b.framing, 2) * 6
        cam = b.override or Camera(
            preset=b.framing,
            target=b.subject,
            compose=True,
            focal_length_mm=lens,
            lag=0.08 if b.movement else 0,
        )
        t = bounds[i] / fps
        stop = bounds[i + 1] / fps if i + 1 < len(beats) else scene.duration_seconds
        cuts.append(Shot(id=f"{b.role}_{i}", start=t, duration=stop - t, camera=cam))
    return Scene.model_validate({**scene.model_dump(), "shots": cuts})
