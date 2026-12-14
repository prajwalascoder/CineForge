"""Review final scene instructions after resolution, including direct render requests."""

from math import atan, degrees, dist

from engine.assets.intelligence import rights

TIERS = ("placeholder", "proxy", "background", "midground", "hero", "closeup")
DETAIL = {"Close-up", "Extreme close-up", "Detail"}
# Extents of the original illustrative proxies. Never historical dimensions.
SPAN = {"vehicle": 4.55, "truck": 5.66, "aircraft": 37.6, "ship": 11.46}


def footprint(camera, span, pixels):
    """Conservative estimate along the sensor's long edge, before Blender evaluation."""
    if not camera.follow or not camera.position:
        return None
    start = camera.position
    end = camera.end_position or start
    control = camera.control or tuple((a + b) / 2 for a, b in zip(start, end))
    closest = float("inf")
    for i in range(17):
        u = i / 16
        eye = [
            a * (1 - u) ** 2 + 2 * u * (1 - u) * c + b * u**2
            for a, b, c in zip(start, end, control)
        ]
        closest = min(closest, dist(eye, (0, 0, 0)))
    fraction = span * camera.focal_length_mm / (camera.sensor_mm * max(0.001, closest))
    return round(closest, 3), round(fraction, 4), round(pixels * min(1, fraction))


def inspect_shots(scene, settings, assets):
    if not scene.objects:
        return []
    cameras = [(shot.id, shot.camera) for shot in scene.shots]
    if not cameras or scene.shots[0].start > 0:
        cameras.insert(0, ("opening", scene.camera))
    results = []
    for shot, cam in cameras:
        for obj in scene.objects:
            asset = assets.get(obj.asset_id)
            targeted = obj.id == (cam.target or scene.objects[0].id)
            span = max(asset.normalized_dimensions, default=3) if asset else SPAN.get(obj.asset_id)
            if asset and scene.environment.preset == "estuary":
                span = max(asset.dimensions, default=0)
            estimate = footprint(cam, span * obj.scale, max(settings.size)) if targeted and span else None
            fraction = estimate[1] if estimate else None
            if not targeted:
                # No visibility proof for secondary objects. Require review.
                tier = "midground"
            elif cam.preset in DETAIL or (fraction is not None and fraction >= 0.78):
                tier = "closeup"
            elif fraction is None or fraction >= 0.35:
                tier = "hero"
            elif fraction >= 0.14:
                tier = "midground"
            else:
                tier = "background"
            px = estimate[2] if estimate else max(settings.size)
            resolution = next((k for k in (1024, 2048, 4096, 8192) if k >= px), 8192)
            results.append({
                "shot": shot, "entity": obj.id, "asset": obj.asset_id,
                "tier": tier, "target": targeted,
                "actual": asset.quality if asset else "illustrative",
                "distance_m": estimate[0] if estimate else None,
                "coverage": fraction, "texture_px": resolution,
                "fov_long_deg": round(degrees(2 * atan(cam.sensor_mm / (2 * cam.focal_length_mm))), 1),
            })
    return results


def model_gaps(asset, tier, texture_px):
    if not asset:
        return ["requires a reviewed, licensed model in place of illustrative geometry"]
    issues = []
    if not asset.approved or asset.quality not in TIERS or TIERS.index(asset.quality) < TIERS.index(tier):
        issues.append(f"needs {tier} approval (currently {asset.quality})")
    if not rights(asset) or not asset.attribution.strip() or asset.redistribution == "unknown":
        issues.append("record licence, commercial rights, attribution and redistribution terms")
    if asset.geometry_issues or not asset.polygons or asset.missing:
        issues.append("repair geometry or missing dependencies")
    if len(asset.dimensions) != 3 or min(asset.dimensions) <= 0:
        issues.append("verify nonzero model dimensions in metres")
    if asset.rig_issues:
        issues.append("repair incompatible rig")
    if not asset.materials or asset.material_quality in ("bare", "unrated", "flat"):
        issues.append("review source materials")
    if asset.uv_status == "unchecked":
        issues.append("reimport to inspect geometry and UVs")
    if asset.textures or tier in ("hero", "closeup"):
        if asset.uv_status != "valid":
            issues.append("repair UV coordinates")
        if not asset.texture_sizes or any(
            min(size) < texture_px for size in asset.texture_sizes.values()
        ):
            issues.append(f"review texture maps below {texture_px} px for this framing")
    return issues


def blockers(project, assets):
    """Production eligibility is narrower than illustration support."""
    cfg = project.settings
    if cfg.fidelity != "photorealistic":
        return
    minimum = 64 if cfg.profile == "4K" else 32
    if cfg.profile in ("Preview", "720p") or cfg.fps < 24 or cfg.samples < minimum:
        yield f"Choose 1080p or higher, 24/30 fps and at least {minimum} samples."
    if cfg.viewport or cfg.backend == "EEVEE" or cfg.lod != "full":
        yield "Choose Cycles with full detail. Native previews and EEVEE are unqualified."
    for scene in project.scenes:
        label = scene.title
        if not scene.cinematic or not scene.objects or scene.projection:
            yield f"{label} needs a fully staged 3D scene."
            continue
        if scene.environment.preset != "studio":
            yield f"{label} needs a reviewed {scene.environment.preset} set. Only studio product staging is eligible."
        if not scene.film or not scene.film.denoise:
            yield f"{label} needs a denoised film configuration."
        if scene.film and scene.film.surfaces:
            yield f"{label} uses unreviewed material overrides. Review the final mapped model."
        if scene.environment.hdri:
            hdri = assets.get(scene.environment.hdri)
            if not hdri or not rights(hdri):
                yield f"{label} needs a licensed HDRI."
        for obj in scene.objects:
            asset = assets.get(obj.asset_id)
            if asset and abs(asset.scale * obj.scale - 1) > .01:
                yield f"{label} / {obj.id} must retain reviewed metric dimensions after normalization."
            if obj.clip_id or obj.grip or obj.follow_path or obj.mass_kg:
                yield f"{label} / {obj.id} needs motion and contact review. Only rigid studio transforms are eligible."
        for row in inspect_shots(scene, cfg, assets):
            for gap in model_gaps(assets.get(row["asset"]), row["tier"], row["texture_px"]):
                yield f"{label} / {row['shot']} / {row['entity']} {gap}."
