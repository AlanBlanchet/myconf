from hintconf import MyConf


class Lang(MyConf):
    code: str = ""
    priority: int = 0

    def __init__(self, code, **kwargs):
        super().__init__(code=code.strip().lower(), **kwargs)


def test_custom_init_delegates_binding_to_the_framework():
    lang = Lang("  FR ", priority="3")
    assert (lang.code, lang.priority) == ("fr", 3)


def test_normalizing_value_type_compares_equal_whatever_the_input():
    assert Lang("FR") == Lang(" fr ")


def test_custom_init_is_inherited_instead_of_silently_replaced():
    class Regional(Lang):
        region: str = ""

    r = Regional(" FR ", region="alps")
    assert (r.code, r.region) == ("fr", "alps")


def test_delegated_field_still_coerces_to_its_annotation():
    class Port(MyConf):
        number: int = 0

        def __init__(self, number):
            super().__init__(number=str(number).removeprefix(":"))

    assert Port(":8080").number == 8080


def test_custom_init_that_binds_by_hand_still_owns_the_binding():
    class Doubling(MyConf):
        x: int = 1

        def __init__(self, x: int = 5):
            self.x = x * 2

    assert (Doubling().x, Doubling(4).x) == (10, 8)


def test_delegation_drives_a_foreign_base_too():
    class Connection:
        def __init__(self, host, port=80):
            self.host, self.port = host, port

    class Service(MyConf, Connection):
        retries: int = 1

        def __init__(self, url, **kwargs):
            host, _, port = url.partition(":")
            super().__init__(host=host, port=port or 80, **kwargs)

    s = Service("api:8080", retries="4")
    assert (s.host, s.port, s.retries) == ("api", "8080", 4)


def test_a_field_the_custom_init_never_passes_keeps_its_default():
    class Half(MyConf):
        a: int = 1
        b: int = 2

        def __init__(self):
            super().__init__(a=9)

    assert (Half().a, Half().b) == (9, 2)


def test_stub_shows_the_handwritten_signature_not_the_generated_one():
    from hintconf import stub_for_class

    block = stub_for_class(Lang)
    assert "def __init__(self, code, **kwargs) -> None: ..." in block
    assert "Bind every declared field" not in block


def test_required_field_left_unbound_reads_as_none_not_as_a_crash():
    class Loose(MyConf):
        needed: int

        def __init__(self):
            super().__init__()

    assert Loose().needed is None
