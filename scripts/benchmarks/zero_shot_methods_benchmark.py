"""Compare the zero-shot methods on the 20-sentence Polish set (4 labels).

Runs ``embedding``, ``nli`` (torch), ``nli`` with ``backend="onnx"`` (int8) and ``llm`` through
``ZeroShotClassifier`` and writes accuracy, seconds per sentence, load time and size as JSON,
Markdown and HTML.

    python scripts/benchmarks/zero_shot_methods_benchmark.py --out doc/report/benchmarks/2026-12-14
"""
import argparse
import html
import json
import time
from pathlib import Path

from ai_platform.backend.service_layer.ai_algorithms.text.zero_shot import (
    DEFAULT_LLM_MODEL, DEFAULT_SMALL_NLI_MODEL, ZeroShotClassifier)

from polish_nli_benchmark import DATA, LABELS, disk_mb  # pylint: disable=wrong-import-order

#: (name, constructor arguments)
CASES = [
    ("embedding (default)", {"method": "embedding"}),
    ("nli small MiniLMv2, torch", {"method": "nli", "model": DEFAULT_SMALL_NLI_MODEL}),
    ("nli mDeBERTa, torch", {"method": "nli"}),
    ("nli mDeBERTa, onnx int8", {"method": "nli", "backend": "onnx"}),
    ("nli mDeBERTa, onnx fp32", {"method": "nli", "backend": "onnx-fp32"}),
    (f"llm {DEFAULT_LLM_MODEL} (Ollama)", {"method": "llm"}),
]


def size_mb(clf: ZeroShotClassifier) -> float:
    """Size of the model files in MB (int8 file for ONNX, Hub weights otherwise)."""
    if clf.method == "nli" and clf.backend != "torch":
        return round(clf.onnx_path().stat().st_size / 1e6)
    return disk_mb(clf.model_name)


def run(name: str, kwargs: dict) -> dict:
    """Accuracy and seconds of one case; the load (and ONNX export) time is kept apart."""
    clf = ZeroShotClassifier(**kwargs)
    start = time.perf_counter()
    clf._load()  # pylint: disable=protected-access
    load_s = time.perf_counter() - start
    start = time.perf_counter()
    results = clf.classify([t for t, _ in DATA], LABELS)
    run_s = time.perf_counter() - start
    wrong = [(t, g, r.label) for (t, g), r in zip(DATA, results) if r.label != g]
    return {"case": name, "correct": len(DATA) - len(wrong), "accuracy": 1 - len(wrong) / len(DATA),
            "s_per_sentence": round(run_s / len(DATA), 3), "classify_s": round(run_s, 1),
            "load_s": round(load_s, 1), "size_mb": size_mb(clf),
            "mean_top_score": round(sum(r.scores[0] for r in results) / len(results), 3),
            "wrong": wrong}


def main() -> None:
    """Run all cases and write the reports."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    rows = []
    for name, kwargs in CASES:
        print("running", name, flush=True)
        rows.append(run(name, kwargs))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "zero_shot_methods.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    head = ["case", "correct/20", "accuracy", "s per sentence", "load s (first use)", "size MB",
            "mean top score", "wrong"]
    body = [[r["case"], f'{r["correct"]}/{len(DATA)}', f'{r["accuracy"]:.0%}',
             r["s_per_sentence"], r["load_s"], r["size_mb"], r["mean_top_score"],
             "; ".join(f'{g}->{p}' for _, g, p in r["wrong"]) or "-"] for r in rows]
    md = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
    (out / "zero_shot_methods.md").write_text(
        "# Zero-shot methods, 20 Polish sentences, 4 labels\n\n" + "\n".join(md) + "\n",
        encoding="utf-8")
    table = "<tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in row) + "</tr>" for row in body)
    (out / "zero_shot_methods.html").write_text(
        "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<title>Zero-shot methods</title>"
        "</head><body><h1>Zero-shot methods, 20 Polish sentences, 4 labels</h1>"
        f'<table border="1">{table}</table></body></html>\n', encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
