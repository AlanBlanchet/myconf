"""
MyConf: A flexible configuration framework inspired by Pydantic.

MyConf provides automatic type conversion, property management, and configuration handling.
"""

from .core import F
from .auto_construct import auto_construct, construct_from_kwargs
from .blanket import Blanket
from .config import MyConf
from .discovery import discover
from .stubs import generate_stub, stub_for_class, write_stub

# Core exports
__all__ = [
    # Core classes
    "MyConf",
    "F",
    "Blanket",
    # Construction utilities
    "auto_construct",
    "construct_from_kwargs",
    "discover",
    # Stub generation
    "generate_stub",
    "stub_for_class",
    "write_stub",
]

# Version info
__version__ = "0.1.0"
