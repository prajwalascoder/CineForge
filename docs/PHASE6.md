# Phase 6 simulation studies

This increment covers selected interactions across the existing director, persistent world and Blender stage. The studies are fictional. The [audit](PHASE6_AUDIT.md) records the starting point. The [measurements](phase6-results.json) include output hashes and actual elapsed times.

## Run locally

From the canonical repository root, use the [normal installation](../README.md#run-the-studio) with Python 3.12, Node 24, Blender 4.5 LTS, a C++17 compiler, FFmpeg and FFprobe. Activate the Python environment. After pulling, rebuild the native helper and restart the server.

```sh
python scripts/check_repository_integrity.py
python -m pip install -r requirements.txt
npm --prefix apps/studio ci
python -m scripts.build_viewport
python -m engine probe
npm --prefix apps/studio run build
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

Open http://127.0.0.1:3000 and select **Generate → New prompt**. Paste [the Tide screenplay](../templates/phase6/tide.txt) into **Cinematic prompt**. Choose the native CPU viewport under **Production quality**, then **Generate Storyboard**. Expand the simulation details for each scene. Review the assumptions, assets, camera and memory checks. Select **Generate Preview** to see frame progress and watch the 20-second cut. A single supported sentence such as “A car drives along the road in the rain” also works. No file upload or Blender window is necessary.

For a repeatable command-line render with the same director, run the following in an activated shell.

```sh
python -m engine direct templates/phase6/tide.json scratch-outputs/Tide.json
python -m engine scratch-outputs/Tide.json scratch-outputs/Tide.mp4
python -m pytest -q tests/test_phase6.py
```

Substitute `crossing`, `dusk`, `motor`, `gravity` or `road` for `tide` and change both output names. The short Brief files explicitly request the native viewport. The adjacent report contains the resolved Board and requirements. An existing Project keeps its saved scene instructions. Regenerate the storyboard from the original prompt to opt into new movement rules.

For a complete Studio job, use the same data directory and an unused path outside it. Replace JOB_ID with the completed job ID from the MP4 URL. The verifier copies each editable Blender scene, projected camera points, motion samples, project, asset references, log and QA report before the cache is cleared.

```sh
python -m scripts.verify_phase5 JOB_ID scratch-outputs/review/Tide.mp4
ffmpeg -v error -i scratch-outputs/review/Tide.mp4 -vf "fps=1,scale=300:-2,tile=4x5" -frames:v 1 scratch-outputs/review/Tide.jpg
```

## What runs

- The director resolves assets, derives modules from operations and environment, then checks property ownership, physical inputs, resource estimates and source requirements. Each module declares entities, inputs, geometry, dependencies, cost, interactions, validation and limitations. Unsupported free motion, incompatible contact properties, missing marine rigs and excessive estimated working sets block the proposal. Estimates are approximate and include Linux cgroup limits where available.
- Coordinates use metres, seconds, kg and radians, with +Z up and +X forward. Ocean headings are degrees counterclockwise from +X. Current is a two-component velocity in m/s. The five seeded wave bands use finite-depth dispersion with an advective current. Height and chop are authored visual controls. The Blender stage animates ten spatial shape keys on a moving grid, compensating their phase as the grid moves. Four hull probes sample that same field for mean heave and fore-aft and transverse slopes. A response factor scales this motion. The camera damps heave and respects a minimum height. Foam depends on hull heading and speed. The native shader adds ripples, glints, cloud shading and broken white water. The editable Blender file retains the moving mesh and linked foam patches. Its appearance differs from the native export.
- World time advances across cuts. A full-beat two-point cruise preserves a constant velocity through aligned paths. Partial movements still ease. A change in direction, seed or sea state between scenes may introduce a discontinuity. Keep those inputs consistent for a continuous shot. The world tracks travelled distance for road wheels. The car has a contoured shell, rotating hubs, steering, suspension on the sprung body and a level road with wet or snow-verge treatments. Aircraft inlet motion uses seconds. Tyre travel gates on height and gear. Clouds, precipitation, kelp, suspended particles, propellers and the ship scanner use world time. The technical study animates an exposed rotor, bearing parts and tracked component labels.
- **A** denotes illustrative animation. **B** is limited to isolated Bullet bearing drops with assumed mass, spherical collision geometry, gravity and contact settings. The sample uses a 0.24 m radius and 1 kg illustrative body, without measured material data. The deck and bearing restitution defaults are 0.73 and 0.81. Bullet uses approximately 480 substeps per second. At 12 fps the previous 80 substeps per frame suppressed this particular rebound. Numerical contact varies with step size. **C** source-driven and **D** independently validated designations are unavailable. A citation alone cannot certify a simulation.
- Frame and scene keys include simulation settings, world start and relevant asset hashes. The stage samples the full beat even when rendering selected images. Motion records include the seed, simulation settings and environment, then one row per frame with global time, camera, evaluated positions and quaternions, active actions and warnings. Finite-difference velocities start at the second sample. A truncated record triggers evaluation again. The recovery test renders across two beats, reuses a selected range, corrupts one frame and then truncates the motion file. It checks regenerated image bytes, water contact and numerical poses.

## Review and limitations

Native preview on Linux x86-64, two CPU cores, 8 GiB, Blender 4.5.3 and FFmpeg 7.1.5. Every row is a separate 640 × 360, 12 fps H.264 render with zero reused frames. These single runs include encoding and variable machine load. They are unsuitable for extrapolating production render times.

| Study | Seconds | Frames | Elapsed seconds | Observation |
| --- | ---: | ---: | ---: | --- |
| Phase 5 dusk at 5ce513a | 3 | 36 | 10.5 | No convincing trailing wake |
| Dusk | 3 | 36 | 13.7 | Visible foam and reflected light |
| Rough crossing | 6 | 72 | 21.2 | Two cameras, 0.641 m heave range |
| Motor | 4 | 48 | 9.7 | Rotor detail and three tracked callouts |
| Drop | 2 | 24 | 6.5 | 1.85 mm maximum sampled deck penetration and 0.625 m rebound clearance |
| Rain on the road | 3 | 36 | 15.3 | 20.42 m between first and last sampled positions |
| Tide | 20 | 240 | 65.3 | Two ocean shots, descent, motor insert and wreck discovery |

Tide played to completion in headless Chromium with zero reported drops. The 240 decoded frame hashes were distinct. The observed x velocity at the first cut was 2.200001 m/s. The first 96 samples cover 0.634 m of heave. These checks establish movement and playback only. The drop settles before the end, so unique compressed frames do not imply continued physical motion.

The CLI Brief reproduced the five Studio scene definitions and cache keys. Two CLI runs reused all 240 Blender frames and took 5.9 and 3.4 seconds respectively, including finishing and encoding. The encoded files differed. FFmpeg reported SSIM 0.995815 between the Studio movie and the first CLI re-encode and 0.999873 between the CLI re-encodes. Treat hashes as identifiers of individual deliveries. Byte-identical MP4 output is unverified.

Frame review caught an ocean shadow boundary and a boxy first car design. The revised footage removes the displaced sea from the shadow casters and replaces the car body with shaped panels and glazing. Low sun still produces a strong hull shadow. The wide wreck shot begins with the submarine partly outside the frame. Terrain is visibly faceted, rain is sparse, spray and wakes are stylized, and the motor cutaway omits electromagnetic fields. There is no validated buoyancy, CFD, soft-body or cloth solver, arbitrary vehicle suspension, new animal retargeter, general obstacle avoidance, continuous weather interpolation, or general-purpose geographic elevation importer in this increment. The bearing bake cannot hand off live Bullet state between beats. Collision proxies, sampled framing and camera-origin diagnostics cannot prove all geometry is clear. GPU, macOS, Windows and production-size output remain untested here.

No external scene assets were acquired. The studies use CineForge procedural geometry and existing bundled typography. See [licence notes](LICENCES.md) and the Studio export manifest. No real incident or scientific measurement is depicted.
