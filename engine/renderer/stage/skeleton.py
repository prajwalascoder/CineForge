"""Suggest families for review. A naming match alone cannot authorize retargeting."""

import re


def recognize(hierarchy):
    if not hierarchy:
        return "", []
    if CORE.issubset({canonical(key) for key in hierarchy}):
        return "humanoid", []
    names = {re.sub("[^a-z]", "", key.casefold()) for key in hierarchy}

    def has(term):
        return any(term in name for name in names)

    for kind, signals, needs in [
        ("bird", ("wing",), ("spine", "wing", "head", "leg")),
        ("quadruped", ("foreleg", "hindleg", "frontleg"), ("spine", "head", "leg")),
        ("cetacean", ("fluke", "flipper"), ("spine", "head", "fluke")),
        ("fish", ("fin", "gill"), ("spine", "head", "tail")),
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


def canonical(name):
    n = re.sub("[^a-z0-9]", "", name.lower().split(":")[-1]).removeprefix("mixamorig")
    aliases = {
        "hips": "Pelvis",
        "pelvis": "Pelvis",
        "spine": "Spine",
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
        ]:
            aliases[word + src] = dst + tag
            aliases[(dst + tag[1]).lower()] = dst + tag
    return aliases.get(n)
