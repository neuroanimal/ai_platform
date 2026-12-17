"""SJP odmiany: parse raw lines into (base form, forms) and look them up (50-line sample)."""
# pylint: disable=missing-function-docstring
import zipfile

from ai_platform.backend.service_layer.ai_algorithms.text import corpora

BASES = [f"slowo{n}" for n in range(46)]
SAMPLE = ["abakus, abakusa, abakusowi, abakusem",
          "", "  kot ,kota,  kotu , kota ,, ",
          "zamek, zamku, zamkowi", "zamek, zamka, zamkowi",     # homograph, repeated form
          "tylko"] + [f"{b}, {b}a, {b}u" for b in BASES]          # 6 + 46 lines, one blank


def test_parse_lines():
    parsed = corpora.parse_sjp_odmiany(SAMPLE)
    assert len(parsed) == 51                                       # blank line skipped
    assert parsed[0] == ("abakus", ["abakusa", "abakusowi", "abakusem"])
    assert parsed[1] == ("kot", ["kota", "kotu"])                  # trimmed, deduplicated
    assert ("tylko", []) in parsed


def test_lookup_both_directions():
    lookup = corpora.SJPInflections(dict(corpora.parse_sjp_odmiany(SAMPLE)))
    assert lookup.forms("kot") == ["kota", "kotu"] and lookup.forms("nie ma") == []
    assert lookup.bases("kotu") == ["kot"] and lookup.bases("kot") == ["kot"]
    assert lookup.bases("nic") == []


def test_load_from_zip_merges_homographs(tmp_path):
    archive = tmp_path / "odm.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr("odm.txt", "\n".join(SAMPLE))
    lookup = corpora.load_sjp_odmiany(archive)
    assert len(lookup) == 50                                       # "zamek" lines merged
    assert lookup.forms("zamek") == ["zamku", "zamkowi", "zamka"]
    assert corpora.load_sjp_odmiany(tmp_path / "missing.zip") is None
