"""Type conversion and formatting logic for MyConf"""

from typing import Any, Literal, get_args, get_origin

from .constants import TYPE_ERROR_MSG
from .utils import UNION_ORIGINS, is_hintconf_class


def _name(annotation):
    return getattr(annotation, "__name__", None) or str(annotation)


def _format(value, cls):
    """Coerce value to cls. Already-correct values pass through untouched;
    Union members are preserved; uncoercible values raise a clear error."""
    if value is None:
        return None
    if cls is Any or cls is None:
        return value
    if hasattr(cls, "__metadata__"):
        return _format(value, cls.__origin__)

    origin = get_origin(cls)
    if origin in UNION_ORIGINS:
        return _format_union(value, get_args(cls))
    if origin is Literal:
        return _format_literal(value, get_args(cls))
    if origin is not None:
        return _format_generic(value, origin, get_args(cls))

    if not isinstance(cls, type):
        return value
    if isinstance(value, cls):
        return value
    return _convert_value_to_class(value, cls)


def _format_union(value, args):
    members = [a for a in args if a is not type(None)]

    # Already one of the accepted concrete types -> leave untouched (don't
    # convert an int to a str or vice versa). Parameterized generics
    # (list[Leaf], ...) are not short-circuited: their elements still coerce.
    for member in members:
        if get_origin(member) is None and isinstance(member, type) and isinstance(value, member):
            return value

    # Not a member yet -> try to coerce to each, in order.
    for member in members:
        try:
            return _format(value, member)
        except (ValueError, TypeError):
            continue

    raise ValueError(
        f"Could not coerce {value!r} to any of {', '.join(_name(m) for m in members)}"
    )


def _format_literal(value, args):
    if value in args:
        return value
    raise ValueError(f"{value!r} is not one of the allowed values {args}")


def _format_generic(value, origin, args):
    if origin is list:
        return [_format(v, args[0]) for v in value] if args else list(value)
    if origin is set:
        return {_format(v, args[0]) for v in value} if args else set(value)
    if origin is tuple:
        if not args:
            return tuple(value)
        if len(args) == 2 and args[1] is Ellipsis:
            return tuple(_format(v, args[0]) for v in value)
        return tuple(_format(v, a) for v, a in zip(value, args))
    if origin is dict:
        key_type, val_type = args if len(args) == 2 else (Any, Any)
        return {
            _format(k, key_type): _format(v, val_type) for k, v in value.items()
        }

    if isinstance(value, origin):
        return value
    return _convert_value_to_class(value, origin)


def _convert_value_to_class(value, cls):
    """Convert a value to the target (concrete) class"""
    if isinstance(value, cls):
        return value

    # MyConf classes own their coercion through the overridable parse() hook
    if is_hintconf_class(cls):
        return cls.parse(value)

    try:
        if cls is bool:
            return _convert_to_bool(value)
        if isinstance(value, dict):
            return cls(**value)
        if isinstance(value, (list, tuple)):
            return cls(*value)
        return cls(value)
    except Exception as e:
        raise ValueError(TYPE_ERROR_MSG.format(value=repr(value), cls=_name(cls))) from e


def _convert_to_bool(value):
    """Convert various types to boolean with smart string handling"""
    if isinstance(value, str):
        lower_val = value.lower().strip()
        if lower_val in ("true", "yes", "1", "on", "enabled"):
            return True
        if lower_val in ("false", "no", "0", "off", "disabled", ""):
            return False
        raise ValueError(f"Cannot interpret {value!r} as bool")
    return bool(value)
