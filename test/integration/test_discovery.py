import sys

from hintconf import MyConf, discover


def _write_pkg(tmp_path, name):
    pkg = tmp_path / name
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "base.py").write_text(
        "from hintconf import MyConf\n\n\nclass Animal(MyConf):\n    legs: int = 4\n"
    )
    (pkg / "cat.py").write_text(
        f"from {name}.base import Animal\n\n\nclass Cat(Animal):\n    sound: str = 'meow'\n"
    )
    (pkg / "dog.py").write_text(
        f"from {name}.base import Animal\n\n\nclass Dog(Animal):\n    sound: str = 'woof'\n"
    )


def test_discover_makes_separated_modules_resolvable(tmp_path, monkeypatch):
    name = "zoo_pkg"
    _write_pkg(tmp_path, name)
    monkeypatch.syspath_prepend(str(tmp_path))
    added = [m for m in list(sys.modules) if m == name or m.startswith(name + ".")]
    for m in added:
        del sys.modules[m]

    try:
        base = __import__(f"{name}.base", fromlist=["Animal"])
        Animal = base.Animal

        assert Animal._resolve("Cat") is None

        discover(name)

        cat = Animal.parse("Cat")
        assert type(cat).__name__ == "Cat"
        assert cat.sound == "meow"
        assert isinstance(cat, MyConf)
    finally:
        for m in [m for m in list(sys.modules) if m == name or m.startswith(name + ".")]:
            del sys.modules[m]
