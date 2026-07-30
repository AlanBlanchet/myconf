from abc import ABC, abstractmethod

from hintconf import MyConf


class Connection:
    def __init__(self, host, port=80):
        self.host = host
        self.port = port

    def url(self):
        return f"{self.host}:{self.port}"


def test_foreign_base_with_args_and_method_sharing():
    class Service(MyConf, Connection):
        retries: int = 3

    s = Service(host="api", port=8080, retries=5)
    assert s.host == "api"
    assert s.port == 8080
    assert s.retries == 5
    assert s.url() == "api:8080"


def test_foreign_metaclass_no_conflict():
    class Plugin(ABC):
        @abstractmethod
        def run(self):
            ...

    class MyPlugin(MyConf, Plugin):
        name: str = "p"

        def run(self):
            return f"running {self.name}"

    p = MyPlugin(name="demo")
    assert p.name == "demo"
    assert p.run() == "running demo"


def test_foreign_base_init_runs_before_field_assignment():
    order = []

    class Tracker:
        def __init__(self):
            order.append("parent")

    class Child(MyConf, Tracker):
        value: int = 1

    Child(value=2)
    assert order == ["parent"]


def test_indirect_foreign_base_is_initialized():
    class L(MyConf, list):
        n: int = 0

    class L2(L):
        pass

    assert list(L([1, 2, 3], n=2)) == [1, 2, 3]
    assert list(L2([1, 2, 3], n=2)) == [1, 2, 3]
    assert L2([1, 2, 3], n=2).n == 2
