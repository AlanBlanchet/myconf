from hintconf import MyConf


def test_multiple_hintconf_mixins_merge_and_coerce_fields():
    class HasName(MyConf):
        name: str = "x"

    class HasSize(MyConf):
        size: int = 1

    class Both(HasName, HasSize):
        extra: bool = False

    b = Both(name="a", size="5", extra="yes")
    assert b.name == "a"
    assert b.size == 5
    assert b.extra is True


def test_cooperative_method_chain_across_mixins():
    calls = []

    class A(MyConf):
        def setup(self):
            calls.append("A")

    class B(MyConf):
        def setup(self):
            calls.append("B")
            super().setup()

    class C(B, A):
        def setup(self):
            calls.append("C")
            super().setup()

    C().setup()
    assert calls == ["C", "B", "A"]


def test_multiple_cooperative_foreign_bases_all_initialize():
    class P1:
        def __init__(self, **kw):
            self.p1 = True
            super().__init__(**kw)

    class P2:
        def __init__(self, **kw):
            self.p2 = True

    class M(MyConf, P1, P2):
        x: int = 1

    m = M(x=2)
    assert m.x == 2
    assert m.p1 is True
    assert m.p2 is True


def test_non_cooperative_foreign_bases_all_initialize():
    class P1:
        def __init__(self):
            self.p1 = True

    class P2:
        def __init__(self):
            self.p2 = True

    class M(MyConf, P1, P2):
        x: int = 1

    m = M()
    assert m.x == 1
    assert m.p1 is True
    assert m.p2 is True


def test_cooperative_base_initialized_exactly_once():
    counts = {"n": 0}

    class P1:
        def __init__(self, **kw):
            counts["n"] += 1
            super().__init__(**kw)

    class M(MyConf, P1):
        x: int = 1

    M(x=2)
    assert counts["n"] == 1
