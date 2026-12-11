from lumen.util.money import format_cents, to_cents


def test_negative_amounts_are_parsed():
    assert to_cents("-12,50") == -1250
    assert to_cents("-12,50 EUR") == -1250
    assert to_cents("-0,05") == -5


def test_negative_amounts_are_formatted():
    assert format_cents(-1250) == "-12,50"
    assert format_cents(-5) == "-0,05"
    assert format_cents(-100) == "-1,00"


def test_refund_cancels_payment():
    assert to_cents("12,50") + to_cents("-12,50") == 0


def test_positive_amounts_unchanged():
    assert to_cents("12,50") == 1250
    assert format_cents(1250) == "12,50"
    assert format_cents(5) == "0,05"
