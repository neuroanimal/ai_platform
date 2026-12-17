"""Build the static demo page of ai_platform (GitHub Pages) from the README scenarios.

Usage: python scripts/build_demo_page.py <pages_repo>/ai_platform

The code snippets and their output are copied from the README section "Example scenarios", where
they were pasted from real runs; nothing is invented here. Screenshots are read from
<out>/assets/ and attached to the cards named in SHOTS.
"""
# pylint: disable=line-too-long,unsubscriptable-object
import html
import re
import sys
from pathlib import Path

README = Path(__file__).resolve().parents[1] / "README.md"
REPO_URL = "https://github.com/neuroanimal/ai_platform"
BACK_URL = "https://neuroanimal.github.io/"

# card title -> list of (file, alt text, caption)
SHOTS = {
    "Keywords": [("st_keywords.png", "Streamlit page Keywords: a Polish sentence, method yake, and a table of extracted keywords with scores", "Streamlit app, page Keywords")],
    "PII detection and anonymization": [("st_pii.png", "Streamlit page PII in detect mode, listing an e-mail address, a URL and two phone number findings with scores", "Streamlit app, page PII")],
    "Charts": [("st_charts.png", "Streamlit page Charts drawing a line chart of five values with Altair", "Streamlit app, page Charts")],
    "REST API": [("rest_docs.png", "Interactive FastAPI documentation listing POST endpoints ocr, translate, zero-shot, keywords, analyze, kg-query, greedy, knapsack and lcs", "REST API, page /docs")],
    "Streamlit app": [("st_ocr.png", "Streamlit app start page with the sidebar listing the pages OCR, Translation, Zero-shot, Keywords, Linguistic analysis, PII, Documents and Charts", "Streamlit app, start page")],
}
REPORTS = [
    ("report_verified.png", "Verification matrix: a table of areas, items, status colours, dates and evidence", "Verification matrix (what was run live and what only with fakes)"),
    ("report_zero_shot.png", "Zero-shot benchmark table: six methods with accuracy, seconds per sentence, model size and wrong cases", "Zero-shot methods on 20 Polish sentences"),
    ("report_tool_calling.png", "Tool-calling benchmark tables per model and per framework", "Tool calling, harder cases"),
]
CSS = """
:root{--bg:#0f1216;--fg:#e8eaed;--muted:#a9b2bc;--accent:#7cc4ff;--accent2:#b39dff;--card:rgba(255,255,255,.045);--code:#161b22;--line:rgba(255,255,255,.12)}
@media (prefers-color-scheme:light){:root{--bg:#f7f8fa;--fg:#1d2127;--muted:#4f5862;--accent:#0b5cad;--accent2:#6a3fc8;--card:#fff;--code:#eef1f5;--line:rgba(0,0,0,.14)}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 "Segoe UI",system-ui,-apple-system,"Helvetica Neue",sans-serif}
main{max-width:1000px;margin:0 auto;padding:2.5rem 1.25rem 4rem}a{color:var(--accent)}a:focus-visible,summary:focus-visible{outline:3px solid var(--accent2);outline-offset:2px}
.skip{position:absolute;left:-999px}.skip:focus{left:1rem;top:1rem;background:var(--bg);padding:.4rem .8rem;z-index:9}
h1{font-size:clamp(2rem,5vw,2.8rem);margin:.2rem 0;background:linear-gradient(90deg,var(--accent),var(--accent2));-webkit-background-clip:text;background-clip:text;color:transparent}
h2{margin:2.6rem 0 .6rem;font-size:1.5rem;border-bottom:1px solid var(--line);padding-bottom:.3rem}
.lead{color:var(--muted);font-size:1.08rem;max-width:46rem}.top a{margin-right:1rem}
nav.toc{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:.8rem 1.2rem;margin:1.5rem 0}
nav.toc h2{font-size:1.1rem;margin:0 0 .4rem;border:0}nav.toc ul{margin:.2rem 0;padding-left:1.2rem;columns:2}nav.toc li{break-inside:avoid;margin:.1rem 0}
nav.toc ul ul{columns:1}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:1rem 1.2rem;margin:1rem 0}
.card h3{margin:0 0 .4rem;font-size:1.2rem}.card p{margin:.4rem 0;color:var(--muted)}
pre{background:var(--code);border-radius:8px;padding:.7rem .9rem;overflow-x:auto;font:13.5px/1.45 ui-monospace,Consolas,monospace;margin:.5rem 0}
.out{border-left:4px solid var(--accent2)}.lbl{font-size:.8rem;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin:.6rem 0 0}
figure{margin:.8rem 0}figure img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:8px;display:block}figcaption{color:var(--muted);font-size:.9rem;margin-top:.3rem}
footer{margin-top:3rem;color:var(--muted);font-size:.9rem}@media(max-width:640px){nav.toc ul{columns:1}}
"""


def slug(text):
    """Return an anchor id for a heading."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def inline(text):
    """Escape text and turn `code` and [a](b) into HTML."""
    t = html.escape(text)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', t)


def parse():
    """Parse README scenarios into [(group, intro, [card])]; card = (title, [("p"|"code"|"out", text)])."""
    lines = README.read_text(encoding="utf-8").split("\n")
    start = next(i for i, ln in enumerate(lines) if ln.startswith("### Classic machine learning"))
    end = next(i for i, ln in enumerate(lines) if ln.startswith("## Tutorials") or ln.startswith("## What exists"))
    groups, group, card, fence, buf = [], None, None, None, []
    for ln in lines[start:end]:
        if fence:
            if ln.startswith("```"):
                kind = "out" if fence == "text" else "code"
                card[1].append((kind, "\n".join(buf)))
                fence, buf = None, []
            else:
                buf.append(ln)
            continue
        if ln.startswith("```"):
            fence = ln[3:].strip() or "text"
            if card is None:
                card = (group[0], [])
                group[2].append(card)
            continue
        if ln.startswith("### "):
            group = (ln[4:].strip(), [], [])
            groups.append(group)
            card = None
        elif ln.startswith("#### ") or (group and group[0] == "Access points" and re.match(r"^\*\*.+\*\*", ln)):
            card = (re.sub(r"^#### |^\*\*|\*\*.*$", "", ln).strip() if ln.startswith("#### ") else re.match(r"^\*\*(.+?)\*\*", ln).group(1), [])
            group[2].append(card)
            rest = re.sub(r"^\*\*.+?\*\*\s*", "", ln) if ln.startswith("**") else ""
            if rest.strip():
                card[1].append(("p", rest.strip()))
        elif ln.strip() and group:
            (card[1] if card else group[1]).append(("p", ln.strip()) if card else ln.strip())
    return groups


def figure(out, file, alt, cap):
    """Return a figure element, or '' when the screenshot is missing."""
    if not (out / "assets" / file).exists():
        return ""
    return f'<figure><img src="assets/{file}" alt="{html.escape(alt)}" loading="lazy"><figcaption>{html.escape(cap)}</figcaption></figure>'


def main(out):
    """Write out/index.html."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    groups = parse()
    toc, body = [], []
    for g_title, g_intro, cards in groups:
        gid = slug(g_title)
        sub = "".join(f'<li><a href="#{slug(c[0])}">{html.escape(c[0].replace("`", ""))}</a></li>' for c in cards)
        toc.append(f'<li><a href="#{gid}">{html.escape(g_title)}</a><ul>{sub}</ul></li>')
        body.append(f'<section aria-labelledby="{gid}"><h2 id="{gid}">{html.escape(g_title)}</h2>')
        body += [f"<p>{inline(p)}</p>" for p in g_intro]
        for title, items in cards:
            cid = slug(title)
            parts = [f'<article class="card" aria-labelledby="{cid}"><h3 id="{cid}">{html.escape(title.replace("`", ""))}</h3>']
            for kind, text in items:
                if kind == "p":
                    parts.append(f"<p>{inline(text)}</p>")
                elif kind == "code":
                    parts.append(f'<p class="lbl">Code</p><pre><code>{html.escape(text)}</code></pre>')
                else:
                    parts.append(f'<p class="lbl">Output</p><pre class="out"><code>{html.escape(text)}</code></pre>')
            for f, a, c in SHOTS.get(title, []) + (SHOTS.get(title.split(" (")[0], []) if " (" in title else []):
                parts.append(figure(out, f, a, c))
            body.append("".join(parts) + "</article>")
        body.append("</section>")
    figs = "".join(figure(out, *r) for r in REPORTS)
    toc.append('<li><a href="#reports">Reports</a></li>')
    body.append(f'<section aria-labelledby="reports"><h2 id="reports">Reports</h2><p>Existing HTML reports of the repository, as screenshots.</p>{figs}</section>')
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Platform - demo</title><meta name="description" content="Static demo of ai_platform: runnable scenarios with their real output and screenshots.">
<style>{CSS}</style></head><body><a class="skip" href="#content">Skip to content</a>
<main><header><p class="top"><a href="{BACK_URL}">&larr; Portfolio</a><a href="{REPO_URL}">Source on GitHub</a></p>
<h1>AI Platform</h1>
<p class="lead">An all-purpose AI platform in Python: classical machine learning, deep learning, NLP, OCR, LLM adapters, RAG, vector databases, agent frameworks, evaluation, speech and charts, all behind small adapter contracts. Layers are strictly separated and every optional library is imported lazily.</p>
<p class="lead">This page is static. Each card shows the code and the output it really printed when it was run (no paid API was called); screenshots come from the Streamlit app, the REST docs and the repository's HTML reports. Try the <a href=\"interactive/\">interactive version</a>: parts of the platform running in your browser with Pyodide, no server (it downloads about 16 to 42 MB on first use, only after you press Run).</p></header>
<nav class="toc" aria-label="Contents"><h2>Contents</h2><ul>{"".join(toc)}</ul></nav>
<div id="content">{"".join(body)}</div>
<footer><p>Source, installation and the verification matrix: <a href="{REPO_URL}">{REPO_URL}</a>. Scenario sources are in <code>scripts/readme_scenarios/</code>.</p></footer></main></body></html>"""
    (out / "index.html").write_text(page, encoding="utf-8")
    print("written", out / "index.html", len(page), "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
