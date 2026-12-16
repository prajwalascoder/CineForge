"""Conservative flat-ground stance correction for retargeted locomotion."""

from itertools import groupby
from statistics import median

from kit import key, pivot, scene


def intervals(samples, height, fps):
    """Keep sustained slow contacts, excluding fast swings and high ankles."""

    def contact(i):
        a = samples[max(0, i - 1)][0]
        b = samples[min(len(samples) - 1, i + 1)][0]
        frames = 1 if i in (0, len(samples) - 1) else 2
        return (
            abs(samples[i][0].z - height) < 0.045
            and (a - b).length * fps < 0.24 * frames
        )

    for stance, group in groupby(range(len(samples)), contact):
        frames = list(group)
        if stance and len(frames) >= max(3, round(0.1 * fps)):
            yield frames


def plant(rig, root, roles, length, fps):
    """World IK targets retain the sampled foot rotation and release on swing."""
    feet = [roles["Foot.L"], roles["Foot.R"]]
    heights = [(rig.matrix_world @ foot.bone.head_local).z for foot in feet]
    samples = [[], []]
    positions = []
    for frame in range(length):
        scene.frame_set(frame)
        positions.append(root.location.copy())
        for foot, track in zip(feet, samples):
            matrix = rig.matrix_world @ foot.matrix
            track.append((matrix.translation, matrix.to_quaternion()))
    # The action was trimmed relative to its first hip sample. Recover floor
    # clearance from slow ankles. Interpolate only between supported stances
    # so lift and airborne arcs survive, with a hard limit on root adjustment.
    levels = []
    for track, height in zip(samples, heights):
        low = min(pos.z for pos, _ in track)
        for frames in intervals(track, low, fps):
            delta = height - median(track[f][0].z for f in frames)
            if abs(delta) <= 0.12:
                levels.append((frames[len(frames) // 2], delta))
    if levels:
        levels.sort()
        rig["motion_height_correction_m"] = max(abs(d) for _, d in levels)
        for frame, pos in enumerate(positions):
            a, da = max((p for p in levels if p[0] <= frame), default=levels[0])
            b, db = min((p for p in levels if p[0] >= frame), default=levels[-1])
            delta = da if a == b else da + (db - da) * (frame - a) / (b - a)
            pos.z += delta
            root.location = pos
            key(root, frame, "location")
            for track in samples:
                track[frame][0].z += delta
    checks = []
    for side, foot, track, height in zip((".L", ".R"), feet, samples, heights):
        anchors = {}
        for frames in intervals(track, height, fps):
            anchor = track[frames[0]][0].copy()
            anchor.z = height
            # An implausibly long drag probably isn't a stationary foot.
            if max((track[f][0] - anchor).length for f in frames) > 0.085:
                continue
            anchors.update(dict.fromkeys(frames, anchor))
            checks.append((foot, track, frames))
        if not anchors:
            continue
        target = pivot("Foot contact" + side)
        target.rotation_mode = "QUATERNION"
        solver = foot.parent.constraints.new("IK")
        solver.name = "Stance" + side
        solver.target = target
        solver.use_stretch = False
        solver.chain_count = foot.parent_recursive.index(roles["Thigh" + side]) + 1
        orientation = foot.constraints.new("COPY_ROTATION")
        orientation.target = target
        prev = None
        for f, (pos, rot) in enumerate(track):
            if prev and prev.dot(rot) < 0:
                rot.negate()
            prev = rot
            target.location = anchors.get(f, pos)
            target.rotation_quaternion = rot
            key(target, f, "location", "rotation_quaternion")
            solver.influence = orientation.influence = float(f in anchors)
            key(solver, f, "influence")
            key(orientation, f, "influence")
    before, after = 0.0, 0.0
    for foot, track, frames in checks:
        for f in frames:
            scene.frame_set(f)
            ankle = rig.matrix_world @ foot.head
            if f == frames[0]:
                start = ankle
            before = max(before, (track[f][0] - track[frames[0]][0]).xy.length)
            after = max(after, (ankle - start).xy.length)
    rig["motion_contacts"] = len(checks)
    rig["motion_slip_before_m"] = before
    rig["motion_slip_after_m"] = after
    rig["motion_contact_review"] = not checks or after > 0.015
    scene.frame_set(0)
