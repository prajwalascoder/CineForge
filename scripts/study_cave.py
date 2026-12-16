"""Edit the director's world plan for a dry approach and a skinned underwater performance."""

import json
from math import pi

from engine.assets import library
from engine.core.config import ROOT
from engine.core.models import Camera, Object, Project, Scene, Shot, Surface
from engine.director.universal import Brief, propose


def maps(folder) -> dict[str, Surface]:
    from engine.assets.materials import TERRAIN_ROLES, import_materials

    return import_materials(
        folder / "assets", ("mud", "rock"), TERRAIN_ROLES, ingest=library.ingest
    )


def route(folder, asset, task):
    surfaces = maps(folder)

    def source(name, duration):
        data = json.loads((ROOT / "templates" / "phase75" / f"{name}.json").read_text())
        data["duration"] = duration
        data["settings"]["samples"] = 3
        result = propose(Brief.model_validate(data))
        if not result.project:
            raise ValueError(result.checks)
        s = result.project.scenes[0]
        s.film.surfaces = surfaces
        s.film.shadows = 0.018
        s.film.contrast = 0.98
        return result.project

    def camera(start, pos, end, aim, lens, moving=False, finish=None):
        return Shot(
            id=f"cut{round(start * 12)}",
            start=start,
            camera=Camera(
                target="operator",
                position=pos,
                end_position=end,
                follow=moving,
                offset=aim,
                end_offset=finish,
                focal_length_mm=lens,
            ),
        )

    def actor(kind, name, duration, place, cameras):
        base = source("thailand", duration)
        s = base.scenes[0]
        s.title = name
        s.scene_id = kind
        s.direction = None
        s.tracks = []
        s.objects = [
            Object(
                id="operator",
                asset_id=asset.id,
                performance=kind,
                position=place,
                rotation=(0, 0, 0 if kind == "swim" else pi / 2),
            )
        ]
        spec = s.world.objects[0]
        spec.id = "operator"
        spec.subject = "Fitted field operator"
        spec.asset_id = asset.id
        spec.method = "local"
        spec.position = place
        spec.checksum = asset.checksum
        spec.dimensions = tuple(asset.dimensions)
        spec.triangles_estimate = asset.polygons
        spec.animations = [kind]
        spec.structure = ["skinned suit", "bone-mounted protective equipment"]
        spec.uncertainty = ["Invented choreography, no action or historical sign-off"]
        s.shots = cameras
        s.camera = cameras[0].camera
        s.continuity = "Field operator 1, same limestone ridge and entrance"
        return Scene.model_validate_json(s.model_dump_json())

    dive = actor(
        "swim",
        "Below the waterline",
        10,
        (0, 0, 0),
        [
            camera(
                0, (-1.22, -2.62, 1.03), (0.25, -2.27, 0.66), (-0.15, 0, 0.05), 25, True
            ),
            camera(
                2.5,
                (-0.79, -2.17, -0.16),
                (-0.21, -1.96, -0.12),
                (-0.29, 0, 0.01),
                20,
                True,
            ),
            camera(
                5.5,
                (0.95, -1.16, 0.025),
                (0.39, -1.15, -0.02),
                (0.43, -0.156, -0.065),
                24,
                True,
            ),
            camera(
                7.5,
                (-2.01, -1.55, -0.15),
                (-2.61, -0.88, 0.039),
                (-0.25, 0, 0),
                21,
                True,
            ),
        ],
    )
    dive.film.exposure += 0.52
    origin = source("highlands", 4)
    scenes = []
    if task == "sequence":
        wide = origin.scenes[0]
        wide.scene_id = "valley"
        wide.title = "Karst forest"
        wide.direction = None
        wide.shots[0].camera.end_position = (-55, -6, 26)
        wide.shots[0].camera.end_offset = (-15.5, 0, 14)
        wide.overlay = "Chiang Rai, Thailand  /  2018"
        walk = actor(
            "stride",
            "The approach",
            4.5,
            (-10, 0, 1.52),
            [
                camera(
                    0,
                    (-14, -2.49, 3.04),
                    (-11.7, -1.98, 2.72),
                    (0.63, 0, 0.32),
                    32,
                    False,
                    (2.48, 0, 0.22),
                )
            ],
        )
        # The prop remains in the lane throughout the approach. Lift uses
        # the same local grip-origin height and forward reach.
        walk.objects[0].staged_case = (0, -2.43 - 0.419, 0.35)
        lift = actor(
            "lift",
            "Collecting equipment",
            6.5,
            (-7.57, 0, 1.52),
            [
                camera(
                    0, (-6.14, -3.75, 2.87), (-5.85, -3.09, 2.43), (0.16, 0, -0.015), 32
                )
            ],
        )
        portal = source("thailand", 5).scenes[0]
        portal.scene_id = "entry"
        portal.title = "Flooded threshold"
        portal.direction = None
        portal.tracks = []
        portal.objects = [Object(id="operator", asset_id="cf_survey")]
        survey = wide.world.objects[0].model_copy(deep=True)
        survey.id = "operator"
        survey.position = (0, 0, 0)
        portal.world.objects = [survey]
        portal.shots = [
            camera(0, (-11, -3, 4.1), (-6, -1.94, 3.21), (0, 0, 3.52), 27),
            camera(
                2.5,
                (2.61, -1.22, 2.62),
                (4.4, -0.91, 2.22),
                (8, 1.22, 2.42),
                23,
                False,
                (9, 1.45, 1.9),
            ),
        ]
        portal.camera = portal.shots[0].camera
        scenes = [wide, walk, lift, portal]
    scenes.append(dive)
    return Project(
        name="Flooded limestone · " + task,
        category="Cinematic study",
        scenes=scenes,
        settings=origin.settings,
        sources=origin.sources,
        notes="Illustrative continuous film edit. Invented route and anonymous adult. No surveyed geometry. Gear changes off camera. No historical, safety or human approval.",
    )
