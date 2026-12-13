"""Tests of the corpus loaders and the TextBlob sentiment wrapper (offline)."""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import zipfile

import pytest

from ai_platform.backend.service_layer.ai_algorithms.text import corpora, english_sentiment as sent


def test_from_folder_reads_text_with_metadata(tmp_path):
    (tmp_path / "a.txt").write_text("zażółć gęślą jaźń", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.md").write_text("drugi", encoding="utf-8")
    (tmp_path / "skip.csv").write_text("x", encoding="utf-8")
    corpus = corpora.from_folder(tmp_path)
    assert corpus.ids() == ["a.txt", "sub/b.md"]
    assert corpus.texts()[0] == "zażółć gęślą jaźń"
    assert {"source", "date"} <= set(corpus.documents[0].metadata)


def test_from_folder_missing_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        corpora.from_folder(tmp_path / "nope")


def test_table_readers(tmp_path):
    csv_file = tmp_path / "train.csv"
    csv_file.write_text('sentence,target\n"Dobry, hotel",__label__z_plus_m\n', encoding="utf-8")
    rows = corpora._read_table(csv_file, "sentence", "target")  # pylint: disable=protected-access
    assert rows[0]["sentence"] == "Dobry, hotel"
    txt = tmp_path / "x.txt"
    txt.write_text("__label__z_minus_m bardzo zle\n\n", encoding="utf-8")
    rows = corpora._read_table(txt, "sentence", "target")  # pylint: disable=protected-access
    assert rows == [{"sentence": "bardzo zle", "target": "z_minus_m"}]


def test_from_sjp_optional_and_zip(tmp_path):
    assert corpora.from_sjp(tmp_path / "missing.zip") is None
    archive = tmp_path / "sjp.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("slowa.txt", "ala\nkot\n\npies\n")
    corpus = corpora.from_sjp(archive)
    assert corpus.texts() == ["ala", "kot", "pies"]
    assert len(corpora.from_sjp(archive, limit=2)) == 2


def test_filter_by_metadata():
    corpus = corpora.Corpus("c", [corpora.Document("1", "a", {"label": "x"}),
                                  corpora.Document("2", "b", {"label": "y"})])
    assert corpus.filter(label="y").ids() == ["2"]


def test_sentiment_labels():
    pytest.importorskip("textblob")
    assert sent.sentiment("This is a wonderful, excellent product.").label == "positive"
    assert sent.sentiment("This is a terrible, awful product.").label == "negative"
