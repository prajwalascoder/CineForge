# Phase 7.5 verification · 15 December 2026

All results here are engineering studies awaiting human review. [Authoring and reproduction](PHASE75.md) · [Studio test](WORLD_STUDIO.md) · [Mesh measurements](MODEL_LIBRARY.md).

## Host and baseline

The clean local main branch at 5ce513a fast-forwarded eight commits to df6b330 from the selected GitHub repository. No conflicts or local commits were present. Checked the root marker, Git integrity, prior capability and phase reports, renderer, director, asset paths, application workflow and quality contract. Previous illustrated sets, authored motion, local asset ranking, permissions, cache recovery and Phase 7 quality gates remain part of the same application. Unavailable reference comparisons and high-fidelity exterior approval from Phase 7 remain open.

The Intel MacBook Pro reported macOS 26.5.1, 12 logical CPUs, 16 GiB RAM, Python 3.12.16, Node 24.16.0, Blender 4.5.17 LTS, FFmpeg/FFprobe 9.1 and no detected Cycles accelerator. Built the native helper and used a fresh data directory. Background Blender ran with automatic execution disabled. Resource contention varied over the session. These wall times are individual measurements, unsuitable for extrapolation.

At the Phase 7 baseline, 202 Python tests passed in 158.10 s. All four Vitest tests, the TypeScript/Vite build and 12 Playwright scenarios passed. The original benchmark rendered two adjacent 1280 × 720 Cycles CPU frames on opposite sides of each cut at eight samples and 24 fps. The aircraft pair took 47.506 s, road 34.300 s and rail 34.324 s, including encoding. No cached images were used. All three studies decoded and showed distinct views. Angular mountain silhouettes, tree repetition and a roadside post near the vehicle remain visible. The test did not measure full six-second motion or reference matching.

## Integrated tests

- The final full run of `python -m pytest -q` passed 245 tests in 121.23 s with one Starlette warning. The first run passed 244 tests and caught one compatibility problem. A new progress event appeared in ordinary screenplay planning. Restricting it to world requests restored the stream contract. The previously failing timed screenplay test then passed.
- `npm --prefix apps/studio test` passed six Vitest tests. `npm --prefix apps/studio run build` passed TypeScript and Vite. `npm --prefix apps/studio run e2e` passed 16 Playwright scenarios in 2.7 minutes. This included desktop and narrow layouts, calibrated reference upload, object revision persistence, placement conflict recovery, model queue, preview, gallery, duplicate reuse, cancellation, resumption and selective rendering.
- The independent full Studio bench preview passed `python -m scripts.verify_phase5` against the downloaded export. Chromium reported zero drops. The cinematic benchmarks below used the shared Python director and compositor. Their timing and decoded images were checked separately.
- The checks cover unsupported inputs, non-finite bounds, invalid surfaces, path-like IDs, unknown code fields, fixed task signatures, altered references, interrupted model recovery, quality review and pinned snapshots. Generated Python is never accepted. Native content parsers still require trusted files. No OS sandbox, adversarial Blender importer certification or AI code execution is claimed.
- Regenerated public schemas with `python -m scripts.contracts --schemas-only` and confirmed an identical second run. Checked the marked root, changed Python files with Ruff, and the Git diff for whitespace errors. Warnings included Starlette's TestClient deprecation, terminal colour settings and a large frontend bundle.
- The automated visual checks decode frames, test timing, exposure and luma spread, catch exact adjacent duplicates, and compare sampled metrics after cache reuse. They do not measure photorealism. No Wyngx frames were present to compute or approve a reference comparison.

## Actual Cycles renders

All rows used the same director, WorldPlan, Board compiler, Blender stage and compositor. Each is a silent 640 × 360 H.264 preview at 12 fps with four Cycles CPU samples and zero cache hits. Times include rendering, finishing and encoding. Peak RSS is the recorded worker peak in MiB. For the local measurements, full-frame counts and file hashes see [results](phase75-results.json).

| Study | Seconds of footage | Unique frames | Elapsed s | Peak MiB | Visual review |
| --- | ---: | ---: | ---: | ---: | --- |
| Mountain approach | 2 | 24 | 256.010 | 627.0 | Entrance reads against the layered ridges. Repeated shrubs and smooth distant cliffs remain. |
| Flooded passage | 9 | 108 | 934.271 | 607.0 | Three shots on a moving diver. The lamp glints, fin framing and murky final view need work. |
| Airfield | 2 | 24 | 69.839 | 658.2 | Taxi direction, wheels and shadow read. The airport remains sparsely dressed. |
| Historical architecture | 2 | 24 | 98.526 | 551.7 | Three bays, capitals and timber slats are visible. Spandrels now support the cornice. Patina and surrounding context are weak. |
| Maritime | 2 | 24 | 68.271 | 582.2 | Working deck and reflected light. The wake remains stylized. |
| Urban | 2 | 24 | 82.129 | 568.0 | Revised abutments and graded approaches carry the road across the channel. Repeating façades, bare banks and a distant water cutoff remain visible. |
| Science | 2 | 24 | 176.556 | 446.8 | Removed a backdrop edge visible during rotation. The molecular form and sequence are explanatory. |
| Interior | 2 | 24 | 244.453 | 520.1 | The camera crosses aligned openings from the exterior into the suite. The move is fast and the exterior is deliberately plain. |

The same-seed mountain and passage clips form a four-shot, 11-second preview. The normal compositor reused all 132 frames in 14.807 s. The full decode has 132 distinct frame hashes. In the saved nine-second Blender scene, 108 sampled camera positions and 107 heel angles were distinct. The maximum guide-to-glove pivot error was 0.0000009611 m. The minimum sampled clearance was 0.2747 m for nine equipment/body meshes against the rock shell and 0.5282 m for interior camera origins. This excludes self-collision, continuous sweep tests and actual fingertip contact.

The cross-category reel remuxes the aircraft, arcade, ship, city, helix and interior in that order. All 144 frames decoded distinctly. Run `python -m scripts.review_phase75 "$OUT"` after the full benchmark to check the study hashes, regenerate the contact sheets and build the reel. Keep the source footage and Blender files in the external review folder.

No UHD, production-cadence, GPU, Windows, production-length or scientific validation was run. Full testing against other platforms, external paid models, surveyed geometry and real rescue equipment remains outstanding.
