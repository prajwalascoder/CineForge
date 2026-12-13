import pytest

from engine.core.config import ROOT
from scripts.check_repository_integrity import (
    MARKER,
    REQUIRED,
    audit,
    check,
    repository,
)


def test_checkout():
    assert repository(ROOT / "apps/studio") == ROOT
    assert not check()


@pytest.fixture
def tree(tmp_path):
    (tmp_path / MARKER).write_text("cineforge-studio-v1")
    for name in REQUIRED:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    assert not audit(tmp_path)
    return tmp_path


@pytest.mark.parametrize(
    "name",
    [
        ".git",
        MARKER,
        "requirements.txt",
        "package.json",
        "api/main.py",
        "src/main.tsx",
        "engine/__main__.py",
    ],
)
def test_duplicate(tree, name):
    path = tree / "old" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    assert audit(tree)


def test_paths(tree):
    (tree / "engine/__main__.py").unlink()
    (tree / "bad.py").write_text("import_path = 'Cine" + "Forge/apps/api'")
    assert len(audit(tree)) == 2
