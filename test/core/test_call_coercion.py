from hintconf import MyConf


class Modality(MyConf):
    raw: str = ""


def test_call_arguments_are_coerced_like_any_method():
    class Preprocess(MyConf):
        def __call__(self, x: Modality) -> str:
            assert isinstance(x, Modality)
            return x.raw

    assert Preprocess()("hi") == "hi"


def test_call_coerces_every_parameter_and_the_return():
    class Metric(MyConf):
        def __call__(self, pred: Modality, target: Modality, k: int) -> str:
            return f"{pred.raw}/{target.raw}/{k}"

    assert Metric()("a", {"raw": "b"}, "3") == "a/b/3"


def test_framework_dunders_stay_untouched():
    class Cfg(MyConf):
        n: int = 1

        def __eq__(self, other: int):
            return "compared"

    assert (Cfg() == 1) == "compared"
    assert Cfg(n="2").n == 2
