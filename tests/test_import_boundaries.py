"""Each part of the package may import only what its extra installs.

This enforces the first principle of the library plan: the base install imports no LangChain,
web framework, cloud, or model-vendor SDK.
"""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parent.parent / "src"

_CORE = ("opentelemetry", "pydantic", "pydantic_settings")
_LLM = (*_CORE, "langchain_core", "langgraph")

# Third-party imports allowed in each part of the package. The longest matching name wins.
THIRD_PARTY: dict[str, tuple[str, ...]] = {
    "nl_ai": _CORE,
    "nl_ai.llm": _LLM,
    "nl_ai.llm.providers.gemini": (*_LLM, "google.auth", "google.genai", "langchain_google_genai"),
    "nl_ai.web": (*_CORE, "fastapi", "starlette"),
    "nl_ai.observability": (*_CORE, "structlog"),
    "nl_ai.security": (*_CORE, "cryptography", "httpx", "jwt"),
    "nl_ai.google_cloud": (*_CORE, "google.api_core", "google.auth", "google.cloud.firestore"),
    "nl_ai.testing": _LLM,
}

# The OpenTelemetry API is safe anywhere, but the SDK arrives only with one extra.
OBSERVABILITY_ONLY = ("opentelemetry.exporter", "opentelemetry.sdk")

SUBPACKAGES = ("core", "google_cloud", "llm", "observability", "security", "testing", "web")


def is_within(name: str, package: str) -> bool:
    return name == package or name.startswith(f"{package}.")


def imported_names(module: str, source: str, *, is_package: bool) -> Iterator[str]:
    """Yield every imported name in full, with relative imports resolved."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = module.split(".")
                parts = parts[: len(parts) - node.level + is_package]
                base = ".".join([*parts, base] if base else parts)
            for alias in node.names:
                yield f"{base}.{alias.name}"


def may_import_internal(module: str, name: str) -> bool:
    """A part of the package may use the root, `core`, and itself."""
    own = module.split(".")[1:2]
    target = name.split(".")[1:2]
    if own == ["testing"] or not target or target[0] not in SUBPACKAGES:
        return True
    return target == ["core"] or target == own


def violations(module: str, source: str, *, is_package: bool = False) -> list[str]:
    region = max((part for part in THIRD_PARTY if is_within(module, part)), key=len)
    found = []
    for name in imported_names(module, source, is_package=is_package):
        top = name.partition(".")[0]
        if top in sys.stdlib_module_names:
            continue
        if top == "nl_ai":
            allowed = may_import_internal(module, name)
        elif any(is_within(name, package) for package in OBSERVABILITY_ONLY):
            allowed = is_within(module, "nl_ai.observability")
        else:
            allowed = any(is_within(name, package) for package in THIRD_PARTY[region])
        if not allowed:
            found.append(name)
    return found


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("nl_ai", "import fastapi"),
        ("nl_ai.core.settings", "from langchain_core.messages import AIMessage"),
        ("nl_ai.core.telemetry", "from opentelemetry.sdk.trace import TracerProvider"),
        ("nl_ai.core.telemetry", "from opentelemetry import sdk"),
        ("nl_ai.core.settings", "def load():\n    import google.cloud.firestore"),
        ("nl_ai.llm.factory", "import langchain_google_genai"),
        ("nl_ai.web.app", "import structlog"),
        ("nl_ai.web.app", "from nl_ai.security import oidc"),
        ("nl_ai.core.errors", "from ..web import errors"),
    ],
)
def test_forbidden_import_is_reported(module: str, source: str) -> None:
    assert violations(module, source)


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("nl_ai.core.settings", "from pydantic_settings import BaseSettings"),
        ("nl_ai.core.telemetry", "from __future__ import annotations\nimport json"),
        ("nl_ai.core.telemetry", "from opentelemetry import trace"),
        ("nl_ai.llm.providers.gemini", "from langchain_google_genai import ChatGoogleGenerativeAI"),
        ("nl_ai.google_cloud.firestore_state", "from google.cloud import firestore"),
        ("nl_ai.observability.otel", "from opentelemetry.sdk.trace import TracerProvider"),
        ("nl_ai.web.app", "from nl_ai import __version__"),
        ("nl_ai.web.app", "from nl_ai.core import errors"),
        ("nl_ai.web.app", "from . import health"),
        ("nl_ai.testing.fakes", "from nl_ai.llm import factory"),
    ],
)
def test_allowed_import_is_accepted(module: str, source: str) -> None:
    assert violations(module, source) == []


def test_source_tree_respects_the_boundaries() -> None:
    files = sorted((SOURCE / "nl_ai").rglob("*.py"))
    assert files, f"no source files found under {SOURCE}"

    broken = {}
    for path in files:
        parts = path.relative_to(SOURCE).with_suffix("").parts
        is_package = parts[-1] == "__init__"
        module = ".".join(parts[:-1] if is_package else parts)
        if found := violations(module, path.read_text(encoding="utf-8"), is_package=is_package):
            broken[module] = found
    assert broken == {}


def test_every_subpackage_has_a_rule() -> None:
    present = {
        path.name
        for path in (SOURCE / "nl_ai").iterdir()
        if path.is_dir() and path.name != "__pycache__"
    }
    assert present <= set(SUBPACKAGES), "add the new subpackage to SUBPACKAGES and THIRD_PARTY"
