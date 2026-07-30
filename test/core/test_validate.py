import pytest

from hintconf import F, MyConf


class Pool(MyConf):
    workers: int = F(8, validate=lambda v: v > 0)


def test_validate_passes_after_coercion():
    assert Pool(workers="4").workers == 4


def test_validate_rejects_bad_value():
    with pytest.raises(ValueError):
        Pool(workers=-1)


def test_validate_runs_on_later_assignment():
    p = Pool()
    with pytest.raises(ValueError):
        p.workers = 0


def test_default_value_is_valid():
    assert Pool().workers == 8
