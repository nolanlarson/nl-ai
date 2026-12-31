"""Install nl-ai the way an application would, and check what each extra brings with it.

Usage: check_package.py SOURCE --python 3.12 [--python 3.15]
       check_package.py --lowest --python 3.12

SOURCE is a built wheel, or a git URL such as git+https://github.com/owner/nl-ai@v0.1.0.
--lowest installs this checkout instead, with every dependency at its declared minimum.
(uv lowers the minimums of a checkout, but not those of a wheel.)
"""

import argparse
import json
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The modules each extra must make importable.
PROVIDES: dict[str, tuple[str, ...]] = {
    "llm": ("langchain_core", "langgraph"),
    "gemini": ("langchain_core", "langgraph", "langchain_google_genai"),
    "web": ("fastapi",),
    "observability": ("opentelemetry.sdk", "structlog"),
    "security": ("cryptography", "httpx", "jwt"),
    "google-cloud": ("google.cloud.firestore",),
}

# A module from each extra that no other extra pulls in. It may appear only when asked for.
MARKERS = (
    "fastapi",
    "google.cloud.firestore",
    "jwt",
    "langchain_core",
    "langchain_google_genai",
    "langgraph",
    "opentelemetry.sdk",
    "structlog",
)

OPTIONAL_MODULES = sorted({module for modules in PROVIDES.values() for module in modules})

# Runs inside the fresh environment, so it may use only the standard library and nl_ai.
PROBE = """
import importlib, importlib.util, json, sys
from importlib.resources import files

expected = json.loads(sys.argv[1])
problems = []

def installed(name):
    try:
        return importlib.util.find_spec(name) is not None
    except ModuleNotFoundError:
        return False

import nl_ai

loaded = [name for name in expected["optional"] if name in sys.modules]
if loaded:
    problems.append(f"importing nl_ai also imported {loaded}")
for name in expected["present"]:
    try:
        importlib.import_module(name)
    except ImportError as error:
        problems.append(f"cannot import {name}: {error}")
problems += [f"{name} should not be installed" for name in expected["absent"] if installed(name)]
if not files("nl_ai").joinpath("py.typed").is_file():
    problems.append("py.typed is missing")
if nl_ai.__version__ != expected["version"]:
    problems.append(f"version is {nl_ai.__version__}, expected {expected['version']}")
print(json.dumps(problems))
"""


def expectations(extra: str, version: str) -> dict[str, object]:
    present = PROVIDES.get(extra, ())
    absent = set(MARKERS) - set(present)
    if not extra:
        absent |= set(OPTIONAL_MODULES)
    return {
        "version": version,
        "optional": OPTIONAL_MODULES,
        "present": list(present),
        "absent": sorted(absent),
    }


def install_arguments(extra: str, source: str | None) -> list[str]:
    suffix = f"[{extra}]" if extra else ""
    if source is None:
        return ["--resolution", "lowest-direct", "--editable", f"{ROOT}{suffix}"]
    url = source if source.startswith("git+") else Path(source).resolve().as_uri()
    return [f"nl-ai{suffix} @ {url}"]


def unexpected_wheel_entries(wheel: Path, version: str) -> list[str]:
    wanted = ("nl_ai/", f"nl_ai-{version}.dist-info/")
    with zipfile.ZipFile(wheel) as archive:
        return [name for name in archive.namelist() if not name.startswith(wanted)]


def check_install(source: str | None, extra: str, python: str, version: str) -> list[str]:
    with tempfile.TemporaryDirectory() as temporary:
        environment = Path(temporary) / "venv"
        interpreter = str(environment / "bin" / "python")
        steps = [
            ["uv", "venv", "--quiet", "--python", python, str(environment)],
            ["uv", "pip", "install", "--quiet", "--python", interpreter,
             *install_arguments(extra, source)],
            [interpreter, "-I", "-c", PROBE, json.dumps(expectations(extra, version))],
        ]  # fmt: skip
        output = ""
        for step in steps:
            result = subprocess.run(step, capture_output=True, text=True, cwd=temporary)
            if result.returncode != 0:
                return [f"`{' '.join(step[:3])}` failed:\n{result.stderr.strip()}"]
            output = result.stdout
    problems: list[str] = json.loads(output)
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("source", nargs="?", help="a wheel file or a git+ URL")
    parser.add_argument("--lowest", action="store_true", help="check the minimum versions")
    parser.add_argument("--python", action="append", required=True, help="may be repeated")
    arguments = parser.parse_args()
    if arguments.lowest == bool(arguments.source):
        parser.error("give either SOURCE or --lowest")

    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = version["project"]["version"]

    failures = 0
    if arguments.source and not arguments.source.startswith("git+"):
        extra_files = unexpected_wheel_entries(Path(arguments.source), version)
        if extra_files:
            print(f"FAIL  the wheel holds files outside the package: {extra_files}")
            failures += 1

    for python in arguments.python:
        for extra in ("", *PROVIDES):
            problems = check_install(arguments.source, extra, python, version)
            label = f"nl-ai[{extra}]" if extra else "nl-ai"
            print(f"{'FAIL' if problems else 'ok  '}  Python {python}  {label}", flush=True)
            for problem in problems:
                print(f"        {problem}")
            failures += bool(problems)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
