import ast

import pytest

import test.conftest as conf
from hintconf.stubs import generate_stub, stub_for_class


@pytest.mark.parametrize(
    "cls,expected",
    [
        (
            conf.A,
            "def __init__(self, value: Union[int, str] = ..., name: str = ...) -> None:",
        ),
        (
            conf.SimpleClass,
            "def __init__(self, name: str = ..., value: Union[int, str] = ..., enabled: Union[bool, str] = ...) -> None:",
        ),
        (
            conf.ComplexClass,
            "def __init__(self, path: Union[Path, str] = ..., nested: Union[NestedClass, str, dict, list, tuple] = ...) -> None:",
        ),
        (
            conf.ChildClass,
            "def __init__(self, child_field: str = ..., shared_field: str = ..., base_field: str = ...) -> None:",
        ),
    ],
)
def test_init_signature(cls, expected):
    assert expected in stub_for_class(cls)


def test_scalar_param_widened_to_accept_string():
    block = stub_for_class(conf.A)
    assert "value: Union[int, str]" in block


def test_init_has_generated_docstring_in_stub():
    block = stub_for_class(conf.A)
    assert '"""Construct a A.' in block
    assert "Args:" in block


def test_attribute_annotations_enrich_stub():
    block = stub_for_class(conf.SimpleClass)
    assert "    name: str" in block
    assert "    value: int" in block


def test_generate_stub_is_valid_python():
    stub = generate_stub(conf)
    ast.parse(stub)


def test_generate_stub_emits_needed_imports():
    stub = generate_stub(conf)
    assert "from pathlib import Path" in stub
    assert "from typing import Union" in stub


def test_generate_stub_covers_every_hintconf_class():
    stub = generate_stub(conf)
    defined = {
        name
        for name, obj in vars(conf).items()
        if isinstance(obj, type)
        and hasattr(obj, "_hintconf_properties")
        and obj.__module__ == conf.__name__
    }
    for name in defined:
        assert f"class {name}(" in stub


def test_hintconf_typed_param_accepts_name_string():
    block = stub_for_class(conf.ComplexClass)
    assert "Union[NestedClass, str, dict, list, tuple]" in block


def test_methods_appear_in_stub_with_coercible_param_types():
    from hintconf import MyConf

    class Model(MyConf):
        depth: int = 0

    class Runner(MyConf):
        def fit(self, model: Model, epochs: int) -> str:
            return ""

    block = stub_for_class(Runner)
    assert "def fit(self, model: Union[Model, str, dict, list, tuple], epochs: Union[int, str]) -> str: ..." in block


def test_stub_declares_real_bases_for_inherited_members():
    block = stub_for_class(conf.ChildClass)
    assert block.startswith("class ChildClass(BaseClass):")


def test_pep604_union_field_renders_as_union_not_uniontype():
    from hintconf import MyConf

    class C(MyConf):
        maybe: int | None = None

    block = stub_for_class(C)
    assert "Union[int, None]" in block
    assert "UnionType" not in block


def test_literal_and_annotated_fields_render_valid_stub():
    from typing import Annotated, Literal

    from hintconf import MyConf

    class C(MyConf):
        mode: Literal["a", "b"] = "a"
        tagged: Annotated[int, "m"] = 0

    block = stub_for_class(C)
    ast.parse(block)
    assert "Literal['a', 'b']" in block
    assert "tagged: int" in block
