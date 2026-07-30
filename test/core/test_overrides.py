from hintconf import F, MyConf


def test_custom_init_is_respected():
    class Custom(MyConf):
        x: int = 1

        def __init__(self, x: int = 5):
            self.x = x * 2

    assert Custom().x == 10
    assert Custom(4).x == 8


def test_custom_init_still_gets_type_conversion_on_assignment():
    class Custom(MyConf):
        x: int = 1

        def __init__(self, x="9"):
            self.x = x

    inst = Custom()
    assert inst.x == 9
    assert isinstance(inst.x, int)


def test_override_method():
    class Custom(MyConf):
        x: int = 1

        def config(self):
            return {"overridden": True}

    assert Custom().config() == {"overridden": True}


def test_override_dunder_str():
    class Custom(MyConf):
        x: int = 1

        def __str__(self):
            return "custom-str"

    assert str(Custom()) == "custom-str"


def test_override_field_with_property_method():
    class Base(MyConf):
        value: int = 10

    class Child(Base):
        value: int = 20

    assert Child().value == 20
    assert Base().value == 10


def test_override_f_with_plain_value():
    class Base(MyConf):
        label: str = F(lambda self: "computed")

    class Child(Base):
        label: str = "literal"

    assert Child().label == "literal"
    assert Base().label == "computed"


def test_subclass_adds_and_keeps_parent_fields():
    class Base(MyConf):
        a: int = 1

    class Child(Base):
        b: int = 2

    inst = Child(a=5, b=6)
    assert (inst.a, inst.b) == (5, 6)


def test_classmethod_override():
    class Custom(MyConf):
        x: int = 1

        @classmethod
        def build(cls):
            return cls(x=99)

    assert Custom.build().x == 99
