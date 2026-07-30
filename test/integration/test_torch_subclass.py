import pytest

torch = pytest.importorskip("torch")

from hintconf import MyConf


def test_subclassing_torch_tensor_has_no_metaclass_conflict():
    class Tensorish(MyConf, torch.Tensor):
        channel_first: bool = True

    assert issubclass(Tensorish, torch.Tensor)
    assert issubclass(Tensorish, MyConf)


def test_zero_boilerplate_tensor_subclass_with_defaults():
    class Image(MyConf, torch.Tensor):
        channel_first: bool = True

    img = Image([1.0, 2.0, 3.0])
    assert isinstance(img, torch.Tensor)
    assert img.sum().item() == 6.0
    assert img.channel_first is True
    assert (img * 2).sum().item() == 12.0


def test_tensor_subclass_takes_config_via_tiny_new():
    class Image(MyConf, torch.Tensor):
        channel_first: bool = True

        @staticmethod
        def __new__(cls, data, **kwargs):
            return torch.as_tensor(data).as_subclass(cls)

    img = Image([1.0, 2.0], channel_first=False)
    assert img.channel_first is False
    assert (img + 1).sum().item() == 5.0


def test_stub_for_tensor_subclass_is_valid_and_rich():
    import ast

    from hintconf import stub_for_class

    class Dataset(MyConf):
        name: str = ""

    class Image(MyConf, torch.Tensor):
        channel_first: bool = True

        def to_dataset(self, ds: Dataset, *, strict: bool = False) -> Dataset:
            return ds

        @property
        def kind(self) -> str:
            return "x"

    block = stub_for_class(Image)
    ast.parse(block)
    assert block.startswith("class Image(MyConf, Tensor):")
    assert (
        "def to_dataset(self, ds: Union[Dataset, str, dict, list, tuple], *, strict: Union[bool, str] = ...) -> Dataset: ..."
        in block
    )
    assert "@property" in block
    assert "def kind(self) -> str: ..." in block
