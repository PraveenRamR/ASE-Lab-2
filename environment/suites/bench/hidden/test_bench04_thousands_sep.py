from lumen.util.money import to_cents


def test_thousands_separators():
    assert to_cents("1.234,56 EUR") == 123456
    assert to_cents("12.345.678,90") == 1234567890
    assert to_cents("1,234.56") == 123456


def test_simple_amounts_still_work():
    assert to_cents("12,50") == 1250
    assert to_cents("12.50") == 1250
    assert to_cents("7") == 700
    assert to_cents("0,05") == 5
    assert to_cents("-1.234,56") == -123456
