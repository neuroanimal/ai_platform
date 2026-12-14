"""datapane adapter (report page with the chart data as a table).

Not a chart: like ``great_tables`` the data is shown as a table (one row per x
value and one column per series; a histogram as bin / count), wrapped in a
``datapane.View`` with the title as a heading. ``plot`` returns the
``datapane.View``; ``save`` writes .html through ``datapane.save_report``.

datapane (0.17, unmaintained) installs only on Python <= 3.11, so it lives in
``~/repo/.venv.ai311`` (see ``PYTHON_VERSIONS.md``). The saved page embeds the
data, but its JavaScript and CSS are loaded from ``datapane-cdn.com`` when the
page is opened, so it needs network access and renders only while that CDN is
still served: the file content is checked by the tests, the rendering is not.
"""

from ai_platform.common.visualization.base import VisualizationAdapter
from ai_platform.common.visualization.chart_data import (
    Chart,
    ChartAdapterBase,
    VisualizationError,
    histogram,
)


class DatapaneAdapter(ChartAdapterBase, VisualizationAdapter):
    """Report pages with datapane."""

    LIBRARY = "datapane"
    FORMATS = (".html",)

    def _setup(self) -> None:
        try:
            import pandas  # pylint: disable=import-outside-toplevel
            import datapane  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise VisualizationError(
                "DatapaneAdapter requires: pip install datapane (Python <= 3.11)") from exc
        self._dp, self._pd = datapane, pandas  # pylint: disable=attribute-defined-outside-init

    def draw(self, chart: Chart):
        """One row per x value (or bin), one column per series, under the title."""
        if chart.plot_type == "hist":
            columns = {"bin": None}
            for name, values in chart.series.items():
                edges, counts = histogram([float(v) for v in values], chart.bins)
                columns["bin"] = [f"{edges[i]:.3g} - {edges[i + 1]:.3g}" for i in range(chart.bins)]
                columns[name] = counts
        else:
            columns = {chart.xlabel or "x": list(chart.x)}
            columns.update({name: list(values) for name, values in chart.series.items()})
        blocks = []
        if chart.title:
            blocks.append(self._dp.Text(f"# {chart.title}"))
        blocks.append(self._dp.Table(self._pd.DataFrame(columns)))
        return self._dp.View(*blocks)

    def export(self, figure, output_path: str, extension: str) -> None:  # pylint: disable=unused-argument
        """Write .html (the only format)."""
        try:
            self._dp.save_report(figure, output_path, open=False)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            raise VisualizationError(f"datapane export failed: {exc}") from exc
