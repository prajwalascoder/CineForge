"""Optional trusted local C++17 preview helper. No runtime compilation."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

stage = Path(__file__).resolve().parents[1] / "engine" / "renderer" / "stage"


def build():
    with tempfile.TemporaryDirectory(dir=stage) as tmp:
        out = Path(tmp) / "raster.bin"
        if sys.platform == "win32" and shutil.which("cl"):
            cmd = [
                "cl",
                "/std:c++17",
                "/O2",
                "/LD",
                "/EHsc",
                str(stage / "raster.cpp"),
                "/link",
                "/OUT:" + str(out),
            ]
        else:
            cmd = [
                os.getenv("CXX", "c++"),
                "-O3",
                "-std=c++17",
                "-fPIC",
                "-pthread",
                "-dynamiclib" if sys.platform == "darwin" else "-shared",
                str(stage / "raster.cpp"),
                "-o",
                str(out),
            ]
        subprocess.run(cmd, check=True, cwd=tmp)
        os.replace(out, stage / out.name)


if __name__ == "__main__":
    build()
