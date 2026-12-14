"""Command line for the ai_algorithms modules (no Python needed).

    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli ocr scan.png --engine tesseract
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli ocr line.png --handwriting
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli translate --source pl \
        --target en "Dzień dobry"
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli zero-shot \
        --labels sport,ekonomia "Bank podniósł stopy."
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli keywords -f text.txt --top 5
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli analyze --language pl \
        "Ala ma kota."
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli kg-query graph.ttl \
        "SELECT ?s WHERE { ?s ?p ?o }"

    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli knapsack --values 60,100,120 \
        --weights 10,20,30 --capacity 50
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli lcs AGGTAB GXTXAYB
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli pii --language pl --anonymize \
        "PESEL 44051401359"
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli documents report.pdf
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli perceptron \
        "[[0,0],[0,1],[1,0],[1,1]]" "[0,0,0,1]"
    python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli clip a.jpg b.jpg --labels cat,dog

Also: greedy, viterbi, rnn, simclr (data as JSON text, or ``@file.json``).

Plain text by default, ``--json`` for machine output. Exit code 0 = ok, 1 = the
operation failed (missing model or library, bad file), 2 = bad arguments.
"""

import argparse
import json
import sys
from typing import Optional

from ai_platform.backend.service_layer.ai_algorithms import operations


def _add_text_arguments(parser: argparse.ArgumentParser) -> None:
    """``text`` positional (optional) and ``-f FILE`` shared by the text commands."""
    parser.add_argument("text", nargs="?", help="the text (or use -f)")
    parser.add_argument("-f", "--file", help="read the text from FILE ('-' = standard input)")


def _add_algorithm_parsers(sub) -> None:  # pylint: disable=too-many-statements
    """Subcommands of the classic algorithms, perceptron, RNN, CLIP, SimCLR, PII and documents."""
    gr = sub.add_parser("greedy", help="greedy forward feature selection")
    gr.add_argument("X", help="JSON matrix (rows = samples), or @file.json")
    gr.add_argument("y", help="JSON list of labels, or @file.json")
    gr.add_argument("--n-features", type=int, help="stop after this many features")
    gr.add_argument("--cv", type=int, default=3)
    gr.add_argument("--min-gain", type=float, default=0.0)

    ks = sub.add_parser("knapsack", help="0/1 knapsack")
    ks.add_argument("--values", required=True, help="JSON list, e.g. 60,100,120 or [60,100]")
    ks.add_argument("--weights", required=True)
    ks.add_argument("--capacity", type=float, required=True)
    ks.add_argument("--method", default="dp", choices=["dp", "greedy"])

    lc = sub.add_parser("lcs", help="longest common subsequence of two strings")
    lc.add_argument("a")
    lc.add_argument("b")

    vi = sub.add_parser("viterbi", help="most probable hidden-state path of an HMM")
    vi.add_argument("--obs", required=True, help="JSON list of observation indices")
    vi.add_argument("--start", required=True, help="JSON start probabilities (S)")
    vi.add_argument("--trans", required=True, help="JSON transition matrix (S x S)")
    vi.add_argument("--emit", required=True, help="JSON emission matrix (S x O)")

    pe = sub.add_parser("perceptron", help="Rosenblatt perceptron")
    pe.add_argument("X", help="JSON matrix, or @file.json")
    pe.add_argument("y", help="JSON list of labels, or @file.json")
    pe.add_argument("--predict", help="JSON matrix of rows to classify")
    pe.add_argument("--lr", type=float, default=1.0)
    pe.add_argument("--max-epochs", type=int, default=100)

    rn = sub.add_parser("rnn", help="RNN / GRU / LSTM sequence classifier (torch)")
    rn.add_argument("X", help="JSON list of sequences, or @file.json")
    rn.add_argument("y", help="JSON list of labels, or @file.json")
    rn.add_argument("--predict", help="JSON list of sequences to classify")
    rn.add_argument("--cell", default="gru", choices=["rnn", "gru", "lstm"])
    rn.add_argument("--hidden", type=int, default=32)
    rn.add_argument("--epochs", type=int, default=30)

    cl = sub.add_parser("clip", help="CLIP: classify images into labels, or search by text")
    cl.add_argument("images", nargs="+", help="image files")
    cl.add_argument("--labels", help="comma-separated labels (classification)")
    cl.add_argument("--query", help="text to search for (search)")
    cl.add_argument("--top", type=int, default=5)
    cl.add_argument("--model", help="CLIP model instead of the default")

    sc = sub.add_parser("simclr", help="SimCLR pre-training on images, prints embeddings (torch)")
    sc.add_argument("X", help="JSON array (N,H,W) or (N,C,H,W), or @file.json")
    sc.add_argument("--epochs", type=int, default=10)
    sc.add_argument("--embedding", type=int, default=16)

    pi = sub.add_parser("pii", help="detect or anonymise personal data")
    pi.add_argument("--language", default="pl", choices=["pl", "en"])
    pi.add_argument("--anonymize", action="store_true")
    pi.add_argument("--operator", default="replace", choices=["replace", "mask", "hash"])
    pi.add_argument("--entities", help="comma-separated entity types (default: all)")
    _add_text_arguments(pi)

    do = sub.add_parser("documents", help="document (PDF, DOCX, ...; path or URL) to Markdown")
    do.add_argument("source")


def build_parser() -> argparse.ArgumentParser:
    """The argument parser with one subcommand per operation."""
    parser = argparse.ArgumentParser(
        prog="ai_algorithms_cli", description=__doc__.split("\n", maxsplit=1)[0])
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    sub = parser.add_subparsers(dest="command", required=True)

    ocr = sub.add_parser("ocr", help="text of an image")
    ocr.add_argument("image")
    ocr.add_argument("--engine", default="tesseract", choices=["tesseract", "easyocr", "paddleocr"])
    ocr.add_argument("--lang", default="pol+eng", help="Tesseract language codes")
    ocr.add_argument("--handwriting", action="store_true", help="use TrOCR handwriting model")
    ocr.add_argument("--segment", action="store_true", help="handwriting: split into lines first")

    tr = sub.add_parser("translate", help="machine translation")
    tr.add_argument("--source", required=True, help="source language, e.g. pl")
    tr.add_argument("--target", required=True, help="target language, e.g. en")
    tr.add_argument("--backend", default="marian", choices=["marian", "argos"])
    tr.add_argument("--model", help="model of the backend (e.g. a MarianMT repository id)")
    _add_text_arguments(tr)

    zs = sub.add_parser("zero-shot", help="classify a text into labels without training")
    zs.add_argument("--labels", required=True, help="comma-separated labels")
    zs.add_argument("--method", default="embedding", choices=["embedding", "nli"])
    zs.add_argument("--multi-label", action="store_true")
    zs.add_argument("--model", help="embedding / NLI model instead of the default of the method")
    _add_text_arguments(zs)

    kw = sub.add_parser("keywords", help="keywords of a text")
    kw.add_argument("--method", default="yake", choices=["yake", "keybert"])
    kw.add_argument("--top", type=int, default=10)
    kw.add_argument("--language", default="pl")
    _add_text_arguments(kw)

    an = sub.add_parser("analyze", help="spaCy (and Morfeusz for pl) analysis")
    an.add_argument("--language", default="pl")
    _add_text_arguments(an)

    _add_algorithm_parsers(sub)

    kg = sub.add_parser("kg-query", help="SPARQL SELECT on a Turtle file")
    kg.add_argument("ttl")
    kg.add_argument("sparql")
    return parser


def _csv_or_json(value: str):
    """A JSON list, or a bare comma-separated list of numbers (``60,100,120``)."""
    return operations.load_json(value if value.lstrip().startswith(("[", "@")) else f"[{value}]")


def _clip(args: argparse.Namespace) -> dict:
    """CLIP command: ``--labels`` classifies, ``--query`` searches."""
    labels = [x.strip() for x in args.labels.split(",") if x.strip()] if args.labels else None
    return operations.clip(args.images, labels, args.query, args.top, args.model)


_DIRECT = {
    "greedy": lambda a: operations.greedy_select(a.X, a.y, a.n_features, a.cv, a.min_gain),
    "knapsack": lambda a: operations.knapsack(_csv_or_json(a.values), _csv_or_json(a.weights),
                                              a.capacity, a.method),
    "lcs": lambda a: operations.lcs(a.a, a.b),
    "viterbi": lambda a: operations.viterbi(_csv_or_json(a.obs), _csv_or_json(a.start),
                                          a.trans, a.emit),
    "perceptron": lambda a: operations.perceptron(a.X, a.y, a.predict, a.lr, a.max_epochs),
    "rnn": lambda a: operations.rnn(a.X, a.y, a.predict, a.cell, a.hidden, a.epochs),
    "clip": _clip,
    "simclr": lambda a: operations.simclr(a.X, a.epochs, a.embedding),
    "documents": lambda a: operations.documents(a.source),
}


def run(args: argparse.Namespace) -> dict:  # pylint: disable=too-many-return-statements
    """Run the chosen operation and return its result dictionary."""
    command = args.command
    if command == "ocr":
        return operations.ocr(args.image, args.engine, args.lang, args.handwriting, args.segment)
    if command == "kg-query":
        return operations.kg_query(args.ttl, args.sparql)
    if command in _DIRECT:
        return _DIRECT[command](args)
    text = operations.read_text(args.text, args.file)
    if command == "pii":
        entities = [x.strip() for x in args.entities.split(",") if x.strip()] \
            if args.entities else None
        return operations.pii(text, args.language, args.anonymize, args.operator, entities)
    if command == "translate":
        return operations.translate([text], args.source, args.target, args.backend,
                                    args.model)
    if command == "zero-shot":
        labels = [x.strip() for x in args.labels.split(",") if x.strip()]
        if not labels:
            raise ValueError("--labels needs at least one label")
        return operations.zero_shot([text], labels, args.method, args.multi_label,
                                  args.model)
    if command == "keywords":
        return operations.keywords(text, args.method, args.top, args.language)
    return operations.analyze(text, args.language)


def main(argv: Optional[list] = None) -> int:
    """Entry point; see the module docstring for exit codes."""
    args = build_parser().parse_args(argv)
    try:
        result = run(args)
    except (ValueError, ImportError, OSError, RuntimeError) as exc:
        print(f"{args.command}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str) if args.json
          else operations.format_plain(args.command, result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
