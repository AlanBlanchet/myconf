"""Property setup run from MyConf.__init_subclass__"""

from .core import Info
from .utils import is_class_var


def setup_myconf_properties(cls):
    if hasattr(cls, "_myconf_properties") and cls._myconf_properties:
        if not getattr(cls, "__annotations__", {}):
            return

    properties = _get_parent_myconf_properties(cls)
    annots = getattr(cls, "__annotations__", {})

    _missing = object()
    for prop_name, annotation in annots.items():
        if prop_name.startswith("_") or is_class_var(annotation):
            continue

        if prop_name in cls.__dict__:
            attr_value = cls.__dict__[prop_name]
        elif hasattr(cls, prop_name):
            attr_value = getattr(cls, prop_name)
        else:
            attr_value = _missing

        if isinstance(attr_value, Info):
            attr_value.annotation = annotation
            properties[prop_name] = attr_value
        elif attr_value is _missing:
            properties[prop_name] = Info(annotation=annotation)
        else:
            properties[prop_name] = Info(value=attr_value, annotation=annotation)

    cls._myconf_properties = properties


def _get_parent_myconf_properties(cls):
    parent_properties = {}
    for base in cls.__mro__[1:]:
        for prop_name, prop_info in getattr(base, "_myconf_properties", {}).items():
            parent_properties.setdefault(prop_name, prop_info)
    return parent_properties
