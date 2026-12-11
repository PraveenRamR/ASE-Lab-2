from lumen.validation.rules import validate_all


def test_error_message_uses_zero_based_index():
    assert validate_all([{"a": 1}, {}], ["a"]) == ["record 1: missing a"]
