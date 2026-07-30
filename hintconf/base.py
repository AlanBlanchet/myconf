"""Base MyConf classes"""

import json
from pathlib import Path
from typing import Self
from .constants import JSON_INDENT
from .utils import is_class_var, is_hintconf_class, ordered_property_names, subclasses


def _to_config(value):
    """Recursively serialize a value: MyConf -> config(), Path -> str, containers walked"""
    if isinstance(value, MyConf):
        return value.config()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, list):
        return [_to_config(v) for v in value]
    if isinstance(value, tuple):
        return tuple(_to_config(v) for v in value)
    if isinstance(value, dict):
        return {k: _to_config(v) for k, v in value.items()}
    return value


def _process_value_for_display(value, indent=0):
    """Process a value for display, handling nested MyConf objects recursively"""
    if isinstance(value, MyConf):
        # For MyConf objects, use their indented string representation
        # Check if the __str__ method accepts an indent parameter
        try:
            return value.__str__(indent)
        except TypeError:
            # Fallback to regular __str__ if it doesn't accept indent
            return str(value)
    elif isinstance(value, list):
        # For lists containing MyConf objects, create a special formatted representation
        if any(isinstance(item, MyConf) for item in value):
            # Create a formatted list string that preserves MyConf formatting
            formatted_items = []
            for item in value:
                if isinstance(item, MyConf):
                    try:
                        formatted_items.append(item.__str__(indent + 1))
                    except TypeError:
                        formatted_items.append(str(item))
                else:
                    # Keep primitive values as-is, don't convert to string
                    formatted_items.append(item)

            # Return a custom list representation that will be handled specially
            return ListWithMyConf(formatted_items, indent)
        else:
            # For lists without MyConf objects, return as-is to preserve primitive types
            return value
    elif isinstance(value, dict):
        # For dicts, recursively process each value
        processed_dict = {}
        for k, v in value.items():
            processed_dict[k] = _process_value_for_display(v, indent)
        return processed_dict
    elif isinstance(value, tuple):
        # For tuples, recursively process each item
        processed_items = []
        for item in value:
            processed_items.append(_process_value_for_display(item, indent))
        return tuple(processed_items)
    elif hasattr(value, "__str__") and hasattr(value, "__class__"):
        # For any object with string representation, use it
        return str(value)
    else:
        # Regular values
        return value


class ListWithMyConf:
    """Special list representation for lists containing MyConf objects"""

    def __init__(self, formatted_items, indent=0):
        self.formatted_items = formatted_items
        self.indent = indent

    def __str__(self):
        if not self.formatted_items:
            return "[]"

        # Check if all items are simple (no newlines and not complex objects)
        all_simple = all(
            isinstance(item, (int, float, str, bool))
            or (isinstance(item, str) and "\n" not in item)
            for item in self.formatted_items
        )

        if all_simple and len(str(self.formatted_items)) < 80:
            # Use regular list representation for simple items
            return str(self.formatted_items)

        # Multi-line format for complex or long lists
        indent_str = "  " * self.indent
        next_indent_str = "  " * (self.indent + 1)

        items_str = []
        for item in self.formatted_items:
            item_str = str(item)
            if "\n" in item_str:
                # Multi-line item - indent each line
                lines = item_str.split("\n")
                first_line = lines[0]
                if len(lines) > 1:
                    indented_lines = [
                        next_indent_str + line if line.strip() else line
                        for line in lines[1:]
                    ]
                    formatted_item = first_line + "\n" + "\n".join(indented_lines)
                else:
                    formatted_item = first_line
                items_str.append(f"{next_indent_str}{formatted_item}")
            else:
                items_str.append(f"{next_indent_str}{item_str}")

        items_text = ",\n".join(items_str)
        return f"[\n{items_text}\n{indent_str}]"


def _is_parent_handled_property_setattr(cls, prop_name):
    """Check if a property is handled by a parent class for setattr"""
    import inspect

    for base in cls.__mro__[1:]:  # Skip self
        if (
            base.__name__ != "MyConf"
            and not is_hintconf_class(base)
            and hasattr(base, "__init__")
            and base.__init__ is not object.__init__
        ):
            try:
                sig = inspect.signature(base.__init__)
                if prop_name in sig.parameters:
                    return True
            except Exception:
                continue
    return False


def _process_classvar_type_conversion(cls):
    """Convert ClassVar[T] values to their annotated type at class creation"""
    from typing import ClassVar, get_args, get_origin

    from .type_conversion import _format

    for klass in cls.__mro__:
        for name, annotation in getattr(klass, "__annotations__", {}).items():
            if get_origin(annotation) is not ClassVar or not hasattr(cls, name):
                continue
            inner = get_args(annotation)
            if not inner:
                continue
            try:
                setattr(cls, name, _format(getattr(cls, name), inner[0]))
            except Exception:
                pass


class MyConf:
    """Base configuration class"""

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        from .blanket import Blanket
        from .init_generation import generate_init
        from .methods import wrap_method_coercion
        from .property_processing import setup_hintconf_properties

        setup_hintconf_properties(cls)
        generate_init(cls)
        _process_classvar_type_conversion(cls)
        wrap_method_coercion(cls)
        Blanket.install_all(cls)

    def __init__(self, *args, **kwargs):
        """Bind every declared field — what a hand-written __init__ delegates to.

        A value type that normalizes its input writes the constructor it wants
        and hands the parsing and assignment back with
        super().__init__(code=code.strip().lower())."""
        from .init_generation import bind

        bind(self, type(self), args, kwargs)

    def __getattr__(self, name):
        """Resolve a parameterized blanket impl, or refuse naming the bound.

        Plain blanket impls live on the class itself, so they never reach
        here; a foreign base's own hook (nn.Module's) still does."""
        from .blanket import Blanket

        if not name.startswith("_"):
            impl = Blanket.resolve(type(self), self, name)
            if impl is not None:
                return impl
        inherited = getattr(super(), "__getattr__", None)
        if inherited is not None:
            return inherited(name)
        raise AttributeError(
            f"{type(self).__name__!r} object has no attribute {name!r}"
        )

    def __setattr__(self, name, value):
        """Coerce a field to its annotation, then store it through the MRO.

        Parsing is hintconf's job, storing stays the foreign base's: a value it
        tracks (an nn.Module child) must still be tracked once parsed."""
        from .type_conversion import _format

        cls = self.__class__

        # Only process MyConf properties, let everything else go through object.__setattr__
        if (
            hasattr(cls, "_hintconf_properties")
            and name in cls._hintconf_properties
            and not getattr(self, "_in_parent_init", False)
            and not _is_parent_handled_property_setattr(cls, name)
            and not name.startswith("_")  # Never process private attributes
        ):
            info = cls._hintconf_properties[name]
            value = _format(value, info.annotation)
            validate = getattr(info, "validate", None)
            if validate is not None and not validate(value):
                raise ValueError(f"Invalid value for {name!r}: {value!r}")

        super().__setattr__(name, value)

    def __str__(self, indent=0):
        """Custom __str__ for MyConf instances with proper indentation"""
        # Check if this object also inherits from list-like types
        if isinstance(self, list):
            # For list-like MyConf objects, always use proper collapsing format
            if len(self) == 0:
                return f"{self.__class__.__name__}()"
            else:
                # Use collapsing logic for all non-empty lists
                return self._format_list_with_collapsing(
                    self.__class__.__name__, list(self), indent
                )

        # Use display-specific config that preserves MyConf objects as string representations
        display_config = self._get_display_config(indent + 1)

        # If we have config properties, show them in clean format
        if display_config:
            return self._format_indented_string(
                self.__class__.__name__, display_config, indent
            )

        # If no MyConf properties but we have constructor annotations, show those parameters
        constructor_params = self._extract_constructor_params(indent + 1)
        if constructor_params:
            return self._format_indented_string(
                self.__class__.__name__, constructor_params, indent
            )

        # Fallback to empty dict format
        return f"{self.__class__.__name__}()"

    def __eq__(self, other):
        """Custom __eq__ for MyConf instances"""
        if not isinstance(other, self.__class__):
            return False
        return self.config() == other.config()

    def __hash__(self):
        """Make MyConf objects hashable for PyTorch compatibility"""
        # Use the class and a hash of the config for uniqueness
        # Convert config values to a hashable form
        config = self.config()
        try:
            # Create a tuple of sorted key-value pairs
            hashable_items = []
            for k, v in sorted(config.items()):
                if isinstance(v, (list, dict)):
                    # Convert unhashable types to strings
                    hashable_items.append((k, str(v)))
                else:
                    hashable_items.append((k, v))
            return hash((self.__class__.__name__, tuple(hashable_items)))
        except (TypeError, ValueError):
            # Fallback to object id if config can't be hashed
            return hash(id(self))

    def _get_display_config(self, indent=0):
        """Get configuration for display purposes (preserves MyConf objects as strings)"""
        display_config = {}
        for k in ordered_property_names(self.__class__):
            if k.startswith("_") or k in ("args", "kwargs"):
                continue

            # Skip regular methods (not F() functions)
            if hasattr(self.__class__, k):
                attr = getattr(self.__class__, k)
                if callable(attr) and not isinstance(attr, property):
                    # Check if this is an F() function vs regular method
                    if k in self._hintconf_properties:
                        info = self._hintconf_properties[k]
                        if not (hasattr(info, "fn") and info.fn is not None):
                            continue  # Skip regular methods
                    else:
                        continue  # Skip regular methods

            info = self._hintconf_properties[k]

            # Check if this is a lazy property that hasn't been computed yet
            if hasattr(info, "on_use") and info.on_use:
                computed_attr = f"_computed_{k}"
                if hasattr(self, computed_attr) and not getattr(self, computed_attr):
                    # Lazy property not computed yet - show special indicator
                    v = "lazy"
                elif hasattr(self, k):
                    # Lazy property has been computed - get the value
                    v = getattr(self, k)
                else:
                    # Lazy property setup not complete
                    v = "lazy"
            elif hasattr(self, k):
                v = getattr(self, k)
            elif hasattr(info, "fn") and info.fn is not None:
                # For function-based properties, check if it's lazy (on_use=True)
                if hasattr(info, "on_use") and info.on_use:
                    # Lazy property - don't call function, show placeholder
                    v = "lazy"
                else:
                    # For regular function-based properties, call the function to get the value
                    v = info.fn(self)
            elif hasattr(info, "value") and info.value is not None:
                # For default values, don't show them unless explicitly requested
                continue
            else:
                continue

            # Skip inspect._empty objects and None values
            if hasattr(v, "__class__") and v.__class__.__name__ == "_empty":
                continue
            if v is None:
                continue

            # Process value for display
            display_config[k] = _process_value_for_display(v, indent)

        return display_config

    def _extract_constructor_params(self, indent=0):
        """Extract constructor parameters for display"""
        if not (
            hasattr(self.__class__, "__annotations__")
            and self.__class__.__annotations__
        ):
            return {}

        constructor_params = {}
        for param_name, param_type in self.__class__.__annotations__.items():
            # Filter out ClassVars, private variables, args, and kwargs
            if (
                is_class_var(param_type)
                or param_name.startswith("_")
                or param_name in ("args", "kwargs")
            ):
                continue

            # Prioritize instance values over defaults
            if hasattr(self, param_name):
                value = getattr(self, param_name)
            elif (
                hasattr(self, "_hintconf_properties")
                and param_name in self._hintconf_properties
            ):
                prop_info = self._hintconf_properties[param_name]
                if hasattr(prop_info, "fn") and prop_info.fn is not None:
                    # For function-based properties, check if it's lazy (on_use=True)
                    if hasattr(prop_info, "on_use") and prop_info.on_use:
                        # Lazy property - don't call function, skip it from config
                        continue
                    else:
                        # For regular function-based properties, call the function to get the value
                        value = prop_info.fn(self)
                elif hasattr(prop_info, "value") and prop_info.value is not None:
                    # Fall back to default value only if no instance value exists
                    value = prop_info.value
                else:
                    continue
            else:
                continue

            # Skip inspect._empty and other invalid values including None
            if hasattr(value, "__class__") and value.__class__.__name__ == "_empty":
                continue
            if value is None:
                continue

            # Process value for display
            constructor_params[param_name] = _process_value_for_display(value, indent)

        return constructor_params

    def _format_indented_string(self, class_name, params, indent=0):
        """Format a string with proper indentation for nested objects"""
        if not params:
            return f"{class_name}()"

        indent_str = "  " * indent
        next_indent_str = "  " * (indent + 1)

        # Check if any value contains newlines (indicating nested objects) OR if we have MyConf objects
        has_nested = any("\n" in str(value) for value in params.values())
        has_hintconf = any(
            isinstance(value, str) and "(" in str(value) and ")" in str(value)
            for value in params.values()
        )  # Detect MyConf string representations

        # Force multi-line format if we have nested objects or if there are many parameters
        should_use_multiline = has_nested or has_hintconf or len(params) > 3

        if not should_use_multiline:
            # Single line format for simple objects
            param_strs = [f"{key}={value}" for key, value in params.items()]
            single_line = f"{class_name}({', '.join(param_strs)})"
            # If the single line is too long, switch to multi-line
            if len(single_line) > 80:
                should_use_multiline = True
            else:
                return single_line

        # Multi-line format for objects with nested content
        param_lines = []
        for key, value in params.items():
            value_str = str(value)
            if "\n" in value_str:
                # For nested objects, indent each line properly
                lines = value_str.split("\n")
                # First line goes right after the key=
                first_line = lines[0]
                # Subsequent lines need proper indentation
                if len(lines) > 1:
                    indented_lines = [
                        next_indent_str + line if line.strip() else line
                        for line in lines[1:]
                    ]
                    indented_value = first_line + "\n" + "\n".join(indented_lines)
                else:
                    indented_value = first_line
                param_lines.append(f"{next_indent_str}{key}={indented_value}")
            else:
                param_lines.append(f"{next_indent_str}{key}={value_str}")

        param_text = ",\n".join(param_lines)
        return f"{class_name}(\n{param_text}\n{indent_str})"

    @classmethod
    def parse(cls, value):
        """Coerce any value into an instance of cls. Override to customize.

        Default: pass through instances, resolve a string to a subclass by
        name, build from a dict (kwargs) or list/tuple (positional)."""
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            target = cls._resolve(value)
            if target is not None:
                return target()
            return cls(value)
        if isinstance(value, dict):
            return cls(**value)
        if isinstance(value, (list, tuple)):
            return cls(*value)
        return cls(value)

    @classmethod
    def accepts(cls, value):
        """Whether this class applies to value. Override to build a type lattice
        where most_specific() picks the right subclass for a given value."""
        return True

    @classmethod
    def most_specific(cls, value):
        """Deepest subclass (incl. cls) whose accepts(value) is True.

        The generic mechanism behind 'progressive' typing: an operation that
        changes a value's nature re-resolves it to the most specialized type
        that still applies (re-tagging the instance is the caller's job)."""
        best = cls if cls.accepts(value) else None
        best_depth = len(cls.__mro__) if best is not None else -1
        for sub in cls.__subclasses__():
            cand = sub.most_specific(value)
            if cand is not None and len(cand.__mro__) > best_depth:
                best, best_depth = cand, len(cand.__mro__)
        return best

    @classmethod
    def _resolve(cls, name):
        """Find cls or a subclass (recursively) whose __name__ matches name"""
        return next((k for k in subclasses(cls) if k.__name__ == name), None)

    @classmethod
    def __get_pydantic_core_schema__(cls, source, handler):
        """Let any MyConf class be used/validated/serialized by pydantic v2"""
        from pydantic_core import core_schema

        def validate(value):
            if isinstance(value, cls):
                return value
            if isinstance(value, dict):
                return cls(**value)
            if isinstance(value, (list, tuple)):
                return cls(*value)
            return cls(value)

        return core_schema.no_info_plain_validator_function(
            validate,
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda v: v.config()
            ),
        )

    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema_obj, handler):
        return {"type": "object", "title": cls.__name__}

    def config(self):
        """Get configuration dictionary for MyConf instance"""
        conf = {}
        for k in ordered_property_names(self.__class__):
            info = self._hintconf_properties[k]

            if getattr(info, "on_use", False):
                computed_attr = f"_computed_{k}"
                if not (hasattr(self, computed_attr) and getattr(self, computed_attr)):
                    continue

            if hasattr(self, k):
                v = getattr(self, k)
                if v is not None:
                    conf[k] = _to_config(v)

        return conf

    def save(self, path: Path, fmt: list[str] = None):
        """Save MyConf instance to file"""
        if fmt is None:
            fmt = [str(JSON_INDENT)]

        indent = JSON_INDENT
        if isinstance(fmt, list) and fmt:
            try:
                if fmt[0] is not None:
                    indent = int(fmt[0])
            except (ValueError, IndexError, TypeError):
                indent = JSON_INDENT

        with open(path, "w") as f:
            json.dump(self.config(), f, indent=indent)
        return path

    @classmethod
    def load(cls, path: Path):
        """Load configuration from file"""
        with open(path, "r") as f:
            config = json.load(f)
        return cls(**config)

    @classmethod
    def from_config(cls, config: dict) -> Self:
        """Create instance from config dictionary with list-to-dict transformation"""
        if len(config) == 1 and isinstance(list(config.values())[0], dict):
            class_name = list(config.keys())[0]
            target_cls = _find_target_class(class_name)
            if target_cls:
                inner_config = config[class_name]
                return _create_from_config(target_cls, inner_config)
            else:
                _raise_class_not_found_error(class_name)

        return _create_from_config(cls, config)

    def _format_list_with_collapsing(self, class_name, items, indent=0):
        """Format a list with collapsing logic for identical consecutive items"""
        if not items:
            return f"{class_name}()"

        indent_str = "  " * indent
        next_indent_str = "  " * (indent + 1)

        # Group consecutive identical items
        grouped_items = []
        current_group = [items[0]]
        current_comparison_value = _get_comparison_value(items[0])

        for i in range(1, len(items)):
            item_comparison_value = _get_comparison_value(items[i])
            if _items_are_equivalent(current_comparison_value, item_comparison_value):
                current_group.append(items[i])
            else:
                grouped_items.append((current_group, current_comparison_value))
                current_group = [items[i]]
                current_comparison_value = item_comparison_value

        # Add the last group
        grouped_items.append((current_group, current_comparison_value))

        # Format grouped items
        item_lines = []
        current_index = 0

        for group, comparison_value in grouped_items:
            group_size = len(group)
            if group_size == 1:
                # Single item
                item_str = str(group[0])
                if "\n" in item_str:
                    # Multi-line item - indent properly
                    lines = item_str.split("\n")
                    first_line = lines[0]
                    if len(lines) > 1:
                        indented_lines = [
                            next_indent_str + line if line.strip() else line
                            for line in lines[1:]
                        ]
                        formatted_item = first_line + "\n" + "\n".join(indented_lines)
                    else:
                        formatted_item = first_line
                    item_lines.append(
                        f"{next_indent_str}({current_index}): {formatted_item}"
                    )
                else:
                    # Single line item
                    item_lines.append(f"{next_indent_str}({current_index}): {item_str}")
            else:
                # Multiple identical items - use collapsed format
                start_index = current_index
                end_index = current_index + group_size - 1

                # Use the first item as representative
                representative_item = group[0]
                item_str = str(representative_item)

                if "\n" in item_str:
                    # Multi-line collapsed item
                    lines = item_str.split("\n")
                    first_line = lines[0]
                    if len(lines) > 1:
                        indented_lines = [
                            next_indent_str + line if line.strip() else line
                            for line in lines[1:]
                        ]
                        formatted_item = first_line + "\n" + "\n".join(indented_lines)
                    else:
                        formatted_item = first_line

                    if start_index == end_index:
                        item_lines.append(
                            f"{next_indent_str}({start_index}): {formatted_item}"
                        )
                    else:
                        item_lines.append(
                            f"{next_indent_str}({start_index}-{end_index}): {group_size} x {formatted_item}"
                        )
                else:
                    # Single line collapsed item
                    if start_index == end_index:
                        item_lines.append(
                            f"{next_indent_str}({start_index}): {item_str}"
                        )
                    else:
                        item_lines.append(
                            f"{next_indent_str}({start_index}-{end_index}): {group_size} x {item_str}"
                        )

            current_index += group_size

        item_text = "\n".join(item_lines)
        return f"{class_name}(\n{item_text}\n{indent_str})"


def _get_comparison_value(item):
    """Get comparison value for an item to determine if items are equivalent"""
    if isinstance(item, MyConf):
        # For list-like MyConf objects, compare both the list contents AND the MyConf properties
        if isinstance(item, list):
            hintconf_props = _get_hintconf_properties_for_comparison(item)
            list_contents = []
            for list_item in item:
                list_contents.append(_get_comparison_value(list_item))
            return {
                "__hintconf_properties__": hintconf_props,
                "__list_contents__": list_contents,
            }
        else:
            return _get_hintconf_properties_for_comparison(item)
    else:
        # For non-MyConf items, use string representation
        return str(item)


def _get_hintconf_properties_for_comparison(obj):
    """Get all relevant MyConf properties for comparison, including defaults"""
    if not hasattr(obj, "_hintconf_properties"):
        return {}

    comparison_dict = {}

    for k in ordered_property_names(obj.__class__):
        info = obj._hintconf_properties[k]

        # Get the actual value for comparison
        if hasattr(obj, k):
            value = getattr(obj, k)
        elif hasattr(info, "fn") and info.fn is not None:
            # For function-based properties, check if it's lazy (on_use=True)
            if hasattr(info, "on_use") and info.on_use:
                # Lazy property - don't call function, skip from comparison
                continue
            else:
                # For regular function-based properties, call the function to get the value
                value = info.fn(obj)
        elif hasattr(info, "value") and info.value is not None:
            # Use default value
            value = info.value
        else:
            continue

        # Process value for comparison
        if isinstance(value, MyConf):
            comparison_dict[k] = _get_hintconf_properties_for_comparison(value)
        elif isinstance(value, list):
            # Recursively process lists
            processed_list = []
            for item in value:
                if isinstance(item, MyConf):
                    processed_list.append(_get_hintconf_properties_for_comparison(item))
                else:
                    processed_list.append(item)
            comparison_dict[k] = processed_list
        elif isinstance(value, dict):
            # Recursively process dicts
            processed_dict = {}
            for dict_k, dict_v in value.items():
                if isinstance(dict_v, MyConf):
                    processed_dict[dict_k] = _get_hintconf_properties_for_comparison(
                        dict_v
                    )
                else:
                    processed_dict[dict_k] = dict_v
            comparison_dict[k] = processed_dict
        else:
            comparison_dict[k] = value

    return comparison_dict


def _items_are_equivalent(value1, value2):
    """Check if two comparison values are equivalent"""
    return value1 == value2


def _find_target_class(class_name):
    """Find target class by name"""
    import sys
    import importlib

    # Handle dotted module classes
    if "." in class_name:
        module_path, class_name_only = class_name.rsplit(".", 1)
        try:
            module = importlib.import_module(module_path)
            if hasattr(module, class_name_only):
                target_cls = getattr(module, class_name_only)
                return target_cls
        except ImportError:
            pass

    # Search in loaded modules
    found_classes = set()

    for module in sys.modules.values():
        if module is None:
            continue
        try:
            if hasattr(module, class_name):
                target_cls = getattr(module, class_name)
                try:
                    if issubclass(target_cls, MyConf):
                        return target_cls
                    else:
                        found_classes.add(
                            f"{target_cls.__module__}.{target_cls.__name__}"
                        )
                except (TypeError, RuntimeError):
                    # Skip problematic classes
                    continue
        except (AttributeError, RuntimeError):
            # Skip problematic modules
            continue

    return None


def _raise_class_not_found_error(class_name):
    """Raise error when class is not found"""
    error_msg = f"Could not find MyConf subclass '{class_name}' to instantiate."
    error_msg += " Make sure the class is imported and inherits from MyConf."
    raise ValueError(error_msg)


def _create_from_config(target_cls, config):
    """Create instance with list-to-dict transformation for complex objects"""
    if not hasattr(target_cls, "_hintconf_properties"):
        return target_cls(**config)

    transformed_config = {}

    for prop_name, prop_info in target_cls._hintconf_properties.items():
        if prop_name in config:
            value = config[prop_name]

            if isinstance(value, list) and hasattr(prop_info, "annotation"):
                annotation = prop_info.annotation
                if hasattr(annotation, "__origin__") or (
                    hasattr(annotation, "__class__") and _is_hintconf_subclass(annotation)
                ):
                    transformed_config[prop_name] = _transform_list_to_dict(
                        value, annotation, target_cls
                    )
                else:
                    transformed_config[prop_name] = value
            else:
                transformed_config[prop_name] = value
        elif hasattr(prop_info, "value") and prop_info.value is not None:
            transformed_config[prop_name] = prop_info.value

    return target_cls(**transformed_config)


def _is_hintconf_subclass(annotation):
    """Check if annotation is a MyConf subclass"""
    try:
        return issubclass(annotation, MyConf)
    except (TypeError, ImportError):
        return False


def _transform_list_to_dict(value_list, annotation, target_cls):
    """Transform list to dict based on annotation"""
    if hasattr(annotation, "__origin__") and annotation.__origin__ is list:
        list_item_type = annotation.__args__[0]
        if isinstance(list_item_type, type) and issubclass(list_item_type, MyConf):
            return [list_item_type.from_config(item) for item in value_list]

    if hasattr(annotation, "__origin__") and annotation.__origin__ is dict:
        dict_value_type = annotation.__args__[1]
        if isinstance(dict_value_type, type) and issubclass(dict_value_type, MyConf):
            return {k: dict_value_type.from_config(v) for k, v in value_list.items()}

    if hasattr(annotation, "_hintconf_properties"):
        param_names = list(annotation._hintconf_properties.keys())
        return {
            param_names[i]: value_list[i]
            for i in range(min(len(value_list), len(param_names)))
        }

    return value_list
