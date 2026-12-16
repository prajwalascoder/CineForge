"""Suggest families for review. A naming match alone cannot authorize retargeting."""

import re
from functools import lru_cache
from itertools import pairwise


def recognize(hierarchy):
    if not hierarchy:
        return "", []
    roles = assignments(hierarchy)
    if CORE.issubset(roles):
        return "humanoid", problems(hierarchy, roles)
    names = {re.sub("[^a-z]", "", key.casefold()) for key in hierarchy}

    def has(term):
        return any(term in name for name in names)

    if "Pelvis" in roles and len(roles) >= 4:
        return "humanoid", problems(hierarchy, roles)
    for kind, signals, needs in [
        ("bird", ("wing",), ("spine", "wing", "head", "leg")),
        ("quadruped", ("foreleg", "hindleg", "frontleg"), ("spine", "head", "leg")),
        ("cetacean", ("fluke", "flipper"), ("spine", "head", "fluke")),
        (
            "fish",
            ("gill", "dorsalfin", "pectoralfin", "tailfin")
            + (("fin",) if "fin" in names else ()),
            ("spine", "head", "tail"),
        ),
        (
            "humanoid",
            ("thigh", "upleg", "upperarm", "forearm"),
            ("spine", "head", "arm", "leg"),
        ),
        ("mechanical", ("gear", "piston", "rotor"), ()),
    ]:
        if any(has(t) for t in signals):
            return kind, ["Missing " + t for t in needs if not has(t)]
    return "articulated", []


CORE = {"Pelvis", "Spine", "Head"} | {
    stem + tag
    for stem in ("Thigh", "Shin", "Foot", "Arm", "Forearm", "Hand")
    for tag in (".L", ".R")
}


@lru_cache(maxsize=2048)
def canonical(name):
    """Canonical FK role. Control, secondary twist and mechanism bones stay unmapped."""
    raw = name.casefold().split(":")[-1]
    if raw.startswith(("org-", "mch-", "ik.", "ctrl-", "fk.")):
        return None
    if raw.startswith("def-"):
        if raw.startswith("def-spine"):
            return {
                "def-spine": "Pelvis",
                "def-spine.001": "Spine",
                "def-spine.002": "Chest",
                "def-spine.003": "Chest2",
                "def-spine.004": "UpperChest",
                "def-spine.005": "Neck",
                "def-spine.006": "Head",
            }.get(raw)
        raw = raw[4:]
    n = re.sub(r"^mixamorig\d*", "", re.sub("[^a-z0-9]", "", raw))
    aliases = {
        "hips": "Pelvis",
        "pelvis": "Pelvis",
        "spine": "Spine",
        "spine1": "Chest",
        "spine2": "Chest2",
        "chest": "Chest",
        "chest2": "Chest2",
        "upperchest": "UpperChest",
        "head": "Head",
        "neck": "Neck",
    }
    for word, tag in (("left", ".L"), ("right", ".R")):
        for src, dst in [
            ("upleg", "Thigh"),
            ("leg", "Shin"),
            ("foot", "Foot"),
            ("arm", "Arm"),
            ("forearm", "Forearm"),
            ("hand", "Hand"),
            ("shoulder", "Shoulder"),
            ("toebase", "Toe"),
            ("upperarm", "Arm"),
            ("lowerarm", "Forearm"),
            ("upperleg", "Thigh"),
            ("lowerleg", "Shin"),
            ("toes", "Toe"),
            ("clavicle", "Shoulder"),
        ]:
            aliases[word + src] = dst + tag
            aliases[src + tag[1].lower()] = dst + tag
            aliases[(dst + tag[1]).lower()] = dst + tag
        for digit in ("Thumb", "Index", "Middle", "Ring", "Little"):
            finger = "pinky" if digit == "Little" else digit.lower()
            for i in range(1, 4):
                role = f"{digit}{i}{tag}"
                aliases[role.lower().replace(".", "")] = role
                aliases[f"{word}hand{finger}{i}"] = role
                stem = "thumb" if finger == "thumb" else "f" + finger
                aliases[f"{stem}0{i}{tag[1].lower()}"] = role
    return aliases.get(n)


def assignments(hierarchy, manual=None):
    """Use the deform layer alone when a Rigify control rig is present."""
    deform = any(k.rsplit(":", 1)[-1].lower() == "def-spine" for k in hierarchy)
    # Default MakeHuman has a centred root, two half-pelvis bones and
    # proximal + distal segments. Never map arbitrary scene roots to hips.
    mh = {"root", "spine05", "upperleg01.l", "upperleg02.l"} <= {
        k.rsplit(":", 1)[-1].lower() for k in hierarchy
    }
    roles = {}
    for key in hierarchy:
        raw = key.rsplit(":", 1)[-1].lower()
        if deform and not raw.startswith("def-"):
            continue
        role = canonical(key)
        if mh:
            role = {
                "root": "Pelvis",
                "spine05": "Spine",
                "spine03": "Chest",
                "spine02": "Chest2",
                "spine01": "UpperChest",
                "neck01": "Neck",
            }.get(raw, role)
            if raw.endswith((".l", ".r")):
                tag = raw[-2:].upper()
                part = {
                    "upperleg01": "Thigh",
                    "lowerleg01": "Shin",
                    "upperarm01": "Arm",
                    "lowerarm01": "Forearm",
                    "wrist": "Hand",
                    "clavicle": "Shoulder",
                }.get(raw[:-2])
                finger = re.fullmatch(r"finger([1-5])-([1-3])", raw[:-2])
                if finger:
                    part = ("Thumb", "Index", "Middle", "Ring", "Little")[
                        int(finger[1]) - 1
                    ] + finger[2]
                if part:
                    role = part + tag
        if role:
            roles.setdefault(role, []).append(key)
    if manual:
        roles = {r: [n for n in names if n not in manual] for r, names in roles.items()}
        for name, role in manual.items():
            if name not in hierarchy:
                raise ValueError("Unknown source bone " + name)
            roles.setdefault(role, []).append(name)
        roles = {k: v for k, v in roles.items() if v}
    return roles


def problems(hierarchy, roles):
    issues = []
    missing = CORE - roles.keys()
    if missing:
        issues.append("Missing humanoid bones: " + ", ".join(sorted(missing)))
    for role, names in roles.items():
        if len(names) != 1:
            issues.append("Ambiguous bone for " + role)
    chains = [("Pelvis", "Spine", "Head")]
    for side in (".L", ".R"):
        chains += [
            ("Pelvis", "Thigh" + side, "Shin" + side, "Foot" + side),
            ("Spine", "Arm" + side, "Forearm" + side, "Hand" + side),
        ]
    for chain in chains:
        for a, b in pairwise(chain):
            if a not in roles or b not in roles:
                continue
            parent = hierarchy.get(roles[b][0])
            seen = set()
            while parent and parent not in seen and parent != roles[a][0]:
                seen.add(parent)
                parent = hierarchy.get(parent)
            if parent != roles[a][0]:
                issues.append("Invalid parent chain for " + b)
    return issues
