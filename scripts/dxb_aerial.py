"""Build the portable opening shot with CineForge's background stage."""

import argparse
import gzip
import json
from pathlib import Path
from engine.renderer.frames import background, valid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("survey", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--scout", action="store_true", help="Internal lighting check only")
    ap.add_argument(
        "--concrete", type=Path, help="C15 texture cache for the low approach"
    )
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--v2", action="store_true", help="Wide multi-airline DXB study")
    args = ap.parse_args()
    work = args.output.resolve()
    out = work / "check"
    out.mkdir(parents=True, exist_ok=True)
    size = [960, 540] if args.scout else [1920, 1080]
    job = dict(
        scene=dict(seed=730, continuity="DXB aerial", environment=dict(preset="omdb")),
        settings=dict(
            backend="CPU",
            samples=4 if args.scout else 256,
            fps=24,
            profile="Director" if args.scout else "Production",
            motion_blur=True,
            lod="full",
        ),
        threads=args.threads,
        length=240,
        size=size,
        maps={
            k: str((args.concrete / (k + ".jpg")).resolve(strict=True))
            for k in ("diff", "nor_gl", "rough", "disp")
        }
        if args.concrete
        else {},
        models={},
        hdri=None,
        aerial=str(args.survey.resolve()),
        cache=str(work),
        out=str(out),
    )
    if args.v2:
        from engine.renderer.stage.fleet import plan_airport, clearance

        with gzip.open(args.survey, "rt") as stream:
            survey = json.load(stream)
        if not survey.get("near") or not args.concrete:
            ap.error("V2 needs the approach survey and --concrete")
        fleet = json.loads(Path("templates/fleets/omdb_fleet.json").read_text())
        plan = plan_airport(fleet, survey["airport"])
        report = clearance(fleet, plan)
        job.update(fleet=fleet, placements=plan)
        (work / "fleet.json").write_text(
            json.dumps(dict(config=fleet, placements=plan, clearance=report), indent=2)
        )
    for i in background(job, [0] if args.scout else [], out, lambda: None, stage=print):
        if not valid(out / f"{i}.png", tuple(size)):
            raise RuntimeError("Invalid camera check")
    print(work / "scene.blend")


if __name__ == "__main__":
    main()
