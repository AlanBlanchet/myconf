from pathlib import Path


def test_config_creation(sample_config):
    from test.conftest import ComplexClass

    instance = ComplexClass.from_config(sample_config)
    assert instance.path == Path("sample.txt")
    assert instance.nested.x == 42
    assert instance.nested.y == "test"


def test_basic_instantiation():
    from test.conftest import ComplexClass, NestedClass

    instance = ComplexClass(path="test.txt", nested=NestedClass(x=100, y="nested"))
    assert instance.path == Path("test.txt")
    assert instance.nested.x == 100


def test_nested_config_loading():
    from test.conftest import ComplexClass

    config = {"path": "/tmp/test.txt", "nested": {"x": 999, "y": "loaded_value"}}
    instance = ComplexClass.from_config(config)
    assert instance.path == Path("/tmp/test.txt")
    assert instance.nested.x == 999
    assert instance.nested.y == "loaded_value"


def test_config_serializes_nested_hintconf_and_paths():
    from hintconf import MyConf

    class Leaf(MyConf):
        path: Path = Path("/x")
        n: int = 1

    class Tree(MyConf):
        leaves: list[Leaf]
        tags: dict[str, Leaf]

    tree = Tree(leaves=[Leaf(path="/a", n=2)], tags={"k": Leaf(path="/b", n=3)})
    assert tree.config() == {
        "leaves": [{"path": "/a", "n": 2}],
        "tags": {"k": {"path": "/b", "n": 3}},
    }


def test_save_load_round_trip(tmp_path):
    from test.conftest import ComplexClass, NestedClass

    original = ComplexClass(path="round.txt", nested=NestedClass(x=7, y="hi"))
    target = tmp_path / "cfg.json"
    original.save(target)

    loaded = ComplexClass.load(target)
    assert loaded.path == Path("round.txt")
    assert loaded.nested.x == 7
    assert loaded.nested.y == "hi"
