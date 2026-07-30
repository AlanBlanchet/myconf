from hintconf import MyConf


class Value:
    def __init__(self, ndim):
        self.ndim = ndim


class Shape(MyConf):
    pass


class Image2D(Shape):
    @classmethod
    def accepts(cls, value):
        return getattr(value, "ndim", None) in (2, 3)


class RGBImage(Image2D):
    @classmethod
    def accepts(cls, value):
        return getattr(value, "ndim", None) == 3


def test_picks_deepest_accepting_subclass():
    assert Shape.most_specific(Value(3)) is RGBImage


def test_degrades_to_more_general_type():
    assert Shape.most_specific(Value(2)) is Image2D


def test_falls_back_to_base_when_only_base_accepts():
    assert Shape.most_specific(Value(1)) is Shape


def test_default_accepts_is_true():
    class Anything(MyConf):
        pass

    assert Anything.accepts(object()) is True
    assert Anything.most_specific(object()) is Anything
