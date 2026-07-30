"""
Tests for IDE type hint support in MyConf.
Ensures that IDEs can properly infer types for MyConf properties.
"""

from hintconf import MyConf, F


class SimpleClass(MyConf):
    """Simple class for IDE type hint testing"""

    name: str = "default"
    value: int = 42
    enabled: bool = True


class FunctionClass(MyConf):
    """Class with F() properties for IDE testing"""

    base: str = "test"
    computed: str = F(lambda self: f"computed_{self.base}")


def test_class_annotations():
    """Test that class annotations are preserved"""
    assert SimpleClass.__annotations__["name"] == str
    assert SimpleClass.__annotations__["value"] == int
    assert SimpleClass.__annotations__["enabled"] == bool


def test_runtime_type_checking():
    """Test that runtime type conversion still works"""
    instance = SimpleClass(name="test", value="123", enabled="true")

    assert instance.name == "test"
    assert instance.value == 123
    assert instance.enabled is True
    assert isinstance(instance.value, int)
    assert isinstance(instance.enabled, bool)
