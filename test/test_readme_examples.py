"""Executable checks for the README examples so the docs cannot rot."""

from pathlib import Path

from hintconf import F, MyConf


def test_field_coercion_example():
    class Server(MyConf):
        host: str
        port: int = 8080
        root: Path = Path(".")
        debug: bool = False

    s = Server(host="api", port="9000", debug="yes")
    assert s.port == 9000
    assert s.debug is True
    assert isinstance(Server(host="x", root="/srv").root, Path)


def test_recursive_nested_coercion_example():
    class Layer(MyConf):
        units: int = 64

    class Net(MyConf):
        layers: list[Layer]

    net = Net(layers=[{"units": 32}, {"units": "16"}])
    assert isinstance(net.layers[1], Layer)
    assert net.layers[1].units == 16


def test_computed_field_example():
    class Box(MyConf):
        w: int = 2
        h: int = 3
        area: int = F(lambda self: self.w * self.h)

    assert Box(w=4).area == 12


def test_domain_layer_recipe_example():
    class Model(MyConf):
        depth: int = 0

    class Classification(MyConf):
        @property
        def classes(self):
            return ["a", "b"]

    class ResNet18(Model):
        depth: int = 18

    class Dataset(MyConf):
        path: str = ""

    class Cifar10(Dataset, Classification):
        path: str = "uoft-cs/cifar10"

    # polymorphic construction by name, zero registry
    assert isinstance(Model.parse("ResNet18"), ResNet18)
    # capability via plain inheritance
    assert Cifar10().classes == ["a", "b"]
