# Asset review and production eligibility

Phase 7.5 failed visual review. The cave study showed repeated vegetation silhouettes and a segmented diver. The water looked comparatively acceptable. Higher sample counts cannot repair those silhouettes or establish believable joint motion. The production gate therefore checks the assets, stage and shot before queuing work. Phase 7.6 remains open for human assessment.

## Studio workflow

1. Import a model or animation in **Assets**. Supply the real source, licence and commercial permission. Add exact subject tags for automatic matching. A URL can suggest external origin but conveys no rights by itself.
2. Open the asset. Inspect the source, preview, geometry, UVs, material evidence and any skin report. Record origin, attribution, redistribution terms and review notes. Select a detail tier for illustrative reuse and separately select a production class. Production approval requires an explicit inspection of the file and a recorded note. The server compares the SHA-256 digest before saving. Rejection blocks use, including previews. Rejection and approval affect future renders that reference the same library entry.
3. In **Generate**, choose **Production quality** to request reviewed geometry. Review the asset plan and any missing evidence. For an existing project, use **Settings** or **Export → Delivery intent**. **Check production eligibility** reports technical blockers and per-shot requirements without starting a job. The check uses current render settings. A changed scene or library invalidates the displayed result. Submission always runs validation again.
4. For imported models, use **Editor → Inspector → Replacement model** to choose a reviewed asset. Review scale and camera framing after a change. In a world, use the object's replacement control and regenerate the plan to update its measured dimensions and checksum. The original files stay in the library.
5. For a compatible imported humanoid in a cinematic model scene, choose **Motion source**, then a named action and category. Use the clip in and out times, speed, looping and blend controls to inspect motion. Compatible 163-bone field-suit models also expose fitted performances. Swimming requires a cave route. These are movement studies. Preview continuous motion, watch foot and prop contact, and inspect joint deformation before making decisions.

## Classification

| Class | Meaning |
| --- | --- |
| Placeholder | Layout only. Models of at most 12 faces always fall in this category unless rejected. |
| Preview quality | Default for imports and generated studies. A reviewed detail tier permits illustrative reuse. |
| Production candidate | Awaiting explicit review or lacking valid approval evidence. |
| Production approved | Human asset review recorded for a specific digest and detail tier. The shot must independently pass technical checks. |
| Rejected | Replace or explicitly re-review before use. Failed structural skin checks block rendering independently. |

Search filters incompatible identity, scale, rig, rights and dependencies. Among suitable reviewed assets, preference goes to production-approved sources, then local, licensed external, scan, reconstruction and cached generated geometry. Explicit selections never fall back to an unrelated model. A generated static study cannot receive production approval. Imported motion requires compatible rig data. The licensed motion clip must have a real skeletal action. Imported rigs and procedural Atlas characters have separate target requirements.

## Render boundaries

- **Preview** supports layout and motion tests. Existing projects without delivery metadata retain their legacy illustrative behavior.
- **Illustrative study** rejects declared placeholders, proxy-rated assets and built-in cubes or spheres, including at 720p. It can contain procedural studies. Its export carries no visual sign-off.
- **Production** and legacy photorealistic requests both require full-detail Cycles, at least 1080p, 24 or 30 fps, denoising and at least 32 samples, rising to 64 at 4K. Only rigid reviewed models in the qualified studio stage are eligible. Unknown rights, incompatible scale, unresolved materials, bad meshes or UVs, absent hero texture detail and insufficient approval for projected coverage block submission. Character performances, clips, unreviewed environments and procedural stand-ins remain blocked.
- The server verifies file digests and linked dependencies for direct renders and queued jobs. A technical pass always leaves visual approval pending. The local review record is an operator attestation, without user authentication or external licence verification. Polygon counts and framing estimates cannot detect all primitive assemblies, poor anatomy, stretched textures, sliding, plastic materials or weak cinematography. Inspect neutral frames, close-ups, contact sheets and continuous clips before release.

## Verification

The gate tests use synthetic metadata only. A local run of the targeted Python regressions passed 32 tests, including resolution, rights, file changes, motion compatibility and the existing procedural render/cache test. Eight Studio unit tests passed. A scoped Chromium test built an illustrative historical arcade, observed the blocked production result, checked the strict export settings and switched back to preview. The Studio build succeeded with the existing large-chunk warning. No benchmark has received human approval.

The inspected field-operator benchmark metadata reported 163 deform bones, one skinned mesh with 53,514 vertices, zero unweighted or unnormalised vertices and 49 or 56 attached meshes across two wardrobe variants. Both remained preview quality after the numerical skin checks. These measurements give no verdict on visual realism or contact.
