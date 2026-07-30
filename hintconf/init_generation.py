"""Init generation logic for MyConf classes"""

from .type_conversion import _format
from .utils import is_hintconf_class, named_params, ordered_property_names


def generate_init(cls):
    """Generate an __init__ method for the class based on properties"""
    if not hasattr(cls, "_hintconf_properties"):
        return

    if _handwritten_init(cls) is not None:
        return

    properties = cls._hintconf_properties
    _clear_unset_field_attrs(cls, properties)
    parent_params = _extract_parent_init_as_properties(cls.__mro__[1:])

    if not properties and not parent_params:
        _create_empty_init(cls)
    else:
        _create_simple_init(cls)


def _handwritten_init(cls):
    """The nearest __init__ a hintconf class in the MRO wrote by hand.

    A hand-written __init__ is inherited like any other method: a subclass
    never silently replaces it with a generated one. It binds whatever fields
    it wants — including the ones its subclasses add — by handing the work
    back through super().__init__()."""
    for klass in cls.__mro__:
        init = klass.__dict__.get("__init__")
        if (
            is_hintconf_class(klass)
            and init is not None
            and not getattr(init, "__hintconf_generated__", False)
        ):
            return init
    return None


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


def _create_simple_init(cls):
    """Create the __init__ of a class that did not write one"""

    def __init__(self, *args, **kwargs):
        bind(self, cls, args, kwargs)

    __init__.__hintconf_generated__ = True
    __init__.__doc__ = _build_init_doc(cls, *_init_plan(cls))
    cls.__init__ = __init__


def bind(instance, cls, args, kwargs):
    """Drive the foreign bases, then assign every declared field.

    The single binding implementation: a generated __init__ is a call to it,
    and so is MyConf.__init__ — which is how a hand-written __init__ hands the
    work back to the framework through super().__init__()."""
    # A custom __new__ (e.g. torch.Tensor, list) owns the positional payload;
    # fields then bind from keywords only, and the positionals the base names
    # no parameter for still reach its *args.
    foreign_owns_payload = cls.__new__ is not object.__new__

    # Call each foreign base in MRO order until one cooperates (calls
    # super().__init__), which chains the remainder; this also drives
    # non-cooperative bases that never call super().
    for base in cls.__mro__[1:]:
        if _should_process_parent_init(base):
            parent_args, parent_kwargs = _extract_parent_args_for_init(
                base, args, kwargs, foreign_owns_payload
            )
            base.__init__(instance, *parent_args, **parent_kwargs)
            if _calls_super(base.__init__):
                break

    prop_names, properties = _init_plan(cls)
    field_args = () if foreign_owns_payload else args
    _assign_args_to_properties(instance, field_args, kwargs, prop_names, properties)


def _init_plan(cls):
    """The init parameter names in order, and the info behind each.

    Fields ordered over the full MRO set (inherited included), with the
    parameters foreign bases name first — the same order the stubs emit.
    Fixed once the class exists, so it is computed once."""
    plan = cls.__dict__.get("_hintconf_init_plan")
    if plan is None:
        properties = getattr(cls, "_hintconf_properties", {})
        parent_params = _extract_parent_init_as_properties(cls.__mro__[1:])
        names = list(parent_params) + [
            name
            for name in ordered_property_names(cls)
            if name not in parent_params
            and getattr(properties[name], "set_in_init", True)
        ]
        plan = (names, {**parent_params, **properties})
        cls._hintconf_init_plan = plan
    return plan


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


def _extract_parent_args_for_init(parent_class, args, kwargs, takes_payload):
    """Arguments to hand a foreign base.

    Only parameters the base names are claimed; its *args/**kwargs name
    nothing, so they claim nothing — unless the base owns the positional
    payload, in which case the arguments the fields left over feed them."""
    parent_args = []
    parent_kwargs = {}
    named = named_params(parent_class.__init__)

    for i, (param_name, _) in enumerate(named):
        if i < len(args):
            parent_args.append(args[i])
        elif param_name in kwargs:
            parent_kwargs[param_name] = kwargs[param_name]

    if takes_payload:
        parent_args.extend(args[len(named) :])

    return parent_args, parent_kwargs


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
        and not is_hintconf_class(base)
        and hasattr(base, "__init__")
        and base.__init__ is not object.__init__
    )


def _extract_init_params(base):
    """Extract parameters from a class's __init__ method"""
    from .core import Info

    return {
        name: Info(
            annotation=None if param.annotation is param.empty else param.annotation,
            value=None if param.default is param.empty else param.default,
        )
        for name, param in named_params(base.__init__)
    }


