import pytest

from hintconf import Blanket, MyConf


class Detection(MyConf):
    name: str = "det"


class Realtime(MyConf):
    fps: int = 30


class Detector(Detection, Realtime):
    pass


class Offline(Detection):
    pass


@Blanket.provide("detect_realtime", Detection, Realtime)
def _(model, frames):
    return f"{model.name}@{model.fps}:{frames}"


class Lang(MyConf):
    code: str = ""

    @classmethod
    def parse(cls, value):
        if isinstance(value, str):
            if value not in ("fr", "en"):
                raise ValueError(f"unknown language {value!r}")
            return cls(code=value)
        return super().parse(value)


class Translator(MyConf):
    pass


@Blanket.provide("translate_from_{source}_to_{target}", Translator, source=Lang, target=Lang)
def _(model, text, source, target):
    return f"{text} {source.code}->{target.code}"


def test_class_satisfying_the_bounds_gains_the_method():
    assert Detector().detect_realtime(5) == "det@30:5"


def test_impl_is_visible_on_the_type_not_only_the_instance():
    assert hasattr(Detector, "detect_realtime")
    assert not hasattr(Offline, "detect_realtime")


def test_blanket_declared_after_the_class_still_reaches_it():
    class Streaming(MyConf):
        pass

    class Late(Detection, Streaming):
        pass

    @Blanket.provide("detect_streaming", Detection, Streaming)
    def _(model):
        return model.name

    assert Late().detect_streaming() == "det"
    assert hasattr(Late, "detect_streaming")


def test_class_created_after_the_blanket_gains_it_too():
    class Later(Realtime, Detection):
        pass

    assert Later().detect_realtime(1) == "det@30:1"


def test_refusal_names_the_missing_bound():
    with pytest.raises(AttributeError, match="Realtime"):
        Offline().detect_realtime(1)


def test_unknown_attribute_still_raises_a_plain_attribute_error():
    with pytest.raises(AttributeError):
        Offline().not_a_blanket_at_all


def test_explicit_method_wins_over_the_blanket():
    class Custom(Detection, Realtime):
        def detect_realtime(self, frames):
            return "custom"

    assert Custom().detect_realtime(0) == "custom"


def test_parameterized_impl_binds_coerced_values():
    assert Translator().translate_from_fr_to_en("bonjour") == "bonjour fr->en"


def test_parameterized_impl_rejects_an_invalid_parameter():
    with pytest.raises(TypeError, match="klingon"):
        Translator().translate_from_fr_to_klingon


def test_parameterized_impl_refuses_a_class_missing_the_bound():
    with pytest.raises(AttributeError, match="Translator"):
        Detector().translate_from_fr_to_en
