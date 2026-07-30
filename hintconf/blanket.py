"""Blanket implementations: methods a class gets from the bounds it satisfies.

Rust writes `impl<T: Detection + Realtime> RealtimeDetection for T` once and
every type satisfying both bounds gains the methods, including types defined
later. Python's MRO carries exactly the same information and then discards it,
so the combination is hand-written once per class — or, far more often, never
exists at all.

A blanket declares a capability against its bounds; every class satisfying them
receives it, whether it was defined before or after the declaration. A class
missing a bound is refused by name, so an unmet requirement never reads like a
typo.

Type-level visibility (`hasattr(DETR, "detect_realtime")`) is a statement about
the type, so a plain impl is installed on the class itself. hintconf cannot reach
for a metaclass hook to do it: MyConf must stay combinable with foreign
metaclasses (torch.Tensor, ABC), and adding one of its own makes every such
combination a metaclass conflict. Parameterized impls cannot be enumerated, so
those resolve at attribute access instead."""

import re
from functools import partial

from .methods import coerce_signature
from .type_conversion import _format, _name
from .utils import subclasses

_PLACEHOLDER = re.compile(r"\{(\w+)\}")


class Blanket:
    """One declared implementation, and the registry of all of them"""

    _declared = []

    def __init__(self, template, bounds, params, fn):
        self.template = template
        self.bounds = bounds
        self.params = params
        self.fn = coerce_signature(fn)
        self.fn.__blanket__ = self
        self.pattern = _pattern(template) if params else None

    @classmethod
    def provide(cls, template, *bounds, **params):
        """Declare fn as the impl of template for every class meeting bounds.

        template may carry {placeholders}; each is a keyword naming the type
        its value parses to, so one declaration yields a method per parameter
        combination without enumerating any of them."""

        def declare(fn):
            blanket = cls(template, bounds, params, fn)
            cls._declared.append(blanket)
            for klass in subclasses(bounds[0] if bounds else _root()):
                blanket.install(klass)
            return fn

        return declare

    @classmethod
    def install_all(cls, klass):
        """Give a freshly created class every impl its bounds already earn it"""
        for blanket in cls._declared:
            blanket.install(klass)

    @classmethod
    def resolve(cls, owner, instance, name):
        """The impl of name for owner, bound to instance.

        None when no blanket claims the name at all — a plain missing
        attribute. AttributeError naming the bounds when one claims it and
        owner does not satisfy them."""
        refusal = None
        for blanket in cls._declared:
            captured = blanket.match(name)
            if captured is None:
                continue
            missing = blanket.unmet(owner)
            if not missing:
                return blanket.bind(instance, captured, name)
            refusal = refusal or (
                f"{owner.__name__} has no {name!r}: {blanket.template!r} is "
                f"provided for {', '.join(_name(b) for b in blanket.bounds)}, "
                f"and {owner.__name__} is not {', '.join(_name(b) for b in missing)}"
            )
        if refusal:
            raise AttributeError(refusal)
        return None

    def install(self, klass):
        """Set the impl on klass, unless parameterized, out of bounds, or the
        class already answers the name with something of its own"""
        current = getattr(klass, self.template, None)
        if self.params or self.unmet(klass) or current is self.fn:
            return
        if current is None or hasattr(current, "__blanket__"):
            setattr(klass, self.template, self.fn)

    def unmet(self, klass):
        return [bound for bound in self.bounds if not issubclass(klass, bound)]

    def match(self, name):
        """The {placeholder} values name carries, or None if it is not this impl"""
        if self.pattern is None:
            return {} if name == self.template else None
        found = self.pattern.fullmatch(name)
        return found.groupdict() if found else None

    def bind(self, instance, captured, name):
        """Bind the impl to instance, each captured parameter parsed to its type"""
        values = {}
        for key, text in captured.items():
            try:
                values[key] = _format(text, self.params[key])
            except (ValueError, TypeError) as e:
                raise TypeError(
                    f"{name!r}: {key}={text!r} is not a valid "
                    f"{_name(self.params[key])}: {e}"
                ) from e
        return partial(self.fn, instance, **values)


def _pattern(template):
    parts, last = [], 0
    for found in _PLACEHOLDER.finditer(template):
        parts += [re.escape(template[last : found.start()]), f"(?P<{found[1]}>.+?)"]
        last = found.end()
    parts.append(re.escape(template[last:]))
    return re.compile("".join(parts))


def _root():
    from .base import MyConf

    return MyConf
