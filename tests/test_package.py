"""The installed package behaves as its metadata promises."""

import importlib
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

import nl_ai
from check_package import MARKERS, OPTIONAL_MODULES, PROVIDES

PROJECT = tomllib.loads(
    (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8")
)["project"]


def test_version_matches_pyproject() -> None:
    assert nl_ai.__version__ == PROJECT["version"]


def test_importing_nl_ai_loads_no_optional_dependency() -> None:
    code = "import json, sys; import nl_ai; print(json.dumps(sorted(sys.modules)))"
    result = subprocess.run(
        [sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True
    )
    assert set(json.loads(result.stdout)).isdisjoint(OPTIONAL_MODULES)


def test_package_check_covers_every_extra() -> None:
    assert set(PROVIDES) == set(PROJECT["optional-dependencies"])
    assert set(MARKERS) <= set(OPTIONAL_MODULES)


# Matters most in the lowest-versions run: it proves the declared minimums import.
@pytest.mark.parametrize("module", OPTIONAL_MODULES)
def test_optional_dependency_imports(module: str) -> None:
    importlib.import_module(module)
