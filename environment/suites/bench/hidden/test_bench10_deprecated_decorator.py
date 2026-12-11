from lumen.util.legacy import coerce
from lumen.util.text import squeeze


def test_deprecated_functions_still_return_their_value():
    assert coerce({"a": 1}) == {"a": "1"}
    assert squeeze("a  b") == "a b"
