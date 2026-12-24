# Reusable worlds in Studio

## First run

Use an existing checkout and a **trusted** packed Blender project. Use Python 3.12, Node 24, Blender 4.5 LTS and FFmpeg with ffprobe. The application runs on the local machine. Keep it bound to loopback and run a single server worker. Example for macOS from the repository root, after updating the checkout with `git pull --ff-only origin main` when your working tree permits it.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix apps/studio ci
npm --prefix apps/studio run build
export CINEFORGE_HOME="$HOME/CineForgeData"
python -m engine probe
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

On Windows use `py -3.12 -m venv .venv`, activate with `.venv\Scripts\Activate.ps1` and set `$env:CINEFORGE_HOME = "$HOME\CineForgeData"`. Set the same home each time. If discovery misses Blender, set BLENDER_BIN to the executable inside the Blender installation. The default home is the repository's ignored data directory. Changing the home switches libraries. Copy the entire old data folder with Studio stopped to migrate existing projects and cached observations.

1. Open http://127.0.0.1:3000 and select **Worlds**. Import **DXB-CineForge.world.zip** directly. Keep the ZIP intact. The source repository excludes the world and renders. A separate earlier **DXB-Shot01-V2.zip** also works. Allow time for Blender to inspect the packed file and extract an interactive proxy. The master SHA-256 is `4451d27568bb9d98f0ba82b8dd5923ea07c39f562ce0e7efba61a85b0938c499`.
2. Enter “Create a 60-second aerial shot of DXB on 30 September 2026 at 7:05 AM using historical weather.” Click **Direct shot**. Review the projected camera, 1,440-frame timeline and source record. Use **Weather → Lock report** to pin the exact observation. Select **Save**. Subsequent changes autosave to the named project after a short delay.
3. Enter “Keep everything identical but change the camera to a 90-degree top-down perspective.” Inspect **Through lens**. Use Undo or the saved project revision selector to restore the approach. Select **Offline only** before requesting weather offline. With no report, explicitly choose manual weather. “Show Dubai Airport at night with live weather” uses the latest observation and an independent 22:00 lighting clock.
4. Use the mouse to orbit, shift-drag to pan, scroll to zoom and WASD/QE to move. Click surfaces to target a point. Draw a path by selecting two or more points at the chosen camera altitude. Smooth paths use cubic Bézier spans with shared slopes. Change position, orientation, optics and interpolation in Camera. Use Bookmarks to save a camera. Multi-angle edits use a shared time axis. Scrub or split at the playhead. Timeline keys for light exposure, clouds and visibility use absolute seconds.
5. **Preview** renders the current frame using the selected settings. Start with draft and two threads on a constrained Intel Mac. **Output → Build editable .blend** compiles the whole sequence without rendering frames. Use the queue's Blender download to open a copy manually. **Render** queues the selected format. Sequence jobs retain editable projects and individual frame downloads. Use Stop & retain frames and Resume to interrupt a run. Playback support varies by browser and codec. H.264 is the most portable option.
6. The library can duplicate, rename, update and restore worlds. Relink requires an identical master. Use Update when a master changed. Verify integrity after migration. Only export worlds with redistribution rights. A world export contains the packed master and supported sidecars. Back up the home to retain project history, the weather cache and bookmarks.

## Storage and isolation

* `engine/assets/worlds.py` indexes local source paths without moving files. Set CINEFORGE_WORLD_DIRS to additional roots separated by the platform path separator. Scan again after adding files. Drop a known DXB ZIP in the home's inbox before first startup for automatic registration. Other trusted files need explicit registration. Imported .blend files must have an active camera, packed images and local libraries. Auto-execution is disabled. This is a trusted desktop workflow, without sandboxing of untrusted files.
* `worlds/blobs/<sha256>` stores the master, inspection, checksums and compressed proxy. Copies share a blob. Revision records under worlds/versions pin the master. Repairs preserve a backup. Export packages accept specific filenames only. The reviewed survey hash protects the two taxi routes. The standalone master lacks this survey. Import the complete ZIP to support longer taxi motion and attribution.
* `engine/director/world.py` applies deterministic edits to a copy of the current validated plan. `engine/scene_compiler/world_shot.py` samples camera transforms and aircraft positions for both WebGL and Blender. Local positions are metres with Z up. DXB uses a rotated local azimuthal equidistant projection. Angles use local +Y as yaw zero and positive pitch down. Time uses the IANA zone Asia/Dubai for DXB. Set origin, axis, timezone and station manually for custom sites. Ambiguous and missing DST wall times require explicit correction.
* `engine/geospatial/weather.py` uses Iowa Environmental Mesonet for archived station observations, NOAA Aviation Weather Center for current METARs and MET Norway Locationforecast for forecasts. Credit [MET Norway](https://api.met.no/doc/TermsOfService) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) when used. Check the provider's current use and attribution terms. Report validity and retrieval timestamps are separate. The observation lookup accepts up to 90 minutes preceding the target. Missing data remains identified. NSC and CAVOK are rendered with a small illustrative cloud fraction. Rain strength and optical attenuation are approximations. Solar calculations follow the existing NOAA approximation. Moon phase is an estimated fraction of the cycle.
* `apps/api/worlds.py` and the existing queue in `apps/api/main.py` run the shared Blender stage. `recorded_world.py` opens a copy in memory, configures lighting, atmospheric effects, activity, camera markers and tracks, then saves only to the job directory. Cycles uses AgX, adaptive sampling, OIDN albedo and normal passes. Draft, clean, production and cinematic request 3, 24, 128 and 256 samples respectively. Custom accepts 1–1024 samples. Request a GPU explicitly when available. An unavailable requested GPU blocks the job.
* `outputs/world_<id>` holds the exact plan and resolved weather in manifest.json, scene.blend, render logs, runs.jsonl and frames. The worker uses chunks of up to 480 frames. It checks frame dimensions before writing content receipts and checks hashes on resume. A changed renderer, inputs or Blender version requires a new job. FFprobe checks frame count, rate, dimensions and duration for encoded video. The disk estimate is advisory. Monitor free space for long sequences.

## Evidence and boundaries

The DXB package includes Assets.md, survey data, sources and a fleet manifest. Credit © OpenStreetMap contributors, ODbL, and retain those files when migrating. See [OpenStreetMap copyright](https://www.openstreetmap.org/copyright). The city has 58,137 retained footprints, with measured or tagged height/storey inputs on 3,127 of them. The remaining heights, tower details, liveries, stands and ground activity are illustrative. A6-FKF appears once. No flight or actual gate assignment is asserted.

The local worker used Blender 4.5.3 LTS on Linux, two CPU cores and no dedicated GPU. These are native 1920 × 1080 **draft diagnostics** at three samples, including process setup. Times reflect shared CPU load.

| Run | Frames | Time | Peak resident bytes |
| --- | --- | ---: | ---: |
| Archived weather, morning approach | 720 of a 1,440-frame plan | 116.449 s | 3,827,593,216 |
| Artistic rain and night | 0 | 58.039 s | 3,906,686,976 |
| Top-down H.264 pipeline check | 0–2 of a three-frame test | 149.808 s | 3,901,722,624 |

The archive returned `OMDB 300300Z 10006KT 7000 NSC 30/24 Q1009 NOSIG` for 03:05 UTC, five minutes after the report. Solar elevation was approximately 11.69° at 07:05 GST. A separate live query returned a NOAA report valid at 09:30 UTC on 21 December 2026. The night study uses manually specified rain. A separate API test imported the migration ZIP into an empty home, duplicated, renamed and restored a world, saved a project and preset, and compiled a 1,440-frame scene with 25 aircraft, tracking, cloud and exposure keys. The master hash matched before and after. Reopening the app retained the project and preset.

* The prompt vocabulary is bounded. Inspect the plan for unrecognized details. There is no automatic global timezone polygon lookup, historical flight integration, passenger interior or generic scene understanding. Aircraft and airline mentions are metadata unless a supported activity, replacement or tracking operation is requested.
* DXB offers up to 23 parked positions and two survey paths. Only compatible swaps are supported. Three existing crew and the service actions have finite choreography. Taxis slow to a stop at the end of each path. Long takes do not invent new operations. Validate the scene for obstructions and bridge fit before final rendering.
* The proxy samples actual mesh triangles and uses aircraft silhouettes. It previews framing, sun, haze and motion, omitting full shading, distant geometry and most secondary animations. Boundary checks do not establish complete collision safety. Weather effects are artistic approximations. No validated cloud microphysics, continuous wetness simulation, windsock or full vegetation dynamics are claimed.
* The Worlds timeline covers cameras, exposure, cloud amount and visibility for aircraft, crew and vehicles. Use the original editor for footage, audio and titles. There is no unified multi-track NLE, independent keyframing of every scene property, remote farm, or EEVEE world export.
* Real tests covered H.264 and Blender scene output. Hardware acceleration, Intel macOS, Windows, full system reboot, sustained long-form export, forecast availability and the other delivery codecs still need separate validation. No production-length or production-quality approval is implied.

### Repeating the tests

Activate the Python environment and build the app first. The package test needs the separate trusted ZIP and a working Blender binary. The application tests use isolated data homes. Set CHROMIUM_BIN to an installed Chromium if Playwright's default browser is unavailable.

```bash
python scripts/check_repository_integrity.py
python -m pytest -q
CINEFORGE_TEST_WORLD="$HOME/Downloads/DXB-CineForge.world.zip" python -m pytest -q tests/test_world_package.py
npm --prefix apps/studio test
BLENDER_BIN="$(python -c 'from engine.core.config import BLENDER; print(BLENDER or "")')" CINEFORGE_SLOW_CPU=1 npm --prefix apps/studio run e2e
```

The unit suite uses recorded weather fixtures and a simulated subprocess for corrupted-frame recovery. The package test invokes Blender to reopen and evaluate the camera, moving aircraft, focus and lighting on the saved timeline. The Worlds browser test generates a small test project with Blender for an isolated import.
