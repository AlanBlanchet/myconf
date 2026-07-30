from hintconf import F, MyConf
from hintconf.core import Info


def test_computed_field_excluded_from_init_still_works():
    class C(MyConf):
        x: int = 1
        derived: int = F(lambda self: self.x + 10, set_in_init=False)

    c = C(x=5)
    assert c.x == 5
    assert c.derived == 15


def test_managed_field_excluded_from_positional_binding():
    class C(MyConf):
        slot: int = F(set_in_init=False)
        x: int = 1

    c = C(7)
    assert c.x == 7


def test_managed_field_leaves_no_info_class_attr():
    class C(MyConf):
        x: int = 1
        slot: int = F(set_in_init=False)

    assert not isinstance(C.__dict__.get("slot"), Info)


def test_set_in_init_false_field_not_settable_by_kwarg():
    class C(MyConf):
        x: int = 1
        derived: int = F(lambda self: self.x + 10, set_in_init=False)

    c = C(x=2, derived=999)
    assert c.derived == 12


def test_set_in_init_false_with_value_becomes_class_default():
    class C(MyConf):
        x: int = 1
        kind: str = F("base", set_in_init=False)

    assert C(x=9).kind == "base"
    assert not isinstance(C.__dict__.get("kind"), Info)


def test_set_in_init_false_excluded_from_stub():
    from hintconf import stub_for_class

    class C(MyConf):
        x: int = 1
        slot: int = F(set_in_init=False)

    block = stub_for_class(C)
    assert "x: Union[int, str] = ..." in block
    assert "slot" not in block.split("def __init__")[1]
