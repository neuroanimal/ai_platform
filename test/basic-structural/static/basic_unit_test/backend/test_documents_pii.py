"""Tests of documents.to_markdown and the Polish/English PII detector."""
# pylint: disable=redefined-outer-name,missing-function-docstring
import pytest

from ai_platform.backend.service_layer.ai_algorithms.text import pii
from ai_platform.backend.service_layer.ai_algorithms.text.documents import to_markdown


# ---- checksums (no models needed) ----
def test_pesel_checksum():
    assert pii.valid_pesel("44051401359")
    assert not pii.valid_pesel("44051401358")
    assert not pii.valid_pesel("4405140135")


def test_nip_checksum():
    assert pii.valid_nip("526-104-08-28")
    assert pii.valid_nip("5261040828")
    assert not pii.valid_nip("5261040829")


def test_regon_checksum():
    assert pii.valid_regon("123456785")
    assert not pii.valid_regon("123456780")
    assert pii.valid_regon("12345678512347")
    assert not pii.valid_regon("12345678512340")


def test_iban_and_phone():
    assert pii.valid_iban_pl("PL61 1090 1014 0000 0712 1981 2874")
    assert not pii.valid_iban_pl("PL61 1090 1014 0000 0712 1981 2875")
    assert pii.valid_phone_pl("+48 601 234 567")
    assert not pii.valid_phone_pl("100 456 789")


# ---- Presidio (needs en_core_web_lg and pl_core_news_md) ----
@pytest.fixture(scope="module")
def detector():
    pytest.importorskip("presidio_analyzer")
    spacy = pytest.importorskip("spacy")
    for model in pii.SPACY_MODELS.values():
        if not spacy.util.is_package(model):
            pytest.skip(f"spaCy model {model} not installed")
    return pii.PIIDetector()


def types(findings):
    return {f.entity_type for f in findings}


def test_polish_sentence(detector):
    text = "Jan Kowalski, PESEL 44051401359, NIP 526-104-08-28, tel. +48 601 234 567."
    found = types(detector.detect(text, "pl"))
    assert {"PL_PESEL", "PL_NIP", "PL_PHONE_NUMBER", "PERSON"} <= found


def test_invalid_checksums_are_dropped(detector):
    found = types(detector.detect("PESEL 44051401358, NIP 5261040829", "pl"))
    assert "PL_PESEL" not in found and "PL_NIP" not in found


def test_english_sentence(detector):
    found = types(detector.detect("John Smith lives in London, mail john@x.com", "en"))
    assert {"PERSON", "LOCATION", "EMAIL_ADDRESS"} <= found


@pytest.mark.parametrize("operator", pii.OPERATORS)
def test_anonymize_hides_pesel(detector, operator):
    out = detector.anonymize("PESEL 44051401359 ok", "pl", operator)
    assert "44051401359" not in out and out.endswith(" ok")


def test_anonymize_replace_label(detector):
    assert "<PL_PESEL>" in detector.anonymize("PESEL 44051401359", "pl", "replace")


def test_bad_arguments(detector):
    with pytest.raises(ValueError):
        detector.detect("x", "de")
    with pytest.raises(ValueError):
        detector.anonymize("x", "en", "shred")


# ---- documents ----
def test_missing_file():
    with pytest.raises(FileNotFoundError):
        to_markdown("/tmp/definitely_missing_doc.pdf")


def test_docx_xlsx_pptx_html_pdf(tmp_path):
    pytest.importorskip("markitdown")
    docx = pytest.importorskip("docx")
    openpyxl = pytest.importorskip("openpyxl")
    pptx = pytest.importorskip("pptx")
    d = docx.Document()
    d.add_heading("Raport kwartalny", 1)
    d.add_paragraph("Treść akapitu.")
    d.save(tmp_path / "a.docx")
    assert "Raport kwartalny" in to_markdown(tmp_path / "a.docx")

    wb = openpyxl.Workbook()
    wb.active.append(["name", "qty"])
    wb.active.append(["apple", 3])
    wb.save(tmp_path / "a.xlsx")
    md = to_markdown(tmp_path / "a.xlsx")
    assert "apple" in md and "|" in md

    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Slide title"
    prs.save(tmp_path / "a.pptx")
    assert "Slide title" in to_markdown(tmp_path / "a.pptx")

    (tmp_path / "a.html").write_text("<html><body><h1>Head</h1><p>Body text</p></body></html>")
    assert "# Head" in to_markdown(tmp_path / "a.html")

    plt = pytest.importorskip("matplotlib.pyplot")
    from matplotlib.backends.backend_pdf import PdfPages  # pylint: disable=import-outside-toplevel
    with PdfPages(tmp_path / "a.pdf") as pdf:
        fig = plt.figure()
        fig.text(0.1, 0.5, "Hello PDF world")
        pdf.savefig(fig)
        plt.close(fig)
    assert "Hello PDF world" in to_markdown(tmp_path / "a.pdf")
