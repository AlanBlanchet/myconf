"""Generate enriched .pyi stubs so IDEs see the generated __init__, the
coercible argument types (e.g. a model field accepts the model's *name*),
and every method/property an instance carries through inheritance."""

import importlib
import importlib.util
import inspect
import sys
from pathlib import Path
from typing import Any, Literal, get_args, get_origin

from .init_generation import _handwritten_init
from .utils import UNION_ORIGINS, is_hintconf_class, ordered_property_names


def _public_module(cls):
    best = cls.__module__
    while "." in best:
        parent = best.rsplit(".", 1)[0]
        try:
            module = importlib.import_module(parent)
        except Exception:
            break
        if getattr(module, cls.__name__, None) is cls:
            best = parent
        else:
            break
    return best


def _init_params(cls):
    props = getattr(cls, "_hintconf_properties", {})
    names = [
        k
        for k in ordered_property_names(cls)
        if not k.startswith("_")
        and k not in ("args", "kwargs")
        and getattr(props[k], "set_in_init", True)
    ]
    return [(k, getattr(props[k], "annotation", None)) for k in names]


def _ref(cls, module, imports):
    home = _public_module(cls)
    if home not in (module, "builtins"):
        imports.add((home, cls.__name__))
    return cls.__name__


def _render(annot, module, imports):
    if annot is None or annot is Any:
        imports.add(("typing", "Any"))
        return "Any"
    if isinstance(annot, str):
        return annot
    if annot is type(None):
        return "None"
    if hasattr(annot, "__metadata__"):
        return _render(annot.__origin__, module, imports)

    origin = get_origin(annot)
    if origin is not None:
        if origin is Literal:
            imports.add(("typing", "Literal"))
            return f"Literal[{', '.join(repr(a) for a in get_args(annot))}]"
        args = [_render(a, module, imports) for a in get_args(annot)]
        if origin in UNION_ORIGINS:
            imports.add(("typing", "Union"))
            return f"Union[{', '.join(args)}]"
        name = getattr(origin, "__name__", None) or str(annot)
        return f"{name}[{', '.join(args)}]" if args else name

    if isinstance(annot, type):
        return _ref(annot, module, imports)

    return "Any"


_SCALAR_FROM_STR = (int, float, bool, complex, bytes)


def _is_pathlike(annot):
    try:
        from pathlib import PurePath

        return issubclass(annot, PurePath)
    except TypeError:
        return False


def _render_param(annot, module, imports):
    """Widen a parameter to everything coercion accepts, so editors offer it:
    a MyConf type also accepts a name/dict/list/tuple; a scalar also accepts a
    string. Uncoercible values still raise a clear error at runtime."""
    if hasattr(annot, "__metadata__"):
        annot = annot.__origin__
    if isinstance(annot, type):
        if is_hintconf_class(annot):
            imports.add(("typing", "Union"))
            return f"Union[{_ref(annot, module, imports)}, str, dict, list, tuple]"
        if (annot in _SCALAR_FROM_STR or _is_pathlike(annot)) and annot is not str:
            imports.add(("typing", "Union"))
            return f"Union[{_render(annot, module, imports)}, str]"
    return _render(annot, module, imports)


def _render_bases(cls, module, imports):
    return [_ref(b, module, imports) for b in cls.__bases__ if b is not object]


def _doc_block(doc, indent):
    lines = doc.split("\n")
    if len(lines) == 1:
        return [f'{indent}"""{doc}"""']
    out = [f'{indent}"""{lines[0]}']
    out += [f"{indent}{line}" if line else "" for line in lines[1:]]
    out.append(f'{indent}"""')
    return out


def _annots(func):
    try:
        return inspect.get_annotations(func, eval_str=True)
    except Exception:
        return dict(getattr(func, "__annotations__", {}))


def _render_signature(func, module, imports):
    """The rendered parameter list of func, and its return annotation"""
    sig = inspect.signature(func)
    hints = _annots(func)
    parts, saw_var_pos, star_done = [], False, False

    for pname, p in sig.parameters.items():
        ann = hints.get(pname)
        if p.kind is inspect.Parameter.VAR_POSITIONAL:
            saw_var_pos = True
            parts.append(f"*{pname}" + (f": {_render_param(ann, module, imports)}" if ann is not None else ""))
            continue
        if p.kind is inspect.Parameter.VAR_KEYWORD:
            parts.append(f"**{pname}" + (f": {_render_param(ann, module, imports)}" if ann is not None else ""))
            continue
        if p.kind is inspect.Parameter.KEYWORD_ONLY and not saw_var_pos and not star_done:
            parts.append("*")
            star_done = True
        part = pname
        if ann is not None:
            part += f": {_render_param(ann, module, imports)}"
        if p.default is not inspect.Parameter.empty:
            part += " = ..."
        parts.append(part)

    return ", ".join(parts), hints.get("return")


def _render_method(name, func, decorator, module, imports):
    params, ret = _render_signature(func, module, imports)
    ret_s = f" -> {_render(ret, module, imports)}" if ret is not None else ""
    lines = [f"    {decorator}"] if decorator else []
    lines.append(f"    def {name}({params}){ret_s}: ...")
    return lines


def _own_members(cls):
    members = []
    for name, attr in cls.__dict__.items():
        if name.startswith("__"):
            continue
        if isinstance(attr, staticmethod):
            members.append(("method", name, attr.__func__, "@staticmethod"))
        elif isinstance(attr, classmethod):
            members.append(("method", name, attr.__func__, "@classmethod"))
        elif isinstance(attr, property):
            if attr.fget is not None:
                members.append(("property", name, attr.fget, "@property"))
        elif inspect.isfunction(attr):
            members.append(("method", name, attr, None))
    return members


def stub_for_class(cls, module=None, imports=None):
    module = module if module is not None else cls.__module__
    imports = imports if imports is not None else set()

    params = _init_params(cls)
    bases = _render_bases(cls, module, imports)
    header = f"class {cls.__name__}({', '.join(bases)}):" if bases else f"class {cls.__name__}:"

    body = [f"    {name}: {_render(annot, module, imports)}" for name, annot in params]

    handwritten = _handwritten_init(cls)
    if handwritten is not None:
        sig, _ = _render_signature(handwritten, module, imports)
        doc = handwritten.__doc__
    else:
        sig = ", ".join(
            f"{name}: {_render_param(annot, module, imports)} = ..."
            for name, annot in params
        )
        sig = f"self, {sig}" if sig else "self"
        doc = inspect.getdoc(cls.__init__)
    if doc:
        body.append(f"    def __init__({sig}) -> None:")
        body.extend(_doc_block(inspect.cleandoc(doc), "        "))
    else:
        body.append(f"    def __init__({sig}) -> None: ...")
    body.append("    @classmethod")
    body.append(f"    def parse(cls, value) -> {cls.__name__}: ...")

    for kind, name, func, decorator in _own_members(cls):
        body.extend(_render_method(name, func, decorator, module, imports))

    return "\n".join([header] + body)


def _render_imports(imports):
    by_module = {}
    for mod, name in imports:
        by_module.setdefault(mod, set()).add(name)
    return [
        f"from {mod} import {', '.join(sorted(names))}"
        for mod, names in sorted(by_module.items())
    ]


def generate_stub(module):
    classes = [
        obj
        for obj in vars(module).values()
        if isinstance(obj, type)
        and is_hintconf_class(obj)
        and obj.__module__ == module.__name__
    ]

    imports = set()
    bodies = [stub_for_class(cls, module.__name__, imports) for cls in classes]
    header = _render_imports(imports)
    parts = []
    if header:
        parts.append("\n".join(header))
    parts.extend(bodies)
    return "\n\n".join(parts) + "\n"


def _import_path(path):
    path = Path(path)
    name = path.stem
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def write_stub(path):
    path = Path(path)
    module = _import_path(path)
    out = path.with_suffix(".pyi")
    out.write_text(generate_stub(module))
    return out


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    for arg in argv:
        out = write_stub(arg)
        print(out)


if __name__ == "__main__":
    main()
