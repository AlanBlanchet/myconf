"""Utility functions for MyConf"""

import types
from typing import ClassVar, Union

from .constants import MYCONF_PROPERTIES_ATTR

UNION_ORIGINS = (Union, types.UnionType)


def is_class_var(annotation):
    """Check if an annotation is a ClassVar"""
    return annotation is ClassVar or (
        hasattr(annotation, "__origin__") and annotation.__origin__ is ClassVar
    )


def is_myconf_class(cls):
    """Check if a class is a MyConf class"""
    return hasattr(cls, MYCONF_PROPERTIES_ATTR)


def ordered_property_names(cls):
    """Property names in annotation order, then any remaining MyConf properties"""
    props = getattr(cls, "_myconf_properties", {})
    annots = getattr(cls, "__annotations__", {})
    ordered = [k for k in annots if k in props]
    ordered.extend(k for k in props if k not in ordered)
    return ordered
