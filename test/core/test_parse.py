from hintconf import MyConf


class Module(MyConf):
    depth: int = 0


class ResNet18(Module):
    depth: int = 18


class ResNet50(Module):
    depth: int = 50


def test_parse_resolves_subclass_by_name_zero_boilerplate():
    m = Module.parse("ResNet18")
    assert isinstance(m, ResNet18)
    assert m.depth == 18


def test_parse_resolves_self_name():
    assert isinstance(Module.parse("Module"), Module)


def test_parse_passes_through_instance():
    r = ResNet18()
    assert Module.parse(r) is r


def test_parse_from_dict():
    assert ResNet50.parse({"depth": 101}).depth == 101


def test_field_annotation_auto_parses_string_via_parse():
    class Trainer(MyConf):
        model: Module

    t = Trainer(model="ResNet18")
    assert isinstance(t.model, ResNet18)
    assert t.model.depth == 18


def test_setattr_also_routes_through_parse():
    class Trainer(MyConf):
        model: Module = None

    t = Trainer()
    t.model = "ResNet50"
    assert isinstance(t.model, ResNet50)


def test_override_parse_controls_coercion():
    class Dataset(MyConf):
        source: str = ""
        kind: str = "unknown"

        @classmethod
        def parse(cls, value):
            if isinstance(value, str):
                if value.startswith("http"):
                    return cls(source=value, kind="url")
                if value.startswith(".") or "/" in value:
                    return cls(source=value, kind="path")
                return cls(source=value, kind="name")
            return super().parse(value)

    assert Dataset.parse("https://x.zip").kind == "url"
    assert Dataset.parse("./data").kind == "path"
    assert Dataset.parse("ImageNet-1k").kind == "name"

    class Job(MyConf):
        data: Dataset

    assert Job(data="ImageNet-1k").data.kind == "name"
    assert Job(data="https://x.zip").data.kind == "url"


def test_overridden_parse_receives_raw_value_when_annotated():
    class Thing(MyConf):
        tag: str = ""

    class Special(Thing):
        @classmethod
        def parse(cls, value: Thing):
            if isinstance(value, str):
                return cls(tag=value.upper())
            return super().parse(value)

    out = Special.parse("abc")
    assert isinstance(out, Special)
    assert out.tag == "ABC"
