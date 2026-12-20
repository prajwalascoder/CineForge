# DXB · Concourse C airside study

**Status** — Five-second illustrative reconstruction, awaiting human review. The studio production gate remains closed. Inspect the MP4 together with the credits. This is reconstructed imagery, and the flight reference does not establish what was visible at the gate at that instant.

**Historical record for b88b8e4.** Current CLI defaults, evidence and output paths are in [Phase 7.8B](PHASE78B.md).

## Reproduce the shot

Use the repository root, Python 3.12, Blender 4.5 LTS and FFmpeg with libx264 and FFprobe on PATH. The existing detector also searches standard macOS app locations. Set BLENDER_BIN to the executable if needed. No display, credentials, GPU, native viewport build, server, AI or paid API is needed. On macOS or Linux, after installing the programs, run the following.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m engine probe
python -m scripts.location omdb --fetch --cpu --elevation
```

This first opt-in fetch downloads six bounded OSM XML extracts, three hash-checked CC0 textures and an optional elevation tile. It caches them under `$CINEFORGE_HOME/locations/omdb` (default `data/locations/omdb`). Do not use the OSM editing API for repeated or large area extraction. Reuse the snapshots. No network call occurs by default. Live maps can change. A failed or renamed control requires checking the current data before editing the location profile. Do not turn off the alignment checks.

Review frames 0, 60 and 119 first. The higher-sample stills and full preview use separate caches.

```sh
python -m scripts.location omdb --cpu --profile production --samples 10
python -m scripts.location omdb --cpu --film --verify
```

For one-command regeneration from a fresh installation with network access use `python -m scripts.location omdb --fetch --cpu --film --verify`. With the delivered archive extracted as DXB, use this **offline** command from the repository instead.

```sh
python -m scripts.location DXB --source DXB/sources --cpu --film --verify --out scratch-outputs/dxb
```

Use the actual path to the extracted sources directory. The archive omits OSM contributor IDs and changesets. The original and packaged hashes differ. The OSM geometry remains under ODbL 1.0. The regenerated control distances were checked against the original extracts. The location is selectable by code or name. The main offline prompt director warns on mapped airport requests and directs the editor to this CLI. Arbitrary natural-language direction of mapped scenes in Studio remains open.

Default outputs go in `data/outputs/omdb/<profile>`. Each take includes an editable packed scene.blend, measured runs.jsonl, stage.json, hardware.json, provenance.json, licences.json and credits.txt. The movie is reconstruction.mp4. Use a fresh --out directory when changing a take. --still 60 selects an individual zero-based frame. Repeat an interrupted command to validate and reuse cached PNGs. Set --threads 2 and --max-rss-mb 3072 for explicit worker limits. The RSS limit is polled, not a preallocation guarantee. Automatic device detection selects an available Cycles backend or CPU. --gpu requires a supported GPU. --time 2026-09-30T07:05:00+04:00, --exposure -0.075 and --haze 0.00029 control the light study independently of the vector source.

| Cycles study | Size at 24 fps | Default samples | Motion blur |
| --- | --- | ---: | --- |
| preview | 960 × 540 | 2 | off |
| production | 1920 × 1080 | 32 | on |
| cinematic | 3840 × 2160 | 96 | on |

These names select render settings. No profile grants asset approval. Denoising is enabled, with adaptive sampling from 12 samples up. The delivered 1080p studies explicitly use ten samples. Default 32-sample and 4K jobs, macOS Intel, Windows and GPUs remain unbenchmarked.

## Geography, references and assumptions

- [FR24 playback](https://www.flightradar24.com/data/playback/41e663ed) identified flydubai FZ1073 on 30 September 2026, B38M A6-FKF, Terminal 3 and C15. The record distinguishes 06:45 scheduled from 07:05:18 actual departure, UTC+4. The sun study uses the requested 07:05 local minute. No historical parked pose, precise stand assignment, passenger load, weather, taxi path, runway, traffic or ATC is inferred.
- [UAE GCAA OMDB AD 2-21](https://www.gcaa.gov.ae/en/ais/AIPHtmlFiles/AIP/Current/AIRACs/2026-P12/graphics/OMDB-AD-2-21_2026-08.pdf) was inspected for airport layout. Terminal 3 and Concourse C are distinct structures. The chart's 62 ft aerodrome elevation does not establish the pavement height at C15.
- [OSM C15](https://www.openstreetmap.org/node/4563783531) defines the local origin, 55.3538921° E, 25.2531717° N. Project WGS84 onto a local azimuthal equidistant plane, rotate the axes −31.45° and use metres with +Z up. Gate to [Concourse C](https://www.openstreetmap.org/way/10315513) footprint distance was 8.47 m, to [Terminal 3](https://www.openstreetmap.org/way/98425182) 898.48 m and to [bridge centreline](https://www.openstreetmap.org/way/1270873084) 11.34 m. We used the near endpoint of the mapped F8 parking position 25.97 m from C15 as an **artistic assumption**. These are distances to mapped geometry, not walking distances. There is no survey of the alignment or proof of exact historical geography.
- The reusable importer merges node and way IDs across tiles, rejects incomplete ways and uses heights in metres or estimates from levels. Building heights, barrel section, glazed rib spacing, plinth, vents, docking equipment, stand paint and movements include modelling assumptions. The 5 runway ways and 364 taxiway ways in the extract represent segments. Counts are not numbers of distinct runways or taxiways. The initial gate count included access barriers. Corrected aeroway filtering found 111 gate nodes across the tiles without changing any control point. The packed review includes both the original receipt and updated offline-data.json.
- Optional --elevation converts [Mapzen Skadi](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md) N25E055 to a 281 × 158 local XYZ grid in surface.json. Sample extremes −50 to 73 m include suspect values in built-up areas. Treat the samples as regional context only. They do not displace the apron. Apron contact uses z=0. OSM multipolygon relations, surveying, satellite imagery and continuous terrain draping are outside this extraction.
- Solar geometry follows the [NOAA fractional year equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF). Estimated azimuth 98.33° clockwise from north and geometric elevation 11.69°. Nishita sky, sun, AgX, reflective glazing and a distance fade are art directed. They do not reproduce measured conditions.
- See the [rights ledger](../assets/phase78-licences.json) and the URLs and hashes in the export. © OpenStreetMap contributors, [ODbL 1.0](https://www.openstreetmap.org/copyright). Concrete Floor 02 by Rob Tuytel / Poly Haven (CC0). The aircraft and terminal were modelled in code. No chart, playback media, photo pixels or proprietary simulator assets were copied into the render. The airline's marks remain third-party property. Review usage before distribution.

## Asset preparation

The Sketchfab candidate listed 42,264 faces, 26,394 vertices and CC BY 4.0 in metadata. The model download required authentication. Geometry, texture and suitability could not be checked. It was excluded. The new original loft, flight surfaces, split tips, nacelles, fan blades, gear and windows use principal dimensions from Boeing D6-38A004 Rev K sections 2.2.2 and 2.3.2. The drawn markings, engine and shell detail remain approximations. This is not a verified commercial aircraft asset.

Use Studio Assets or the following local tool for separately licensed models. Supply the actual creator, terms, source, URL, required credit and longest span in metres. The example uses shell variables for those project-specific values.

```sh
python -m scripts.site_asset "$MODEL" --source "$SOURCE" --creator "$CREATOR" --licence "$TERMS" --download-url "$URL" --attribution "$CREDIT" --span "$METRES"
```

The existing library validates, deduplicates, measures and thumbnails the source. Keep textures packed or use a glTF ZIP with sidecars. Blender 4.5 supports self-contained geometry-only COLLADA on builds with the legacy importer. DTDs, scripts and external paths are rejected. OBJ is geometry only. Supply --axis Y or Z where appropriate. Verify orientation visually. Static --span generates two reversible decimation studies under data/locations/assets, with a registry, dimensions and credit. Omit --span for rigged imports. A DAE test mesh gave 7,200 and 2,160 evaluated proxy triangles at 1.05 m span. This workflow does not approve models, replace the airframe or automatically set bridge sockets on a new mesh.

## Evidence and review

| CPU job | Frames | Elapsed incl. setup | Peak Blender RSS |
| --- | --- | ---: | ---: |
| Pre-seal 960 × 540 light studies, 10 samples | 0, 60, 119 | 104.515 s | 1,367,363,584 bytes |
| Continuous 960 × 540 preview, 2 samples | 0–119 | 1,021.897 s | 1,406,205,952 bytes |
| Revised 1920 × 1080 stills, 10 samples | 0, 60, 119 | 388.653 s | 2,411,810,816 bytes |

Measured on Linux x86_64, 2 CPU quota, 8 GiB, Blender 4.5.3 LTS and FFmpeg 7.1.5. The 1080p run shared CPU with tests. The packed study has 3,006 objects and 197,040 stored mesh polygons before evaluated instances. The initial mapped context had excessive building heights. We limited near-airside extrusions, adjusted the framing and paint, and added a flexible bridge seal over the rigid hood gap. A 41 mm lens descends from 27.5 to 12.8 m on a quadratic path. The scene includes three rigged Atlas walkers, a service truck, a tug with carts and patrol traffic.

Independent inspection reopened the packed file, evaluated all 120 scene frames and sampled the contact geometry. Aircraft span, length and height were 35.92, 39.47 and 12.21 m. Six tread minima were within 0.001 m of the plane. The largest flexible-seal gap across 80 samples was 0.0021 m or less. Minimum sampled landmark margin was 11.7%. Maximum change of camera step length was 0.00452 m. No missing packed image or coincident same-mesh instance was detected. These tests cannot exclude every possible intersection, gait issue or occlusion.

FFmpeg decoded 120 frames, 24 fps, 5.000 s, with zero repeated adjacent pairs. Chromium completed playback without a dropped frame. Maximum adjacent mean luminance change was 0.514 or less on an 8-bit scale. Re-encoding the complete cache reproduced the original MP4 hash before adding the attribution metadata. A fresh CPU rerender of frame 60 differed from the original by at most one 8-bit level. Use `python -m scripts.verify_location data/outputs/omdb/preview` to rerun the inspection. Append local licensed image paths to compare corresponding samples. Supplied aviation screenshots were unavailable.

The sampled frames show stronger perspective, contact and architectural context than the generic set. The ending angle partly hides the boarding connection behind the fuselage. Distant blocks and the secondary aircraft look sparse. Repeated façade sections, simplified service trucks, limited surface wear, approximate livery and small stylized crew remain visible. Fine glazing and edges at two samples need temporal review. No dedicated fuel fleet, accurate city skyline, comprehensive road traffic, surveyed façade, photoreal ground team or validated weather is claimed. The study has no overlays, narration, music or filler. Hold a longer production until these gaps and human review are resolved.
