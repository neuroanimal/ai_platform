"""
Diachrony demo, second step: spelling normalisation, lemmas and stability over seeds.

Uses the corpus of ``diachrony_wolnelektury.py`` (cached in ``--cache``, nothing is downloaded
when the files are there). Four runs, each trained over ``--seeds`` seeds:

- ``raw``: the texts as they are (the first slice, but with 5 seeds instead of 1);
- ``normalised``: archaic spelling replaced by ``normalise_spelling``.

Frequency change is also counted on lemmas (Morfeusz 2) of the normalised texts. The report
shows the mean rank and its spread per word, which words are stable, how many spelling
variants stay in the top lists before and after, and the overlap of the per-seed top lists.

    python scripts/demos/diachrony_stability_wolnelektury.py --seeds 5
"""
import argparse
import html
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# pylint: disable=wrong-import-position
from diachrony_wolnelektury import STOP, load  # noqa: E402

from ai_platform.backend.service_layer.ai_algorithms.text import (  # noqa: E402
    Diachrony, lemmatise_texts, normalise_spelling, split_by_period,
    stable_semantic_change)

# Forms that Morfeusz does not know or that the rule table handles: spelling, not meaning.
SPELLING_VARIANTS = set("""potym mię tedy naszy wszytko wszytkich wszytkie wszytkim aleć
xiążę xiążąt xięstwo xięstwa okazyjej barzo kożdy polszcze czem przytem takiem jednem
innem którem pewnem każdem całem poczem wszystkiem temi swemi któremi nię
""".split())


def table(rows, head):
    """Markdown and HTML of a table."""
    md = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    htm = ("<table border='1'><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in head)
           + "</tr>" + "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r)
                               + "</tr>" for r in rows) + "</table>")
    return "\n".join(md), htm


def main() -> None:
    """Run both variants, write the report."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    parser.add_argument("--cache", type=Path, default=Path("/tmp/aip_diachrony"))
    parser.add_argument("--out", type=Path,
                        default=Path("scripts/demos/results/diachrony_stability_wolnelektury"))
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--top", type=int, default=30)
    args = parser.parse_args()
    report = split_by_period(load(args.cache), [1500, 1700, 1880, 1926])
    raw = {k: v for k, v in report.slices.items() if v}
    labels = list(raw)
    norm = {k: [normalise_spelling(t) for t in v] for k, v in raw.items()}
    changed = {k: sum(a != b.lower() for a, b in zip(norm[k], raw[k])) for k in raw}
    print("paragraphs changed by normalisation:", changed, flush=True)
    kw = {"vector_size": 100, "window": 5, "min_count": 30, "epochs": 10,
          "stop_words": STOP, "min_token_length": 3}
    seeds = list(range(args.seeds))
    parts_md, parts_html, summary = [], [], {}
    for name, slices in (("raw", raw), ("normalised", norm)):
        start = time.time()
        rep = stable_semantic_change(slices, labels[0], labels[1], seeds=seeds,
                                     top_n=args.top, **kw)
        print(name, "done in", round(time.time() - start), "s; overlap", rep.top_overlap,
              "stable", len(rep.stable_words), flush=True)
        top = rep.words[:args.top]
        spelling = [w.word for w in top if w.word in SPELLING_VARIANTS]
        summary[name] = (rep.top_overlap, len(rep.stable_words), spelling)
        rows = [(w.word, f"{w.mean_rank:.1f}", f"{w.std_rank:.1f}", f"{w.mean_distance:.3f}",
                 f"{w.std_distance:.3f}", f"{w.seeds_in_top}/{len(seeds)}",
                 "yes" if w.stable else "") for w in top]
        md, htm = table(rows, ["word", "mean rank", "rank sd", "mean distance",
                               "distance sd", f"in top {args.top}", "stable"])
        parts_md.append(f"## Semantic change, {name} ({len(seeds)} seeds)\n\n{md}\n")
        parts_html.append(f"<h2>Semantic change, {name} ({len(seeds)} seeds)</h2>{htm}")
    # Frequency on lemmas of the normalised text (fast: counts only).
    both = [t for v in norm.values() for t in v]
    lemma_slices = {k: lemmatise_texts(v, both) for k, v in norm.items()}
    freq_spelling = {}
    for name, slices in (("raw forms", raw), ("normalised forms", norm),
                         ("lemmas of normalised", lemma_slices)):
        dia = Diachrony(min_count=1, stop_words=STOP, min_token_length=3).fit(slices, train=False)
        freq = dia.frequency_change(labels[0], labels[1], top_n=args.top, min_total=50)
        freq_spelling[name] = [r.word for r in freq if r.word in SPELLING_VARIANTS]
        md, htm = table([(r.word, f"{r.per_million_a:.0f}", f"{r.per_million_b:.0f}",
                          f"{r.log2_ratio:+.2f}", f"{r.g2:.0f}") for r in freq],
                        ["word", f"per million {labels[0]}", f"per million {labels[1]}",
                         "log2 ratio", "G2"])
        parts_md.append(f"## Frequency change, {name}\n\n{md}\n")
        parts_html.append(f"<h2>Frequency change, {name}</h2>{htm}")
    for name, found in freq_spelling.items():
        summary[f"frequency, {name}"] = (float("nan"), 0, found)
    head_md = ["# Diachrony stability: before and after normalisation", "",
               f"Seeds: {seeds}. Top list size: {args.top}. Paragraphs changed by the rules: "
               f"{changed}.", ""]
    rows = [(n, "-" if math.isnan(o) else f"{o:.2f}", "-" if n.startswith("frequency") else s,
             ", ".join(sp) or "-") for n, (o, s, sp) in summary.items()]
    md, htm = table(rows, ["variant", "mean Jaccard of per-seed top lists",
                           "stable words (in top in every seed)",
                           "spelling variants in the top list"])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".md").write_text("\n".join(head_md) + md + "\n\n" + "\n".join(parts_md),
                                           encoding="utf-8")
    args.out.with_suffix(".html").write_text(
        "<html><body><h1>Diachrony stability: before and after normalisation</h1>"
        f"<p>Seeds: {seeds}. Top list size: {args.top}.</p>{htm}{''.join(parts_html)}"
        "</body></html>\n", encoding="utf-8")
    print("written:", args.out.with_suffix(".md").resolve())


if __name__ == "__main__":
    main()
