"""Remove comments from CMake files, safely."""

from .core import CMakeSyntaxError, Kind, Segment, scan, strip_comments

__all__ = ["CMakeSyntaxError", "Kind", "Segment", "scan", "strip_comments"]
__version__ = "2.0.0"
