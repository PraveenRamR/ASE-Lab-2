from lumen.io_.csv_source import CsvSource


def test_explicit_delimiter_wins(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("a,b\n1,2\n", encoding="utf-8")
    source = CsvSource(path, delimiter=",")
    assert source.delimiter == ","
    assert source.read() == [{"a": "1", "b": "2"}]


def test_default_delimiter_comes_from_config(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("a;b\n1;2\n", encoding="utf-8")
    assert CsvSource(path).read() == [{"a": "1", "b": "2"}]
