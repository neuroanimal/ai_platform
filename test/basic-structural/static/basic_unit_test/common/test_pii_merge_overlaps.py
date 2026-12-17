"""merge_overlapping_findings keeps one finding per overlapping group (no Presidio needed)."""

import pytest

pytest.importorskip("presidio_analyzer")

from ai_platform.backend.service_layer.ai_algorithms.text.pii import (  # noqa: E402
    PIIFinding, merge_overlapping_findings)


def test_overlapping_phone_findings_collapse_to_the_best():
    text = "call +48 601 234 567 now"
    a = PIIFinding("PL_PHONE_NUMBER", 5, 20, 0.9, text[5:20])
    b = PIIFinding("PHONE_NUMBER", 5, 20, 0.4, text[5:20])
    mail = PIIFinding("EMAIL_ADDRESS", 0, 4, 0.9, "call")
    merged = merge_overlapping_findings([b, a, mail])
    assert [f.entity_type for f in merged] == ["EMAIL_ADDRESS", "PL_PHONE_NUMBER"]


def test_touching_spans_are_not_overlaps():
    one = PIIFinding("X", 0, 3, 0.5, "abc")
    two = PIIFinding("Y", 3, 6, 0.5, "def")
    assert merge_overlapping_findings([two, one]) == [one, two]
