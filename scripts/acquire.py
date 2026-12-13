"""Explicit opt-in, manifest-based download of reviewed CC0 glTF models."""

import argparse

from engine.assets import providers


def acquire(key, offline=None):
    return providers.acquire("polyhaven", key, providers.policy(), offline)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("asset", choices=["desk_lamp_arm_01"])
    ap.add_argument("--from-folder")
    args = ap.parse_args()
    print(acquire(args.asset, args.from_folder).model_dump_json(indent=2))
