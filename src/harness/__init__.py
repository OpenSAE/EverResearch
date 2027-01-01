"""Expose the EverResearch workspace context and project errors."""

from .central import HarnessContext, ProjectError, load_harness

__version__ = "0.3.1"
__all__ = ["HarnessContext", "ProjectError", "load_harness"]
