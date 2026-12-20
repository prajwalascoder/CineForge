# C15 render audit and recovery

## Why the same video appeared twice

The submitted OMDB-C15.mp4 and the 7.8A delivery both hash to
`14715b97754604276c4d8b0b2d9c1e5c9ff73aaaf21a0c52869c8f12aa1dd00b`.
FFprobe identifies 120 frames at 960 × 540 and 24 fps. The link supplied during the interruption still pointed to the 7.8A file. The separate 7.8B production job's runs.jsonl recorded Blender exit 0, 1,216.826 seconds and exactly three requested frames, 0, 60 and 119 at 1920 × 1080. Its output and cache contain no 7.8B movie. A separate one-frame test requested only frame 119 at preview size. No 7.8B encode was found. Reusing the 7.8A download explains both the identical bytes and the dimensions.

At audit time the canonical checkout and GitHub main were at b88b8e4. The B edits were only in the canonical working tree. A separate older sibling checkout at 6184f1f was an ancestor. It was left alone. The integrity check found a single repository root inside the application. Stage imports start with the directory containing the Blender script. The mapped renderer does not read a previous video, use the CPU raster preview or fall back to a generic airport.

The old command selected preview by default. It only called FFmpeg with a full set of frames. Its stable output directory could retain an older MP4 for the same take even after a still-only run. The old cache already included job data and stage code, but validated cached PNGs primarily by dimensions and decodability. Neither a cache collision nor browser caching is needed to explain this incident.

## Generate to delivery

1. Studio's Director sends the brief to POST /api/plan. The offline director recognizes the installed location. Earlier versions stopped at a configuration message with CLI instructions. Normal storyboards instead used POST /api/jobs, compile_plan, the general compositor, renderer and a job-specific MP4. They never called the C15 stage.
2. Generate Storyboard for “A plane parked at Gate C15 at DXB” now offers the mapped study. Choose the mapped profile explicitly. It controls this fixed five-second shot independently of general storyboard settings. Opt in to downloads if the local cache is empty. Force regeneration creates a separate cache. Generate three stills queues POST /api/locations/omdb. The worker uses the same mapped driver as the CLI. Inspect all three stills before selecting **Reviewed stills · Render 120 frames**. The new movie job references the reviewed job and checks that the project, profile, inputs and cached review pixels still match. Changing them requires a new review.
3. scripts/location.py loads projected OSM data and checks the map files. engine/renderer/frames.py starts background Blender with factory settings, disabled auto-execution and Python errors treated as failures. stage/main.py sets the resolution, scale, frame rate, sampling and device. Its site branch runs airport_site.build, packs the maps, saves the editable scene and renders each requested frame via Cycles. The C15 stage records its evaluated Blender settings and instantiated components in stage.json. A nonzero Blender exit fails even after the last frame marker.
4. The renderer checks each native PNG and records its source job, SHA-256 and render timestamp. Only the ordered 0–119 sequence enters FFmpeg. Before publication, FFprobe counts decoded frames and checks both frame rates, size, duration and the single silent video stream. Before publication the renderer compares decoded frames 0, 60 and 119 with the native stills. A mean absolute difference above six 8-bit RGB levels at a checkpoint stops the export. This threshold is a mismatch alarm for this encoder. Studio and CLI --verify also reopen the saved scene and check the decoded video for repeated frames. Only then does the temporary file become reconstruction.mp4.
5. The player uses /api/output/JOB_ID.mp4. The mapped endpoint checks completion, job ID and file hash on disk and disables HTTP caching. A still job cannot serve an MP4. An absent or failed job does not redirect to an earlier result. Use Renders to reopen the job and retrieve the scene, evidence and logs.

## Local execution

Use the existing repository, Python 3.12 environment, requirements.txt, Blender 4.5 LTS and FFmpeg with libx264 and FFprobe. The detector searches standard macOS installations. BLENDER_BIN can point to another installed binary. Rebuild Studio with `npm --prefix apps/studio run build` and restart the API for UI changes.

One command for a fresh CPU export from the configured root, using the same adaptive threshold as the inspection run, is

```sh
python -m scripts.location omdb --fetch --cpu --profile production --threshold .075 --force --film --verify --png
```

This directly requests all 120 frames. For separate review and recovery use

```sh
python -m scripts.location omdb --fetch --cpu --profile production --threshold .075 --force
python -m scripts.verify_location data/outputs/omdb/production/JOB_ID --baseline /path/to/OMDB-C15.mp4
python -m scripts.location omdb --cpu --profile production --threshold .075 --resume JOB_ID --film --verify --png
```

Replace JOB_ID with the printed CLI identifier. Resume an interrupted film with its own ID and the same settings. Use the same --source and --out roots on every call if overridden. Normal jobs can share a cache. --force bypasses all cached scene files and frames, retaining the original source data and every earlier job. --resume deliberately selects an existing cache after checking the input digest. A changed generator, Blender version, source data or settings invalidates reuse. A changed PNG is regenerated even when its size is correct. An exclusive writer lock prevents concurrent writes. The rendered frames, packed blend and logs are local artifacts outside Git.

The default output root is CINEFORGE_HOME/outputs/omdb, where CINEFORGE_HOME defaults to data in the checkout. --out replaces that root. Each export adds PROFILE/JOB_ID. Inspect provenance.json for the base commit, dirty flag, source hashes, profile, asset receipts, requested indices, timestamps, cache hits, hashes and publication status. licences.json and credits.txt carry attributions. Blender output is in blender.log. A pure cache hit has no new Blender output. runs.jsonl contains the cache's invocation history. Hardware data is in hardware.json. No system check grants visual approval.

| Profile | Native size | Default sample cap | Default adaptive threshold | Motion blur |
| --- | --- | ---: | ---: | --- |
| preview | 960 × 540 | 16 | .085 | off |
| production | 1920 × 1080 | 128 | .035 | on |
| cinematic | 3840 × 2160 | 256 | .015 | on |

All run at 24 fps. Sampling caps are adjustable. Threshold .075 is an explicit test choice. The MacBook and GPU performance are unmeasured. See the [visual audit](PHASE78B_AUDIT.md) and [asset register](PHASE78B_ASSETS.md) for the distinction between map controls and illustrative details. No taxi, weather or historic operational record is inferred from this study.

## Source review

| Component | Role in this repair |
| --- | --- |
| templates/locations/omdb.json | Preserves the 41 mm camera and mapped origin. Supplies the door socket and a smaller illustrative fleet at adjacent stands and F12. No verified flight movements. |
| assets/concrete_floor_02.json and assets/phase78-licences.json | Pins byte lengths, hashes and rights for diffuse, normal, roughness and height files. The 1080p camera path selects 2K maps. Use --texture for a deliberate override. |
| engine/renderer/stage/airport_site.py | Builds the local map, slabs, glazing, bridge, truck and tug animation, sky and sun. Reduces excessive overlapping tyre marks and records actual Blender values and component counts. |
| stage/narrowbody.py and stage/finishes.py | Creates the window reveals, seals, gear and nacelle layers and stationary fan axes. Implements coated paint, glass, rubber, metal and pavement shaders. |
| stage/apron.py and stage/human.py | Adds loader and service-vehicle details, synchronizes wheel travel and binds protective equipment to the existing worker rigs. |
| stage/inspect_site.py and scripts/verify_location.py | Inspects evaluated animation, mesh relationships and contact, checks decoded temporal variation and produces the paired comparison. |
| engine/renderer/frames.py, scripts/location.py and scripts/location_evidence.py | Enforces process exit, per-job storage, cache isolation, evidence and publication checks. |
| engine/director/universal.py, apps/api/main.py and apps/api/locations.py | Offers the named location, routes jobs through the existing worker, enforces review continuity and validates the served artifact. |
| Director.tsx and Workspace.tsx | Exposes separate C15 settings, per-job inspection frames, review, downloads and video playback. |
| tests/test_location.py and studio.spec.ts | Exercises cache mutation, changed source, forced generation, wrong size, job transitions, stale media rejection and the offline Studio path. |

The checks cover the mapped study only. Other projects retain the existing renderer revision keys and compositor. A matching file digest establishes identity. It cannot establish aesthetic quality. The comparison downsamples only the review copy of each new still to match the submitted preview. The left column contains decoded original frames. Differences include sampling, compression and resolution as well as changes to geometry, materials and lighting.


## Render evidence

See the [development status](../DEVELOPMENT_STATUS.md) for measured times and visual limits. The preserved 7.8A clip stayed unchanged. The table lists the hashes of the fresh native PNGs. The comparison column is the mean absolute change per 8-bit colour channel relative to the matching original frame, computed after reducing the review copy to 960 × 540. No resampling is used to publish the stills.

| Frame | Native SHA-256 | Comparison |
| ---: | --- | ---: |
| 0 | `4a9f1617725b33bbae42dd8b192ed9938e9b05f2dfa089f2b74721b6964d433a` | 15.99 |
| 60 | `968c1764791ca7a5ee2d49cb39e05357dd6798a744964f0529cfd4f81357b5e4` | 16.52 |
| 119 | `8f1d210460b396e0c3502aa775007f05a03e1b7ed4509f188a086510def653df` | 16.45 |
