"""Compare multilingual NLI models for Polish zero-shot classification.

Builds a small hand-written Polish set (20 sentences, 4 labels), runs every model
through ``ZeroShotClassifier(method="nli")`` and writes accuracy, seconds and
size (MB on disk, from the Hub cache) as JSON, Markdown and HTML.

    python scripts/benchmarks/polish_nli_benchmark.py --out doc/report/benchmarks/2026-12-14
"""
import argparse
import html
import json
import time
from pathlib import Path

from ai_platform.backend.service_layer.ai_algorithms.text.zero_shot import ZeroShotClassifier

LABELS = ["sport", "polityka", "ekonomia", "technologia"]
#: (sentence, expected label) - written by hand, 5 per label
DATA = [
    ("Reprezentacja Polski wygrała mecz eliminacyjny 2:0.", "sport"),
    ("Iga Świątek awansowała do finału turnieju w Rzymie.", "sport"),
    ("Trener ogłosił skład drużyny na sobotnie spotkanie ligowe.", "sport"),
    ("Kolarz zdobył złoty medal na mistrzostwach świata.", "sport"),
    ("Siatkarze przegrali w tie-breaku i odpadli z turnieju.", "sport"),
    ("Sejm uchwalił nowelizację ustawy o wyborach samorządowych.", "polityka"),
    ("Premier spotkał się z prezydentem, aby omówić skład rządu.", "polityka"),
    ("Opozycja zapowiedziała wotum nieufności wobec ministra.", "polityka"),
    ("Parlament Europejski przyjął rezolucję w sprawie praworządności.", "polityka"),
    ("Kampania wyborcza wchodzi w decydującą fazę, sondaże są wyrównane.", "polityka"),
    ("Inflacja w październiku spadła do poziomu 4,5 procent.", "ekonomia"),
    ("Narodowy Bank Polski pozostawił stopy procentowe bez zmian.", "ekonomia"),
    ("Kurs złotego wobec euro umocnił się po publikacji danych o PKB.", "ekonomia"),
    ("Spółka opublikowała wyniki finansowe, zysk netto wzrósł o 12 proc.", "ekonomia"),
    ("Ceny mieszkań w dużych miastach rosną szybciej niż pensje.", "ekonomia"),
    ("Nowy procesor przyspiesza uczenie sieci neuronowych dwukrotnie.", "technologia"),
    ("Firma zaprezentowała smartfon ze składanym ekranem i szybkim modemem 5G.", "technologia"),
    ("Aktualizacja systemu naprawia lukę bezpieczeństwa w przeglądarce.", "technologia"),
    ("Programiści udostępnili otwartą bibliotekę do analizy obrazów.", "technologia"),
    ("Sztuczna inteligencja generuje kod programu na podstawie opisu.", "technologia"),
]
MODELS = [
    "MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli",
    "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7",
    "joeddav/xlm-roberta-large-xnli",
]


def disk_mb(model: str) -> int:
    """Size of the model weights (safetensors) in the Hugging Face cache, in MB."""
    root = Path.home() / ".cache/huggingface/hub" / ("models--" + model.replace("/", "--"))
    files = list(root.glob("snapshots/*/model.safetensors"))
    return round(files[0].resolve().stat().st_size / 1e6) if files else 0


def run(model: str, template: str) -> dict:
    """Accuracy and wall time (load excluded and included) of one model."""
    clf = ZeroShotClassifier(method="nli", model=model, hypothesis_template=template)
    start = time.perf_counter()
    clf._load()  # pylint: disable=protected-access
    load_s = time.perf_counter() - start
    start = time.perf_counter()
    results = clf.classify([t for t, _ in DATA], LABELS)
    run_s = time.perf_counter() - start
    wrong = [(t, g, r.label) for (t, g), r in zip(DATA, results) if r.label != g]
    return {"model": model, "template": template, "accuracy": 1 - len(wrong) / len(DATA),
            "correct": len(DATA) - len(wrong), "load_s": round(load_s, 1),
            "classify_s": round(run_s, 1), "size_mb": disk_mb(model), "wrong": wrong}


def main() -> None:
    """Run all models with an English and a Polish hypothesis template and write reports."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--models", nargs="*", default=MODELS)
    args = parser.parse_args()
    templates = ["This text is about {}.", "Ten tekst dotyczy tematu: {}."]
    rows = [run(m, t) for m in args.models for t in templates]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "polish_nli_benchmark.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    head = "| model | template | correct/20 | accuracy | load s | classify s | size MB |"
    md = [head, "|---|---|---|---|---|---|---|"]
    tr = []
    for r in rows:
        cells = [r["model"], r["template"], f'{r["correct"]}/{len(DATA)}',
                 f'{r["accuracy"]:.0%}', r["load_s"], r["classify_s"], r["size_mb"]]
        md.append("| " + " | ".join(str(c) for c in cells) + " |")
        tr.append("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in cells) + "</tr>")
    (out / "polish_nli_benchmark.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    heads = "".join(f"<th>{h.strip()}</th>" for h in head.strip("|").split("|"))
    (out / "polish_nli_benchmark.html").write_text(
        "<!DOCTYPE html><html lang=\"pl\"><head><meta charset=\"utf-8\">"
        "<title>Polish NLI zero-shot</title></head><body><h1>Polish NLI zero-shot, 20 sentences, "
        "4 labels</h1><table border=\"1\"><thead><tr>" + heads + "</tr></thead><tbody>"
        + "".join(tr) + "</tbody></table></body></html>\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
