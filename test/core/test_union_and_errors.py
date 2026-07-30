from typing import Optional, Union

import pytest

from hintconf import MyConf


class Cfg(MyConf):
    x: Union[int, str] = 0
    maybe: Optional[int] = None


def test_union_leaves_existing_member_untouched():
    assert Cfg(x="5").x == "5"
    assert isinstance(Cfg(x="5").x, str)
    assert Cfg(x=5).x == 5
    assert isinstance(Cfg(x=5).x, int)


def test_union_coerces_when_value_is_not_a_member():
    assert Cfg(x=5.0).x == 5


def test_optional_allows_none_and_coerces_otherwise():
    assert Cfg(maybe=None).maybe is None
    assert Cfg(maybe="7").maybe == 7


def test_meaningful_error_on_uncoercible_field():
    class N(MyConf):
        n: int = 0

    with pytest.raises((ValueError, TypeError)):
        N(n="not-a-number")


def test_meaningful_error_on_uncoercible_method_arg():
    class R(MyConf):
        def run(self, n: int):
            return n

    with pytest.raises((ValueError, TypeError)):
        R().run("not-a-number")


def test_method_union_arg_left_untouched_when_member():
    class R(MyConf):
        def run(self, v: Union[int, str]):
            return v

    assert R().run("hi") == "hi"
    assert R().run(3) == 3


def test_list_and_dict_combinations_coerce_elements():
    class R(MyConf):
        def run(self, items: list[int], table: dict[str, int]):
            return items, table

    items, table = R().run(["1", "2"], {"a": "3"})
    assert items == [1, 2]
    assert table == {"a": 3}


def test_optional_list_of_hintconf_combination():
    class Leaf(MyConf):
        v: int = 0

    class R(MyConf):
        def run(self, leaves: Optional[list[Leaf]]):
            return leaves

    out = R().run([{"v": "1"}, {"v": 2}])
    assert all(isinstance(x, Leaf) for x in out)
    assert [x.v for x in out] == [1, 2]
    assert R().run(None) is None


def test_pep604_union_member_untouched_and_coerces():
    class C(MyConf):
        x: int | str = 0
        maybe: int | None = None

    assert C(x="5").x == "5"
    assert isinstance(C(x="5").x, str)
    assert C(x=5.0).x == 5
    assert C(maybe=None).maybe is None
    assert C(maybe="7").maybe == 7


def test_pep604_union_method_arg():
    class R(MyConf):
        def run(self, v: int | None):
            return v

    assert R().run(None) is None
    assert R().run("9") == 9
    assert R().run(4) == 4


def test_literal_accepts_member_and_rejects_other():
    from typing import Literal

    class C(MyConf):
        mode: Literal["a", "b"] = "a"

    assert C(mode="b").mode == "b"
    assert C().mode == "a"
    with pytest.raises((ValueError, TypeError)):
        C(mode="c")


def test_annotated_coerces_to_underlying_type():
    from typing import Annotated

    class C(MyConf):
        tagged: Annotated[int, "meta"] = 0

    assert C(tagged="5").tagged == 5
    assert isinstance(C(tagged="5").tagged, int)


def test_literal_inside_optional_union():
    from typing import Literal

    class C(MyConf):
        lit: Literal[1, 2] | None = None

    assert C(lit=None).lit is None
    assert C(lit=2).lit == 2
    with pytest.raises((ValueError, TypeError)):
        C(lit=9)
