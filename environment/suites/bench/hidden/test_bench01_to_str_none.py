from lumen.util.text import slugify, to_str


def test_none_becomes_empty():
    assert to_str(None) == ""


def test_slugify_with_none():
    assert slugify(None) == ""
