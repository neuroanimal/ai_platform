#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Overview of several benchmark runs in one report (HTML + Markdown).

Joins, per model:

- LLM benchmark reports of the time-budget protocol (``llm_benchmark_*.json``)
  with their screenings (``*_screening.json`` beside them): correct answers
  per language (``candidate_correct*``; a human verdict, where given, wins),
  median and p90 seconds, median time to the first token, stops by the time
  limit and by loop detection, the run window (UTC), and how many English
  answers came back in Polish;
- agent-RAG reports (``agent_rag_*.json``): correct / tasks per variant.

Usage::

    python3 -m ai_platform.backend.ui_layer.cli.benchmark_overview_cli \\
        --llm results/llm_benchmark_a.json results/llm_benchmark_b.json \\
        --agent-rag results/agent_rag_v2_x.json \\
        --out doc/report/benchmarks/2026-11-25/overview --title "..."

Screening is a rule-based pre-assessment, not a verdict; the report says so.
"""

import argparse
import html
import json
import re
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Sequence

from ai_platform.backend.ui_layer.cli.benchmark_report_rendering import (
    CAVEAT,
    html_table,
    md_table,
)

#: Polish letters, or frequent Polish words, in an answer to an English question.
_POLISH = re.compile(r"[ąćęłńśźżĄĆĘŁŃŚŹŻ]|\b(jest|wynosi|wynik|odpowiedź|więc|że)\b",
                     re.IGNORECASE)

LLM_COLUMNS = [("model", "Model"), ("pl_correct", "PL correct"), ("en_correct", "EN correct"),
               ("total", "Total"), ("pl_median", "PL median s"), ("en_median", "EN median s"),
               ("p90", "p90 s"), ("first_token", "First token median s"),
               ("time_limit", "Time limit stops"), ("loops", "Loop stops"),
               ("en_in_polish", "EN answers in Polish"), ("window", "Run window UTC")]
RAG_COLUMNS = [("model", "Model"), ("rag", "rag"), ("agent_search", "agent_search"),
               ("agent_search_calc", "agent_search_calc"),
               ("search_first_calc", "search_first_calc"), ("best", "Best"),
               ("rag_seconds", "rag mean s"), ("source", "Report")]


def _load(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _correct(row: Dict[str, Any]) -> bool:
    screening = row.get("automatic_assessment", {}).get("answer_screening", {})
    if screening.get("human_verdict"):
        return screening["human_verdict"] == "correct"
    return str(screening.get("status", "")).startswith("candidate_correct")


def _median(values: Sequence[float]) -> Any:
    return round(statistics.median(values), 1) if values else None


def llm_rows(paths: Sequence[Path]) -> List[Dict[str, Any]]:  # pylint: disable=too-many-locals
    """One row per model from LLM benchmark reports and their screenings."""
    rows = []
    for path in paths:
        report = _load(path)
        screening_path = path.with_name(path.stem + "_screening.json")
        screened = {(r["model"], r["language"], r["test_id"], r["run_index"]): r
                    for r in _load(screening_path).get("results", [])} \
            if screening_path.exists() else {}
        by_model: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for record in report["results"]:
            by_model[record["model"]].append(record)
        for model in report["models"]:
            records = by_model.get(model, [])
            row: Dict[str, Any] = {"model": model, "source": path.name}
            total = 0
            for language in ("pl", "en"):
                own = [r for r in records if r["language"] == language]
                good = sum(_correct(screened.get((model, language, r["test_id"],
                                                  r["run_index"]), {})) for r in own)
                total += good
                row[f"{language}_correct"] = f"{good}/{len(own)}"
                row[f"{language}_median"] = _median([r["elapsed_seconds"] for r in own])
            row["total"] = total
            row["p90"] = (round(statistics.quantiles([r["elapsed_seconds"] for r in records],
                                                     n=10)[-1], 1)
                          if len(records) > 1 else None)
            row["first_token"] = _median([r["timing"]["first_token_seconds"] for r in records
                                          if r.get("timing", {}).get("first_token_seconds")
                                          is not None])
            row["time_limit"] = sum(r.get("finish_reason") == "time_limit" for r in records)
            row["loops"] = sum(r.get("finish_reason") == "loop" for r in records)
            english = [r for r in records if r["language"] == "en"]
            polish = sum(bool(_POLISH.search(r.get("answer") or "")) for r in english)
            row["en_in_polish"] = f"{polish}/{len(english)}"
            sent = sorted(r["timing"]["request_sent_utc"] for r in records if r.get("timing"))
            done = sorted(r["timing"]["finished_utc"] for r in records if r.get("timing"))
            row["window"] = f"{sent[0][:16]} to {done[-1][11:16]}" if sent else ""
            rows.append(row)
    return sorted(rows, key=lambda r: -r["total"])


def rag_rows(paths: Sequence[Path]) -> List[Dict[str, Any]]:
    """One row per model from agent-RAG reports; the newest report given last wins."""
    rows: Dict[str, Dict[str, Any]] = {}
    for path in paths:
        report = _load(path)
        for entry in report.get("summary", []):
            row = rows.setdefault(entry["model"], {"model": entry["model"]})
            row[entry["variant"]] = f"{entry['correct']}/{entry['tasks']}"
            row.setdefault("_scores", {})[entry["variant"]] = entry["correct"]
            if entry["variant"] == "rag":
                row["rag_seconds"] = entry.get("mean_seconds")
            row["source"] = f"{path.name} (prompt {report.get('prompt')})"
    for row in rows.values():
        scores = row.pop("_scores")
        best = max(scores.values())
        row["best"] = f"{best} ({', '.join(v for v, s in scores.items() if s == best)})"
    return sorted(rows.values(), key=lambda r: -int(r["best"].split()[0]))


def render(title: str, notes: Sequence[str], llm: List[Dict[str, Any]],
           rag: List[Dict[str, Any]]) -> Dict[str, str]:
    """HTML and Markdown versions of the overview."""
    esc = html.escape
    page = [f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f"<title>{esc(title)}</title><style>table{{border-collapse:collapse;margin:1em 0}}"
            "th,td{border:1px solid #999;padding:3px 6px;text-align:left}</style></head><body>",
            f"<h1>{esc(title)}</h1>", f"<p>{esc(CAVEAT)}</p>", "<ul>"]
    page += [f"<li>{esc(note)}</li>" for note in notes] + ["</ul>"]
    page.append(html_table("Bilingual reasoning, 16 tasks x 2 runs per language",
                           LLM_COLUMNS, llm))
    page.append(html_table("Agent-RAG, 11 tasks per variant", RAG_COLUMNS, rag))
    page.append("</body></html>")
    markdown = [f"# {title}", "", CAVEAT, ""] + [f"- {note}" for note in notes]
    markdown += ["", "## Bilingual reasoning (16 tasks x 2 runs per language)", "",
                 md_table(LLM_COLUMNS, llm), "", "## Agent-RAG (11 tasks per variant)", "",
                 md_table(RAG_COLUMNS, rag), ""]
    return {"html": "\n".join(page) + "\n", "md": "\n".join(markdown)}


def main(argv: Sequence[str] = None) -> int:
    """Command line entry point."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    parser.add_argument("--llm", nargs="+", type=Path, default=[])
    parser.add_argument("--agent-rag", nargs="*", type=Path, default=[])
    parser.add_argument("--out", type=Path, required=True, help="path without extension")
    parser.add_argument("--title", default="Benchmark overview")
    parser.add_argument("--note", action="append", default=[], help="line for the notes list")
    args = parser.parse_args(argv)
    llm, rag = llm_rows(args.llm), rag_rows(args.agent_rag)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for suffix, text in render(args.title, args.note, llm, rag).items():
        target = args.out.with_suffix(f".{suffix}")
        target.write_text(text, encoding="utf-8")
        print(f"written: {target.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
