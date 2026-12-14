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

A main-branch push with `[render-check]` in the commit message opts into the daylight GitHub Actions job on the public repository. It renders four contiguous frames around the first cut or midpoint of each brief using `--frames 4`. This short framing check preserves the original sample count and frame rate. Longer playback is required to assess animation. It uses the three original briefs, an isolated library and the verified Blender 4.5.3 Linux archive. Check the workflow for the seven-day daylight-studies artifact and small JPEG preview pairs in the render log. This opt-in check also builds the native helper, runs Blender tests and exercises Studio in headless Chrome before checking schema regeneration. Keep private reference frames, assets and projects local.

Reimporting an identical legacy model with unchecked UVs reruns inspection and retains the original ID, rights and orientation. The old approval is cleared. Revisit quality review before using it for delivery.

## Measured baseline for daylight studies

[GitHub run 49323828465](https://github.com/prajwalascoder/CineForge/actions/runs/49323828465) at d1f9ff2 used Blender 4.5.3 LTS and FFmpeg 8.0.1 on a four-core Linux runner with 15.6 GiB RAM and no detected GPU. Each clip contains 24 freshly rendered frames, 1280 × 720 at 24 fps with eight Cycles CPU samples. The decoder found no identical consecutive reduced-size frames. All numbers below predate the foliage revision.

| Illustrative study | Inclusive range | Render and encode |
| --- | --- | --- |
| Airfield | 60–83 | 419.859 s |
| Road | 60–83 | 396.488 s |
| Rail | 36–59 | 433.132 s |

I inspected two decoded frames per sample. The aircraft stays readable through the angle change and the cast shadow is visible. The terminal lacks close-range detail and the range looks angular. The road shoulder has useful depth cues, but the shrubs read as balls and a foreground post partially covers a wheel. The train is legible against the slope, but the trees read as stacked cones. These observations prompted linked branching vegetation, gentler rail ridges and removal of a second sun from daylight valleys. The opt-in CI check uses a shorter four-frame range after this expensive run. Neither sample length establishes motion quality for the complete journey. No reference screenshots were available.

### Foliage review

[Run 49329385680](https://github.com/prajwalascoder/CineForge/actions/runs/49329385680) at 54f71a7 passed 202 Python, four Studio and 12 browser tests, builds and contracts. The four-frame Cycles ranges took 98.147 s for airfield, 91.509 s for road and 97.508 s for rail, including encoding and cold setup. These timings cannot be compared directly to the 24-frame totals.

The new rail silhouettes break up the straight treeline and the scrub reads as foliage. The road's sparse distant spruce variant still appeared prominently against the sky. Full detail now extends across that visible belt. The procedurally shaded terrain, windows and terminal remain simplified. Continue to treat these as illustrative test scenes.
