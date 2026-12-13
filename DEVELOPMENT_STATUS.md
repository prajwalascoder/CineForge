# CineForge Studio development status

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
