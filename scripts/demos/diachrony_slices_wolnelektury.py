"""
Diachrony over three centuries with a bootstrap over documents and a genre baseline.

Corpus: Polish originals (language ``pol``, no translators) of Wolne Lektury, picked by the
EPOCH of the catalogue as a proxy of the date (the API has no year): Barok = 17th century,
Oświecenie = 18th, Romantyzm + Pozytywizm = 19th. A book is placed by its epoch, not by its
year of writing, so the slices are fuzzy at the edges. Only the kind ``Epika`` is used for
the three slices, so that genre is the same in all of them; every slice is cut to the same
text budget (``--budget`` bytes).

Baseline of "change" without a change of period: inside the 19th century (Romantyzm only)
Epika is compared with Liryka and with Dramat, with the same method and the same budget.

Every comparison is bootstrapped over paragraphs, and over books (the stricter unit).

    python scripts/demos/diachrony_slices_wolnelektury.py --boot 20
"""
# pylint: disable=too-many-positional-arguments
import argparse
import concurrent.futures as cf
import html
import json
import random
import re
import time
import urllib.request
from pathlib import Path

from ai_platform.backend.service_layer.ai_algorithms.text import (
    beyond_baseline, bootstrap_semantic_change, normalise_spelling)

API = "https://wolnelektury.pl/api/"
EPOCHS = ["barok", "oswiecenie", "romantyzm", "pozytywizm"]
STOP = ("i w na z że się nie do to jak a o co ale by od po za już tak jest go mu mi ja "
        "ty on ona ich jej jego tym tej ten ta te przez dla bo ze we czy tylko też tego "
        "mnie sobie było był była być są jako gdy ani albo który która które aby iż lub "
        "nas was im je oni one tu tam pan pani").split()


def fetch(url: str, path: Path, head: bool = False):
    """Download ``url`` into ``path`` once (HEAD returns the size instead)."""
    if head:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=60) as response:
            return int(response.headers["Content-Length"])
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as response:
            path.write_bytes(response.read())
    return path


def catalogue(cache: Path) -> list:
    """Polish originals of the four epochs with kind, epoch and size (HEAD, cached)."""
    meta_path = cache / "meta.json"
    if meta_path.exists():
        return json.loads(meta_path.read_text(encoding="utf-8"))
    meta = []
    for epoch in EPOCHS:
        listing = json.loads(fetch(f"{API}epochs/{epoch}/books/", cache / f"{epoch}.json")
                             .read_text(encoding="utf-8"))
        with cf.ThreadPoolExecutor(6) as pool:
            details = list(pool.map(lambda b: json.loads(fetch(
                f"{API}books/{b['slug']}/", cache / "det" / f"{b['slug']}.json")
                .read_text(encoding="utf-8")), listing))
        for book, det in zip(listing, details):
            if det.get("language") == "pol" and not det.get("translators") and det.get("txt"):
                meta.append({"slug": book["slug"], "epoch": epoch, "kind": book["kind"],
                             "author": book["author"], "title": book["title"],
                             "txt": det["txt"]})
    with cf.ThreadPoolExecutor(8) as pool:
        sizes = list(pool.map(lambda m: fetch(m["txt"], cache, head=True), meta))
    for m, size in zip(meta, sizes):
        m["size"] = size
    meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return meta


def pick(meta, epochs, kind, budget, seed, max_book):
    """Books of the given epochs and kind, shuffled, until ``budget`` bytes are reached."""
    pool = [m for m in meta if m["epoch"] in epochs and m["kind"] == kind
            and 0 < m["size"] <= max_book]
    random.Random(seed).shuffle(pool)
    chosen, total = [], 0
    for m in pool:
        if total >= budget:
            break
        chosen.append(m)
        total += m["size"]
    return chosen, total


def paragraphs(books, cache: Path):
    """Normalised paragraphs and the book each one comes from."""
    texts, groups = [], []
    for m in books:
        path = fetch(m["txt"], cache / "txt" / f"{m['slug']}.txt")
        raw = path.read_text(encoding="utf-8").split("\n-----", 1)[0]
        for para in re.split(r"\n\s*\n", raw):
            if len(para.split()) >= 3:
                texts.append(normalise_spelling(para))
                groups.append(m["slug"])
    return texts, groups


def table(rows, head):
    """Markdown and HTML of a table."""
    md = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    htm = ("<table border='1'><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in head)
           + "</tr>" + "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r)
                               + "</tr>" for r in rows) + "</table>")
    return "\n".join(md), htm


def word_rows(words, limit):
    """Table rows of the best ``limit`` words of a report."""
    return [(w.word, f"{w.mean_rank:.1f}", f"{w.std_rank:.1f}", f"{w.mean_distance:.3f}",
             f"{w.share_in_top:.2f}", "yes" if w.stable else "") for w in words[:limit]]


def main() -> None:  # pylint: disable=too-many-locals,too-many-statements
    """Build the slices, run the bootstraps, write the report."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    parser.add_argument("--cache", type=Path, default=Path("/tmp/aip_diachrony41"))
    parser.add_argument("--out", type=Path, default=Path("doc/report/diachrony_slices"))
    parser.add_argument("--boot", type=int, default=20)
    parser.add_argument("--top", type=int, default=30)
    parser.add_argument("--budget", type=int, default=2_300_000)
    parser.add_argument("--max-book", type=int, default=900_000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    meta = catalogue(args.cache)
    spec = {"17th (Barok)": (["barok"], "Epika"),
            "18th (Oświecenie)": (["oswiecenie"], "Epika"),
            "19th (Romantyzm, Pozytywizm)": (["romantyzm", "pozytywizm"], "Epika"),
            "19th Epika": (["romantyzm"], "Epika"),
            "19th Liryka": (["romantyzm"], "Liryka"),
            "19th Dramat": (["romantyzm"], "Dramat")}
    slices, groups, sizes = {}, {}, []
    for label, (epochs, kind) in spec.items():
        books, total = pick(meta, epochs, kind, args.budget, args.seed, args.max_book)
        slices[label], groups[label] = paragraphs(books, args.cache)
        sizes.append((label, kind, len(books), len(slices[label]),
                      sum(len(t.split()) for t in slices[label]), f"{total / 1e6:.2f}"))
        print(sizes[-1], flush=True)
    labels = list(spec)
    transitions = [(labels[0], labels[1]), (labels[1], labels[2])]
    baselines = [("19th Epika", "19th Liryka"), ("19th Epika", "19th Dramat")]
    kw = {"vector_size": 100, "window": 5, "min_count": 30, "epochs": 10,
          "stop_words": STOP, "min_token_length": 3}
    results = {}
    for unit, grp in (("paragraph", None), ("book", groups)):
        start = time.time()
        results[unit] = bootstrap_semantic_change(
            slices, transitions + baselines, n_boot=args.boot, top_n=args.top, seed=args.seed,
            groups=grp, **kw)
        print(unit, "bootstrap done in", round(time.time() - start), "s", flush=True)

    md = ["# Diachrony over three centuries: bootstrap over documents and genre baseline", "",
          f"Wolne Lektury, Polish originals, epoch as proxy of the date. {args.boot} replicates "
          f"per unit, top {args.top}, a word is stable when it is in the top list in at least "
          "80 % of the replicates. Spelling normalised (`normalise_spelling`), no lemmas.", "",
          "## Slices (equal text budget)", ""]
    htm = ["<html><body><h1>Diachrony over three centuries</h1>"]
    t_md, t_html = table(sizes, ["slice", "kind", "books", "paragraphs", "tokens", "MB"])
    md.append(t_md)
    htm.append(f"<h2>Slices</h2>{t_html}")
    verdict = {}
    for unit, res in results.items():
        base_reps = [res[b] for b in baselines]
        base_overlap = max(r.top_overlap for r in base_reps)
        summary = []
        for pair in transitions + baselines:
            rep = res[pair]
            beyond = beyond_baseline(rep, base_reps) if pair in transitions else []
            summary.append((f"{pair[0]} -> {pair[1]}",
                            "transition" if pair in transitions else "baseline",
                            f"{rep.top_overlap:.2f}", f"{rep.rank_correlation:.2f}",
                            len(rep.stable_words), len(beyond)))
        s_md, s_html = table(summary, ["comparison", "role", "top overlap", "rank rho",
                                       "stable words", "stable beyond baseline"])
        md += ["", f"## Bootstrap over {unit}s: summary", "", s_md]
        htm.append(f"<h2>Bootstrap over {unit}s: summary</h2>{s_html}")
        ok = all(res[p].top_overlap > base_overlap and len(beyond_baseline(res[p], base_reps)) >= 5
                 for p in transitions)
        verdict[unit] = ok
        for pair in transitions + baselines:
            rep = res[pair]
            shown = sorted(rep.words, key=lambda w: (-w.share_in_top, w.mean_rank))
            title = ("the 15 words most often in the top list; 'stable' = in it in at least "
                     "80 % of the replicates (none is listed as stable when the column is empty)")
            w_md, w_html = table(word_rows(shown, 15), [
                "word", "mean rank", "rank sd", "mean distance", f"share in top {args.top}",
                "stable"])
            md += ["", f"### {pair[0]} -> {pair[1]} ({unit}): {title}", "", w_md]
            htm.append(f"<h3>{html.escape(pair[0])} -&gt; {html.escape(pair[1])} ({unit}): "
                       f"{title}</h3>{w_html}")
    supports = all(verdict.values())
    text = (f"supports_diachronic = {supports}. Rule: for both transitions the top-list overlap "
            "must exceed the best genre baseline and at least 5 stable words must lie beyond "
            f"the baseline, in both bootstrap units. Per unit: {verdict}.")
    md[2:2] = ["", "**Decision:** " + text]
    htm.insert(1, f"<p><b>Decision:</b> {html.escape(text)}</p>")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    args.out.with_suffix(".html").write_text("".join(htm) + "</body></html>\n", encoding="utf-8")
    print(text)
    print("written:", args.out.with_suffix(".md").resolve(),
          args.out.with_suffix(".html").resolve())


if __name__ == "__main__":
    main()
