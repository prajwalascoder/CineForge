# Operation and data flow

See [Meridian](PHASE2.md) for the cinematic stage, keyframe channels, hardware selection and recovery.

## Boundaries

The React/Vite application edits typed project snapshots. Zustand owns transient playback, scene selection and undo state. FastAPI validates contracts with Pydantic, writes revisions through SQLAlchemy and runs Alembic migrations on startup. A change based on an obsolete revision receives HTTP 409. Save a copy or reopen the latest version before editing further.

The API persists job inputs in SQLite. One worker thread processes them sequentially to limit peak resource use. The /api/events SSE stream reports progress. Restarting recovers jobs marked running. A cancellation can take time during an individual external audio or encoding operation.

The engine does not import the web application. The scene compiler resolves dependencies, verifies hashes, rounds durations to whole frames, intersects the requested range with scene boundaries and computes cache keys. Project, timeline, source, shot, character, scene and asset records use schema version 1.0. Unrecognized fields are rejected. Rebuild JSON Schema files and sample inputs with `python -m scripts.contracts` after changes.

Blender runs headlessly in factory settings with automatic script execution disabled. Only subprocess scripts running inside Blender import bpy. The renderer receives validated scene data and resolved model paths. It uses short batches, hands off each completed PNG separately, then the compositor applies disclosure labels, subtitles and graphics. Cached intermediates are high-quality JPEGs. The compositor streams them into FFmpeg, mixes 48 kHz audio, and checks dimensions, frame count and audio duration with FFprobe before publishing the MP4. A new export reuses decoded, size-checked frames. Re-encoding and mixing restart after interruption. This is a lossy delivery pipeline. There is no EXR mastering workflow.

## Files and trust

CINEFORGE_HOME overrides the default data directory. Keep the database on a local filesystem. Stop the app and back up studio.sqlite3 and library together, plus outputs to retain prior exports. A project package includes the current project and used assets. It excludes revision and job history. The render_cache directory may be removed when idle to reclaim space. Clean up temporary job or cache subdirectories after a hard shutdown only when no processes are running.

Treat media, Blender files and worker packages as trusted inputs. Scene JSON cannot supply executable code. Native parsers still process media and may resolve linked files. The server has no user accounts, tenant isolation, upload quotas or hardened render sandbox. Keep it on loopback or behind a trusted private access layer. A project or its citations may contain sensitive details. Do not publish the API to the open internet.

For portability, pack model resources before import and prefer self-contained GLB or embedded glTF. Blender, FFmpeg, FFprobe and optional eSpeak binaries are external tools. No downloads occur during rendering. Use one Blender version and engine across a job. Hardware and engine changes can alter pixels. Use a fresh data root after renderer upgrades or when switching hardware with an existing cache.

## Formats and coordinates

Photo scenes support JPEG, PNG and WebP. Video scenes use MP4 with looping visual frames and independent audio lanes. Audio supports WAV, MP3, Ogg, WebM and M4A subject to the local codecs. The model importer uses Blender's GLB, embedded glTF, OBJ, FBX and BLEND readers. Submit glTF buffers and textures as sidecars on import or embed them. HDR and EXR can light cinematic scenes. BVH can supply character motion. SVG remains a catalogue format.

Blender uses metres, Z up, XYZ Euler rotations in radians, and focal length in millimetres. Custom object lists replace the automatically chosen subject. An object asset_id can identify a procedural aircraft, character, vehicle, truck, ship, turbine, sphere or cube, a project character ID, or an imported model ID. Camera targets use object IDs. Shots change cameras at seconds from the start of the scene.

Routes accept WGS 84 [longitude, latitude] pairs and an optional polygon GeoJSON FeatureCollection. Projected rendering uses a midpoint-centred azimuthal equidistant projection with geodesic interpolation. Total length comes from the ellipsoidal geodesic. Distances away from the projection centre and areas can be distorted. The simplified map layer omits interior holes and may show artifacts near the antipode. Check regional boundaries against authoritative sources. No timeline, speed or causal inference should be inferred from a displayed route.

## Optional services

The default director uses local deterministic rules. Set CINEFORGE_DIRECTOR_URL to a full OpenAI-compatible chat completions URL and CINEFORGE_DIRECTOR_MODEL to a model identifier to expose an additional opt-in button. CINEFORGE_DIRECTOR_KEY is optional. Use an approved local endpoint or a trusted HTTPS provider. Clicking the AI button sends the script and a schema to that provider. Output is constrained to built-in visuals, timing, narration, camera and light suggestions. Additional fields, including claims of verification, are rejected. Review all suggestions before replacing the timeline.

If eSpeak NG or eSpeak is on PATH, the audio editor exposes English scratch narration. Confirm rights and pronunciation before distribution. There is no voice cloning. The optional external model endpoint and local speech binary are independent of normal rendering.
