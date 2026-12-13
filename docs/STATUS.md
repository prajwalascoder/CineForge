# CineForge Studio 0.1 verification and scope

This historical report covers Phase 1. See [current status](../DEVELOPMENT_STATUS.md) for Phase 2. The master specification describes a larger production system. This document distinguishes working paths, narrowly tested paths and future work.

## Verification performed

The Linux x86-64 machine exposed a two-core quota, 8 GiB memory and no Cycles GPU. Blender 4.5.3 LTS was installed separately with its archive checked against the published SHA-256 list. The system Blender was 4.3.2. Rendering used the 4.5.3 executable. FFmpeg and FFprobe were 7.1.5, Python 3.12.14 and Node 24.22.3.

| Check | Observed result |
| --- | --- |
| Static checks | Ruff passed. TypeScript and Vite production build passed. The lazy Three.js bundle produces a chunk-size warning. |
| Automated checks | 15 Python tests, two Vitest tests and three Chromium Playwright tests passed. Starlette emits a test-client deprecation warning. |
| Starter film | 40 s, 1280 × 720, 24 fps, 960 H.264 frames, AAC audio and six SRT cues. Decoded with FFmpeg. Sample illustrations use pan and zoom. |
| Blender blocking | 18 Cycles CPU frames, 640 × 360 at 12 fps. Aircraft, faceless actor and a vehicle. Also rendered with denoising for visual review. |
| Recovery | Cancelled after one Blender frame and resumed with it cached. Corrupted a cached still frame and recovered it. A full 720p rerender reused all 960 frames. |
| Length test | 7,200 frames at 12 fps over 600 seconds with matching audio. Fifteen repetitions of six sample shots, 6,720 cache hits. This tests timing and assembly, not ten minutes of unique 3D content. |
| Delivery sizes | Three frames each in both landscape and portrait at 720p, 1080p, 1440p and 4K. Measured actual streams with FFprobe. |
| Package handoff | A second data directory and separate worker process rendered the zipped six-scene project to 960 frames at preview resolution. Both were on the same host. |
| Portability | Wheel-only dependency resolution succeeded for CPython 3.12 on Intel macOS, Apple Silicon macOS and x64 Windows. Runtime execution was tested on Linux only. |
| Suggestions | Offline director tested. Optional compatible model interface tested with a mocked reply, including rejection of extra verification fields. No external AI endpoint was contacted. |

## Delivery boundaries

| Area | Implemented | Remaining production work |
| --- | --- | --- |
| Editing | Projects, revision history, script import, manual source checks, chapter lines, editable storyboard and timeline, frame stepping, scene trim, split, duplicate, undo, clips and waveforms | Multi-user workflows, large-project UI optimization, arbitrary track routing, precise ripple editing and continuous animation through cuts. Split scenes currently restart procedural motion. |
| Rendering | CLI, API jobs, inclusive ranges, caching, retry, SSE, CPU rendering, worker packages, requested GPU/EEVEE with CPU retry | Real GPU and remote-host qualification, device scheduling, preflight capacity estimates, process supervision, HDR/lossless masters, 30-minute unique scene stress test |
| Asset library | Local import, metadata, search, manifests, file checksums and duplicate detection, media thumbnails, normalization for imported model geometry | Automatic rig analysis, model thumbnails, native previews of imported meshes, full dependency relinking, texture/HDRI authoring, asset updates and object storage |
| People | Reusable identity, scale and materials, faceless primitive geometry and articulated walk, run and wave actions | Production models, deforming rigs, retargeting, IK, grounding, animation blending, interaction library and crowd motion |
| Aviation and vehicles | Procedural generic jet and car, bank, cruise, taxi and linear travel, simple environments | Verified trajectory ingestion, physical flight model, detailed mechanisms, wheeled dynamics, engineering diagrams, cabins and additional vehicle families |
| Maps and graphics | Geodesic route, distance, GeoJSON polygons, Natural Earth land, three map themes, animated bars, line, counter, titles, lower thirds and fades | Terrain, historical datasets, satellite tiles, globe zoom, boundary transitions, collision-aware label placement and advanced graphics |
| Cinematography | Nine motion choices, scene and shot camera overrides, tracking, lens, Blender aperture, shake, motion blur and light presets | Full camera library, collision checks, automated blocking and framing, calibrated weather and materials, large environments and level of detail |
| Audio | Uploads, browser recording path, trim, measured waveform peaks, loudness and silence analysis, normalization, compression, noise reduction, music ducking, scene-timed SRT and burn-in | Physical microphone and optional speech-tool testing, word alignment, separate effects and ambience buses, provider integrations and broadcast loudness mastering |
| Editorial review | Linked citations, source attestation, automatic reconstruction labels, local rules and opt-in model suggestions | Independent fact checking, historical dataset review, rights clearance and editorial signoff |

A browser viewport, an illustrative reconstruction and a physically validated simulation have different evidentiary value. This release supplies the first two. It makes no claim about accident dynamics, incident causes or the authenticity of any depicted event.
