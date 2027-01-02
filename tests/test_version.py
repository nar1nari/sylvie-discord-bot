from __future__ import annotations

import tomllib
from pathlib import Path

from sylvie.version import get_version

PYPROJECT = Path(__file__).parents[1] / "pyproject.toml"


def test_version_matches_pyproject() -> None:
    with PYPROJECT.open("rb") as f:
        expected = tomllib.load(f)["project"]["version"]

    assert get_version() == expected
