# CineForge capabilities

## 7.9 · [Local world director](docs/PHASE79.md)

| Capability | Working path | Boundary |
| --- | --- | --- |
| Persistent environments | Worlds → Import, Update, Relink, Check integrity, Restore | Trusted packed projects, separate DXB ZIP, user-confirmed redistribution rights for custom exports |
| Direction and editing | Direct shot, multi-angle camera timeline, bookmarks, project revisions | Offline grammar, metric proxy, finite DXB actors, no universal prompt interpretation |
| Weather | Historical IEM, current NOAA, MET Norway forecast adapter, cache and manual mode | METAR queries exercised, forecast integration needs field verification, rendering uses artistic approximations |
| Rendering | Individual shots, editable scene, video, PNG or EXR, CPU or explicit GPU | Linux CPU and H.264 exercised, full-length exports and other platforms pending |

## 7.8A · [Mapped airside study](docs/PHASE78A.md)

| Capability | Working path | Boundary |
| --- | --- | --- |
| Location | OSM XML to local metres, Skadi grid export, solar vector and control validation | Single calibrated OMDB shot, planar apron, CLI only |
| Assets | Existing library plus restricted DAE and independent static LOD preparation | No automatic rights, orientation or visual approval |
| Delivery | 120-frame Cycles preview, 1080p stills, editable scene, measured contacts, cache reuse, credits and playback | Illustrative. More detail and review required before production |

## 7.7 · limited to illustrative studies

| Capability | Working path | Boundary |
| --- | --- | --- |
| Directed travel | Timed natural-language cues, multiple metric sets, street traffic, flat route | Controlled vocabulary and eight city names. No surveyed airport, real operations or historical reconstruction. |
| Performance | Calibrated belt inspection, rolling cases, ordered walkers and seated head gestures | Existing faceless Atlas rig. No new mocap or facial system. No arbitrary crossing crowds. |
| Continuity and edit | Linked boundary checks, clock, cut markers, reference pins, review decisions and range regeneration | A scene edit invalidates its cache. Changed environments and offscreen interactions need review. |
| Evidence | Blender readback, decoded video checks, bounded framing and noise retry | Proxy measurements cannot establish realism or guarantee absence of intersections. |
| Handoff | Local BLEND, JPEG-derived PNG and ProRes, linear Blender EXR, H.264, CSV and JSON | No native Resolve timeline or automatic source-footage camera solve. |

[Commands and limitations](docs/PHASE77.md) · [Measured evidence](docs/PHASE77_RESULTS.md)

## 7.6 corrective work · pending owner review

| Area | Working scope | Remaining acceptance work |
| --- | --- | --- |
| [Source and delivery](docs/PHASE76_GATES.md) | Digest-bound asset review, provenance ranking, technical preflight, Studio replacement | Strict delivery eligibility limited to reviewed rigid studio subjects |
| [Humanoid import](docs/PHASE76_RIGS.md) | Skin and ancestry checks, baked FK, fitted operator, root motion, foot locks, recorded transfer and layered clips | Active control rigs, broad actor diversity, facial performance, joint correctives and professional motion library |
| [Contact and motion](docs/PHASE76.md) | Planted turns, sampled terrain, crouch and grasp, dedicated underwater motion and clearance diagnostics | Load and grip forces, general climbing, crawling, subframe collision, motion approval |
| [Landscape](docs/PHASE76_ENVIRONMENT.md) | Linked multi-species scatter, banks, ridges, cave deposits, moisture response, preserved water | Surveyed terrain, scanned rock geometry, verified flora, natural ridge silhouettes |
| [Materials](docs/PHASE76_MATERIALS.md) | Offline map verification, UV diagnostics, mapped fabric, rock and mud | Close framing, seams, skin, vegetation and lighting review |
| [A–G](docs/PHASE76_TESTS.md) | Local Cycles diagnostics, editable scenes, sampled geometry checks and film studies | Continuous delivery-cadence pictures and human approval |

## Earlier releases

The cinematic director is experimental. Lettered examples in the first table refer to the earlier universal director studies. It accepts a controlled English screenplay, a validated [Board](schemas/board.schema.json), or an explicitly configured model returning the same Board. The runtime declaration list is available from `GET /api/capabilities`. A ready check means the request can enter the renderer. Review the resulting motion and framing before approving it.

| Area | Status | Verified scope and boundary |
| --- | --- | --- |
| [Photorealistic request](docs/PHASE7.md) | Restricted | Explicit fidelity, per-shot asset checks, source scale and Cycles delivery constraints. Only reviewed studio products can qualify for further human review. Outdoor studies, digital humans and complex interaction remain illustrative. |
| Daylight and reference QA | Partial | Airfield, road and rail CPU samples and FFmpeg contact sheets were generated. See the [review](docs/PHASE7.md#measured-baseline-for-daylight-studies). Reference matching and long-range motion remain open. |
| Prompt to MP4 | Available for supported scenes | Generate or Script uses one planner for timed or numbered scenes, validation, preview, playback and production export. Photo screenplay is opt-in. |
| Atlas | Partial | A and F use multiple actors with individual identities, timed movement, gaze and gestures. The earlier office study retains desk, chair, door and dossier contacts. General multi-person physical handovers remain unavailable. |
| Road and air | Partial | Touring car, truck and aircraft paths, wheel rotation, steering, suspension approximation, tracked shots and time-based inlet rotation. The passenger flight above clouds uses retracted landing gear and a moving cloud bank. Flat ground and illustrative trajectories. |
| Maritime | Partial | Directed ocean scenes use a seeded wave field, hull probes, heading, pitch, roll, heave and wake on the procedural survey vessel. Imported hulls lack coupling. Older projects retain authored motion. |
| Orbits | Experimental | C combines a star, planet and satellite with hierarchical circular trajectories. An asteroid generator is also included. Scale, angular rates and appearance are illustrative. |
| Engineering | Experimental | D and F have an electric motor with keyed rotor, stator, bearing and projected labels. The existing turbine assembly is also supported. |
| Laboratory and underwater | Experimental | Procedural control room, laboratory, instruments, suspended particles, seabed and survey ROV. The ROV has rotating thrusters. The survey submarine has a separate pressure hull, propeller and twin searchlights. A procedural freighter wreck is available for discovery and wide shots. |
| Marine animals | Requires assets and implementation | E stops before rendering. No compatible species rig, swim cycle or species retargeter ships here. |
| Physics | Experimental | [Phase 6](docs/PHASE6.md) plans, classifies and records supported interactions. Bullet contact parameters apply to spherical bearings on a studio deck. Other motion is illustrative. No independent validation. |
| Environmental response | Partial | Animated swell, visual cloud shading, wind-driven precipitation, wet road surfaces, snow verges, current-driven kelp and suspended particles. No general atmosphere or fluid solver. |
| Maps and graphics | Available for supported inputs | Real geodesic route animation, tracked annotations, measurements and highlights. Existing structured story tools retain charts, timelines, masked graphics and archive workflows. |
| Abstract graphics | Experimental | Procedural rotating ring sculpture. |
| Asset selection | Partial | Tagged, reviewed local model search, explicit asset IDs, project preference, rights, checksum, bounds and missing-file checks. One reviewed catalogue adapter is available with explicit opt-in. |
| World and interaction | Partial | Stable entity IDs, state transitions, event prerequisites, resource reservation, level pathfinding, actor spacing and reach anchors. No general animated prop exchange. |
| Other subjects | Unsupported unless explicitly registered | No general animal locomotion, arbitrary scientific or medical simulation, arbitrary building synthesis, fluid or cloth solver integration, or automated fact checking. |

The existing manual editor, historical example projects and the earlier structured story planner remain available. Legacy still-image workflows are separate from the cinematic director. This director never substitutes those workflows for a missing capability. Narration generation, music generation and lip synchronization are outside this phase.

## Phase 5 · Verified scope on 14 December 2026

The [Phase 5 results](docs/RENDERING_BENCHMARKS.md) use a separate set of prompts. The tests ran through Generate and the ordinary Studio queue. No prompt selects a finished video or an entire demonstration template.

| Area | What worked | Limits |
| --- | --- | --- |
| Discovery and processing | Subject aliases, tags, shot detail, source and licence checks, compatible project reuse, ranked alternatives, rejection reasons, hashes, model inspection, thumbnails, advisory score, recipe inventory and quality review | Finite vocabulary and one pinned external model. No embeddings, visual matching, broad web search or AI mesh service. |
| A · Underwater | Research vessel, moving waves, scanner, submarine descent and propeller, twin survey lights, suspended particles and freighter wreck | Keyed depth and approximate beam scattering. No buoyancy or hydrodynamic solver. |
| B · Space | Rocky surface, atmosphere rim, orbiting moon, spacecraft flyby and animated solar hinges. One to five panels per array | Stylized scale, shadows and orbital paths. No ephemeris. |
| C · Whale | Correctly blocked at planning with species and motion requirements | Needs a reviewed licensed whale mesh, cetacean rig, compatible swim cycle and a species-specific transfer and playback adapter. No animal render. |
| D · Fictional settlement | 1–12 houses, 1–4 floors, façade width and age controls, timber, masonry, roofs, path, stalls, spruce, wind and walking Atlas inhabitants | Flat walking strip and stylized wardrobe. No verified historical reconstruction or terrain-aware crowd navigation. |
| E · Engineering | 8–28 motor slots, cutaway option, keyed shaft and rotor, separated components and tracked labels | Illustrative geometry. No electromagnetic calculation, tolerances or general CAD importer. |
| F · Rail | 1–6 cars, 4–12 windows, wheel motion, sleepers, forest, seeded ridges, morning light and tracking shots | Level straight track. No curved rail, routing or suspension simulation. |
| G · New combination | Ringed gas planet, then an asteroid orbiting a star. Automatic adjustments to single-planet framing and orbital coverage | Two short beats, artistic trajectories. |
| Imported motion | Naming and hierarchy inspection, approved humanoid action selection, Atlas bind-space transfer, tested with a synthetic clip | Automatic transfer requires a compatible full-beat solo action for the actor, limited to wave, nod or look. Family recognition alone cannot animate a new species. |
| Planning and delivery | Per-scene workload, hardware checks, measured cost history, camera rules, selective preview, recovery, 360p and 720p native previews | Single job worker. Only selected compositions have framing corrections. No general image critic, automatic scene repair or new production-length benchmark. |

## Phase 7.5 · Incomplete

[Studio workflow](docs/WORLD_STUDIO.md) · [Engineering guide](docs/PHASE75.md) · [Test report](docs/PHASE75_TESTS.md)

| Capability | Verified scope | Remaining limits |
| --- | --- | --- |
| A · Semantic planning | Controlled English and structured Boards, metric extents, material controls, explicit overrides, location and period context, diagnostics, references and reuse decisions | Heuristic confidence, no general language or historical verification. The optional provider supplies data only. |
| B · Geometry | Six static families, tiled karst, water, linked vegetation, rooms, moving articulated swimmer and shared earlier aircraft, vehicles, machines and maritime sets. Geometry Nodes repetition and particles, UV repair and two detail levels. | Per-family constraints, simplified material response and topology. Lake/river/coast meshes tested numerically, lake in a short render. No general mesh synthesis. |
| C · References | Raster photos and drawing types, multi-view calibration, reference hashes, measurements, tint, rough shape/material hints, reviewed mesh inputs and corrections | Unseen geometry assumed. Maps and diagrams need interpretation. No automatic survey, arbitrary image reconstruction or photogrammetry. |
| D · Generation | Trusted recipes, bounded Blender processes, recovery checkpoint, one mesh repair pass, preview, quality evidence and explicit approval | No generated code execution or autonomous artistic refinement. Trusted workstation and input files required. |
| E · Library | Immutable generated geometry, versions, source metadata, exact reuse after approval, semantic tags, pinned IDs and hashes | Family-level lineage. Approved bakes are static. Animation rigs require their existing adapters. |
| F · World | Multi-camera seeded set, connected rooms and tunnel, placement checks, linked meshes, terrain tiling and view-dependent vegetation or tile detail | Fixed district membership across beats, no continuous general collision solver, unbounded streaming or surveyed geography. |
| G · Studio | Generate controls, region view, footprint diagram, transformations, reference uploads, job monitoring, previews, inspection, replacement and selective scene export | Regeneration creates a separate project. No general mesh editor or automatic correction of all surroundings. |
| Benchmarks | Four-shot cave study and six additional CPU Cycles clips, plus model thumbnails and a Studio MP4 | Illustrative previews only. Direct reference match, scientific and production approval remain open. |
