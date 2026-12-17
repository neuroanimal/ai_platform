"""REGON checksum (9 and 14 digits) against vectors built from the algorithm; phone number plan."""
# pylint: disable=missing-function-docstring,import-error,no-name-in-module
import pytest

from ai_platform.backend.service_layer.ai_algorithms.text import pii

W9 = (8, 9, 2, 3, 4, 5, 6, 7)
W14 = (2, 4, 8, 5, 0, 9, 7, 3, 6, 1, 2, 4, 8)


def _check(digits: str, weights) -> str:
    """Independent check digit: weighted sum mod 11, a remainder of 10 becomes 0."""
    total = sum(int(d) * w for d, w in zip(digits, weights))
    return str(total % 11 % 10)


def _regon9(base8: str) -> str:
    return base8 + _check(base8, W9)


def _regon14(base8: str, local4: str) -> str:
    """14 digits: a valid 9-digit REGON, 4 local digits, then the 14-digit check digit."""
    head = _regon9(base8)
    return head + local4 + _check(head + local4, W14)


@pytest.mark.parametrize("base", ["12345678", "00000001", "98765432", "11111111", "36047781",
                                  "47585005"])
def test_regon9_constructed(base):
    good = _regon9(base)
    assert pii.valid_regon(good)
    for wrong in range(10):
        if str(wrong) != good[-1]:
            assert not pii.valid_regon(good[:-1] + str(wrong))


def test_regon9_remainder_ten_gives_zero():
    # find a base whose weighted sum mod 11 is 10, the check digit must be 0
    base = next(f"{n:08d}" for n in range(10000)
                if sum(int(d) * w for d, w in zip(f"{n:08d}", W9)) % 11 == 10)
    assert _regon9(base).endswith("0")
    assert pii.valid_regon(_regon9(base))


@pytest.mark.parametrize("base8,local", [("12345678", "2347"), ("00000001", "0000"),
                                         ("98765432", "1234")])
def test_regon14_constructed(base8, local):
    good = _regon14(base8, local)
    assert len(good) == 14 and pii.valid_regon(good)
    for wrong in range(10):
        if str(wrong) != good[-1]:
            assert not pii.valid_regon(good[:-1] + str(wrong))


def test_regon14_with_invalid_head_is_rejected():
    head = _regon9("12345678")
    bad_head = head[:-1] + str((int(head[-1]) + 1) % 10)
    number = bad_head + "2347" + _check(bad_head + "2347", W14)  # 14-digit check itself is right
    assert not pii.valid_regon(number)


@pytest.mark.parametrize("value", ["", "12345678", "1234567850", "123456785123", "abcdefghi"])
def test_regon_wrong_length(value):
    assert not pii.valid_regon(value)


@pytest.mark.parametrize("value", [
    "601 234 567", "+48 601 234 567", "0048 501234567", "451234567",
    "788-123-456", "885123456", "+48 22 123 45 67", "12 345 67 89", "612345678",
    "800 123 456", "703123456"])
def test_phone_valid(value):
    assert pii.valid_phone_pl(value)


@pytest.mark.parametrize("value", [
    "100 456 789", "199 999 999", "201 234 567", "301 234 567", "401 234 567",
    "201 234 567", "900 123 456", "991 234 567", "+48 601 234 56",
    "60123456", "6012345678", "+49 601 234 567", "090 234 567"])
def test_phone_invalid(value):
    assert not pii.valid_phone_pl(value)


def test_every_mobile_prefix_and_no_overlap_with_landline():
    assert not pii.MOBILE_PREFIXES & pii.LANDLINE_AREA_CODES
    for prefix in pii.MOBILE_PREFIXES:
        assert pii.valid_phone_pl(prefix + "1234567")
