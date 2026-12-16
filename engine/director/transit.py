"""Controlled travel instructions. Each cue lowers into the normal Board."""

import re

from engine.core.models import Camera
from engine.core.semantic import Beat, Board, Entity, Event, Physics
from engine.director.screenplay import layout

CITIES = {
    "london": (-0.128, 51.507),
    "paris": (2.352, 48.857),
    "berlin": (13.405, 52.52),
    "rome": (12.496, 41.903),
    "madrid": (-3.704, 40.417),
    "lisbon": (-9.14, 38.72),
    "oslo": (10.75, 59.91),
    "amsterdam": (4.90, 52.37),
}


def travel_board(brief):
    if not re.search(
        r"(?i)\b(baggage|boarding|luggage|aircraft cabin|apron traffic|route map|city street)\b",
        brief.prompt,
    ):
        return None
    if brief.world is not None:
        raise ValueError(
            "Route travel and custom world modelling in separate instructions."
        )
    rows, intro, _ = layout(brief)
    entities = {}
    beats = []
    positions = {}

    def add(key, kind, subject, xyz=(0, 0, 0), **kw):
        if key not in entities:
            entities[key] = Entity(
                id=key, kind=kind, subject=subject, position=xyz, **kw
            )
            positions[key] = xyz
        subjects.append(key)
        return key

    for i, row in enumerate(rows):
        t = row.text.lower()
        if re.search(
            r"\b(crash|emergency|historical|actual|verified|real[- ]world|night|rain|snow|storm|helicopter|animal|child|children|running|runs|dogs?|cats?|trains?|bicycles?|bus|buses|crashes|staircase|escalator|escalators|elevator|unloading|stowing|photorealistic)\b",
            t,
        ):
            raise ValueError(
                "Travel studies support ordinary illustrative daylight with adult actors only."
            )
        duration = row.duration
        subjects, events = [], []
        route = []

        def act(
            k,
            action,
            end=None,
            start=0,
            destination=None,
            *,
            events=events,
            i=i,
            duration=duration,
        ):
            events.append(
                Event(
                    id=f"move{i}_{len(events)}",
                    actor=k,
                    action=action,
                    start=start,
                    end=end or duration,
                    destination=destination,
                )
            )
            if destination is not None:
                positions[k] = destination

        def move(k, rate, delay=0, *, duration=duration, act=act):
            x, y, z = positions[k]
            act(
                k,
                "walk"
                if entities[k].kind == "human"
                else "fly"
                if k == "liner"
                else "drive",
                start=delay,
                destination=(x + rate * (duration - delay), y, z),
            )

        if "route map" in t:
            env = "chartroom"
            names = re.findall(r"\b(" + "|".join(CITIES) + r")\b", t)
            if len(names) != 2 or len(set(names)) != 2:
                raise ValueError(
                    "Name two distinct supported European cities for the illustrative route map."
                )
            route = [CITIES[n] for n in names]
            key = add(
                f"line{i}",
                "object",
                "route line",
                metadata={"from": names[0].title(), "to": names[1].title()},
            )
            act(key, "trace")
            camera = Camera(
                target=key,
                preset="Top down",
                position=(0, -0.001, 12),
                end_position=(0, -0.001, 10.75),
                focal_length_mm=40,
            )
        elif "cabin" in t:
            env = "cabin"
            count = re.search(r"\b(\d+) (?:adult )?(?:passengers?|travellers?)", t)
            n = int(count[1]) if count else 6
            if not 1 <= n <= 8:
                raise ValueError("The cabin has 1–8 animated aisle passengers.")
            for j in range(n):
                key = add(f"traveller{j}", "human", "boarding traveller")
                act(
                    key,
                    "look" if j % 2 else "nod",
                    duration * (0.7 + 0.045 * j),
                    duration * (0.06 + 0.07 * j),
                )
            camera = Camera(
                target=subjects[0],
                preset="Dolly in",
                position=(3.45, 0, 1.54),
                end_position=(1.65, 0, 1.26),
                offset=(0, -0.69, 0.19),
                focal_length_mm=29,
                follow=False,
            )
        elif "conveyor" in t or "baggage handling" in t:
            env = "sorting"
            key = add("loader", "human", "baggage handler")
            act(key, "reach", duration * 0.73, duration * 0.23)
            belt = add("belt", "machine", "luggage conveyor", (0.52, 0, 0.63))
            act(belt, "convey")
            camera = Camera(
                target=key,
                preset="Medium",
                position=(2.9, -2.56, 1.65),
                end_position=(2, -1.93, 1.34),
                offset=(0.27, 0, 0.065),
                focal_length_mm=29,
            )
        elif re.search(r"\b(boarding|luggage|suitcases?)\b", t):
            env = "concourse"
            count = re.search(r"\b(\d+) (?:adult )?(?:passengers?|travellers?)", t)
            n = int(count[1]) if count else 4
            if not 1 <= n <= 8 or not 3 <= duration <= 24:
                raise ValueError(
                    "Boarding supports 1–8 adults and 3–24 seconds per walk."
                )
            for j in range(n):
                key = add(
                    f"traveller{j}",
                    "human",
                    "boarding traveller",
                    (-duration * 0.45 - 1.8 * j, 0.16 * (j % 2), 0),
                    physics=Physics(radius=0.38),
                )
                move(key, (1.08 - 0.036 * j) * (0.85 if "slow" in t else 1), 0.1 * j)
            camera = Camera(
                target=subjects[0],
                preset="Tracking shot",
                position=(2.65, -3.25, 1.08),
                end_position=(1.18, -3.1, 1.28),
                offset=(-0.65, 0, 0.04),
                lag=0.045,
                focal_length_mm=32,
            )
        elif "city street" in t:
            env = "boulevard"
            for j in range(3):
                key = add(
                    f"traffic{j}",
                    "vehicle",
                    "car",
                    (-16 - 14 * j, 0, 0),
                    material=("#ded9c8", "#934b37", "#246173")[j],
                )
                move(key, 5.4 - 0.23 * j)
            camera = Camera(
                target=subjects[0],
                preset="Tracking shot",
                position=(6, -11, 2.5),
                end_position=(-3, -12, 3.7),
                offset=(0, 0, 1),
                focal_length_mm=39,
            )
        elif re.search(r"\b(airport|aircraft|apron|airliner)\b", t):
            env = "airport"
            if re.search(r"\b(landing|takeoff|take.off|flying|climbing|flies)\b", t):
                raise ValueError(
                    "Use the separate aircraft flight provider for airborne motion."
                )
            key = add("liner", "vehicle", "passenger aircraft", (-52, 0, 3.525))
            move(key, 5.2)
            key2 = add("ops", "vehicle", "truck", (-64, 30, 0), material="#dda031")
            move(key2, 6.7)
            if "aerial" in t or "establish" in t:
                camera = Camera(
                    target=key,
                    preset="Aerial",
                    position=(-42, -115, 91),
                    end_position=(13, -92, 54),
                    offset=(0, 32, 0),
                    focal_length_mm=34,
                )
            else:
                camera = Camera(
                    target=key,
                    preset="Tracking shot",
                    position=(44, -48, 6.5),
                    end_position=(12, -55, 2.2),
                    offset=(1, 0, 0.9),
                    focal_length_mm=45,
                    lag=0.08,
                )
        else:
            raise ValueError(
                f"No travel movement registered for {row.text[:80]}. Split unrelated subjects into separate projects."
            )
        if env == "concourse" and any(positions[k][0] > 29 for k in subjects):
            raise ValueError("The queue leaves this terminal. Shorten the walk.")
        if env == "boulevard" and positions["traffic0"][0] > 100:
            raise ValueError(
                "The lead car leaves the dressed street. Shorten the drive."
            )
        if env == "sorting" and sum(b.environment == env for b in beats):
            raise ValueError(
                "Split conveyor angles into cuts of the same take to keep belt time."
            )
        if env in ("sorting", "cabin") and duration < 3:
            raise ValueError("Allow at least three seconds for the interaction.")
        lens = re.search(r"\b(\d+)\s*mm\b", t)
        if lens:
            camera = Camera.model_validate(
                {**camera.model_dump(), "focal_length_mm": int(lens[1])}
            )
        if re.search(r"\b(reduce camera (?:motion|movement)|less camera travel)\b", t):
            camera.end_position = tuple(
                (a + b) / 2 for a, b in zip(camera.position, camera.end_position)
            )
        if (
            re.search(r"\b(lower camera|lower the camera|low.angle)\b", t)
            and env != "chartroom"
        ):
            for attr in ("position", "end_position"):
                x, y, z = getattr(camera, attr)
                setattr(camera, attr, (x, y, max(0.42, 0.76 * z)))
        beats.append(
            Beat(
                id=f"part{i + 1:03}",
                chapter=row.chapter,
                purpose=row.text[:120],
                environment=env,
                duration=duration,
                subjects=subjects,
                events=events,
                lighting="Daylight",
                time_of_day="day",
                seed=77,
                cameras=[camera],
                route=route,
            )
        )
    return Board(
        objective=(intro or "Departure · travel study")[:120],
        entities=list(entities.values()),
        beats=beats,
        style=brief.style,
        classification="Fictional",
    )
