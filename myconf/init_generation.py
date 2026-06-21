"""Init generation logic for MyConf classes"""

import inspect

from .type_conversion import _format
from .utils import is_myconf_class, ordered_property_names


def generate_init(cls):
    """Generate an __init__ method for the class based on properties"""
    if not hasattr(cls, "_myconf_properties"):
        return

    if "__init__" in cls.__dict__:
        return

    properties = cls._myconf_properties
    _clear_unset_field_attrs(cls, properties)
    parent_params = _extract_parent_init_as_properties(cls.__mro__[1:])

    if not properties and not parent_params:
        _create_empty_init(cls)
    else:
        _create_simple_init(cls, properties, parent_params)


def _clear_unset_field_attrs(cls, properties):
    """Resolve leftover Info class attrs for non-fn fields the init won't set.

    A set_in_init=False field with a concrete value becomes a class-level
    default; one with no value is left for the user/__new__ to manage."""
    from .core import Info

    for name, info in properties.items():
        if getattr(info, "set_in_init", True) or getattr(info, "fn", None) is not None:
            continue
        if not isinstance(cls.__dict__.get(name), Info):
            continue
        if info.value is not None:
            setattr(cls, name, info.value)
        else:
            delattr(cls, name)


def _create_empty_init(cls):
    """Create an empty __init__ method"""

    def __init__(self):
        pass

    cls.__init__ = __init__


def _create_simple_init(cls, properties, parent_params):
    """Create a simple __init__ method where all properties have type annotations"""
    # Order over the full MRO field set (inherited fields included), then put
    # foreign-base __init__ params first — same ordering the stubs emit.
    field_names = [
        k
        for k in ordered_property_names(cls)
        if getattr(properties[k], "set_in_init", True)
    ]
    parent_prop_names = list(parent_params.keys())
    prop_names = parent_prop_names + [
        p for p in field_names if p not in parent_prop_names
    ]

    all_properties = {**parent_params, **properties}

    def __init__(self, *args, **kwargs):
        # Initialize foreign (non-MyConf) bases. Call each in MRO order until
        # one cooperates (calls super().__init__), which chains the remainder;
        # this also drives non-cooperative bases that never call super().
        if _parent_needs_init(cls.__mro__[1:]):
            for base in cls.__mro__[1:]:  # Skip self
                if (
                    base.__name__ != "MyConf"
                    and not is_myconf_class(base)
                    and hasattr(base, "__init__")
                    and base.__init__ is not object.__init__
                ):
                    parent_args, parent_kwargs = _extract_parent_args_for_init(
                        base, args, kwargs, prop_names, all_properties
                    )
                    base.__init__(self, *parent_args, **parent_kwargs)
                    if _calls_super(base.__init__):
                        break

        # A custom __new__ (e.g. torch.Tensor) owns the positional args; bind
        # fields from keywords only so they don't collide with the payload.
        field_args = args if cls.__new__ is object.__new__ else ()
        _assign_args_to_properties(self, field_args, kwargs, prop_names, all_properties)

    __init__.__doc__ = _build_init_doc(cls, prop_names, all_properties)
    cls.__init__ = __init__


def _build_init_doc(cls, prop_names, properties):
    head = (
        f"Construct a {cls.__name__}. Each argument is coerced to its annotated "
        f"type: a name string resolves to a matching subclass, and dict / list / "
        f"tuple build nested values."
    )
    if not prop_names:
        return head
    lines = [head, "", "Args:"]
    for name in prop_names:
        annotation = getattr(properties.get(name), "annotation", None)
        type_name = getattr(annotation, "__name__", None) or (
            str(annotation) if annotation is not None else "Any"
        )
        lines.append(f"    {name}: {type_name}")
    return "\n".join(lines)


def _calls_super(func):
    """Heuristic: does this __init__ cooperatively chain via super()?"""
    code = getattr(func, "__code__", None)
    return bool(code) and "super" in code.co_names


def _parent_needs_init(bases):
    """Check if any parent class needs initialization"""
    for base in bases:
        if (
            base.__name__ != "MyConf"
            and not is_myconf_class(base)
            and hasattr(base, "__init__")
            and base.__init__ is not object.__init__
        ):
            return True
    return False


def _extract_parent_args_for_init(
    parent_class, args, kwargs, prop_names, all_properties
):
    """Extract arguments needed for parent class initialization"""
    try:
        sig = inspect.signature(parent_class.__init__)
        parent_params = list(sig.parameters.keys())[1:]  # Skip 'self'

        parent_args = []
        parent_kwargs = {}

        # Extract positional arguments
        for i, param_name in enumerate(parent_params):
            if i < len(args):
                parent_args.append(args[i])
            elif param_name in kwargs:
                parent_kwargs[param_name] = kwargs[param_name]

        return parent_args, parent_kwargs
    except Exception:
        return [], {}


def _assign_args_to_properties(self, args, kwargs, prop_names, properties):
    """Assign arguments to object properties"""
    # Assign positional arguments
    for i, prop_name in enumerate(prop_names):
        if i < len(args):
            _assign_property_value(self, prop_name, args[i], properties)
        elif prop_name in kwargs:
            _assign_property_value(self, prop_name, kwargs[prop_name], properties)
        else:
            _set_default_value(self, prop_name, properties)

    # Assign remaining keyword arguments
    for key, value in kwargs.items():
        if (
            key in properties
            and getattr(properties[key], "set_in_init", True)
            and key not in prop_names[: len(args)]
        ):
            _assign_property_value(self, key, value, properties)

    # Set up remaining F() properties (inherited, or excluded from init) lazily
    for prop_name, prop_info in properties.items():
        if (
            hasattr(prop_info, "fn")
            and prop_info.fn is not None
            and prop_name not in prop_names
            and (
                not getattr(prop_info, "set_in_init", True)
                or prop_name not in kwargs
            )
        ):
            _set_default_value(self, prop_name, properties)


def _assign_property_value(self, prop_name, value, properties):
    """Assign a value to a property with type conversion"""
    prop_info = properties[prop_name]
    annotation = getattr(prop_info, "annotation", None)

    if annotation:
        try:
            value = _format(value, annotation)
        except Exception:
            pass  # Keep original value if conversion fails

    setattr(self, prop_name, value)


def _set_default_value(self, prop_name, properties):
    """Set default value for a property"""
    prop_info = properties[prop_name]

    # Handle F() functions
    if hasattr(prop_info, "fn") and prop_info.fn is not None:
        _create_lazy_property(self, prop_name, prop_info)
    elif hasattr(prop_info, "value"):
        setattr(self, prop_name, prop_info.value)


def _create_lazy_property(obj, prop_name, prop_info):
    """Create a lazy property using F() function"""
    fn = prop_info.fn
    annotation = getattr(prop_info, "annotation", None)

    def lazy_getter(self):
        if not hasattr(self, f"_{prop_name}_computed"):
            value = fn(self)
            if annotation:
                try:
                    value = _format(value, annotation)
                except Exception:
                    pass
            setattr(self, f"_{prop_name}_value", value)
            setattr(self, f"_{prop_name}_computed", True)
        return getattr(self, f"_{prop_name}_value")

    def lazy_setter(self, value):
        if annotation:
            try:
                value = _format(value, annotation)
            except Exception:
                pass
        setattr(self, f"_{prop_name}_value", value)
        setattr(self, f"_{prop_name}_computed", True)

    # Create property and bind to instance
    prop = property(lazy_getter, lazy_setter)
    setattr(obj.__class__, prop_name, prop)


def _extract_parent_init_as_properties(bases):
    """Extract parent __init__ parameters as property-like objects"""
    parent_params = {}

    for base in bases:
        if _should_process_parent_init(base):
            params = _extract_init_params(base)
            parent_params.update(params)

    return parent_params


def _should_process_parent_init(base):
    """Check if we should process this parent's __init__"""
    return (
        base.__name__ != "MyConf"
        and not is_myconf_class(base)
        and hasattr(base, "__init__")
        and base.__init__ is not object.__init__
    )


def _extract_init_params(base):
    """Extract parameters from a class's __init__ method"""
    from .core import Info

    try:
        sig = inspect.signature(base.__init__)
        params = {}
        for param_name, param in sig.parameters.items():
            if param_name == "self":
                continue
            default_value = None if param.default is param.empty else param.default
            annotation = None if param.annotation is param.empty else param.annotation
            params[param_name] = Info(annotation=annotation, value=default_value)
        return params
    except Exception:
        return {}


