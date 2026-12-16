# Phase 7.7 · review record

## Scope and sources

The benchmark is **fictional, illustrative and unapproved**. The cloud checkout contained no owner reference screenshots or prior movie to compare. The internal before/after is a camera and sampling comparison against our own first take. No equivalent-studio claim can be made.

The supplied travel brief generated six timed scenes. The same compiler, camera baking, Cycles subprocess, frame cache and FFmpeg composer used by the application made all six. No generated video service, flat animation substitute, stock plate, voice, looping footage or time extension was used. The map is flat by design. Its coastline geometry, ink, lettering, moving marker and progressive route curve are Blender objects.

## Render record

Cloud Linux x86-64, two CPU quota equivalents, 8 GiB memory limit, Blender 4.5.3 LTS in background mode, Cycles CPU, preview geometry, two samples, 640 × 360, 12 fps. Different jobs ran concurrently and the workspace resumed between takes. The figures are measured wall times for Blender invocations from runs.jsonl. They exclude final editorial encoding and do not predict production GPU speed.

| Time | Subject | Frames | Blender seconds | Peak process MiB |
| --- | --- | ---: | ---: | ---: |
| 00–10 | Aerial and apron traffic | 120 | 278.78 | 509 |
| 10–20 | Aircraft on runway | 120 | 426.56 | 486 |
| 20–30 | Belt, revised 29 mm lens | 120 | 482.15 | 424 |
| 30–42 | Travellers, revised elbow | 144 | 804.34 | 521 |
| 42–52 | Seated cabin motion | 120 | 402.79 | 539 |
| 52–60 | London to Rome chart | 96 | 237.92 | 342 |

Total unique timeline frames 720. The first scene includes four probe frames recovered from cache. An intermediate composition took 525.2 s to replace the 120-frame baggage scene and reuse the remaining 600 frames. Encoding took 18.50 s in that run. A rejected earlier baggage render took 401.4 s including composition and is excluded from the table.

The original boarding take measured 608.54 s. The revised take includes a deliberate process pause during a concurrent recovery test. The final assembly read all 720 distinct timeline positions back from the completed scene caches in a 24.0 s run including 13.26 s of H.264 encoding. No neighbouring image was substituted for a missing frame.

The separate 1920 × 1080 aircraft study used full geometry, eight samples and denoising at local frame 120 of a 24 fps timeline. Blender measured 1213.57 s and 2176 MiB peak RSS for this one low-priority job competing with the animation renders. The livery and engine are more legible. The smooth fuselage, repeating terminal modules and angular hills still read as illustrative. This is a lighting study. A full-resolution film was not rendered.

## Visual inspection

Reviewed the start, midpoint and final frames of every cut. Decoded all 720 frames of both the unfiltered and filtered MP4s. Each ran for exactly 60 seconds at 12 fps with zero identical adjacent pairs in the reduced-resolution check. The filtered viewing copy reduces isolated speckles, with some detail loss. Glazing and the floor still sparkle in the boarding shot. Also inspected all camera records for target visibility and ran low-resolution adjacent-frame brightness and isolated-highlight checks. A positive image delta alone does not establish movement.

- **A**. The plane and service vehicle move right beneath the moving camera. Repetitive terminal fronts, bare grounds and simplified mountains make the scale feel schematic. There is little ground activity.
- **B**. The tracking view picks up the aircraft on the same ground path. Engine, landing gear, coloured tail and glazing read clearly in profile. The wheels are small and the background looks faceted. Ground speed is illustrative.
- **C**. A worker reaches toward the pausing middle case and releases it. The original 36 mm push cropped the helmet. On frames 116–119, one controlled retry widened the lens to 29 mm and enabled denoising. The projected root was outside in 4/4 original frames and 0/4 revised frames. The isolated-highlight fraction changed from 0.000627 to 0.000115. The full revised preview retains the wider lens and the fast, noisy sampling configuration. The test is too short to establish overall motion quality. The brim casts a heavy shadow.
- **D**. Different outfits and body shapes persist through the queue. Cases roll and the poses change. The stance and grip remain stylized, with similar reaching arms, bright glazing and a limited lateral path. The tight end frame cuts into the luggage. Free navigation, foot contact on slopes and crowd variety remain open.
- **E**. The camera now passes through an open vestibule, after a first probe obscured the actors behind seat backs. The passengers turn and nod, but have limited upper body acting. The target origin at the floor leaves the frame for 75 frames as the shot closes in on seated torsos. The priority is the heads, which remain visible. Seat and garment clearance still require visual review. The four missing bag-stow actions are flagged at the set change.
- **F**. The line draws toward Rome with both city labels visible. The coast is generalized, the land pattern looks mottled and this is not an actual satellite product. Thin lettering and highlights trigger a detail warning.

## Animation evidence

- The two inlet fans each change through 119 consecutive intervals in the aerial. The first fan ends at 88.06 radians and resumes at 88.80 in the next saved scene, a one-frame step. The tyre and fan tracks have different rates.
- The guide grip and palm proxy in the sorting hall differ by less than 0.001 mm over 25 sampled contact frames. This measures target agreement. The actor does not support the weight of the bag.
- The original boarding take had an 89.55° local right forearm change between consecutive frames. A rearward elbow pole for the rolling-luggage action reduced the maximum to 15.88°. The largest measured local change remains 37.92° in a shin. At 12 fps the steps still look brisk. Centre spacing never fell below 1.807 m. Over 576 evaluations the largest palm-to-grip target distance was under 0.002 mm. For 618 pairs of sole samples within 12 mm of the floor, mean horizontal displacement per frame was 0.61 mm and the maximum was 15.75 mm. The proxy penetration maximum was below 0.001 mm. These figures do not measure fingers, shoe surfaces or collisions between bodies.
- In the cabin, six rigs perform seated motion. The largest consecutive head rotation was about 4.52 degrees. Eye direction, fingers and facial acting were outside this test.
- The chart curve advances from zero to one with 77 steps above the 1e-6 threshold. The pauses allow the labels to be read at the start and end of the shot.

## Cross-genre evidence

Each sample is a continuous 12-frame, one-second excerpt at 12 fps. The first, middle and last frames were reviewed. These are motion and integration probes. They do not establish feature-length realism.

| Sample | Measured seconds including composition | Observation |
| --- | ---: | --- |
| Street | 218.2 | Lead car tracked along a repeating façade. Supporting vehicles barely visible. |
| Landscape | 223.9 | Forward approach through a layered karst environment. Texture scale and repeated vegetation need work. |
| Passage | 228.0 | Low-lit cave, moving viewpoint and water reflections. Strong practical highlights and crushed dark areas. |
| Industrial | 145.0 | Fan mechanism in the existing industrial study. Blade cadence requires higher frame-rate review. |
| Document | 123.1 | Existing arm and document pickup animation. Fingers read as stylized at close range. |

## Regression checks

- Repository integrity, Git object verification, schema generation and the Studio build passed. The build warns about bundle size.
- The full Python regression run passed 305 tests in 446.23 s with a Starlette deprecation warning. After the final rig and readback changes, the focused suite passed all 10 tests in 93.00 s. Eight check plans and validation with Blender discovery stubbed where needed. Two use real Blender, including wheel and grip evaluation, a six-frame route, PNG and linear EXR output, and cache recovery. A separate aircraft export produced 120 PNG files and a silent ProRes intermediate.
- Vitest passed 10 tests. The browser run passed 17 of 18 including the new per-cut review. Cancel and resume reached 60 frames but exceeded the default playback deadline on the shared CPU. That test passed in isolation with the opt-in longer render budget, retaining the frame reuse check. The full browser suite was not rerun under that setting.

## Review limits

These tests do not cover imported motion quality on arbitrary rigs, eye motion, full-body collision envelopes, autonomous grading, camera matching, hero vehicles, physical baggage transfer, large crowds, validated simulation or real weather continuity. The inspector flags possible framing, lighting and temporal issues. It cannot certify authenticity, believable contact, lighting or art direction. Manual approval is outstanding. **Phase 8 remains on hold.**
