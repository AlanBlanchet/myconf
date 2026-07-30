"""
Auto-construction decorator for MyConf objects.

Allows methods to accept either MyConf objects directly or their constituent arguments,
automatically constructing the objects when needed.
"""

import inspect
from typing import get_type_hints, Optional
from functools import wraps
from .utils import is_hintconf_class


def auto_construct(func):
    """
    Decorator that enables automatic construction of MyConf objects from method arguments.

    Usage:
        @auto_construct
        def fit(data: Data, trainer: Trainer):
            # data and trainer are guaranteed to be MyConf instances
            pass

        # Can be called as:
        fit(data=Data(...), trainer=Trainer(...))  # Direct objects
        # OR
        fit(name="dataset", path="/data", num_workers=4, device=0)  # Auto-constructed
    """

    # Get function signature and type hints outside wrapper
    sig = inspect.signature(func)
    type_hints = get_type_hints(func)

    # Identify MyConf parameters
    hintconf_params = {}
    for param_name, param in sig.parameters.items():
        if param_name in type_hints:
            param_type = type_hints[param_name]
            if is_hintconf_class(param_type):
                hintconf_params[param_name] = param_type

    @wraps(func)
    def wrapper(*args, **kwargs):
        if not hintconf_params:
            # No MyConf parameters, call function normally
            return func(*args, **kwargs)

        # Separate regular function arguments from MyConf construction arguments
        regular_args = {}
        hintconf_construction_kwargs = {}

        # First, bind positional arguments to the original signature
        try:
            bound_args = sig.bind_partial(*args)
            bound_args.apply_defaults()
            regular_args.update(bound_args.arguments)
        except TypeError:
            # If positional args don't bind, treat them as regular args
            pass

        # Collect all expected property names from MyConf classes
        all_hintconf_properties = set()
        for param_name, param_type in hintconf_params.items():
            if hasattr(param_type, "_hintconf_properties"):
                properties = param_type._hintconf_properties.keys()
            else:
                properties = get_type_hints(param_type).keys()
            all_hintconf_properties.update(properties)

        # Separate kwargs into regular function args and MyConf property args
        for key, value in kwargs.items():
            if key in sig.parameters:
                # This is a regular function parameter
                regular_args[key] = value
            elif key in all_hintconf_properties:
                # This is a MyConf property argument
                hintconf_construction_kwargs[key] = value
            else:
                # Unknown argument, pass through as regular
                regular_args[key] = value

        # Determine which MyConf objects need to be constructed
        final_kwargs = {}
        objects_to_construct = {}

        for param_name, param_type in hintconf_params.items():
            if param_name in regular_args:
                value = regular_args[param_name]
                if isinstance(value, param_type):
                    # Already the correct MyConf object
                    final_kwargs[param_name] = value
                else:
                    # Need to construct from this value (shouldn't happen normally)
                    final_kwargs[param_name] = (
                        param_type()
                        if not hasattr(value, "__dict__")
                        else param_type(**value.__dict__)
                    )
            else:
                # Need to construct this object from kwargs
                objects_to_construct[param_name] = param_type

        # Add any other regular arguments that aren't MyConf parameters
        for param_name, value in regular_args.items():
            if param_name not in hintconf_params:
                final_kwargs[param_name] = value

        # Construct missing MyConf objects
        constructed_objects = _construct_hintconf_objects(
            objects_to_construct, hintconf_construction_kwargs, hintconf_params
        )

        # Merge constructed objects
        final_kwargs.update(constructed_objects)

        # Call the original function with constructed objects
        return func(**final_kwargs)

    # Update wrapper signature to show flattened parameters
    wrapper.__signature__ = _create_flattened_signature(func, sig, hintconf_params)

    return wrapper


def _construct_hintconf_objects(construction_args, unused_kwargs, hintconf_params):
    """Construct MyConf objects from available arguments"""
    constructed = {}
    remaining_kwargs = unused_kwargs.copy()

    for param_name, param_type in construction_args.items():
        # Get the properties that this MyConf type expects
        try:
            # Get all properties from the MyConf class
            if hasattr(param_type, "_hintconf_properties"):
                expected_props = param_type._hintconf_properties
            else:
                # Fallback: use type annotations
                expected_props = get_type_hints(param_type)

            # Collect arguments for this MyConf object
            obj_kwargs = {}
            used_keys = []

            for prop_name in expected_props:
                if prop_name in remaining_kwargs:
                    obj_kwargs[prop_name] = remaining_kwargs[prop_name]
                    used_keys.append(prop_name)

            # Remove used kwargs
            for key in used_keys:
                del remaining_kwargs[key]

            # Construct the object if we have any arguments for it
            if obj_kwargs:
                constructed[param_name] = param_type(**obj_kwargs)
            else:
                # No arguments provided, use default construction
                constructed[param_name] = param_type()

        except Exception:
            # If construction fails, use default
            constructed[param_name] = param_type()

    return constructed


def _create_flattened_signature(func, original_sig, hintconf_params):
    """Create a new signature that shows both MyConf objects and their flattened parameters"""
    import inspect

    # Collect parameters in the correct order
    positional_params = []
    keyword_only_params = []
    seen = set()

    def _add_kw(param):
        if param.name in seen:
            return
        seen.add(param.name)
        keyword_only_params.append(param)

    for param_name, param in original_sig.parameters.items():
        if param_name in hintconf_params:
            hintconf_type = hintconf_params[param_name]

            # Make the original MyConf parameter optional and keyword-only
            _add_kw(
                inspect.Parameter(
                    name=param_name,
                    kind=inspect.Parameter.KEYWORD_ONLY,
                    default=None,
                    annotation=Optional[hintconf_type],
                )
            )

            # Add flattened parameters from the MyConf class
            if hasattr(hintconf_type, "_hintconf_properties"):
                for prop_name, prop_info in hintconf_type._hintconf_properties.items():
                    if prop_name.startswith("_") or prop_name in ("args", "kwargs"):
                        continue

                    annotation = getattr(prop_info, "annotation", None)
                    prop_type = (
                        Optional[annotation]
                        if annotation is not None
                        else inspect.Parameter.empty
                    )
                    _add_kw(
                        inspect.Parameter(
                            name=prop_name,
                            kind=inspect.Parameter.KEYWORD_ONLY,
                            default=getattr(prop_info, "value", None),
                            annotation=prop_type,
                        )
                    )
        else:
            # Regular parameter - check its original kind
            if param.kind == inspect.Parameter.KEYWORD_ONLY:
                _add_kw(param)
            elif param.kind == inspect.Parameter.VAR_KEYWORD:
                _add_kw(param)
            elif param.kind == inspect.Parameter.VAR_POSITIONAL:
                positional_params.append(param)
            else:
                # Regular positional parameters become keyword-only to avoid
                # conflicts with the flattened parameters
                _add_kw(
                    inspect.Parameter(
                        name=param.name,
                        kind=inspect.Parameter.KEYWORD_ONLY,
                        default=param.default,
                        annotation=param.annotation,
                    )
                )

    # Combine parameters: positional first, then keyword-only
    all_params = positional_params + keyword_only_params

    return inspect.Signature(
        all_params, return_annotation=original_sig.return_annotation
    )


# Convenience function for explicit construction
def construct_from_kwargs(cls, kwargs_dict):
    """Explicitly construct a MyConf object from a dictionary of kwargs"""
    if not is_hintconf_class(cls):
        raise ValueError(f"{cls} is not a MyConf class")

    # Get expected properties
    if hasattr(cls, "_hintconf_properties"):
        expected_props = cls._hintconf_properties
    else:
        expected_props = get_type_hints(cls)

    # Filter kwargs to only include expected properties
    filtered_kwargs = {
        k: v
        for k, v in kwargs_dict.items()
        if k in expected_props and not k.startswith("_")
    }

    return cls(**filtered_kwargs)
