import pytest

pytest.importorskip("pydantic")

from hintconf import MyConf


class Inner(MyConf):
    x: int = 1
    y: str = "a"


class Outer(MyConf):
    inner: Inner
    n: int = 5


def test_used_as_field_in_pydantic_model():
    from pydantic import BaseModel

    class Request(BaseModel):
        cfg: Outer

    req = Request(cfg={"inner": {"x": 2, "y": "b"}, "n": 9})
    assert isinstance(req.cfg, Outer)
    assert isinstance(req.cfg.inner, Inner)
    assert req.cfg.inner.x == 2
    assert req.cfg.n == 9


def test_type_adapter_validate_keeps_hintconf_coercion():
    from pydantic import TypeAdapter

    ta = TypeAdapter(Inner)
    inst = ta.validate_python({"x": "3", "y": "z"})
    assert isinstance(inst, Inner)
    assert inst.x == 3 and isinstance(inst.x, int)


def test_existing_instance_passes_through():
    from pydantic import TypeAdapter

    ta = TypeAdapter(Inner)
    inst = Inner(x=7)
    assert ta.validate_python(inst) is inst


def test_serialization_uses_config():
    from pydantic import TypeAdapter

    ta = TypeAdapter(Outer)
    inst = Outer(inner=Inner(x=4, y="q"), n=1)
    assert ta.dump_python(inst) == {"inner": {"x": 4, "y": "q"}, "n": 1}


def test_json_round_trip():
    from pydantic import TypeAdapter

    ta = TypeAdapter(Outer)
    inst = ta.validate_json('{"inner": {"x": 4, "y": "q"}, "n": 1}')
    assert inst.inner.x == 4
    assert ta.dump_json(inst) == b'{"inner":{"x":4,"y":"q"},"n":1}'


def test_json_schema_does_not_crash():
    from pydantic import TypeAdapter

    schema = TypeAdapter(Inner).json_schema()
    assert schema["type"] == "object"
