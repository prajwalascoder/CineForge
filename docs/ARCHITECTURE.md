# Architecture

Use the Git root with `.cineforge-root`. The single npm package lives at apps/studio. The FastAPI service at apps/api/main.py serves its production build and a SQLite-backed job queue. The Python CLI, API and trusted remote worker all use the same Project, Render, segment compiler and compositor.

## Planning and continuity

1. The Script panel's cinematic director sends a Brief to `POST /api/plan`. The CLI accepts the same JSON through `python -m engine direct BRIEF.json OUTPUT.json`. Existing `/api/direct` and `/api/story` workflows remain separate for legacy edits.
2. The offline interpreter recognizes registered subjects, a limited action vocabulary, duration, camera and set cues. Empty or unknown requirements become diagnostics. Structured input directly validates a Board. The optional provider returns only that schema. Its source verification flags are cleared. No scripts, model-provided executables, endpoint URLs or imports are evaluated.
3. A Board has a single list of entities, ordered beats and local event times. Each beat lists visible IDs, set, seed, purpose, chapter and cameras. Entity positions use metres with Z up. Orientations use radians. Atlas turn events take degrees and spin/orbit events take turns. Use unique event IDs throughout a board. A dependency must have completed before the dependent event starts.
4. The capability registry matches entity kind, subject and operations. Asset resolution checks tagged installed models and prefers reviewed assets from the open project. Unsuitable local matches are reported. Explicit missing models stop planning. The preflight checks supported sets, motion, source requirements, software availability and estimated storage. It returns findings, the editable board, transitions and a project only on success.
5. World.advance validates a private state snapshot. Resource locks and preconditions protect event order and ownership. A visibility graph routes Atlas performers around expanded rectangular footprints. Turns and locomotion compile through the existing Performance class, then the Atlas rig evaluates footfalls. Vehicle orientation follows the existing path sampler. Stops are represented by the end of a motion path. There is no general traffic simulator.
6. The storyboard compiler lowers events into ordinary Scene, Object, Action, Track, Shot and Direction records. Camera markers switch views of the same animated Blender set. Across beats, the planner carries supported transforms, links and possession forward. Projects persist the compiled motion. CLI reports retain the semantic board and transitions for editing. Replanning is needed after edits that affect later beats.

## Rendering and delivery

A job stores an immutable Render snapshot. The server claims a queued job, launches Blender in background mode with auto-execution disabled and validates each completed frame. Shader and geometry work runs in Blender. The optional C++ viewport reads evaluated meshes for lightweight previews. Cycles renders production profiles. An animated route uses the existing geographic compositor. A cinematic beat keeps its editable scene at `CINEFORGE_HOME/render_cache/<plate>/scene.blend`.

A scene's cache includes its render revision, settings, geometry, animation, relevant asset hashes and cast. Only actors referenced by that scene enter its Blender job. A separate finishing key lets labels change without rerendering the underlying plate. Recovered jobs reuse valid frames. A selected scene or frame range can be regenerated. The compositor streams encoded frames from disk to FFmpeg and verifies frame count, dimensions and stream durations using FFprobe.

The Renders panel reads job events, completed frame previews and progress logs. `GET /api/jobs/{id}/frame` exposes an active plate before final graphics. `GET /api/jobs/{id}/log` exposes recorded progress under the local data root. Do not expose this trusted-workstation service publicly. A single worker runs per server. Use independent data roots for separate machines and the [package worker](../README.md) for offline handoff.

## Adding a capability

Register supported entities, actions, parameters, dependencies, limits and status in engine/director/capabilities.py. Add any required semantic validation, asset resolution, event lowering and stage generator. Declare each new procedural ID in the asset resolver. Use a unique cache revision for visual changes. Add prompt, gap, compiler and actual render tests before claiming availability. The registry is explicit Python code under source control. Project JSON cannot install plugins.
