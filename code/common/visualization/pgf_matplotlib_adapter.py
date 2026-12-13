"""Matplotlib charts for LaTeX: ``.pgf`` (for ``\\input``), ``.pdf`` and PGFPlots ``.tex``.

``plot`` returns a ``matplotlib.figure.Figure`` drawn with the same code as the
Matplotlib adapter. ``save`` writes:

- ``.pgf``: the figure through Matplotlib's pgf backend, to be ``\\input`` in a
  LaTeX document (needs ``\\usepackage{pgf}`` there). Text is typeset by LaTeX.
- ``.pdf``: the same through the pgf backend, compiled by the TeX engine
  (``pgf.texsystem``, default ``lualatex``; config ``texsystem`` overrides it).
- ``.tex``: a native PGFPlots ``tikzpicture`` with the data as inline coordinate
  tables. It is produced from the ``Chart`` without Matplotlib or TeX, so it
  works on a machine with no TeX (the document that includes it needs
  ``\\usepackage{pgfplots}``).

TeX is looked up on PATH and in ``~/.TinyTeX/bin/x86_64-linux`` (TinyTeX in
user space); ``~/.bashrc`` is not touched. Missing TeX gives a
``VisualizationError`` for ``.pgf``/``.pdf``; ``.tex`` never needs it.
Labels are LaTeX-escaped (config ``raw_latex: True`` passes them as TeX source).
``text.usetex`` is off by default (config ``usetex: True`` turns it on).
"""

# pylint: disable=line-too-long
import os
import shutil
from dataclasses import replace

from ai_platform.common.visualization.base import VisualizationAdapter
from ai_platform.common.visualization.chart_data import (
    Chart,
    ChartAdapterBase,
    VisualizationError,
    histogram,
)

TINYTEX_BIN = os.path.expanduser("~/.TinyTeX/bin/x86_64-linux")

_LATEX_SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
                  "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
                  "^": r"\textasciicircum{}"}


def tex_path() -> str:
    """PATH with the TinyTeX directory appended when it exists (this process only)."""
    path = os.environ.get("PATH", "")
    if os.path.isdir(TINYTEX_BIN) and TINYTEX_BIN not in path.split(os.pathsep):
        path = path + os.pathsep + TINYTEX_BIN
    return path


def find_tex_engine(engine: str = "lualatex"):
    """Full path of the TeX engine or None; also makes TinyTeX visible to child processes."""
    os.environ["PATH"] = tex_path()
    return shutil.which(engine)


def latex_escape(text: str) -> str:
    """Escape LaTeX special characters in a label or title."""
    return "".join(_LATEX_SPECIAL.get(char, char) for char in str(text))


def pgfplots_source(chart: Chart) -> str:
    """Native PGFPlots ``tikzpicture`` for the chart (no matplotlib, no TeX needed)."""
    options = [f"width={chart.width / 100:.2f}in", f"height={chart.height / 100:.2f}in"]
    for key, text in (("title", chart.title), ("xlabel", chart.xlabel), ("ylabel", chart.ylabel)):
        if text:
            options.append(f"{key}={{{latex_escape(text)}}}")
    if len(chart.series) > 1:
        options.append("legend pos=north west")
    series, xs = chart.series, list(chart.x)
    if chart.plot_type == "hist":
        series = {}
        for name, values in chart.series.items():
            edges, counts = histogram([float(v) for v in values], chart.bins)
            xs = [(edges[i] + edges[i + 1]) / 2 for i in range(chart.bins)]
            series[name] = counts
        options.append("ybar")
        style = ""
    elif chart.plot_type == "bar":
        labels = [latex_escape(x) for x in xs]
        options += ["ybar", "symbolic x coords={" + ",".join(labels) + "}", "xtick=data"]
        xs, style = labels, ""
    else:
        style = "only marks" if chart.plot_type == "scatter" else "thick"
    lines = ["\\begin{tikzpicture}", "  \\begin{axis}[", "    " + ",\n    ".join(options) + "]"]
    for name, values in series.items():
        points = " ".join(f"({x},{v})" for x, v in zip(xs, values))
        lines.append(f"    \\addplot[{style}] coordinates {{{points}}};")
        lines.append(f"    \\addlegendentry{{{latex_escape(name)}}}")
    lines += ["  \\end{axis}", "\\end{tikzpicture}", ""]
    return "\n".join(lines)


class PgfMatplotlibAdapter(ChartAdapterBase, VisualizationAdapter):
    """Matplotlib charts exported for LaTeX (pgf, pdf) and PGFPlots source."""

    LIBRARY = "Matplotlib (pgf)"
    FORMATS = (".pgf", ".pdf", ".tex")

    def _setup(self) -> None:
        try:
            from matplotlib.figure import Figure  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise VisualizationError("PgfMatplotlibAdapter requires: pip install matplotlib") from exc
        self._figure_cls = Figure  # pylint: disable=attribute-defined-outside-init

    def draw(self, chart: Chart):
        """Same drawing as the Matplotlib adapter; text is LaTeX-escaped unless ``raw_latex`` is set."""
        from ai_platform.common.visualization.matplotlib_adapter import draw_on_axes  # pylint: disable=import-outside-toplevel
        if not self.defaults.get("raw_latex", False):
            # The pgf backend hands text to TeX unchanged, so "_" or "%" would break the build.
            chart = replace(chart, title=latex_escape(chart.title), xlabel=latex_escape(chart.xlabel),
                            ylabel=latex_escape(chart.ylabel),
                            x=[latex_escape(v) if isinstance(v, str) else v for v in chart.x],
                            series={latex_escape(k): v for k, v in chart.series.items()})
        figure = self._figure_cls(figsize=(chart.width / 100, chart.height / 100))
        draw_on_axes(figure.add_subplot(111), chart)
        return figure

    def export(self, figure, output_path: str, extension: str) -> None:
        """``.tex`` from the chart; ``.pgf`` and ``.pdf`` through the pgf backend."""
        if extension == "tex":
            with open(output_path, "w", encoding="utf-8") as handle:
                handle.write(pgfplots_source(self.chart))
            return
        engine = self.defaults.get("texsystem", "lualatex")
        if not find_tex_engine(engine):
            raise VisualizationError(
                f"{engine} not found on PATH or in {TINYTEX_BIN}: install TeX (TinyTeX) for .{extension}")
        import matplotlib  # pylint: disable=import-outside-toplevel
        from matplotlib.backends.backend_pgf import FigureCanvasPgf  # pylint: disable=import-outside-toplevel
        params = {"pgf.texsystem": engine, "text.usetex": bool(self.defaults.get("usetex", False)),
                  "pgf.rcfonts": False}
        try:
            with matplotlib.rc_context(params):
                FigureCanvasPgf(figure)
                figure.savefig(output_path, backend="pgf")
        except Exception as exc:  # pylint: disable=broad-exception-caught
            raise VisualizationError(f"pgf export failed: {exc}") from exc
