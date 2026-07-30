from hintconf import MyConf


def test_method_args_coerced_to_param_types():
    class Trainer(MyConf):
        def scale(self, factor: int, label: str) -> str:
            assert isinstance(factor, int) and isinstance(label, str)
            return f"{label}x{factor}"

    assert Trainer().scale("3", 5) == "5x3"


def test_method_coerces_dict_to_hintconf_type():
    class Data(MyConf):
        name: str = "d"

    class Job(MyConf):
        def run(self, data: Data):
            return data

    out = Job().run({"name": "x"})
    assert isinstance(out, Data)
    assert out.name == "x"


def test_method_resolves_subclass_by_name():
    class Model(MyConf):
        pass

    class ResNet(Model):
        pass

    class Runner(MyConf):
        def use(self, model: Model):
            return model

    assert isinstance(Runner().use("ResNet"), ResNet)


def test_classmethod_and_staticmethod_args_coerced():
    class C(MyConf):
        @staticmethod
        def s(n: int) -> int:
            return n

        @classmethod
        def c(cls, n: int) -> int:
            return n

    assert C.s("4") == 4
    assert C.c("7") == 7


def test_varargs_elements_coerced_to_annotation():
    class C(MyConf):
        def m(self, *args: int):
            return args

    assert C().m("1", "2") == (1, 2)


def test_varargs_elements_are_each_coerced():
    class Model(MyConf):
        pass

    class A(Model):
        pass

    class B(Model):
        pass

    class Zoo(MyConf):
        def add(self, *models: Model):
            return [type(m).__name__ for m in models]

    assert Zoo().add("A", "B") == ["A", "B"]


def test_kwargs_values_are_each_coerced():
    class C(MyConf):
        def m(self, **opts: int):
            return opts

    assert C().m(a="1", b="2") == {"a": 1, "b": 2}


def test_return_value_is_coerced_to_annotation():
    class Data(MyConf):
        name: str = "d"

    class Loader(MyConf):
        def load(self, raw) -> Data:
            return raw

    out = Loader().load({"name": "x"})
    assert isinstance(out, Data)
    assert out.name == "x"


def test_already_correct_argument_passes_through_untouched():
    class Data(MyConf):
        name: str = "d"

    class Job(MyConf):
        def run(self, data: Data):
            return data

    d = Data(name="kept")
    assert Job().run(d) is d


def test_list_parameter_coerces_each_element():
    class Data(MyConf):
        name: str = "d"

    class Job(MyConf):
        def run(self, datasets: list[Data]):
            return datasets

    out = Job().run([{"name": "a"}, {"name": "b"}])
    assert all(isinstance(d, Data) for d in out)
    assert [d.name for d in out] == ["a", "b"]


def test_processing_respects_mixed_positional_and_keyword_order():
    class Model(MyConf):
        pass

    class Net(Model):
        pass

    class Run(MyConf):
        def go(self, model: Model, epochs: int, tag: str = "t"):
            return type(model).__name__, epochs, tag

    assert Run().go("Net", "5") == ("Net", 5, "t")
    assert Run().go("Net", epochs="9", tag=7) == ("Net", 9, "7")


def test_fluent_coercion_chain():
    class Dataset(MyConf):
        name: str = ""

        @classmethod
        def parse(cls, value):
            if isinstance(value, str):
                return cls(name=value)
            return super().parse(value)

    class Model(MyConf):
        ds: Dataset = None

        def data(self, dataset: Dataset):
            self.ds = dataset
            return self

    m = Model().data("imagenet-1k")
    assert isinstance(m.ds, Dataset)
    assert m.ds.name == "imagenet-1k"
