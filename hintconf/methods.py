"""Auto-coerce method arguments (and return values) to their type hints.

The core promise of hintconf: a type hint is a parser. This extends that from
fields to methods, so `obj.fit(data="imagenet-1k", epochs="10")` coerces each
argument to its annotated type — including resolving a string to a MyConf
subclass via parse(), coercing every element of a *args / **kwargs / list
parameter, and coercing the return value to its annotation."""

import inspect
from functools import wraps

_RAW_VALUE_METHODS = frozenset({"parse", "accepts", "most_specific"})
_COERCED_DUNDERS = frozenset({"__call__"})


def wrap_method_coercion(cls):
    """Wrap each method defined on cls so annotated arguments/returns coerce.

    Only methods defined on cls itself are wrapped; framework methods live on
    the MyConf base and are never touched unless a subclass overrides one (in
    which case the override is coerced like any other user method). The
    coercion/dispatch hooks (parse/accepts/most_specific) are skipped: they
    receive raw, not-yet-coerced values by contract — coercing parse()'s own
    argument would recurse through parse() forever. Dunders are framework
    machinery and skipped too, except __call__: a callable config is plain
    user behaviour and wants its arguments coerced like any other method."""
    for name, attr in list(cls.__dict__.items()):
        if name in _RAW_VALUE_METHODS or (
            name.startswith("__") and name not in _COERCED_DUNDERS
        ):
            continue
        func, rewrap = _unwrap(attr)
        if func is None:
            continue
        coerced = coerce_signature(func)
        if coerced is not func:
            setattr(cls, name, rewrap(coerced))


def coerce_signature(func):
    """Wrap func so annotated arguments and return value coerce; func as-is
    when nothing is annotated."""
    params, returns = _annotations(func)
    if not params and returns is None:
        return func
    return _coercing(func, params, returns)


def _unwrap(attr):
    if isinstance(attr, staticmethod):
        return attr.__func__, staticmethod
    if isinstance(attr, classmethod):
        return attr.__func__, classmethod
    if inspect.isfunction(attr):
        return attr, lambda f: f
    return None, None


def _annotations(func):
    try:
        hints = inspect.get_annotations(func, eval_str=True)
    except Exception:
        hints = dict(getattr(func, "__annotations__", {}))
    returns = hints.pop("return", None)
    return hints, returns


def _coercing(func, annots, returns):
    from .type_conversion import _format

    sig = inspect.signature(func)
    params = sig.parameters
    VAR_P, VAR_K = inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD

    @wraps(func)
    def wrapper(*args, **kwargs):
        bound = sig.bind(*args, **kwargs)
        for pname, value in bound.arguments.items():
            annotation = annots.get(pname)
            if annotation is None:
                continue
            kind = params[pname].kind
            try:
                if kind is VAR_P:
                    bound.arguments[pname] = tuple(_format(v, annotation) for v in value)
                elif kind is VAR_K:
                    bound.arguments[pname] = {
                        k: _format(v, annotation) for k, v in value.items()
                    }
                else:
                    bound.arguments[pname] = _format(value, annotation)
            except (ValueError, TypeError) as e:
                raise TypeError(
                    f"{func.__qualname__}(): argument {pname!r} = {value!r} "
                    f"cannot be coerced to {annotation}: {e}"
                ) from e

        result = func(*bound.args, **bound.kwargs)
        if returns is not None:
            try:
                result = _format(result, returns)
            except (ValueError, TypeError) as e:
                raise TypeError(
                    f"{func.__qualname__}(): return value {result!r} "
                    f"cannot be coerced to {returns}: {e}"
                ) from e
        return result

    return wrapper
