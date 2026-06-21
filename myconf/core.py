"""Core types and classes for MyConf"""

from typing import Any, Callable, TypeVar


class Info:
    """Information about a MyConf property"""

    def __init__(
        self,
        fn: Callable = None,
        value: Any = None,
        annotation: type = None,
        on_use: bool = False,
        set_in_init: bool = True,
        validate: Callable[[Any], bool] = None,
    ):
        self.fn = fn
        self.value = value
        self.annotation = annotation
        self.on_use = on_use
        self.set_in_init = set_in_init
        self.validate = validate


T = TypeVar("T")


def F(
    value: Any = None,
    fn: Callable[[T], Any] = None,
    annotation: type = None,
    on_use: bool = False,
    set_in_init: bool = True,
    validate: Callable[[Any], bool] = None,
):
    """Factory function for creating Info instances"""
    # If value is callable and fn is None, treat value as fn
    if callable(value) and fn is None:
        return Info(value=None, fn=value, annotation=annotation, on_use=on_use, set_in_init=set_in_init, validate=validate)
    else:
        return Info(fn=fn, value=value, annotation=annotation, on_use=on_use, set_in_init=set_in_init, validate=validate)
