# Repository recovery · 13 December 2026

## Decision

Use the existing Git root containing .cineforge-root. On the audited Mac this was /Users/prajwalkm/CineForge. At intake main, origin/main and the live GitHub main ref were all 43da636. Origin is https://github.com/prajwalascoder/CineForge.git. The user confirmed main as the sole target. No alternate branch is needed.

The moved sibling CineForge-backup-20261213-221941 contains an empty npm lock outside its inner CineForge checkout, macOS metadata, and a clean independent clone at 6be77fa. Its ignored local database, library, environments and caches remain there, untouched. The six-commit main history contains that entire five-commit history. Both git fsck runs were clean, the ancestry check passed and neither index had gitlinks. Each checkout had one worktree. No nested Git directory, second application, submodule, uncommitted edits or untracked source existed in the active checkout. No second Phase 4A source tree was found in the available workspace. The live remote advertised only main.

Before editing, both repositories were bundled and verified outside the application under the sibling CineForge-recovery-43da636 directory (phase4a.bundle and prior.bundle). Neither checkout required deletion. Git history already consolidates the features. No conflicting independent changes required manual merging. Copying the older tree over main would regress the character engine.

## Source comparison

Compared every working file byte for byte, the two recursive Git trees including modes, the complete path delta and changes to implementation, interfaces and tests. Reproduce with `git diff 6be77fa 43da636` and `git merge-base --is-ancestor 6be77fa 43da636`.

- 306991d provides the editor, API, SQLite, media engine and worker. 4591be2 adds the multi-shot stage, imports and Meridian. b4d2c76 adds structured direction, graphics and Northwell. fd48f9f and 6be77fa include Between Floors, lighting, contact animation and the CPU viewport.
- 43da636 alone adds versioned Atlas actors, wardrobe, cast UI, motion mapping, gesture masks, stairs, contact and interruption checks, portraits, motion studies and The Seventh File. Character and screen-test routes extend the original API. The database migration, package lock, Python dependencies, app entry modules, worker, compositor and earlier assets have no competing versions.
- Reviewed the changed modules as one dependent change. Shot helpers moved from scripts/demos into engine/director/shots and remain re-exported. The broader skeletal importer retains the legacy partial motion route. The character model, renderer revision, stage, JSON contracts, frontend and tests must stay together. No old-only source paths or features were identified. No source directory was removed.
- Recovery fixes cover a platform-dependent sine rounding difference in study B, stale progress and a cancellation race, missing editable scene recovery, asset identity validation, packing material maps, explicit background version probing and output duration checking. Existing limitations include stylized human contact, incomplete general skeleton support and a CPU preview with simplified shading.

### Identical (131)

- `.gitignore`
- `PHASE_3_VISUAL_AUDIT.md`
- `apps/api/db.py`
- `apps/api/migrations/env.py`
- `apps/api/migrations/versions/initial.py`
- `apps/studio/index.html`
- `apps/studio/package-lock.json`
- `apps/studio/package.json`
- `apps/studio/playwright.config.ts`
- `apps/studio/public/forge.svg`
- `apps/studio/public/notices/IBM-Plex-Mono.txt`
- `apps/studio/public/notices/Inter.txt`
- `apps/studio/public/notices/Lucide.txt`
- `apps/studio/src/Monitor.tsx`
- `apps/studio/src/Panels.tsx`
- `apps/studio/src/Stage.tsx`
- `apps/studio/src/Timeline.tsx`
- `apps/studio/src/main.tsx`
- `apps/studio/src/ui.tsx`
- `apps/studio/tsconfig.json`
- `apps/studio/vite.config.ts`
- `assets/DejaVu-LICENSE`
- `assets/DejaVuSans-Bold.ttf`
- `assets/DejaVuSans.ttf`
- `assets/between-floors-licences.json`
- `assets/builtin/airport-vo.mp3`
- `assets/builtin/airport.jpg`
- `assets/builtin/alpine-vo.mp3`
- `assets/builtin/alpine.jpg`
- `assets/builtin/cockpit-vo.mp3`
- `assets/builtin/cockpit.jpg`
- `assets/builtin/engine.jpg`
- `assets/builtin/horizon.mp3`
- `assets/builtin/land.geojson`
- `assets/builtin/mountains-vo.mp3`
- `assets/builtin/mountains.jpg`
- `assets/builtin/runway-vo.mp3`
- `assets/builtin/runway.jpg`
- `assets/builtin/storm-vo.mp3`
- `assets/builtin/storm.jpg`
- `assets/licences.json`
- `assets/northwell-licences.json`
- `assets/phase3-licences.json`
- `docs/LICENCES.md`
- `docs/OPERATIONS.md`
- `docs/PHASE2.md`
- `docs/PHASE3.md`
- `docs/PHASE3C.md`
- `docs/STATUS.md`
- `docs/northwell-hd.json`
- `docs/northwell-results.json`
- `docs/phase2-results.json`
- `docs/phase3-results.json`
- `engine/__main__.py`
- `engine/assets/models.py`
- `engine/audio/analysis.py`
- `engine/audio/mix.py`
- `engine/compositor/grade.py`
- `engine/compositor/movie.py`
- `engine/director/offline.py`
- `engine/director/provider.py`
- `engine/director/sequence.py`
- `engine/director/story.py`
- `engine/director/studies.py`
- `engine/geospatial/route.py`
- `engine/motion_graphics/charts.py`
- `engine/motion_graphics/editorial.py`
- `engine/renderer/blender_scene.py`
- `engine/renderer/stage/acting.py`
- `engine/renderer/stage/aircraft.py`
- `engine/renderer/stage/composition.py`
- `engine/renderer/stage/exterior.py`
- `engine/renderer/stage/film.py`
- `engine/renderer/stage/gallery.py`
- `engine/renderer/stage/ground.py`
- `engine/renderer/stage/inspect_film.py`
- `engine/renderer/stage/inspect_motion.py`
- `engine/renderer/stage/inspect_northwell.py`
- `engine/renderer/stage/interiors.py`
- `engine/renderer/stage/kit.py`
- `engine/renderer/stage/machine.py`
- `engine/renderer/stage/northwell.py`
- `engine/renderer/stage/path_motion.py`
- `engine/renderer/stage/probe_eevee.py`
- `engine/renderer/stage/projection.py`
- `engine/renderer/stage/raster.cpp`
- `engine/renderer/stage/raster.py`
- `engine/renderer/stage/service_lift.py`
- `engine/renderer/stage/station.py`
- `engine/renderer/stage/turbine.py`
- `engine/scene_compiler/motion.py`
- `requirements.txt`
- `schemas/asset.schema.json`
- `scripts/acquire.py`
- `scripts/between_floors.py`
- `scripts/build_viewport.py`
- `scripts/check_profiles.py`
- `scripts/compare_walk.py`
- `scripts/lighting_board.py`
- `scripts/northwell.py`
- `scripts/northwell_proofs.py`
- `scripts/phase3.py`
- `scripts/score.py`
- `scripts/verify_demos.py`
- `scripts/verify_northwell.py`
- `scripts/verify_phase3.py`
- `templates/alpine.json`
- `templates/between-floors.json`
- `templates/blocking.json`
- `templates/flight.json`
- `templates/northwell/project.json`
- `templates/northwell/rescue.json`
- `templates/northwell/story.json`
- `templates/phase2/A.json`
- `templates/phase2/B.json`
- `templates/phase2/C.json`
- `templates/phase2/D.json`
- `templates/phase3/A-proof.json`
- `templates/phase3/A.json`
- `templates/phase3/B-proof.json`
- `templates/phase3/B.json`
- `templates/phase3/C-proof.json`
- `templates/phase3/C.json`
- `tests/conftest.py`
- `tests/test_api.py`
- `tests/test_between_floors.py`
- `tests/test_engine.py`
- `tests/test_phase2.py`
- `tests/test_phase3.py`
- `tests/test_story.py`
- `workers/render.py`

### Changed in place (26)

- `DEVELOPMENT_STATUS.md`
- `README.md`
- `apps/api/main.py`
- `apps/studio/e2e/studio.spec.ts`
- `apps/studio/src/Review.tsx`
- `apps/studio/src/Workspace.tsx`
- `apps/studio/src/model.test.ts`
- `apps/studio/src/model.ts`
- `apps/studio/src/style.css`
- `engine/assets/library.py`
- `engine/core/config.py`
- `engine/core/models.py`
- `engine/director/blocking.py`
- `engine/renderer/frames.py`
- `engine/renderer/probe.py`
- `engine/renderer/stage/human.py`
- `engine/renderer/stage/imports.py`
- `engine/renderer/stage/main.py`
- `engine/renderer/stage/retarget.py`
- `engine/scene_compiler/plan.py`
- `schemas/project.schema.json`
- `schemas/render.schema.json`
- `schemas/scene.schema.json`
- `schemas/story.schema.json`
- `scripts/contracts.py`
- `scripts/demos.py`

### Only in Phase 4A (26)

- `apps/studio/src/Cast.tsx`
- `assets/phase4-licences.json`
- `docs/PHASE4A.md`
- `docs/phase4-results.json`
- `engine/assets/characters.py`
- `engine/director/humans.py`
- `engine/director/shots.py`
- `engine/renderer/stage/atlas.py`
- `engine/renderer/stage/inspect_atlas.py`
- `engine/renderer/stage/inspect_steps.py`
- `engine/renderer/stage/locomotion.py`
- `schemas/character.schema.json`
- `scripts/check_motion.py`
- `scripts/phase4.py`
- `scripts/verify_movement.py`
- `scripts/verify_phase4.py`
- `templates/phase4/file07.json`
- `templates/phase4/iris.jpg`
- `templates/phase4/iris.json`
- `templates/phase4/june.jpg`
- `templates/phase4/june.json`
- `templates/phase4/locomotion.json`
- `templates/phase4/sol.jpg`
- `templates/phase4/sol.json`
- `templates/phase4/views.json`
- `tests/test_phase4.py`

### Only in older checkout (0)

None.

## Acceptance evidence

On Intel macOS with Python 3.12.16 and Node 24.16.0, the initial suite found a one-unit floating-point difference in the generated study B bank angle. Quantizing the sine-derived samples to 12 decimals and regenerating both B fixtures retained the strict equality assertion. The corrected suite passed 110 tests with one TestClient deprecation warning. Ruff, integrity, three Vitest tests, TypeScript, Vite and six Playwright tests passed. Playwright launched the real API and built client with isolated storage, including the multi-camera preview. Two migration runs gave SQLite revision 0001 and integrity_check returned ok.

Blender 4.5.17 LTS, 12 CPU threads, 16 GiB RAM, no detected Cycles GPU, FFmpeg and FFprobe 9.1. Background Atlas viewport frame range 360–383 produced an editable blend and a 640 × 360 H.264 clip, 24 frames at 24 fps, exactly 1.000 s. The Blender subprocess recorded 50.44 s and peak RSS 374214656 bytes. The motion interchange check passed on synthetic 15-bone BLEND, BVH, FBX and GLB fixtures. No full 28-second rerender or GPU claim.
