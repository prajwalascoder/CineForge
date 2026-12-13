"""Check the checkout on disk and gitlinks in its index. Standard library only."""

import os
import re
import subprocess
import sys
from pathlib import Path

MARKER = ".cineforge-root"
REQUIRED = (
    "apps/api/main.py",
    "apps/studio/package.json",
    "apps/studio/package-lock.json",
    "apps/studio/src/main.tsx",
    "apps/studio/index.html",
    "requirements.txt",
    "engine/__main__.py",
    "engine/core/config.py",
    "engine/core/models.py",
    "engine/renderer/stage/main.py",
    "engine/scene_compiler/plan.py",
    "engine/assets/library.py",
    "schemas/project.schema.json",
    "workers/render.py",
)
SKIP = {
    ".venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "test-results",
    "playwright-report",
}
OBSOLETE = re.compile(
    r"(?i)(?:^|[\\/\s'\"])(?:cineforge[\\/]+){2}|(?:^|[\s'\"])(?:\.[\\/])?cineforge[\\/](?:apps|engine|scripts|templates|assets|schemas)[\\/]"
)


def repository(start):
    folder = Path(start).resolve()
    if folder.is_file():
        folder = folder.parent
    result = subprocess.run(
        ["git", "-C", str(folder), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=True,
    )
    return Path(result.stdout.strip()).resolve()


def audit(root):
    root = root.resolve()
    errors = []
    marker = root / MARKER
    if (
        not marker.is_file()
        or marker.is_symlink()
        or marker.read_text().strip() != "cineforge-studio-v1"
    ):
        errors.append("Missing or invalid canonical root marker")
    for name in REQUIRED:
        path = root / name
        if not path.is_file() or path.resolve() != path:
            errors.append(f"Missing or redirected path {name}")
    for base, dirs, files in os.walk(root):
        current = Path(base)
        prefix = current.relative_to(root).as_posix()
        if current != root and ".git" in dirs + files:
            errors.append(f"Nested Git metadata in {prefix}")
        if current != root and MARKER in files + dirs:
            errors.append(f"Duplicate root marker in {prefix}")
        dirs[:] = [d for d in dirs if d not in SKIP | {".git"}]
        if prefix == "tests/fixtures/repository":
            dirs.clear()
            continue
        if current != root and (
            current.name.lower() == "cineforge" or {"apps", "engine"} <= set(dirs)
        ):
            errors.append(f"Nested application in {prefix}")
        for name in dirs:
            item = current / name
            if item.is_symlink() and (
                not item.resolve().is_relative_to(root) or (item / MARKER).exists()
            ):
                errors.append(
                    f"Redirected application directory {item.relative_to(root)}"
                )
        for name in files:
            path = current / name
            rel = path.relative_to(root).as_posix()
            if rel in REQUIRED:
                pass
            elif name in {
                "package.json",
                "package-lock.json",
                "requirements.txt",
                "pyproject.toml",
            } or any(
                rel.lower().endswith("/" + suffix.lower())
                or rel.lower() == suffix.lower()
                for suffix in (
                    *REQUIRED,
                    "api/main.py",
                    "backend/main.py",
                    "src/main.tsx",
                    "renderer/stage/main.py",
                )
            ):
                errors.append(f"Unexpected entry point or manifest {rel}")
            if (
                path.suffix
                in {
                    ".py",
                    ".tsx",
                    ".ts",
                    ".json",
                    ".toml",
                    ".yml",
                    ".yaml",
                    ".sh",
                    ".ps1",
                    ".js",
                }
                and not path.is_symlink()
                and rel.split("/")[0] not in {"data", "scratch-outputs"}
            ) and OBSOLETE.search(path.read_text(encoding="utf-8", errors="replace")):
                errors.append(f"Obsolete nested path in {rel}")
    return errors


def check():
    root = repository(__file__)
    if root != Path(__file__).resolve().parents[1]:
        return ["Integrity script must be in the canonical scripts directory"]
    index = subprocess.check_output(
        ["git", "-C", str(root), "ls-files", "--stage", "-z"]
    )
    return audit(root) + [
        "Unexpected gitlink " + os.fsdecode(row.split(b"\t", 1)[1])
        for row in index.split(b"\0")
        if row.startswith(b"160000 ")
    ]


if __name__ == "__main__":
    problems = check()
    if problems:
        sys.exit("\n".join(problems))
    print("CineForge integrity OK", repository(__file__))
