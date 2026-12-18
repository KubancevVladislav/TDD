from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


@pytest.fixture
def database():
    with TemporaryDirectory() as directory:
        yield Path(directory) / "test.sqlite"
