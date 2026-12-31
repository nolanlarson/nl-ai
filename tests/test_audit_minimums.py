"""Which versions get audited. The audit itself needs the network and runs in `make audit`."""

import tomllib

import pytest

from audit_minimums import ROOT, declared_minimums


def test_reads_minimums_from_dependencies_and_extras() -> None:
    project = {
        "name": "nl-ai",
        "dependencies": ["pydantic-settings[yaml]>=2.14.2"],
        "optional-dependencies": {
            "llm": ["LangGraph>=1.3,<2"],
            "gemini": ["nl-ai[llm]", "langchain-google-genai >= 4.6 ; python_version >= '3.12'"],
        },
    }
    assert declared_minimums(project) == [
        ("langchain-google-genai", "4.6"),
        ("langgraph", "1.3"),
        ("pydantic-settings", "2.14.2"),
    ]


def test_a_dependency_without_a_minimum_is_refused() -> None:
    with pytest.raises(ValueError, match="no minimum"):
        declared_minimums({"name": "nl-ai", "dependencies": ["httpx<1"]})


def test_every_dependency_of_this_package_declares_a_minimum() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert declared_minimums(project)
