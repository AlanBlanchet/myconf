"""Utility functions for MyConf"""

import inspect
import types
from typing import ClassVar, Union

from .constants import HINTCONF_PROPERTIES_ATTR

UNION_ORIGINS = (Union, types.UnionType)
VAR_KINDS = (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)


def is_class_var(annotation):
    """Check if an annotation is a ClassVar"""
    return annotation is ClassVar or (
        hasattr(annotation, "__origin__") and annotation.__origin__ is ClassVar
    )


def is_hintconf_class(cls):
    """Check if a class is a MyConf class"""
    return hasattr(cls, HINTCONF_PROPERTIES_ATTR)


def named_params(func):
    """(name, parameter) pairs func actually binds by name.

    self and the catch-alls (*args / **kwargs) are dropped: a foreign base
    declaring them names no parameter, so it must claim no argument either."""
    try:
        params = inspect.signature(func).parameters
    except (TypeError, ValueError):
        return []
    return [
        (name, param)
        for name, param in params.items()
        if name != "self" and param.kind not in VAR_KINDS
    ]


def subclasses(cls):
    """cls and every subclass of it, recursively"""
    seen, stack = {}, [cls]
    while stack:
        klass = stack.pop()
        if klass not in seen:
            seen[klass] = None
            stack.extend(klass.__subclasses__())
    return list(seen)


def ordered_property_names(cls):
    """Property names in annotation order, then any remaining MyConf properties"""
    props = getattr(cls, "_hintconf_properties", {})
    annots = getattr(cls, "__annotations__", {})
    ordered = [k for k in annots if k in props]
    ordered.extend(k for k in props if k not in ordered)
    return ordered
