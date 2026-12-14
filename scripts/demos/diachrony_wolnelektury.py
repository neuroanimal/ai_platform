"""
Diachrony demo on Wolne Lektury texts: 16th-17th century Polish against 1880-1925.

Downloads 13 plain-text books (about 7.7 MB in total, sizes checked with HTTP HEAD on
2026-12-14) into ``--cache`` unless they are already there, cuts the licence footer
(after the ``-----`` line), and writes the top semantic and frequency changes as
Markdown and HTML. Wolne Lektury editions modernise the old spelling only in part,
so some "changes" are spelling, not meaning: read the result as candidates.

    python scripts/demos/diachrony_wolnelektury.py --top 40
"""
import argparse
import html
import urllib.request
from pathlib import Path

from ai_platform.backend.service_layer.ai_algorithms.text import (
    Corpus, Diachrony, Document, split_by_period)

URL = "https://wolnelektury.pl/media/book/txt/{slug}.txt"
# slug -> approximate year of writing (first edition or composition).
BOOKS = {
    "rej-zywot-czlowieka-poczciwego": 1568,
    "o-poprawie-rzeczypospolitej": 1551,
    "skarga-kazania-sejmowe": 1597,
    "stryjkowski-kronika-polska-litewska-zmudzka-i-wszystkiej-rusi": 1582,
    "dembolecki-pamietniki-o-lisowczykach": 1623,
    "potocki-transakcja-wojny-chocimskiej": 1670,
    "listy-jana-kazimierza-do-maryi-ludwiki-z-lat-1663-1665": 1664,
    "pamietniki": 1690,
    "bez-dogmatu": 1891,
    "lalka-tom-pierwszy": 1890,
    "lalka-tom-drugi": 1890,
    "ziemia-obiecana-tom-pierwszy": 1899,
    "przedwiosnie": 1924,
}
# A short list of Polish function words, so the ranking is about content words.
STOP = ("i w na z że się nie do to jak a o co ale by od po za już tak jest go mu mi ja "
        "ty on ona ich jej jego tym tej ten ta te przez dla bo ze we czy tylko też tego "
        "mnie sobie było był była być są jako gdy ani albo który która które aby iż lub "
        "nas was im je oni one tu tam pan pani").split()


def load(cache: Path) -> Corpus:
    """The books as a dated ``Corpus``, downloading the missing ones into ``cache``."""
    cache.mkdir(parents=True, exist_ok=True)
    docs = []
    for slug, year in BOOKS.items():
        path = cache / f"{slug}.txt"
        if not path.exists():
            with urllib.request.urlopen(URL.format(slug=slug), timeout=60) as response:
                path.write_bytes(response.read())
        text = path.read_text(encoding="utf-8").split("\n-----", 1)[0]
        # One document per paragraph, so word2vec sees sentence-sized contexts.
        for k, para in enumerate(p for p in text.split("\n\n") if p.strip()):
            docs.append(Document(f"{slug}#{k}", para, {"date": str(year), "source": slug}))
    return Corpus("wolnelektury", docs)


def write_report(out: Path, semantic, frequency, labels) -> None:
    """Markdown and HTML tables of both rankings."""
    a, b = labels
    md = [f"# Diachrony demo: {a} against {b}", "",
          "## Semantic change (cosine distance after Procrustes)", "",
          f"| word | distance | count {a} | count {b} |", "|---|---|---|---|"]
    md += [f"| {w.word} | {w.distance:.3f} | {w.count_a} | {w.count_b} |" for w in semantic]
    md += ["", "## Frequency change (G2, per million tokens)", "",
           f"| word | per million {a} | per million {b} | log2 ratio | G2 | p |",
           "|---|---|---|---|---|---|"]
    md += [f"| {r.word} | {r.per_million_a:.0f} | {r.per_million_b:.0f} | "
           f"{r.log2_ratio:+.2f} | {r.g2:.0f} | {r.p_value:.1e} |" for r in frequency]
    out.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    rows = "".join(f"<tr><td>{html.escape(w.word)}</td><td>{w.distance:.3f}</td>"
                   f"<td>{w.count_a}</td><td>{w.count_b}</td></tr>" for w in semantic)
    rows2 = "".join(f"<tr><td>{html.escape(r.word)}</td><td>{r.per_million_a:.0f}</td>"
                    f"<td>{r.per_million_b:.0f}</td><td>{r.log2_ratio:+.2f}</td>"
                    f"<td>{r.g2:.0f}</td><td>{r.p_value:.1e}</td></tr>" for r in frequency)
    out.with_suffix(".html").write_text(
        f"<html><body><h1>Diachrony demo: {a} against {b}</h1>"
        "<h2>Semantic change</h2><table border='1'><tr><th>word</th><th>distance</th>"
        f"<th>count {a}</th><th>count {b}</th></tr>{rows}</table>"
        "<h2>Frequency change</h2><table border='1'><tr><th>word</th>"
        f"<th>per million {a}</th><th>per million {b}</th><th>log2 ratio</th><th>G2</th>"
        f"<th>p</th></tr>{rows2}</table></body></html>\n", encoding="utf-8")


def main() -> None:
    """Load, fit, rank and write the report."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    parser.add_argument("--cache", type=Path, default=Path("/tmp/aip_diachrony"))
    parser.add_argument("--out", type=Path,
                        default=Path("scripts/demos/results/diachrony_wolnelektury"))
    parser.add_argument("--min-count", type=int, default=30)
    parser.add_argument("--top", type=int, default=30)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    report = split_by_period(load(args.cache), [1500, 1700, 1880, 1926])
    slices = {k: v for k, v in report.slices.items() if v}
    dia = Diachrony(vector_size=100, window=5, min_count=args.min_count, epochs=10,
                    stop_words=STOP, min_token_length=3, seed=args.seed).fit(slices)
    labels = list(slices)
    semantic = dia.semantic_change(labels[0], labels[1], top_n=args.top)
    frequency = dia.frequency_change(labels[0], labels[1], top_n=args.top, min_total=50)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_report(args.out, semantic, frequency, labels)
    print({k: len(v) for k, v in slices.items()}, "skipped", len(report.skipped))
    print("semantic:", [(w.word, round(w.distance, 3)) for w in semantic[:15]])
    print("frequency:", [(r.word, round(r.log2_ratio, 2)) for r in frequency[:15]])
    print("written:", args.out.with_suffix(".md").resolve(),
          args.out.with_suffix(".html").resolve())


if __name__ == "__main__":
    main()
