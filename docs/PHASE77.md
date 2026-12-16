# Phase 7.7 · Departure

**Illustrative study, pending human review.** Read the [intake audit](PHASE77_AUDIT.md) and [benchmark record](PHASE77_RESULTS.md). The production gate still blocks unapproved travel sets and performances. These studies use no AI generation, external motion clips or historical incident data.

## Run in Studio

Follow the [root setup](../README.md). Use Blender 4.5 LTS on PATH or set BLENDER_BIN to its executable. Blender runs in the background with auto-execution disabled. The tests and example below use Cycles CPU. Do not select the native viewport or EEVEE for travel sets.

```sh
npm --prefix apps/studio ci
npm --prefix apps/studio run build
python -m engine probe
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

Open http://127.0.0.1:3000 and choose Review → Open Departure study. This creates a project from the timed prompt in [departure.json](../templates/phase77/departure.json). There is no JSON upload step. The same text works in Generate with Cycles. The study requests two samples and disables denoising for the lightweight preview. Interactive planning leaves denoising enabled unless explicitly configured.

Select an item in the storyboard, then select a camera in the timeline. Use the lens slider, halve explicit camera travel or split the current interval at its midpoint. Play a cached scene, or regenerate the selected cut through the normal job queue. A partial range can be played from Renders. The storyboard player needs the full scene in cache. Camera changes invalidate that scene's cache and review receipts. A range job can regenerate a single interval under the new key. Other scenes keep their own keys.

Import a photo or MP4 in the existing asset library. Select it in **Compare with local media**. Pin a video frame to store its playback time with the cut. The viewer samples the local frame for a quantized palette and mean brightness in four halves. The measurements are descriptive. Scene geometry, lens, lighting and depth of field require judgement. A reference is never a render layer. Keep rights records for each individual item. Review decisions do not change a production licence or bypass the delivery gate.

## Prompt vocabulary and limits

Use one subject group per timed cue. For example, try “3 passengers walk slowly through boarding with luggage, 41 mm” for seven seconds. For two camera angles on one action, split the cut in Review. Use “lower the camera” or “reduce camera movement” inside a supported cue. The parser supports a small vocabulary. Check the plan before accepting any interpretation.

- Airport ground traffic uses a taxiing generic airliner and a service truck. Use “apron traffic” to engage this adapter. Aerial and surface views share a set seed, accumulated travel and taxi direction. Under the existing registry, aircraft path events are named fly, even on the ground. No historical velocities are implied.
- Baggage handling pairs one calibrated right-hand reach with a pausing belt. Five cases, cleats and the two end drums share a displacement function. This is a guide contact without lifting or throwing.
- Boarding supports one to eight Atlas adults and an unobstructed straight 3–24 second walk. Ordered lanes reserve spacing with staggered starts and different strides. Cases have travelling casters and grip targets. The method does not generalize to intersecting crowds, stairs or arbitrary luggage.
- The cabin seats up to eight aisle passengers, six by default. The first four identities continue from boarding. A location change is explicit. Stowing bags and changing into a seated pose occur offscreen. Check set-change warnings. There is no boarding bridge simulation or facial acting.
- Flat route maps take two distinct names from London, Paris, Berlin, Rome, Madrid, Lisbon, Oslo and Amsterdam. Local equirectangular projection, generalized Natural Earth coasts and procedural land colours provide context. The line is illustrative, without satellite imagery, navigational data or airline records.
- A city street uses the existing vehicle stage and instanced façade modules. Traffic is constrained to one straight lane.

## Offline reproduction

Use the same CINEFORGE_HOME throughout. Use fresh destination directories for comparisons and handoff packages. All frame numbers are zero-based. CLI render requests have inclusive last frames. The sequence manifest uses exclusive stops.

```sh
mkdir -p scratch-outputs
python -m engine direct templates/phase77/departure.json scratch-outputs/departure.json
python -m engine scratch-outputs/departure.json scratch-outputs/Departure.mp4
python -m scripts.inspect_sequence scratch-outputs/departure.json scratch-outputs/inspection
python -m scripts.verify_phase7 scratch-outputs/Departure.mp4 scratch-outputs/decoded --project scratch-outputs/departure.json
python -m scripts.handoff scratch-outputs/departure.json scratch-outputs/editorial --inspect --formats preview
python -m scripts.handoff scratch-outputs/departure.json scratch-outputs/plane --scene part002 --formats png prores
python -m scripts.genre_reels scratch-outputs/genres
```

Run the same render again to recover missing or corrupt frames. For a scene-linear sequence replace `--formats png prores` with `--formats exr`. This re-renders the saved Blender scene with no editorial overlays. The PNG and ProRes exports preserve the appearance of the finished JPEG cache, including its prior compression. ProRes is a silent editing intermediate. The CSV has frame-accurate scene and camera markers, narration text at scene entry and possible sound cues based on action names. This is a file handoff, with no automated Resolve edit or audio mix. Inspect rights before sharing packed files.

To reproduce the original framing comparison, change the baggage cue to include “36 mm” and compile the result as scratch-outputs/original.json. Run the following command.

```sh
python -m scripts.inspect_sequence scratch-outputs/original.json scratch-outputs/comparison --retry part003 --first 116 --count 4
```

A retry measures the contiguous original frames and optionally renders **one** alternative. The two triggers are projected target origin outside the frame and elevated isolated highlights. The candidate may widen the lens and enable denoising. The original remains available. The result never changes project approval. Clipped framing can be deliberate, and texture detail can fool the noise test. Inspect both versions.

## Implementation and evidence boundaries

The existing offline director sends supported cues to the travel adapter before generic interpretation. The adapter emits typed entities, beats and events. The existing World, capability registry, compiler, Blender stage and FFmpeg pipeline remain authoritative. The new review manifest compares linked scene boundaries, wardrobe asset IDs, authored channels, environmental changes and simulation time. The editable rig and saved motion journal are the evidence for evaluated poses. A change of physical set requires manual review. General continuity across arbitrary prompts remains unresolved.

Inspecting a take opens only the internal cache copy with background Blender. Hand distance is measured between a rig proxy and the modeled grip centre. Stance motion measures adjacent ankle-derived sole points within 12 mm of level ground. Neither measurement checks every deformed vertex. A seated pose is not a walking support phase. No camera score proves quality. Inspect full playback for clipping, texture instability, weak staging and unnaturally timed gestures.

Use [the asset record](../assets/phase77-licences.json) alongside the existing Phase 3 and Phase 4 manifests. Generated media stays outside Git. Phase 8 remains on hold.

## Review copy and verification

The supplied viewing MP4 has a mild FFmpeg denoise pass and interior-only median and gamma adjustments. The boarding shot receives a stronger median filter which softens fabric and signage. Only the original disclosure from the same frame is preserved over the filtered region. Keep the unfiltered master and inspect it for noise. Reproduce from the offline commands above with FFmpeg 7.

```sh
ffmpeg -loglevel error -threads 2 -i scratch-outputs/Departure.mp4 -filter_complex "[0:v]split=2[frame][source];[source]crop=128:24:496:10[label];[frame]median=radius=1:enable='between(n,240,359)+between(n,504,623)',median=radius=2:percentile=0.38:enable='between(n,360,503)',hqdn3d=3:2:4:3,eq=gamma=1.10:enable='between(n,240,623)'[clean];[clean][label]overlay=496:10" -c:v libx264 -threads 2 -preset veryfast -crf 15 -an -movflags +faststart scratch-outputs/Departure-60s.mp4
python -m scripts.verify_phase7 scratch-outputs/Departure-60s.mp4 scratch-outputs/viewing --project scratch-outputs/departure.json
```

For the separate aircraft lighting test, run `python -m engine proof-request.json proof.mp4` from a configured checkout with the request from the handoff archive. It asks for one frame at 1080p with full geometry, CPU Cycles, eight samples and denoising. The supplied JPEG comes directly from the finished cache before H.264 encoding. It retains the illustrative classification.

`--inspect` records per-frame motion statistics in each scene's motion-review.json. For keyed mesh, curve and empty transforms it retains local first and last values, ranges, peak absolute step and number of moving steps above 1e-6. Inspect each axis separately. For a parented wheel this can distinguish axle rotation from vehicle travel. Values describe local channels, not measured vehicle speeds. The channel reader targets the Blender 4.5 action API.

```sh
python scripts/check_repository_integrity.py
python -m pytest -q
npm --prefix apps/studio test
npm --prefix apps/studio run build
npm --prefix apps/studio run e2e
```

On a contended Linux CPU, use `CINEFORGE_SLOW_CPU=1 npm --prefix apps/studio run e2e -- --grep 'Cancel an active Blender'` to allow three minutes for the resumed render. The same frame reuse assertion applies.
