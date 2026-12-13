"""great_tables adapter (publication tables).

Not a chart: the chart data is shown as a table with one row per x value and
one column per series (``plot_type`` is accepted for interface compatibility
and ignored; a histogram is shown as bin / count). ``plot`` returns the
``great_tables.GT``; ``save`` writes .html (a full page, or only the bare
``<table>`` fragment when the config has ``fragment: True``) and .tex (LaTeX
table, ``GT.as_latex``). PNG export needs a browser (selenium) and is not
supported.
"""

from ai_platform.common.visualization.base import VisualizationAdapter
from ai_platform.common.visualization.chart_data import (
    Chart,
    ChartAdapterBase,
    VisualizationError,
    histogram,
)


class GreatTablesAdapter(ChartAdapterBase, VisualizationAdapter):
    """Tables with great_tables."""

    LIBRARY = "great_tables"
    FORMATS = (".html", ".tex")

    def _setup(self) -> None:
        try:
            import pandas  # pylint: disable=import-outside-toplevel
            from great_tables import GT  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise VisualizationError(
                "GreatTablesAdapter requires: pip install great_tables") from exc
        self._gt, self._pd = GT, pandas  # pylint: disable=attribute-defined-outside-init

    def draw(self, chart: Chart):
        if chart.plot_type == "hist":
            columns = {"bin": None}
            for name, values in chart.series.items():
                edges, counts = histogram([float(v) for v in values], chart.bins)
                columns["bin"] = [f"{edges[i]:.3g} - {edges[i + 1]:.3g}" for i in range(chart.bins)]
                columns[name] = counts
        else:
            columns = {chart.xlabel or "x": list(chart.x)}
            columns.update({name: list(values) for name, values in chart.series.items()})
        table = self._gt(self._pd.DataFrame(columns))
        if chart.title:
            table = table.tab_header(title=chart.title)
        return table

    def export(self, figure, output_path: str, extension: str) -> None:
        if extension == "tex":
            text = figure.as_latex()
        else:
            text = figure.as_raw_html(make_page=not self.defaults.get("fragment", False))
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(text)
