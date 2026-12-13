"""great_tables adapter (publication tables).

Not a chart: the chart data is shown as a table with one row per x value and
one column per series (``plot_type`` is accepted for interface compatibility
and ignored; a histogram is shown as bin / count). ``plot`` returns the
``great_tables.GT``; ``save`` writes .html (a full page, or only the bare
``<table>`` fragment when the config has ``fragment: True``), .tex (LaTeX
table, ``GT.as_latex``; needs booktabs, longtable, caption and colortbl in the
document) and .png (screenshot of the table by Playwright's Chromium; without
Playwright or its browser ``save`` raises ``VisualizationError``).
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
    FORMATS = (".html", ".tex", ".png")

    def _setup(self) -> None:
        try:
            import pandas  # pylint: disable=import-outside-toplevel
            from great_tables import GT  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise VisualizationError(
                "GreatTablesAdapter requires: pip install great_tables") from exc
        self._gt, self._pd = GT, pandas  # pylint: disable=attribute-defined-outside-init

    def draw(self, chart: Chart):
        """One row per x value (or bin), one column per series."""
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
        """Write .html, .tex or .png."""
        if extension == "png":
            self._export_png(figure, output_path)
            return
        if extension == "tex":
            text = figure.as_latex()
        else:
            text = figure.as_raw_html(make_page=not self.defaults.get("fragment", False))
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(text)

    @staticmethod
    def _export_png(figure, output_path: str) -> None:
        """Screenshot of the rendered ``<table>`` in headless Chromium (Playwright)."""
        try:
            from playwright.sync_api import sync_playwright  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise VisualizationError("PNG export of tables needs: pip install playwright") from exc
        html = figure.as_raw_html(make_page=True)
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                try:
                    page = browser.new_page()
                    page.set_content(html)
                    page.locator("table").first.screenshot(path=output_path)
                finally:
                    browser.close()
        except Exception as exc:  # pylint: disable=broad-exception-caught
            raise VisualizationError(f"PNG export failed (browser missing?): {exc}") from exc
