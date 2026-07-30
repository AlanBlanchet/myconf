"""Property setup run from MyConf.__init_subclass__"""

from .core import Info
from .utils import is_class_var

_MISSING = object()


def setup_hintconf_properties(cls):
    inherited = _inherited_properties(cls)
    annotations = {name: info.annotation for name, info in inherited.items()} | {
        name: annotation
        for name, annotation in getattr(cls, "__annotations__", {}).items()
        if not name.startswith("_") and not is_class_var(annotation)
    }
    cls._hintconf_properties = {
        name: _resolve(cls, name, annotation, inherited.get(name))
        for name, annotation in annotations.items()
    }


def _inherited_properties(cls):
    """Every field contributed by the class' own MRO, most-derived branch first"""
    inherited = {}
    for base in cls.__mro__[1:]:
        for name, info in getattr(base, "_hintconf_properties", {}).items():
            inherited.setdefault(name, info)
    return inherited


def _resolve(cls, name, annotation, inherited):
    """Field info taken from the most-derived declaration of name.

    A subclass restating a field as a plain value overrides the inherited
    default even without re-annotating it."""
    declared = _declaration(cls, name)
    if isinstance(declared, Info):
        declared.annotation = annotation
        return declared
    if declared is _MISSING:
        return Info(annotation=annotation) if inherited is None else inherited
    return Info(value=declared, annotation=annotation)


def _declaration(cls, name):
    for klass in cls.__mro__:
        if name in klass.__dict__:
            value = klass.__dict__[name]
            return _MISSING if isinstance(value, property) else value
    return _MISSING
