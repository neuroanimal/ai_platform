# pylint: disable=line-too-long,import-error,no-name-in-module
"""LaTeX output: pgf/pdf/PGFPlots charts and great_tables LaTeX/PNG (TeX and browser optional)."""

import importlib.util
import subprocess

import pytest

from ai_platform.common.visualization.chart_data import VisualizationError
from ai_platform.common.visualization.pgf_matplotlib_adapter import (
    PgfMatplotlibAdapter,
    find_tex_engine,
    latex_escape,
)

DATA = {"x": [1, 2, 3, 4], "series": {"model_a": [1, 2, 3, 5], "b%": [2, 1, 4, 3]}}
NEEDS_MPL = pytest.mark.skipif(not importlib.util.find_spec("matplotlib"), reason="matplotlib missing")
NEEDS_TEX = pytest.mark.skipif(find_tex_engine("lualatex") is None, reason="TeX (lualatex) not installed")


def _adapter(config=None):
    adapter = PgfMatplotlibAdapter()
    adapter.initialize(config or {})
    return adapter


def test_latex_escape():
    """Special characters are escaped."""
    assert latex_escape("a_b%&") == r"a\_b\%\&"


@pytest.mark.parametrize("plot_type", ["line", "scatter", "bar", "hist"])
def test_pgfplots_source_needs_no_tex(plot_type, tmp_path):
    """The PGFPlots .tex is written from the data alone."""
    adapter = _adapter()
    data = {"x": ["a", "b"], "series": {"s_1": [1, 2]}} if plot_type == "bar" else DATA
    adapter.plot(data, plot_type, title="T_1")
    adapter.save(str(tmp_path / "c.tex"))
    text = (tmp_path / "c.tex").read_text(encoding="utf-8")
    assert "\\begin{axis}" in text and "T\\_1" in text and "\\addplot" in text
    if plot_type == "bar":
        assert "symbolic x coords={a,b}" in text


def test_unsupported_format_and_not_initialized(tmp_path):
    """Wrong extension and use before initialize are errors."""
    with pytest.raises(VisualizationError, match="not initialized"):
        PgfMatplotlibAdapter().plot([1], "line")
    adapter = _adapter()
    adapter.plot([1, 2], "line")
    with pytest.raises(VisualizationError):
        adapter.save(str(tmp_path / "c.png"))


@NEEDS_MPL
def test_pgf_without_engine_raises(tmp_path):
    """A missing TeX engine gives a clear error."""
    adapter = _adapter({"texsystem": "no-such-engine"})
    adapter.plot([1, 2], "line")
    with pytest.raises(VisualizationError, match="not found"):
        adapter.save(str(tmp_path / "c.pgf"))


@NEEDS_MPL
@NEEDS_TEX
def test_pgf_pdf_and_document_compiles(tmp_path):
    """.pgf and .pdf are written and a document inputting .pgf and .tex compiles."""
    adapter = _adapter()
    adapter.plot(DATA, "line", title="Wyniki_1")
    for name in ("c.pgf", "c.pdf", "c.tex"):
        adapter.save(str(tmp_path / name))
    assert (tmp_path / "c.pdf").read_bytes()[:4] == b"%PDF"
    (tmp_path / "doc.tex").write_text(
        "\\documentclass{article}\\usepackage{pgf}\\usepackage{pgfplots}\\pgfplotsset{compat=1.18}\n"
        "\\begin{document}\\input{c.pgf}\\input{c.tex}\\end{document}\n", encoding="utf-8")
    run = subprocess.run(["lualatex", "-interaction=nonstopmode", "doc.tex"], cwd=tmp_path,
                         capture_output=True, text=True, timeout=240, check=False)
    assert run.returncode == 0, run.stdout[-800:]
    assert (tmp_path / "doc.pdf").exists()


@pytest.mark.skipif(not importlib.util.find_spec("great_tables"), reason="great_tables missing")
@NEEDS_TEX
def test_great_tables_latex_compiles(tmp_path):
    """GT.as_latex output compiles in a plain article document."""
    from ai_platform.common.visualization.great_tables_adapter import GreatTablesAdapter  # pylint: disable=import-outside-toplevel
    adapter = GreatTablesAdapter()
    adapter.initialize({})
    adapter.plot(DATA, "line", title="Tabela")
    adapter.save(str(tmp_path / "t.tex"))
    (tmp_path / "doc.tex").write_text(
        "\\documentclass{article}\\usepackage{booktabs,longtable,caption,colortbl,array,xcolor}\n"
        "\\begin{document}\\input{t.tex}\\end{document}\n", encoding="utf-8")
    run = subprocess.run(["lualatex", "-interaction=nonstopmode", "doc.tex"], cwd=tmp_path,
                         capture_output=True, text=True, timeout=240, check=False)
    assert run.returncode == 0, run.stdout[-800:]


@pytest.mark.skipif(not importlib.util.find_spec("great_tables"), reason="great_tables missing")
def test_great_tables_png_or_clear_error(tmp_path):
    """PNG is written when a Playwright browser works, otherwise VisualizationError."""
    from ai_platform.common.visualization.great_tables_adapter import GreatTablesAdapter  # pylint: disable=import-outside-toplevel
    adapter = GreatTablesAdapter()
    adapter.initialize({})
    adapter.plot(DATA, "line")
    try:
        adapter.save(str(tmp_path / "t.png"))
    except VisualizationError as exc:
        pytest.skip(f"no browser: {exc}")
    assert (tmp_path / "t.png").read_bytes()[:4] == b"\x89PNG"
