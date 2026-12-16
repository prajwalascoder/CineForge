# Phase 7.5 · World modelling studies

**Incomplete, 15 December 2026.** These CPU studies need human visual review. The [production standard](../PRODUCTION_QUALITY_STANDARD.md) remains in force. No Wyngx reference frames were available in this checkout or the current task. No style match, historical sign-off, rights approval or production delivery is claimed.

## Use Studio

Follow the [installation guide](../README.md#run-the-studio) with Python 3.12, Node 24, FFmpeg, FFprobe and Blender 4.5 LTS. Start from the marked Git root. Activate the environment, build the native helper after pulling the Phase 7 C++ changes, then start one Studio per data directory.

```sh
source .venv/bin/activate
python scripts/check_repository_integrity.py
python -m pip install -r requirements.txt
npm --prefix apps/studio ci
python -m scripts.build_viewport
python -m engine probe
npm --prefix apps/studio run build
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

Open [Generate](http://127.0.0.1:3000). Choose **New prompt** and **Offline director**. Try one sentence from the table. Use **Generate Storyboard**, inspect **World plan**, adjust the dimensions or placement, then choose **Regenerate world**. Save edits before leaving the tab. Select Cycles for a cave and start with a short preview. Routine authoring requires no JSON. [Studio walkthrough](WORLD_STUDIO.md) · [Reference and asset review](MODEL_LIBRARY.md) · [Verification report](PHASE75_TESTS.md).

| Prompt | Scope |
| --- | --- |
| An aerial approach to the limestone cave entrance in the mountains of Chiang Rai, Thailand. | Tiled mountain establishing shot |
| An adult diver swims along a guide line through a flooded limestone cave in Chiang Rai, Thailand, inspired by the 2018 Tham Luang rescue. | Three cuts on one continuous 3D route |
| A camera moves through two furnished connected rooms and a corridor | Doorway-to-bookcase camera move |
| A 12 x 5 x 6 m stone arcade and in front of it a timber bench | Editable metric components and a footprint check |
| A modern glass tower beside a concrete bridge | Edit the bridge position to X 24, Y −12, Z 0 for the reviewed crossing |
| A rotating DNA double helix | Enlarged scientific illustration with a seeded base sequence |
| A timber bench by a lake | Procedural water boundary. River and coast are additional district options |
| A ship sails on the ocean at sunset. | Enable world planning to inspect the existing vessel and water adapter |
| A passenger aircraft taxis along the runway in daylight. | Enable world planning for the Phase 7 airfield adapter |

The grammar handles selected English nouns, relations, finishes and dimensions. Use metres or centimetres in width × depth × height order. Yaw is in degrees about +Z. Unsupported words, missing explicit assets, invalid metric bounds and footprint overlaps need correction. Review the complete prompt against the generated plan. Some recognized modifiers guide review only. A single height, period or picture cannot specify unseen geometry. Use the period and place controls when a proper name is outside the vocabulary.

## What the Thailand study depicts

The [Australian Thai Cave Rescue Symposium report](https://www.homeaffairs.gov.au/emergency/files/thai-cave-rescue-report-web.pdf#page=8) describes the Doi Nang Non karst landscape, limestone and constricted passages. The [British Cave Rescue Council update of 8 July 2018](https://www.caverescue.org.uk/more-as-key-phase-begins-of-the-rescue-operation-to-bring-the-boys-out-of-tham-luang-cave/) documents flooding and diving activity. A [BCRC briefing](https://www.caverescue.org.uk/luang-nang-non-cave-rescue-thailand2/) describes the use of guide lines. These are background sources. No imagery or survey geometry was copied.

The 608 × 1,024 metre terrain field and 28 metre rock passage are invented. The camera approaches a mountain entrance and then follows one anonymous adult from the surface into a constriction. A high bank and another air space extend beyond the swimmer's path. The cut compresses the geography and shows no identified rescuer, child or actual rescue manoeuvre. Suit, cylinders, lamp locations, tide, visibility, body motion and timing are illustrative. This study cannot establish historical route, water levels, scale, equipment configuration or safe diving practice.

The actor's torso follows 10.5 metres of authored horizontal travel. A two-link arm tracks the fixed guide, fins move, bubbles rise and a moving wave modifier perturbs the surface. Cycles evaluates practical lights, material absorption and suspended particles. The contact check measures a glove pivot against a mathematical line. The results exclude continuous collision, self-contact, detailed finger grip and any fluid dynamics validation.

## Reproduction for developers

Use a fresh output folder and a separate runtime outside the checkout. Each benchmark stores a validated project, report, MP4, review sheet, timing, pose information and editable Blender scene. The assembled cut references its two components. Media and runtime files are excluded from Git.

```sh
export CINEFORGE_HOME="$(mktemp -d)"
OUT="$(mktemp -d)"
python -m scripts.benchmark_phase75 "$OUT"
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P scripts/inspect_karst.py -- "$OUT/thailand/scene.blend"
python -m scripts.benchmark_phase75 "$OUT" --assemble-only
python -m scripts.review_phase75 "$OUT"
```

For only the two cave components and combined cut, append `--study highlands --study thailand` to the benchmark command. A retry reuses valid frames. `--refresh` explicitly requests new frames. For a single authoring example, use the existing CLI from the same environment.

```sh
python -m engine direct templates/phase75/historical.json "$OUT/arcade.json" &&
python -m engine "$OUT/arcade.json" "$OUT/arcade.mp4"
```

## Limits and remaining work

- General object synthesis and open-ended language remain incomplete. Unknown extra directions can require a new capability. The existing optional provider can return a validated Board. Arbitrary generated Blender code, AI mesh execution, live acquisition from prompts and automatic approval are unavailable.
- Reference analysis supports calibrated silhouette extents, measurements, weak colour and material cues and manual correction. No photogrammetry, arbitrary diagram tracing, OCR, automatic floor-plan interpretation, map alignment or measured terrain recovery is implemented.
- The six static families and the existing specialist sets cover selected subjects. Collision checks use conservative oriented footprints with height intervals. The passage check samples the shell. Arbitrary navigation, moving-object collision avoidance, general rig retargeting, traffic, watertight surveys and animated interiors remain open. Generated surroundings and approach roads also need placement review. Small districts cannot stream an unrestricted city or landscape.
- Reuse requires a compatible asset and a local, durable library. The gallery retains immutable mesh versions. Prompt regeneration makes a separate project. Keep the same district subjects across cuts. Edits can change composition and regenerate the affected plate. Shared scene cache entries require all visual inputs to match. GPU and production profiles inherit the existing controls. No accelerator was detected on this host. Assess 1080p, 4K, dense terrain, long shots and multiple volumes on a larger worker before committing to delivery.
