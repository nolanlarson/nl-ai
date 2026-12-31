"""A provider-neutral foundation for building AI applications."""

from importlib.metadata import version as _distribution_version

__version__ = _distribution_version("nl-ai")

__all__ = ["__version__"]
