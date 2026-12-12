import os
import tempfile

import pytest

session = tempfile.TemporaryDirectory()
os.environ["CINEFORGE_HOME"] = session.name


@pytest.fixture(scope="session", autouse=True)
def library():
    from engine.assets.library import seed

    seed()
