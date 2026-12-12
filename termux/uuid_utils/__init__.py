"""Pure-Python stand-in for the uuid_utils package, for Termux/Android.

The compiled uuid_utils fails to load on some Android builds of Python
("cannot locate symbol PyExc_TypeError"). Robin's dependencies (langchain-core,
langsmith) only use uuid_utils.compat.uuid7, so this provides just that.
"""
from .compat import uuid7

__version__ = "0.0.0+robin-termux"
__all__ = ["uuid7"]
