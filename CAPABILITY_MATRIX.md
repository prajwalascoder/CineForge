# CineForge capabilities

The cinematic director is experimental. It accepts a controlled English screenplay, a validated [Board](schemas/board.schema.json), or an explicitly configured model returning the same Board. The runtime declaration list is available from `GET /api/capabilities`. A ready check means the request can enter the renderer. Review the resulting motion and framing before approving it.

| Area | Status | Verified scope and boundary |
| --- | --- | --- |
| Prompt to MP4 | Available for supported scenes | Generate or Script uses one planner for timed or numbered scenes, validation, preview, playback and production export. Photo screenplay is opt-in. |
| Atlas | Partial | A and F use multiple actors with individual identities, timed movement, gaze and gestures. The earlier office study retains desk, chair, door and dossier contacts. General multi-person physical handovers remain unavailable. |
| Road and air | Partial | Existing truck and aircraft geometry, object tracking and path motion. The passenger flight above clouds uses retracted landing gear and a moving cloud bank. Flat ground and illustrative trajectories. |
| Maritime | Partial | B and F include a procedural survey vessel, radar, deployment gear, moving water and roll. The water uses a travelling mesh. |
| Orbits | Experimental | C combines a star, planet and satellite with hierarchical circular trajectories. An asteroid generator is also included. Scale, angular rates and appearance are illustrative. |
| Engineering | Experimental | D and F have an electric motor with keyed rotor, stator, bearing and projected labels. The existing turbine assembly is also supported. |
| Laboratory and underwater | Experimental | Procedural control room, laboratory, instruments, suspended particles, seabed and survey ROV. The ROV has rotating thrusters. The survey submarine has a separate pressure hull, propeller and twin searchlights. A procedural freighter wreck is available for discovery and wide shots. |
| Marine animals | Requires assets and implementation | E stops before rendering. No compatible species rig, swim cycle or species retargeter ships here. |
| Physics | Experimental | Blender rigid-body gravity and collision for spherical bearings on a studio deck, baked to transform keys. Other motion is kinematic unless explicitly stated. |
| Maps and graphics | Available for supported inputs | Real geodesic route animation, tracked annotations, measurements and highlights. Existing structured story tools retain charts, timelines, masked graphics and archive workflows. |
| Abstract graphics | Experimental | Procedural rotating ring sculpture. |
| Asset selection | Partial | Tagged, reviewed local model search, explicit asset IDs, project preference, rights, checksum, bounds and missing-file checks. External repositories are discovery links only. |
| World and interaction | Partial | Stable entity IDs, state transitions, event prerequisites, resource reservation, level pathfinding, actor spacing and reach anchors. No general animated prop exchange. |
| Other subjects | Unsupported unless explicitly registered | No general animal locomotion, arbitrary scientific or medical simulation, arbitrary building synthesis, fluid or cloth solver integration, or automated fact checking. |

The existing manual editor, historical example projects and the earlier structured story planner remain available. Legacy still-image workflows are separate from the cinematic director. This director never substitutes those workflows for a missing capability. Narration generation, music generation and lip synchronization are outside this phase.
