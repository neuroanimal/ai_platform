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

    kg = sub.add_parser("kg-query", help="SPARQL SELECT on a Turtle file")
    kg.add_argument("ttl")
    kg.add_argument("sparql")
    return parser


def run(args: argparse.Namespace) -> dict:
    """Run the chosen operation and return its result dictionary."""
    command = args.command
    if command == "ocr":
        return operations.ocr(args.image, args.engine, args.lang, args.handwriting, args.segment)
    if command == "kg-query":
        return operations.kg_query(args.ttl, args.sparql)
    text = operations.read_text(args.text, args.file)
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
