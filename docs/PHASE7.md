# Phase 7 review guide

Use the [quality standard](../PRODUCTION_QUALITY_STANDARD.md) and [baseline audit](PHASE_7_VISUAL_GAP_ANALYSIS.md). Follow the root README to install dependencies, Blender 4.5 LTS and FFmpeg. Run from the marked repository root with an isolated CINEFORGE_HOME. Keep reference images and generated outputs outside tracked files.

## Reproduce an illustrative study

```sh
python scripts/check_repository_integrity.py
python -m engine probe
python -m scripts.build_viewport
python -m engine direct templates/phase7/airfield.json scratch-outputs/airfield.json
python -m engine scratch-outputs/airfield.json scratch-outputs/airfield.mp4
python -m scripts.verify_phase7 scratch-outputs/airfield.mp4 scratch-outputs/airport-review --project scratch-outputs/airfield.json
```

Substitute road or rail throughout to change subjects. Each brief requests six seconds, 720p, 24 fps and eight CPU Cycles samples. These are test specifications. Measure each render on the target hardware. The two taxi shots share a scene clock. Check wheel contact, heading, scale and moving shadows at the cut. Inspect near textures, horizon separation and exposure across all three studies. The fictional terrain and procedural vehicles have no historical or geographic certification.

Add one or more `--reference /absolute/path/to/approved.jpg` options to the last command to place local references beside sampled frames. Inspect review.jpg and review.json. Compare similar shot sizes, time of day and lighting. Repeated decoded frames and exposure statistics flag issues for inspection. Play the continuous export, check motion tracks and review adjacent frames before any decision. Keep the sheet private when references carry distribution restrictions.

## Delivery boundaries

Generate accepts an explicit production request and recognizes realism language. Existing illustrative projects keep their settings. For direct projects use `settings.fidelity = "photorealistic"`. Production checks run again during compilation. Choose full-detail Cycles, denoising, 1080p or higher at 24 or 30 fps and at least 32 samples (64 for 4K). These floors do not confer approval. Check memory and rendering capability before committing to a long export.

Reimport legacy models for geometry, UV and texture inspection. Record attribution, redistribution terms and commercial permission. Review metric scale, material quality, topology, animation and silhouette. Approve for the maximum intended shot tier. Proxy and placeholder assets are excluded. Framing estimates sample a follow camera path using the lens, long sensor edge and model extent. Unknown coverage requires conservative manual review. Texture thresholds are heuristics for the imported maps. Inspect UV packing, seams and rendered detail separately. Existing opt-in catalogues and local imports remain the acquisition routes. No purchases or asset downloads are initiated by this change.

Only reviewed studio products at original scale with rigid transforms can enter this restricted path. No realistic person, licensed cockpit, external geography, exterior production set, contact animation or scientific validation is supplied by these changes. An illustrative study must be requested separately. Production renders still need visual and rights sign-off.

## Regression and local interface

```sh
python -m scripts.contracts --schemas-only
python -m pytest -q
npm --prefix apps/studio ci
npm --prefix apps/studio test
npm --prefix apps/studio run build
npm --prefix apps/studio run e2e
python scripts/check_repository_integrity.py
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

Inspect the schema diff after regeneration and review browser playback at http://127.0.0.1:3000. Blender runs in the background.

## Short CPU benchmark

Run `python -m scripts.benchmark_phase7 scratch-outputs/daylight` to measure one continuous second per study. Add `--study road` to select one. This uses the original 720p settings with a fresh render around the first cut or midpoint. The output includes the exact request, editable Blender scene, timing report, MP4, review sheet and available stage telemetry. Timing covers rendering and encoding. It excludes planning and decoding for review. Run with an isolated CINEFORGE_HOME and a new output folder for comparable results.

A main-branch push with `[render-check]` in the commit message opts into the daylight GitHub Actions job on the public repository. It uses the three original briefs, an isolated library and the verified Blender 4.5.3 Linux archive. Check the workflow for the seven-day daylight-studies artifact and small JPEG preview pairs in the render log. This opt-in check also builds the native helper, runs Blender tests and exercises Studio in headless Chrome before checking schema regeneration. Keep private reference frames, assets and projects local.

Reimporting an identical legacy model with unchecked UVs reruns inspection and retains the original ID, rights and orientation. The old approval is cleared. Revisit quality review before using it for delivery.
