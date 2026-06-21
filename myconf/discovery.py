"""Import a package's submodules so subclasses become discoverable.

Lets parse() resolve names defined in separate modules without any manual
registry or hardcoding: keep each class in its own module, then discover()
the package once."""

import importlib
import pkgutil


def discover(package):
    """Recursively import every submodule of package.

    package may be a module/package object or a dotted name string. Returns
    the list of imported modules."""
    if isinstance(package, str):
        package = importlib.import_module(package)

    path = getattr(package, "__path__", None)
    if path is None:
        return [package]

    modules = [package]
    for info in pkgutil.walk_packages(path, package.__name__ + "."):
        modules.append(importlib.import_module(info.name))
    return modules
