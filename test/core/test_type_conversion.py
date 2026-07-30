import pytest

from hintconf import MyConf


class Generics(MyConf):
    ints: list[int]
    mapping: dict[str, int]


@pytest.mark.parametrize(
    "raw,expected",
    [
        (["1", "2", "3"], [1, 2, 3]),
        ([1, 2], [1, 2]),
    ],
)
def test_list_item_conversion(raw, expected):
    assert Generics(ints=raw, mapping={}).ints == expected


def test_dict_converts_every_entry():
    inst = Generics(ints=[], mapping={"a": "1", "b": "2", "c": "3"})
    assert inst.mapping == {"a": 1, "b": 2, "c": 3}


def test_dict_converts_keys():
    inst = Generics(ints=[], mapping={1: "5", 2: "6"})
    assert inst.mapping == {"1": 5, "2": 6}
