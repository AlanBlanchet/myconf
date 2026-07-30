import pytest

from hintconf import F, MyConf


class Root(MyConf):
    n: int = 6


@pytest.mark.parametrize(
    "override, expected",
    [(3, 3), ("7", 7), (True, 1)],
)
def test_unannotated_subclass_attribute_overrides_inherited_default(override, expected):
    Variant = type("Variant", (Root,), {"n": override})
    assert Variant().n == expected
    assert Root().n == 6


def test_unannotated_override_survives_another_level():
    class Mid(Root):
        n = 3

    class Leaf(Mid):
        pass

    assert (Mid().n, Leaf().n) == (3, 3)


def test_unannotated_override_keeps_f_semantics():
    class Lazy(MyConf):
        label: str = F(lambda self: "computed")

    class Fixed(Lazy):
        label = "literal"

    assert (Lazy().label, Fixed().label) == ("computed", "literal")


def test_annotationless_leaf_collects_fields_of_its_whole_mro():
    class Trainable(MyConf):
        run_device: str = "cpu"

    class Net(MyConf):
        n_layer: int = 4

    class Anchored(Net):
        anchor: int = 1

    class Supervised(Net, Trainable):
        pass

    class Student(Anchored, Supervised):
        n_layer = 1

    s = Student(anchor=2)
    assert (s.run_device, s.anchor, s.n_layer) == ("cpu", 2, 1)
    assert set(Student._hintconf_properties) >= {"run_device", "anchor", "n_layer"}


def test_annotationless_leaf_does_not_share_parent_property_dict():
    class Base(MyConf):
        a: int = 1

    class Leaf(Base):
        pass

    assert Leaf._hintconf_properties is not Base._hintconf_properties
