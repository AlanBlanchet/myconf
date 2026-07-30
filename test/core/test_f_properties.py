from hintconf import MyConf, F


def test_f_property_computation(function_instance):
    assert function_instance.computed == "computed_example"


def test_f_property_lazy(function_instance):
    assert function_instance.lazy_prop == "lazy_example"


def test_f_property_creation_with_base():
    from test.conftest import FunctionClass

    instance1 = FunctionClass(base="first")
    instance2 = FunctionClass(base="second")
    assert instance1.computed == "computed_first"
    assert instance2.computed == "computed_second"


def test_f_property_on_use():
    class LazyClass(MyConf):
        base: str = "test"
        call_count: int = 0

        def _increment_and_get(self):
            self.call_count += 1
            return self.call_count

        lazy: str = F(lambda self: f"called_{self._increment_and_get()}", on_use=True)

    instance = LazyClass()
    assert instance.call_count == 0
    first_call = instance.lazy
    assert "called_" in first_call
    second_call = instance.lazy
    assert "called_" in second_call
