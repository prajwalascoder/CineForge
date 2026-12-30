# CineForge Studio development status

## Phase 8.3 · Lensborne chat to video

[Local setup, DXB import, optional authentication and inference](docs/LENSBORNE.md). The canonical main branch previously ended at CineForge 7.9 and Cloud GPU. There was no separate Lensborne implementation to migrate. **Chat** now uses the existing world library, scene compiler, Blender stage, SQLite job queue, progress events and FFmpeg exports. Earlier editor workflows remain available.

* Submitted the documented ten-second DXB prompt through the running Studio chat API using the built-in trained intent model. The separate V2 archive was recovered through inbox discovery. Its master digest matched the pinned V2 digest. A fresh job rendered frames 0–119 in background Blender 4.5.3 LTS on two CPU cores. Cycles used three samples at 384×216. The render log recorded 1,499.684 seconds and 2,913,783,808 bytes peak RSS while other tests shared the machine. FFprobe verified a silent H.264 preview lasting 10.000 seconds at 12 fps. The 120 PNG frames had 120 distinct SHA-256 values.
* Reopened the saved Blender take. The camera descended from 416 to 330.9 m over the sampled frames. Six service vehicle roots moved within the camera frustum. The world contained 16 Emirates and 3 FlyDubai aircraft in a fleet of 25. The manual morning study used 07:05 GST and calculated solar elevation 11.69°. Vehicle movements, airline placement and weather are illustrative. Six inspected frames show a descending airport overview and skyline. Ground action is small and the city and markings look soft. Livery readability, actual operations and photorealistic quality remain unverified.
* After a server restart, signed in and replayed that exact ten-second MP4 in Chromium inside the saved conversation. Anonymous media requests returned 401 before login and after logout. Verified system theme changes and explicit themes in Chat. The password is optional and single-operator. Conversation history is shared locally. There is no multi-user identity service.
* A 100,000-character request persisted in SQLite, including the instruction at the end. 100,001 characters were rejected. Local inference uses small trained classifiers and explicit compiler rules. Separately tested the optional llama.cpp provider with Qwen2.5-0.5B-Instruct Q4_K_M locally. It recognized two contrasting camera, light and traffic prompts but suggested an orbit on the longer DXB prompt. Explicit aerial direction overrides that suggestion. Conflicting camera choices now produce a warning. Other hosted providers were not exercised live.
* Local regression run with Blender and the real world archive passed 373 tests before the final Chat tests. Follow-up API and Worlds checks passed 27 tests, then all eight Lensborne tests passed with Blender disabled, including the additional camera conflict check. The production web build and 10 frontend tests passed. All 22 Playwright cases passed across runs. Four initial failures involved shared CPU timeouts and an editor test that assumed an empty render queue. It now checks its submitted job ID. The new browser test rendered two takes with a model change and played the first inline. No footage, master, weights, credentials or database is distributed in Git.

## Optional GPU rentals for Worlds

[Setup, estimates and billing boundaries](docs/CLOUD_GPU.md). **Worlds → Cloud GPU** compares public single-GPU listings on demand. The user rents through the provider, configures one trusted SSH alias and authorizes each project transfer. The local queue now supports a frame, selected angle or timeline on an external Linux NVIDIA worker with Blender 4.5 LTS. A local .blend export also supports manual submission to a community render farm. Existing local workflows require no supplier connection.

* Both price feeds returned live listings in a Studio browser check. The per-timeline comparison requires measured seconds per frame. Listed prices and availability vary. The panel has no purchasing, termination or account credentials.
* On an isolated loopback SSH server, the production check rejected the CPU-only host. A separate CPU test fixture exercised the same SSH transport, Blender 4.5.3 and local FFmpeg encode. The three returned frames had different hashes. FFprobe confirmed a 960×540, 24 fps H.264 clip lasting 0.125 seconds. In a second 128×72 run, we deliberately damaged one saved frame. Only that frame was requested again. A changed source revision blocked reuse as intended.
* The production web build and 10 frontend unit tests passed. The Python regression run passed 354 with one optional DXB archive test skipped. The subsequent focused run passed 36 GPU and Worlds tests, including transmission failures and retry consent.
* No external project transfer, rental or paid hardware benchmark occurred. Real OptiX/CUDA rendering on supplier hardware, provider-specific images, charges and public render-farm submissions remain unverified. Keep the worker and all shared assets within your trust and licence requirements. Stop rentals at the provider even after cancelling a job in Studio.

## Phase 7.9 · Persistent local worlds and shot direction

The [worlds guide](docs/PHASE79.md) covers setup, migration and verification. The DXB master and its five review and survey files ship outside Git. Studio stores immutable masters separately from versioned world labels, camera presets and projects. The new Worlds view shares the original FastAPI worker, Blender stage and FFmpeg pipeline. Earlier Generate workflows keep their original durations.

* **7.9A–B** · Imported the supplied V2 archive into an empty home and reused the pinned master. An offline prompt edits the current validated shot. Reopening the service preserved the preset, project and world revisions.
* **7.9C–D** · Queried IEM for 30 September 2026 at 07:05 GST and received the OMDB observation valid at 03:00 UTC. Also exercised current NOAA retrieval. Cached reports are separate from artistic overrides. A live browser test used the actual DXB proxy, changed a 60-second shot to top down and saved it. Proxy rendering is for framing only.
* **7.9E–F** · Compiled an editable 1,440-frame Blender shot. A separate three-frame H.264 export measured 0.125 s at 24 fps, 1920 × 1080. Native three-sample draft stills at frame 720 in the morning and frame 0 at night took 116.449 and 58.039 seconds. No 60-second video, production-quality approval or full computer restart is claimed. Long durations are supported in the timeline, but finite human actions and taxi routes end. No verified historical flight replay, universal site calibration or integrated audio/footage editor in Worlds.

Verification on Linux included a 350-test Python regression pass, then 18 focused world tests after revisions and a separate real-package test. Blender reopened the saved camera and checked a moving taxi aircraft, focus, exposure, CPU configuration and cloud geometry at frames 0 and 720. The frontend built and 10 Vitest checks passed. Playwright passed 18 of 20 on the first run. Storyboard generation and render recovery timed out under load. Both passed on a focused retry with CINEFORGE_SLOW_CPU=1 alongside a second successful library import test. The build reports a large Three.js chunk. The test client reports a Starlette deprecation warning.

## DXB opening shot 01 V2 · composition review pending

The opt-in `python -m scripts.dxb_aerial SURVEY OUTPUT --concrete TEXTURE_DIR --v2` uses the existing headless stage. It reads a projected approach survey and the four concrete maps distributed with the local package. V1 and Gate C15 keep their previous paths. A separate fleet catalogue in `templates/fleets/omdb_fleet.json` prevents the location director from mistaking aircraft data for a geographic profile. The portable renderer reads the actual scene to select the five-frame V2 review. Production outputs are isolated by scene hash and device.

Blender 4.5.3 CPU built the revised project in 43.81 seconds. The saved settings are 1920 × 1080, frames 0–239 at 24 fps, adaptive 32–256 samples, threshold 0.01, OIDN albedo and normals, AgX and motion blur. The independent Blender audit checked all 240 camera positions, two taxi paths, the unique A6-FKF and six model families. The study has 23 parked aircraft and two taxiing aircraft, including 16 Emirates aircraft overall. Assignments, dimensions, service movements and carrier artwork are illustrative. No exact livery, gate compatibility or operational accuracy claim is made.

Five native 1080p three-sample diagnostics at 0, 60, 120, 180 and 239 took 248.95 seconds in total on a shared two-core CPU. Comparing the older city approach showed smoother arch boundaries and a wider skyline. Residual noise, simplified city and terminal structures, readable airline details and production temporal stability remain open. The silent 12-frame motion diagnostic at 115–126 uses native 1080p at three samples. FFprobe verified 0.5 s at 24 fps. Fine tower edges shimmer at this sampling rate. No production movie or approval is recorded. Targeted aerial, fleet, location and Phase 7 tests passed 40 cases with a Starlette warning. Offline scenes, textures, geographic data, attribution and review frames stay outside Git.

## 20 December 2026 · Phase 7.8B C15 render repair

The [audit, execution paths and commands](docs/PHASE78B.md) explain why the 7.8A movie was delivered twice. The recovered 7.8B run generated three stills only. The original remains unchanged. The mapped study now has dedicated controls and a review step within Generate, isolated output paths per job and profile, source and asset digests, forced regeneration and checked recovery. Blender settings, individual frame receipts, decoded video metadata and the served movie are checked. H.264 delivery also compares three decoded frames with their native PNGs.

The new production stills began on the modified b88b8e4 worktree in job `1a1b68ce6e2146e0918771c3944974ec`. The controller and validation code were hardened during rendering. All 64 Blender stage module hashes match implementation commit `7e95597bb8bd5a3328a1a4ea38a209b4944dbc94`. A second clean build at that commit, job `0a26b46f512d461d824ed1f39203e678`, recreated the scene without rendering pixels. Stage reports matched apart from the job and input digests. No cached pixels were reused by the still job.

Headless Blender 4.5.3 opened both the original and revised projects. Their camera position, orientation, focus distance and lens matched at frames 0, 60 and 119. The saved scene changed from 3,006 objects and 79 used materials to 5,829 and 221. Four 2048 × 2048 maps were packed. The rebuilt animation passed 120 evaluated positions with no reported warnings. Maximum measured planted-foot drift was 1.05 mm and maximum sampled seal gap was 2.01 mm. These tests cover selected contacts and landmarks only.

Python regression suite, 327 passed with one Starlette deprecation warning. The five affected cache and delivery tests also passed on the final controller. The queue test uses a simulated stage with real PNGs, FFmpeg, FFprobe and HTTP. Vitest passed 10 tests. The production UI built with a large chunk warning. Playwright passed all 19 cases including C15 offline failure handling. Repository integrity, Git object checks and changed-file lint passed. The C15 full-film path has not been run with all 120 real Blender frames.

The forced Cycles CPU job finished frames 0, 60 and 119 at 1920 × 1080, 100 percent scale, 24 fps, 128-sample cap, adaptive threshold .075, full geometry, motion blur, denoising and AgX. It took 2,110.975 seconds with two CPU cores and 8 GiB RAM, including concurrent tests and a three-minute browser-test pause. Peak Blender RSS was 3,156,856,832 bytes. A linear extrapolation gives 23.46 hours for 120 frames at this mixed workload. The worker had no detected GPU. No full 7.8B movie was started or delivered. The [local command](docs/PHASE78B.md#local-execution) requests a fresh encode and verification. Frame-to-frame stability of a complete 7.8B movie remains unverified.

Inspection against the original 960 × 540 MP4 shows distinct concrete joints, more legible loader and truck silhouettes, improved glazing and stronger ground contact. The terminal bays and fleet repeat, the skyline has block-like silhouettes, and the registration is partly obscured in the last frame. This is an illustrative reconstruction pending visual and rights review. The two independently reopened B projects produced identical take-report.json data. The visual comparison uses the original decoded video because separate reference screenshots were unavailable.

## 20 December 2026 · Phase 7.8A DXB study, visual approval pending

The [reconstruction record](docs/PHASE78A.md) documents the C15 controls, sourced and assumed details, rights, commands, timings and visual limits. Intake was main at 3958928. Earlier phases provided the editor and frame recovery, cinematic stage, Atlas humans, asset review, semantic director, simulation, world modelling and Phase 7.7 travel study. Reused those paths for asset inspection, rendering and review. The mapped take runs via the location CLI. No nested project or duplicate application was added. A separate older sibling checkout was left untouched.

Rendered a continuous 120-frame, 24 fps, five-second 960 × 540 CPU preview and three 1920 × 1080 ten-sample stills. Blender 4.5.3 LTS reopened and evaluated the packed project. FFmpeg decoded every frame, Chromium played to the end with zero drops, and regeneration from the supplied offline inputs was checked on frame 60. The 737-8 study is original procedural geometry. The candidate download required authentication. Continuous 1080p and 4K, detailed licensed hero geometry, verified façade and pavement, skyline, close crew movement, exhaustive collision testing and direct studio rendering for location prompts remain open. The study does not establish historical stand occupancy, airline clearance or production quality.

Regression evidence on the Linux worker included 306 passing baseline Python tests, 74 passing tests in a later focused run covering locations, assets and the director (overlapping suites), 10 Vitest tests, the Vite production build and 18 Playwright tests. The focused tests include a real headless COLLADA round trip and a mocked cache-repair test. The map and lighting tests use offline data. A Starlette test-client deprecation and bundle-size warning remain. Generated media, maps and textures are kept out of Git.

## 16 December 2026 · Phase 7.7 animation and continuity study, incomplete

The [intake audit](docs/PHASE77_AUDIT.md) separates the combined Phase 7.5 and 7.6 baseline on main from this work. The offline director, world compiler, Atlas rigs, Cycles stage, Studio review and FFmpeg path now support the [Departure study](docs/PHASE77.md). Use Review → Open Departure study. A camera interval can be split, reviewed, compared with a pinned local frame and regenerated. Editing the scene invalidates its previous cut receipts. The handoff includes editable scenes, local time ranges, contact and motion reports, markers and provenance.

The [render record](docs/PHASE77_RESULTS.md) covers a 60-second fictional airport preview with six cuts, 720 frames at 640 × 360 and 12 fps, plus five one-second cross-genre probes. This was an offline CPU render. A baggage framing retry and a separate rolling-luggage elbow correction are documented. The review included sampled frames, decoded video and measurements from the animated Blender files. No studio-quality sign-off has been given.

**Phase 8 stays on hold.** Detailed licensed hero assets, natural motion and crowd choreography, complete interactions across sets, robust reference matching, general shot continuity, high-quality environmental detail, production renders and human approval remain open. Do not use the illustrative airport study as archival or production evidence.

## 15 December 2026 · Phase 7.6 quality recovery, incomplete

**The owner rejected the Phase 7.5 visuals. Phase 8 is on hold.** The [picture and motion review](docs/PHASE76.md) distinguishes the saved 20-second edit from the shorter benchmarks. The original diver had no deforming skeleton. The vegetation relied on one repeated plant design and the scene lacked image maps. The original unoccupied flood surface matched all four samples in the revised environment checks.

- **Characters and movement.** The existing importer and stage support checked humanoid FK transfer, bounded motion layers, contact correction and a licensed, clothed 163-bone field operator. The separate recorded motion check uses CMU take 07_01. The walk, two-handed carry and dive exercises are authored and remain unapproved.
- **World and materials.** The director can bind a fitted cave performer. The scene compiler retains the model digest and placement. Static boot contact samples the walking surface. The stage adds eroded ridges, linked vegetation, geological deposits and photographic cloth, mud and rock. The offline pack checks 23 local images. There is no automatic acquisition.
- **Quality and evidence.** Studio exposes asset class, review and replacement, motion source, layering and delivery checks. Production preflight rejects the current character and landscape studies. See [execution evidence](docs/PHASE76_TESTS.md), [material checks](docs/PHASE76_MATERIALS.md), [rig and layer tests](docs/PHASE76_RIGS.md), [environment comparisons](docs/PHASE76_ENVIRONMENT.md) and [gate limitations](docs/PHASE76_GATES.md).
- **Local review.** A–G rendered on CPU. The three 10-second studies and the integrated 30-second edit use 640 × 360 at 12 fps. The 20-second recut retained 240 distinct frames. A separate 47 mm forest inspection uses two licensed models. See the [test report](docs/PHASE76_TESTS.md) for contact checks, balance concerns and render settings.
- **Still open.** The helmeted adult, movement, glove closure, shoulder and boot deformation, repeated plants, distant cliffs, wet cave lighting and continuity need owner review. Professional character diversity, natural motion coverage, scanned geography and film-resolution temporal acceptance are outstanding. No reference or production-quality sign-off has been recorded.

## 15 December 2026 · Phase 7.5 world modelling, incomplete

See the [world studies](docs/PHASE75.md), [Studio workflow](docs/WORLD_STUDIO.md), [modelling library](docs/MODEL_LIBRARY.md), [capabilities](CAPABILITY_MATRIX.md) and [test and performance report](docs/PHASE75_TESTS.md). Work extends the Phase 7 main checkout at df6b330. Acquisition remains opt-in. New modelling jobs only execute registered static generators. Geometry, licensing and artistic decisions require review.

- The offline director and structured Boards can carry measured world controls, references, region connections, placement checks, material edits and immutable recipe or imported model selections. A new job path in the existing Studio queue bakes static models in headless Blender, inspects their meshes and creates unapproved previews. Six static families passed individual mesh and thumbnail checks.
- An illustrative 11-second Thailand-inspired study combines a mountain approach with three views of a swimmer in an invented flooded passage. The 132 decoded frames were distinct. A separate 12-second review reel covers aviation, architecture, maritime, urban, science and indoor camera movement. Each component used CPU Cycles at 640 × 360 and 12 fps. The [measurement record](docs/phase75-results.json) separates new rendering from assembly. Media, source images, caches, databases and editable scenes remain outside Git.
- Final regression passed 245 Python tests, six Vitest tests, 16 Playwright scenarios, the frontend build and schema regeneration. Verified a full Studio preview and inspected rendered frames. The tests do not establish a production match.
- Open work includes surveyed reconstruction, photogrammetry, broad semantic coverage, arbitrary room and city layouts, realistic people and contact, physically validated water, long-form resource testing, GPU and production-cadence footage. The Wyngx images were unavailable for direct comparison. Human visual review remains pending. No Phase 8 work started.

## 14 December 2026 · Phase 7 quality controls and natural daylight studies, partial

Read the [production standard](PRODUCTION_QUALITY_STANDARD.md), [pre-change visual audit](docs/PHASE_7_VISUAL_GAP_ANALYSIS.md) and [reproduction guide](docs/PHASE7.md). Production preflight, asset evidence, lens and framing estimates, surface controls, natural daylight, exterior dressing and local reference review extend the existing renderer. The stricter path currently admits a narrow category of reviewed studio assets. The three outdoor briefs are illustrative.

Baseline local regression had 192 passing Python tests. The Cloud workspace became unavailable during development. Work continued on GitHub from the matching commit. [Run 49323828465](https://github.com/prajwalascoder/CineForge/actions/runs/49323828465) at d1f9ff2 passed 202 Python tests with Blender, four Vitest tests, 12 Playwright tests, frontend build, integrity and schema regeneration. It rendered three one-second CPU Cycles clips. See the [measurements and visual review](docs/PHASE7.md#measured-baseline-for-daylight-studies). The full six-second exports, reference matching, photorealistic approval, long-form performance and other platforms remain unverified.

## 14 December 2026 · Phase 6 simulation studies, partial

- Read the [pre-change audit](docs/PHASE6_AUDIT.md), [execution guide and limits](docs/PHASE6.md) and [measured results](docs/phase6-results.json). The canonical director now exposes assumptions and simulation requirements per beat. Existing prompt, Board, project, asset, render and review workflows remain in use.
- Rendered the five-beat fictional Tide brief through Generate with background Blender 4.5.3 and the native CPU viewport on Linux. The H.264 export took 65.3 s including 1.81 s encoding, with 240 new frames at 640 × 360 and 12 fps. All decoded frames were distinct. Chromium played 20 seconds with zero reported drops. The ship crossed the first cut at 2.20 m/s. Five editable scenes, motion samples and camera data were exported separately.
- Additional renders cover rough water, a matched dusk comparison, a motor cutaway, a bearing drop and a car in rain. Corrected low-sun water shadow artifacts, an initial boxy car silhouette and a missed Bullet rebound. Ground contact is approximate. The drop reached 1.85 mm sampled penetration. A recovery test regenerated one corrupt image byte-for-byte and restored a truncated motion record.
- Passed 192 Python tests with Blender, four Vitest tests and 12 Playwright tests. Ruff, formatting, integrity, schemas and Studio build passed. Warnings covered the Starlette test client, terminal colours and a large Vite chunk. Replaying the same CLI brief reused all 240 Blender frames. The H.264 re-encode was visually close (FFmpeg SSIM 0.995815 against the Studio movie) and had a different SHA-256.
- Only the isolated rigid drop is classed physically informed. The other studies are illustrative. General soft bodies, cloth, CFD, advanced character and animal interaction, independent scientific validation and cross-platform production testing remain open.

## 14 December 2026 · Flight 1549 production workflow

- A structured beat can set explicit `camera_times` in seconds. Omit the field for evenly spaced cuts. An `estuary` scene preserves metric coordinates for imported models. Its optional `water_entry` names a subject with a location track and provides the contact time in seconds and beam in metres. Studio exposes the tracked subject and contact frame.
- Rebuild the native helper with `python -m scripts.build_viewport` after pulling. Use the native setting for the waterfront shader. The background Blender stage evaluates the geometry, camera animation and keyed ballistic spray. CineForge's CPU rasterizer applies mapped textures, shadowing, reflections, waves, foam and camera motion blur. The saved Blender scene uses an editable ocean modifier. Standalone Blender playback differs from the native finish.
- Production checks covered one 60-second timeline with nine cameras, a 46,352-face aircraft and 417,930-face mapped environment. The 72-frame 1080p24 landing preview took 150.9 seconds including encoding. Its decoded frames were unique. A second export reused all 240 opening frames. The camera and aircraft transforms were checked at all 1,440 timeline positions. No aircraft hull vertices fell outside the frame.
- The model is an adapted A320-family exterior. The shoreline, skyline and flight path are illustrative. The water treatment approximates displacement and spray. It does not solve fluid dynamics, structural damage or flotation. The generated media, asset sources, editable project, per-frame logs and render measurements stay under the local output directory.
- Regression checks passed 184 Python tests with Blender, four Studio unit tests, the TypeScript and production build, and 11 browser tests. A short independent water-entry test checks that partial renders preserve the animation clock and that a missing plate can be regenerated deterministically.

## 14 December 2026 · Phase 5 representative implementation

Started at `39f6971` on the sole branch, main, in the existing CineForge root. The root marker, recovery record, repository integrity, remotes, working tree and duplicate implementation checks were reviewed first. Three Chromium tests then exercised the previous workflow, including timed cuts, animated output through background Blender, playback and MP4 export. No separate application or data migration was needed.

- **5A** adds semantic requirements, project and library ranking, dependency checks, model inspection, ZIP intake, an opt-in provider adapter and a reusable inventory. One individually approved [Poly Haven desk lamp](https://polyhaven.com/a/desk_lamp_arm_01) was processed in an isolated library. Its alias resolved to the same model offline. Acquisition was disabled again. No downloaded source entered Git.
- **5B** adds bounded, versioned parameters for trains, spacecraft, settlements, planets and electric motors, including real component motion. The existing survey vessel, submarine and wreck were integrated into the revised prompt handling.
- **5C** adds named skeleton family recognition, constrained humanoid gesture matching, procedural terrain, buildings, rail, conifers, wind and weather integration. The synthetic transfer checks used Blender. A compatible one-second nod was selected and rendered.
- **5D** adds scene estimates, measured setup and encoding times, native thread control, automatic framing rules and a 720p Director preview. In the existing UI, Generate shows resolution and animation decisions and can regenerate one scene. Assets supports semantic lookup, review and usage inspection.
- **Verification** exercised six accepted demonstration prompts through the real UI for 93 seconds at 360p12, plus the two-second lamp study. The whale brief remained blocked with the missing mesh, rig, motion and species adapter identified. Framing was revised and rerendered for D and G. A sunrise misclassification and native lighting defect were corrected and F was rerendered. [Measurements and prompts](docs/RENDERING_BENCHMARKS.md) separate rendered results from production estimates.
- **Regression** passed 175 Python tests with Blender, 163 with 12 skips when Blender was disabled, four Vitest tests, type checking, the production build and 11 Chromium tests. The browser tests cover cancellation, recovery, the original workflow, offline discovery and selective rendering. Unit tests use mocked corrupt responses and synthetic timing fixtures. A separate live download was authorized for the single verified model. Optional AI services were not called. Starlette test-client and frontend bundle-size warnings remain.
- **Data preservation** was checked on four local data roots. All 24 saved project revisions revalidated, and rows for projects and 16 historical job records matched their pre-restart SQLite backups. No jobs were active during restarts.

This is partial coverage of the larger Phase 5 brief. General model generation, unrestricted motion transfer, animal production, film-quality visual correction, advanced simulations and cross-platform production benchmarks remain open. See the [capability matrix](CAPABILITY_MATRIX.md) and [known limits](docs/KNOWN_ISSUES.md).

## 13 December 2026 · prompt workflow repair

The single checkout at `/Users/prajwalkm/CineForge` was clean on main at bb4b89a when the repair started. The root marker, integrity scan, branch and remote checks found one application. No project, source directory or database was removed. This is a repair to the existing cinematic system. This work preceded Phase 5.

The former default Script panel called the photo and title planner at `/api/direct`. The separate cinematic director already accepted text but interpreted every non-empty line as a scene, split total duration evenly and sent the user out to another workspace. The supplied expedition failed on the overview, scene descriptions and individual output settings. Neither a submarine nor a wreck existed in the capability registry. The preview renderer was also restricted to its lowest output profile.

**Generate** opens the same director as **Script**. **Generate Storyboard** parses the prompt, validates the existing Board and resolves supported capabilities and assets. It automatically stores the plan and creates a new revisioned project. Original projects stay intact. **Generate Preview** and **Render Final Video** submit the reviewed project to the existing queue. Both can be watched, cancelled, resumed and downloaded here. Real compiler milestones and measured progress appear in job logs. Explicit photo work is available through **Script → Photo screenplay**. See [startup instructions](README.md#run-the-studio), [the input](apps/studio/e2e/expedition.txt), [benchmarks](docs/RENDERING_BENCHMARKS.md) and [limitations](docs/KNOWN_ISSUES.md).

The timed marine prompt plans four Blender scenes lasting 5, 5, 6 and 4 seconds. The native renderer evaluates the moving vessel, ocean mesh, yellow research sub, searchlights and sunken freighter at the chosen size. The exported project uses 1920 × 1080 at 24 fps. The first actual 360p preview contained 240 frames and played in the Generate workspace. The office, aircraft, orbital and mechanical prompts produced separate 2.5-second previews. Review caught the aircraft flying with deployed gear and clipping of the sub in the wide shot. The corrected flight and marine previews were rendered and inspected again.

**Render Final Video** produced 480 new frames in 929.8 seconds with **Native · fast HD**. A fresh browser session reopened the saved project after a server restart and played the full 20-second export without dropping a frame. The four editable scenes and both downloaded MP4s were verified outside the source tree. The footage is a silent, stylized 3D illustration with simplified native lighting.

Local regression checks for a228daf passed with 158 Python tests, 4 frontend tests and 10 Chromium tests. These included real Blender runs, FFmpeg encoding, FFprobe validation, missing asset handling, cancellation and frame reuse on resume. Repository integrity, Ruff, TypeScript and the production build passed. In a separate run with Blender disabled, 147 Python tests passed and 11 Blender-dependent cases were skipped. The optional external model used mock tests only.

## 13 December 2026 · recovery and experimental 4B–4D work

The canonical checkout is the Git root with .cineforge-root. The only publication branch is main on prajwalascoder/CineForge. The [recovery report](docs/REPOSITORY_RECOVERY.md) lists every compared path. The earlier clone had no additional tracked functionality. Baseline 43da636 already contained Phase 4A. Recovery 974ef4c and repairs 0c4563b were pushed and verified. Subsequent commits separate the semantic registry (1ce6473), world state (bc701c6), renderer (c5d111a), direction (f69a071), and Studio (69ebd0f). Use `git log --oneline --decorate -10` for the current documentation and validation commits.

Local acceptance included 134 Python tests, four Vitest tests, seven Playwright tests, TypeScript, production Vite build, Ruff and the repository check. The local Python run used real Blender, FFmpeg, FFprobe, migrations and API jobs. The cloud workflow runs tests without installing Blender and skips Blender-dependent integration tests. Provider tests mock network responses. See [benchmarks](docs/RENDERING_BENCHMARKS.md) for completed clips and [remaining gaps](docs/KNOWN_ISSUES.md) for incomplete features.

The cinematic director can create editable projects and previews for supported inputs. This is partial implementation of the larger universal production brief. The marine animal case blocks. General-purpose natural language, automatic external asset acquisition, arbitrary interaction choreography and comprehensive simulation remain open.

## Phase 1 audit before implementation

Audited clean commit 306991d in the existing repository. The original playback files and frame caches were present. FFprobe measured the 3D exports blender.mp4 and BlenderPreview.mp4 at 640 × 360, 12 fps, 18 frames, 1.500 seconds. The three scenes in templates/blocking.json each request 0.5 s and each cache contained exactly six JPEGs. This was a sample configuration decision. There is no two-second cap. The schema permits up to 1,800 s per scene. The old 12-frame batch size launches a fresh Blender process per batch and imposes setup overhead. It does not impose a duration limit.

Decoded a six-frame contact sheet from each original sequence. The short animation visibly uses basic aircraft, a pivoted figure waving and a box car. The figure has no armature. The old script keys empty transforms and evaluates camera placement inside its render loop without saving a scene. The scenery is sparse, geometry coarse and the two-sample preview noisy. The model loader normalizes a longest dimension but does not build a verified asset manifest or extract rig information.

AlpineCrossing.mp4 is 1280 × 720, 24 fps, 40.000 s. Its six photo scenes resolve to alpine, airport, cockpit, mountains, storm and runway. All 192 + 144 + 168 + 144 + 168 + 144 cached frames were present. Their source is the bundled generated JPEGs, transformed by the Pillow path. None of those 960 frames is Blender footage. sample.mp4 is the 12 fps, 480-frame composition. These paths remain available to existing projects.

The pipeline validates Pydantic records, resolves SHA-256 dependencies, compiles inclusive ranges, hands JSON to a clean Blender subprocess, picks up completed PNGs, stamps provenance and caches JPEGs. FFmpeg encodes H.264 and FFprobe checks stream properties. Retain these boundaries and the independent CLI, SQLite jobs and browser application.

Cold baseline measured with a fresh CINEFORGE_HOME, running python -m engine templates/blocking.json initial.mp4 on Blender 4.5.3 LTS, FFmpeg 7.1.5, Linux x86-64, two CPU quota cores, 8 GiB and no Cycles GPU. Elapsed 24.782 s including startup, library initialization and encoding, 1.377 s per delivered frame. Zero cache hits. Before changes, 15 pytest, 2 Vitest and 3 Chromium Playwright checks passed. Starlette warned about the HTTPX test adapter.

## Phase 2 verification on 12–13 December 2026

**All four requested preview durations were delivered.** The new cinematic stage extends the existing scene compiler and Blender subprocess. Original photo, route, chart, audio, video, script, project, worker and blocking workflows remain available. No generative model was used for the Meridian shots. Each frame carries an illustration disclosure. All exports are H.264 MP4 with silent AAC, 640 × 360 at 12 fps, Cycles CPU, two samples. [Exact reproduction commands and architecture](docs/PHASE2.md) and [machine-readable checks](docs/phase2-results.json) accompany this report.

| Study | Target | Delivered | Shots | Unique frames | Blender wall time | Peak Blender RSS | Whole command |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Dispatch | 15 s | 15 s | 6 | 180/180 | 195.391 s | 422 MiB | 197.904 s |
| B · Flight trial | 15 s | 15 s | 5 | 180/180 | 141.976 s | 450 MiB | 144.600 s |
| C · Fan module | 10 s | 10 s | 4 | 120/120 | 52.132 s | 339 MiB | 53.694 s |
| D · Clearance | 40–60 s | 40 s | 15 | 480/480 | Cached | No Blender process | 7.182 s |

A, B and C each started with zero frame hits. D assembles the three scenes in A, C, B order and uses every rendered frame once. The D time is for a warm assembly and encode. No photographic pan, still sequence, repeated clip or imported footage enters those four previews. Sampled resident memory excludes other processes. The unique preview footage took 389.499 seconds of Blender subprocess time. This comparison with the Phase 1 baseline is descriptive because the scenes and batching differ.

### Motion and visual review

- Reopened the saved Blender sources, evaluated the timeline at every frame and inspected decoded contact sheets for each film. A shows the same uniformed character moving down a furnished corridor, crossing the sliding doorway, sidestepping, sitting and reaching at the workstation. Review of the first pass led to revised doorway framing and alternating lateral foot motion. The skin uses 15 bones. Both thighs recorded at least 179 distinct local poses, and the sliding door had 27 transforms. Peak shoe lift was 10.67 cm. The largest absolute deviation of the lowest sole from the zero plane was 2.15 cm. This check does not rule out foot slip.
- B shows the same airframe during the runway roll, rotation, climb and bank. The aircraft root and inlet fan each recorded 180 transforms. Tyres recorded 145 and the gear hinge recorded 27. The movement is illustrative. The landing gear folds and scales into its stowed position. No aerodynamic or historical accuracy is asserted.
- C shows the fan casing separating, the counter-rotating stages moving apart and the assembly closing. The casing recorded 64 distinct transforms and the low-pressure rotor 120. It is an explanatory assembly, without validated engineering dimensions.
- Within-shot maximum camera rotations were 0.0330, 0.0219 and 0.0360 radians per frame for A, B and C. Cuts were excluded. All decoded frames within each output had distinct hashes. FFprobe agreed with the declared dimensions, duration, frame count and rate. A fresh data root reproduced preview frames A128, B158 and C58 with zero mean absolute RGB difference on this machine.
- Rendered separate 1280 × 720, 24 fps, eight-sample stills at A256, B316 and C116. Blender times were 62.431, 36.702 and 38.241 seconds respectively, including startup, baking and denoising. The first 720p attempt exposed an invalid world sampling enum, corrected for Blender 4.5 before these runs. Only these individual frames were tested at 720p in the new stage. The complete MP4s use Preview.

### Import and environment checks

Verified Poly Haven's Desk Lamp Arm 01 listing and CC0 terms before acquisition. A clean opt-in download and an offline import produced the same embedded glTF SHA-256. The model measured 0.202 × 0.614 × 0.893 m before normalization, with two materials and three textures. Tested thumbnail creation, duplicate recognition and a 12-frame orbit. The exported worker package rendered in a clean local data directory with zero cache hits and the same MP4 SHA-256. There was no separate remote host in this test.

Imported local GLB, FBX and BLEND mesh fixtures with matching measured extents, an OBJ plane, BVH motion and 512 × 256 HDR and EXR fixtures. A short animation exercised BVH transfer. A single-frame review covered the office, adjoining corridor, residential variant, airport, hangar, tunnel, industrial room, desert terrain, ocean and studio. The mountain ridges appear in the airfield shots. The camera originally intersected the tunnel and looked through hangar trusses. The corrected default views showed both subjects. The road test rendered frames 358 and 359 of a 30-second shot. After intentional corruption only frame 358 was regenerated. Timing tests also compiled 5, 10, 30 and 1,800 second scenes.

### Regression results

- 30 Pytest checks passed in 45.40 s, including the original 15. Starlette issued an HTTPX test adapter deprecation warning.
- 2 Vitest checks and 4 Chromium Playwright tests passed. The new browser test opens, retimes, renders and plays a multi-camera study. The production build passed with a size warning for the lazy WebGL bundle. Ruff passed.
- Repeated the full media verifier after the workspace restart. All three Blender files reopened and all four decoded videos passed. The API served cached frames from the four saved projects.

### Remaining limitations

This is a tested filmmaking prototype. Fast Preview visibly shows grain, stepped motion at 12 fps, simplified reflections and stylized terrain. The faceless actor, clothing and hands need further refinement. Basic contact and timed reaching do not solve arbitrary prop interactions. Retargeting covers a limited set of BVH names and a single clip per actor. Arbitrary armature mapping, general animation layering, cloth simulation and automatic collision-free blocking remain open.

The corridor and residential room share the office kit. Secondary environments, road vehicles and the ship are basic. Camera constraints limit floor, tunnel and roof intersections on generated moves. Authored paths and extreme framing still require visual review. The lamp importer relinks glTF sidecars. Other textured models should be packed first. Orientation and size normalization cannot infer real-world dimensions from an arbitrary model. Metadata is file-based and searchable, with no large-catalogue stress test.

No new-stage full-resolution long-form export, physical flight validation, cross-machine scheduling, EEVEE performance, dedicated GPU render or non-Linux runtime was verified. Resolution controls include 1080p, 1440p, 4K and vertical formats. Each batch still bakes the entire scene, so dense multi-minute timelines can be costly. The cache uses lossy JPEG intermediates and stores edits to project definitions independently from manual Blender changes. Save manual .blend edits outside the cache. There is no round trip from them into JSON.

## Phase 3C | Northwell, The Last Lift

The available Git history ended at Phase 2 commit 4591be2. No Phase 3A or 3B implementation, branch or remote was available here. This change extends the checked-out stage, validated contracts, compositor, job queue and editor. [Run and architecture guide](docs/PHASE3C.md) · [Story](templates/northwell/rescue.json) · [Render project](templates/northwell/project.json) · [Licence manifest](assets/northwell-licences.json).

### Delivered film

A fictional recovery at a hydroelectric plant. The H.264 preview runs **60.000 seconds** at 640 × 360 and 12 fps. All 720 frames came from Blender. The cut has 11 shots in six chapters. It uses no still-image inserts, imported footage, narration, score, generative model or remote service. The existing muxer adds silent AAC.

| Time in seconds | Shot | Frames | Blender job seconds | Peak Blender MiB |
| --- | --- | ---: | ---: | ---: |
| 0–8 | inlet | 96 | 94.34 | 368.1 |
| 8–14 | crest | 72 | 135.68 | 428.4 |
| 14–18 | core | 48 | 83.71 | 407.9 |
| 18–23 | dispatch | 60 | 178.21 | 405.2 |
| 23–27 | crossing | 48 | 117.70 | 394.4 |
| 27–30 | panel | 36 | 44.76 | 397.7 |
| 30–37 | cutaway | 84 | 53.07 | 353.7 |
| 37–42 | fault | 60 | 72.02 | 362.6 |
| 42–47 | couple | 60 | 90.60 | 364.6 |
| 47–54 | ascent | 84 | 72.18 | 358.3 |
| 54–60 | return | 72 | 149.19 | 429.8 |

Linux x86_64, two CPU cores of quota, 8 GiB, no detected rendering GPU. Cycles CPU, two samples, Blender 4.5.3 LTS, FFmpeg and FFprobe 7.1.5. The final plate caches recorded **1,091.45 summed Blender job seconds** including sparse frame checks. Peak sampled single-process RSS was 429.8 MiB. Concurrent test jobs, overlap and staggered shots make this a workload measurement. It excludes superseded iterations, compositing, encoding and review. For a separate shading comparison the three independent 1280 × 720, eight-sample, 24 fps scene evaluations took 148.93 s for the gallery, 53.31 s for the drive and 99.36 s for the exterior. These are individual frames.

### Review and evidence

- Recompiled the rescue story to the saved render project. Earlier tests detected cache drift after numeric serialization and a Blender import resolved indirectly through another module. Fixed both. The new tests exercise reloading and rendering from an empty cache. Changing only graphics now reuses the 3D images. The final gallery revision rendered 144 frames and reused the other 576.
- Manually inspected multiple frames throughout the story, before and after the editorial graphics pass. Changed the console framing, adjusted crew separation, cleared the opening shaft and aligned the auxiliary drive callout. An HD inspection exposed the jacket hem intersecting the trousers during a stride and the title crossing a helmet. Revised the workwear fit and changed the title to a smaller label. Review materials include 33 frames, matching raw and finished views, and matched Preview and 720p frames.
- FFprobe confirmed duration, dimensions and rate. FFmpeg decoded 720 unique RGB frames. In a separate Blender process the verifier reopened 11 editable .blend files, sampled every camera and checked the launch, wind turbines, two animated rigs, opening covers, couplings, drum, cabin and sheave. All cameras changed on every frame within each shot. Maximum measured consecutive camera rotation was 0.02076 radians. [Per-shot measurements and SHA-256](docs/northwell-results.json).
- Automated checks passed for 60 Pytest cases, 2 Vitest cases, 5 Chromium Playwright cases, Ruff and the TypeScript/Vite build. One FastAPI TestClient deprecation warning and the Vite large WebGL chunk warning remain. Playback and review decisions were exercised in Chromium. Tests compile 10, 20 and 30 minute schedules without rendering their entire duration.

### Scope and limits

Structured direction supports automatic template selection or explicit blocking, four palettes, attached sources and advisory continuity checks. Requested media and unsupported instructions must be resolved explicitly. Masks, separate projection planes, documents and licensed footage are optional. Commercial rights are recorded from the uploader. The system cannot independently verify them.

The preview shows grain, stepped motion, faceted mountains and stylized bodies. Hands, contact with the panel, clothing and the simplified figures inside the cabin need more work. This is a staged engineering explanation. It is not a validated physical simulation. Crowded labels, view occlusions and very long text require manual review. Arbitrary mesh cross-sections and automatic shot matching are outside this implementation. The full film has only been rendered at Preview size here. Full-length HD, GPU, Windows, macOS and long-form performance remain unverified. Voice and audio production were deferred.

## Between Floors | 30-second fictional short

Run `python -m engine templates/between-floors.json Between-Floors.mp4` with the Phase 3C setup. The project adds a service lift with shaft travel, warning lights, a tracked call button, a sliding door and an upper landing. Sam's gestures and exit use the existing armature. Three cabin shots and a single-passenger cutaway join the Northwell tower, control room and drive shots. Rights are recorded in `assets/between-floors-licences.json`.

The CPU preview decoded to 360 distinct H.264 frames at 640×360, 12 fps, 30.000 seconds. Reopening all seven editable Blender files confirmed camera motion, the arm reach, the drive rotation, the door opening and the walk out. Reviewed the exported contact sheet. The two-sample preview has visible grain and stylized character motion. No narration or music. The shaft motion is illustrative and the cut skips part of the return trip.

`python -m pytest -q tests/test_between_floors.py tests/test_story.py -k 'not render and not blender'` passed 27 tests with five deselected. The final render reused 195 frames from cached scenes and sample runs.

## Phase 3A and 3B | Lighting, performance and camera studies

See the [baseline audit](PHASE_3_VISUAL_AUDIT.md), [render commands and authoring guide](docs/PHASE3.md), [measured results](docs/phase3-results.json) and [licence record](assets/phase3-licences.json). These studies extend the Phase 2 stage and coexist with the Northwell and Between Floors projects.

The optional film settings provide lighting rigs, mapped surfaces, weather, grading and shot controls. Imported assets carry review metadata and production rejects flagged placeholders. The office uses a linked sequence of actions with alternating foot targets, weight transfer, arm IK, a moving handle and a desktop contact point. The flight uses continuous motion tracks. The rotor sequence now has an inspection bay. The three studies use authored camera cuts. A separate Blender bake of the road template verified scored camera choices and a suspension action.

### Measured CPU runs

| Preview | Cameras | Seconds | Distinct decoded frames | Preview render time | 720p Cycles proof time |
|---|---:|---:|---:|---:|---:|
| A · After Hours | 8 | 21 | 504 | 870.182 s | 680.127 s |
| B · First Light | 3 | 12 | 288 | 777.512 s | 230.230 s |
| C · Alignment | 2 | 5 | 120 | 290.729 s | 571.549 s |

Linux, two CPU quota, 8 GiB limit, Blender 4.5.3 LTS and FFmpeg 7.1.5. Times sum successful Blender subprocesses, including scene setup and concurrent host load. They exclude final encoding. A ran in batches of 360 and 144 frames. C reused all 120 cached frames on a second export. All films decoded cleanly at 640 × 360, 24 fps in H.264. The CPU viewport renders the evaluated Blender geometry each frame with simplified lighting. The separate 1280 × 720 eight-sample Cycles proofs use denoising. The office proof precedes the last foot and handle shot adjustments. The early workshop view with an obstructing column is retained in the review files. The delivered angle clears it.

### Review and limits

- Inspected the three contact sheets, lighting comparisons, door grip, sidestep, chair descent, seated pose and mouse reach. The close-up follows the handle, leaving the actor's center outside the image for that 32-frame cut. The handle briefly moves out of view after release. The aircraft center remains in frame on all three shots. The fan, wheels, gear, rotor and casings have separate animated transforms.
- Reopened the Blender files and evaluated the cameras and actor rig across the full timelines. Maximum ankle displacement between consecutive tested stance samples was 2.28 mm. Swing clearance reached 94.6 mm. The palm target error stayed under 0.01 mm during the measured handle hold and reached 7.66 mm at the mouse. The stance metric excludes the side step and sit. These checks sample authored targets and cannot guarantee mesh contact.
- The largest change in forward speed per 1/12 s between consecutive samples of the first walk fell from 0.867 to 0.293 m/s. The Phase 2 route covers 7.66 m and the new first walk covers 4.61 m. This comparison measures acceleration smoothing on two different routes. The gait remains procedural. The fingers are rigid, the seat is calibrated to one character, and fast foot swings and slight intersections still warrant review.
- The viewport omits production texture maps, optical defocus, motion blur and path-traced reflections. The sets are stylized. Automatic occlusion testing samples a few times per cut. No external motion capture was used. General interaction solving, photorealism, production-length HD or 4K exports, GPU rendering and cross-platform validation remain open.
- The full Python suite passed 81 tests in 379.20 s with a Starlette TestClient deprecation warning. Ruff lint and format checks passed. No audio work or frontend changes were included.

## Phase 4A · The Seventh File

The offline office study follows one original adult investigator through a turn, corridor walk, desk approach, two-handed file pickup, sit and quiet examination. Nine cameras share an editable 28-second Blender scene. The earlier office study and editable Phase 3 rig were examined before development and used for the comparison. For installation, reproduction and limits see [the character workflow](docs/PHASE4A.md). [Measurements](docs/phase4-results.json) and [asset rights](assets/phase4-licences.json) accompany the templates.

- **Review → Characters** opens the local revision library, outfit and material controls, view studies, procedural actions and licensed clip import controls. Saved projects embed their cast. Background jobs provide progress and playback. A project that mixes a CPU viewport scene with an incompatible set switches to the full renderer.
- Atlas adds shoulders, neck, digits, toes and baked IK references to the existing rig. The performance queue handles prerequisites, interruptions, contact timing, posture transitions, masks and gesture layers. The procedural study uses floor constraints, a controlled sidestep, arm solving and document targets. It uses no capture data or third-party character model.
- The importer transfers compatible BVH, FBX, GLB, embedded glTF and Blender armature actions. A keyed 15-joint fixture exercised four containers including trimming, speed, retargeting, looping and displacement. This leaves commercial capture libraries and unusual skeletons unverified.
- The Linux x86-64 worker had two CPU cores available and 8 GiB RAM. Blender 4.5.3 LTS ran in background mode. The CPU viewport rasterized Blender's evaluated geometry and cameras at 640 × 360. The first 672 frames took 958.85 s across two Blender runs under concurrent load. The largest logged process RSS was 457,261,056 bytes. These timings exclude assembly. The 3-second front, side and rear study and 12-second movement reel were rendered separately at 12 fps. Each stair sequence maintained at least one tested sole on a step, with eight airborne frames in the run.
- Review of the initial pickup found a tight crop and four sampled frames with possible palm contact through the desktop. Reduced lateral arm swing, a revised grip and a wider lens addressed these. Rerendering frames 286–405 inclusive took 159.765 s. For this repair the other 552 validated images were explicitly copied from the initial cache. Comparing 438 non-camera animation channels in the two scenes localized all changes above 0.000001 to frames 289–402. The changed camera was confined to the repair range. Reassembled and decoded the full H.264 export at 24 fps, with 672 distinct frames. The final desk and clothing check found no palm overlap in 112 sampled poses. The document rises 0.398 m. The largest measured hand-target error was under 0.001 mm. This measures the IK reference points. Individual fingertips can still miss the surface.

### Motion review

Both saved rigs were evaluated at 24 fps. These studies have different choreography and lengths. A stance starts when the evaluated shoe sole is within 1.5 mm of the floor. Accumulated travel sums the horizontal shoe-center motion during contact. Joint angles compare local pose rotations on consecutive frames. Boundary tests include the neighboring frame.

| Measurement | Phase 3, 21 s | Phase 4A, 28 s |
| --- | ---: | ---: |
| Bones | 15 | 45 |
| Worst drift in one stance | 1.388 mm | 0.938 mm |
| Largest walking stance step | 1.056 mm | 0.938 mm |
| Accumulated stance travel | 3.506 mm | 4.379 mm |
| Peak sole penetration | <0.001 mm | <0.001 mm |
| Largest velocity change per frame | 0.159 m/s | 0.121 m/s |
| Peak joint step | 29.71° | 21.61° |
| Peak step at action boundaries | 12.61° | 2.08° |

The reviewed contact sheets and pickup sequence show the same jacket, hair and file through the cuts. The close-up still shows simplified fingers. The silhouette, hair and garment folds are stylized and the fast viewport simplifies shading. The planted stance and action-boundary measures improved, though cumulative travel increased over the longer study. These checks do not cover every mesh, frame or body size. Freeform NLA mixing, fine finger articulation, cloth dynamics, specialized equipment and social interactions, photorealistic bodies and capture-quality motion remain open. Windows, Intel macOS and GPU runs require native verification.

### Validation

The original Python regression set passed 81 tests. A separate run passed 18 Phase 4A tests. Starlette issued a TestClient deprecation warning. All three Vitest checks and six Chromium end-to-end tests passed, including export, playback, wardrobe versioning and project loading. The production web build succeeded with a bundle-size warning. Ruff lint and formatting checks passed for 86 Python files.

Both real-time Chromium plays over loopback reached 28 seconds. Browser playback-quality counters recorded 6 and 28 dropped frames respectively on this worker. The browser counted 672 and 673 frames around the initial seek. For the media frame count, FFprobe and the independent FFmpeg decode both returned 672. Smooth real-time playback on other systems needs testing.
