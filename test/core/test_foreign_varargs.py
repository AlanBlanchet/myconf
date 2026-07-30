from hintconf import MyConf


class Foreign:
    def __init__(self, *args, **kwargs):
        self.seen = (args, kwargs)


class Partial:
    def __init__(self, host, *args, **kwargs):
        self.host = host


def test_varargs_base_does_not_capture_positional_fields():
    class E(MyConf, Foreign):
        p: int
        q: int

    e = E(3, 4)
    assert (e.p, e.q) == (3, 4)
    assert e.seen == ((), {})


def test_varargs_base_does_not_capture_keyword_fields():
    class E(MyConf, Foreign):
        p: int = 0

    assert E(p="5").p == 5


def test_named_params_still_bind_around_varargs():
    class S(MyConf, Partial):
        retries: int = 1

    s = S("api", retries="2")
    assert (s.host, s.retries) == ("api", 2)
