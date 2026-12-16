# World modelling in Studio

Follow the [Studio setup](../README.md#run-the-studio) and open [Generate](http://127.0.0.1:3000). All steps below use the local application. These are illustrative studies awaiting human review under the [production standard](../PRODUCTION_QUALITY_STANDARD.md).

## Plan and revise a world

1. Choose **New prompt** and **Offline director**. Try “A modern glass tower beside a concrete bridge” or “A historical stone arcade and in front of it a timber bench”. Choose **Generate Storyboard**. These subjects enable world planning automatically. For an existing aircraft or maritime prompt, enable **World settings** before planning.
2. Review **World plan**. Expand **Region connections** and each object to check placement, scale, materials, estimated geometry, motion, modelling method and uncertainty. For multiple editable objects, the plan view shows numbered rectangular footprints in metres. Confidence describes the modelling match. Check the proposed objects against the full prompt.
3. Edit an object's size, position, yaw, surface or colour. Choose an approved library model in **Model source** to keep its own dimensions and materials. Use **Reset object** to remove its overrides. Set **World seed** for repeatable procedural variation. **Regenerate world** validates changes and saves a separate project. Correct any reported footprint conflicts. Rendering and model construction stay disabled while changes are pending. Regenerate before leaving the page. Changing the prompt clears object edits.
4. For an underground study, try “An adult diver swims along a guide line through a flooded limestone cave in Chiang Rai, Thailand, inspired by the 2018 Tham Luang rescue.” **Cave water (m)** accepts 1.15–1.50. The connected route and motion are inventions. Place and period identify constraints for review. The cave requires Cycles. Its rig and route are fixed.
5. Choose **Generate Preview** to play the complete study. Use the individual scene preview buttons for a targeted rerender. **Renders** shows progress, logs, cancellation and resume controls.

## Use a reference

Open **Model references** in Assets or World settings. Combine up to 12 local views of one subject. Upload JPEG, PNG or WebP images with source and licence information. For a trusted 3D model or GeoJSON map, first use **Assets → Import**, then **Add from library**.

For each image, select the type and orientation. Click two points a known distance apart or enter their pixel span. Enter the measured length in metres. Front, side and top views can contribute scale estimates. Perspective measurements apply only to the calibration plane. Check foreground separation, units, cropping and disagreement between views. Correct the subject, dimensions, material or colour and choose **Analyse and save**. A saved study can be reopened and revised.

**Link reference** in World settings records context. Linking a study inside an editable object uses available complete dimensions and colour. Manual overrides take priority. Review material guesses and select the surface separately. This workflow estimates bounds and tint. Hidden geometry, photogrammetry, historical authenticity and usage rights require independent work.

## Build a reusable model

Open a generated arcade, bench, bridge, tower, room suite or DNA exhibit in **World plan**. Select **Build reusable model**. Monitor the job in Generate or Renders. **Inspect model** shows the preview, dimensions, UV checks, repair history and provenance. **Assets → Generated models** lists saved builds for review. Check usage rights, geometry, surfaces and intended detail before choosing a quality tier and explicitly saving approval. Unknown or restricted commercial rights and preview proxies prevent approval. Replan to search for an eligible match. Existing project revisions retain their original selections.

## Measured Studio preview · 15 December 2026

The prompt “A timber bench in a modern district.” used a two-second duration, default world settings, **Cycles · 16 samples** for the planned output and **Cycles · 360p / 12 fps** for the actual two-sample preview. Studio ran locally on Intel macOS with 16 GiB and Blender 4.5.17 LTS. The downloaded MP4 passed the full Studio verifier. Its 24 frames contained zero repeated adjacent luma samples, and Chromium reported zero dropped frames during one playback.

| Measurement | Observed value |
| --- | ---: |
| Render and encode under concurrent load | 97.4 s |
| Blender time including setup | 92.56 s |
| Encoding | 0.36 s |
| Peak recorded worker memory | 480,632,832 bytes |
| Reused frames | 0 |

Job `1adf0082e52e4f6793b763f1f4e57ea2` produced a 640 × 360 MP4 with SHA-256 `9562094616f16a551cf5c0bc5b57b87346a7de7897f3f664dfc967ca9c391121`. The contact sheet shows the slats, feet and ground shadow throughout the camera move. Timber grain is weak and the surroundings are sparse. The preview has no production or reference approval.
