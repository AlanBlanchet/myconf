import pytest

torch = pytest.importorskip("torch")

from hintconf import Blanket, MyConf


class Block(MyConf, torch.nn.Module):
    dim: int
    depth: int = 1


def test_module_subclass_binds_positional_fields():
    b = Block(8, "2")
    assert (b.dim, b.depth) == (8, 2)
    assert isinstance(b, torch.nn.Module)


def test_module_typed_field_is_registered_as_a_child():
    class Net(MyConf, torch.nn.Module):
        body: torch.nn.Linear = None

    net = Net(body=torch.nn.Linear(4, 4))
    assert list(dict(net.named_children())) == ["body"]
    assert len(list(net.parameters())) == 2


def test_module_leaf_without_annotations_keeps_the_whole_mro():
    class Trainable(MyConf):
        run_device: str = "cpu"

    class Student(Block, Trainable):
        dim = 16

    s = Student()
    assert (s.dim, s.depth, s.run_device) == (16, 1, "cpu")


def test_blanket_spans_a_foreign_bound():
    class Streamable(MyConf):
        fps: int = 30

    class Streaming(Streamable, torch.nn.Module):
        pass

    @Blanket.provide("stream", Streamable, torch.nn.Module)
    def _(model, x):
        return model.fps * x.numel()

    assert Streaming().stream(torch.zeros(2, 3)) == 180
    assert hasattr(Streaming, "stream")
    assert not hasattr(Streamable, "stream")
