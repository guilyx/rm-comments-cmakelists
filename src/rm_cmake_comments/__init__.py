"""Remove comments from CMake files, safely."""

from importlib.metadata import version

from .core import COMMENTS, CMakeSyntaxError, Kind, Segment, scan, strip_comments

__all__ = ["COMMENTS", "CMakeSyntaxError", "Kind", "Segment", "scan", "strip_comments"]
__version__ = version("rm-cmake-comments")
