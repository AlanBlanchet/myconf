"""
Tests for auto_construct decorator functionality.
"""

from hintconf import MyConf, auto_construct


class Data(MyConf):
    """Test data configuration"""

    name: str = "test_data"
    path: str = "/default"
    size: int = 100


class Trainer(MyConf):
    """Test trainer configuration"""

    epochs: int = 10
    device: str = "cpu"
    learning_rate: float = 0.01


@auto_construct
def train_simple(data: Data, trainer: Trainer):
    """Simple training function with auto-construct"""
    return f"Training {data.name} for {trainer.epochs} epochs on {trainer.device}"


@auto_construct
def train_complex(data: Data, trainer: Trainer, verbose: bool = True):
    """Training function with MyConf objects and regular parameters"""
    result = f"Training {data.name} for {trainer.epochs} epochs"
    if verbose:
        result += " (verbose mode)"
    return result


def test_direct_object_passing():
    """Test passing MyConf objects directly"""
    data = Data(name="mnist", path="/data/mnist", size=60000)
    trainer = Trainer(epochs=50, device="gpu", learning_rate=0.001)

    result = train_simple(data=data, trainer=trainer)
    assert result == "Training mnist for 50 epochs on gpu"


def test_flat_argument_construction():
    """Test auto-construction from flat arguments"""
    result = train_simple(
        name="cifar10",  # -> Data
        path="/data/cifar10",  # -> Data
        size=50000,  # -> Data
        epochs=100,  # -> Trainer
        device="gpu",  # -> Trainer
        learning_rate=0.002,  # -> Trainer
    )

    assert result == "Training cifar10 for 100 epochs on gpu"


def test_mixed_usage():
    """Test mixing direct objects with flat arguments"""
    data = Data(name="imagenet", path="/data/imagenet")

    result = train_simple(
        data=data,  # Direct object
        epochs=200,  # -> Trainer
        device="tpu",  # -> Trainer
        learning_rate=0.005,  # -> Trainer
    )

    assert result == "Training imagenet for 200 epochs on tpu"


def test_partial_arguments():
    """Test providing only some arguments (rest use defaults)"""
    result = train_simple(
        name="partial_data",  # -> Data
        epochs=25,  # -> Trainer
    )

    assert result == "Training partial_data for 25 epochs on cpu"


def test_no_arguments():
    """Test using all default values"""
    result = train_simple()
    assert result == "Training test_data for 10 epochs on cpu"


def test_regular_parameters_mixed():
    """Test MyConf auto-construction with regular function parameters"""
    result = train_complex(
        name="test",  # -> Data
        epochs=15,  # -> Trainer
        verbose=False,  # Regular parameter
    )

    assert result == "Training test for 15 epochs"

    result2 = train_complex(
        name="test2",  # -> Data
        epochs=20,  # -> Trainer
        verbose=True,  # Regular parameter
    )

    assert result2 == "Training test2 for 20 epochs (verbose mode)"


def test_object_and_regular_parameters():
    """Test direct objects with regular parameters"""
    data = Data(name="direct")
    trainer = Trainer(epochs=30)

    result = train_complex(data=data, trainer=trainer, verbose=False)
    assert result == "Training direct for 30 epochs"


def test_property_name_conflicts():
    """Test handling when MyConf properties have the same name"""

    class Config1(MyConf):
        name: str = "config1"
        value: int = 1

    class Config2(MyConf):
        name: str = "config2"  # Same property name as Config1
        count: int = 2

    @auto_construct
    def process(cfg1: Config1, cfg2: Config2):
        return f"{cfg1.name}:{cfg1.value}, {cfg2.name}:{cfg2.count}"

    # When property names conflict, the behavior should still be predictable
    # The first matching MyConf class should get the argument
    result = process(name="shared", value=10, count=20)

    # Config1 should get 'name', Config2 should get its remaining args
    assert "shared" in result
    assert "10" in result
    assert "20" in result


def test_signature_preservation():
    """Test that function signatures are updated properly"""
    import inspect

    # Check that the signature includes the original parameters
    sig = inspect.signature(train_simple)
    assert "data" in sig.parameters
    assert "trainer" in sig.parameters

    # The signature should be callable
    assert callable(train_simple)


def test_construct_from_kwargs_utility():
    """Test the construct_from_kwargs utility function"""
    from hintconf import construct_from_kwargs

    kwargs = {
        "name": "utility_test",
        "path": "/utility/path",
        "size": 500,
        "extra_arg": "ignored",  # Should be filtered out
    }

    data = construct_from_kwargs(Data, kwargs)
    assert isinstance(data, Data)
    assert data.name == "utility_test"
    assert data.path == "/utility/path"
    assert data.size == 500


def test_non_hintconf_function():
    """Test that non-MyConf functions are unaffected"""

    @auto_construct
    def regular_function(x: int, y: str = "default"):
        return f"{x}: {y}"

    # Should work normally
    result = regular_function(42, "test")
    assert result == "42: test"

    result2 = regular_function(100)
    assert result2 == "100: default"
