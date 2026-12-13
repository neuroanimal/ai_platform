"""Plotnine adapter (grammar of graphics in Python, the ggplot2 look).

Builds a ``plotnine.ggplot`` from the long-format records of the chart
(``geom_line``, ``geom_col``, ``geom_point``, ``geom_histogram``). ``plot``
returns the ``ggplot`` object; ``save`` writes .png, .svg, .pdf or .jpg with
plotnine's own ``ggplot.save`` (Matplotlib underneath, no R needed).
"""

from ai_platform.common.visualization.base import VisualizationAdapter
from ai_platform.common.visualization.chart_data import (
    Chart,
    ChartAdapterBase,
    VisualizationError,
)


class PlotnineAdapter(ChartAdapterBase, VisualizationAdapter):
    """Charts with plotnine."""

    LIBRARY = "plotnine"
    FORMATS = (".png", ".svg", ".pdf", ".jpg")

    def _setup(self) -> None:
        try:
            import pandas  # pylint: disable=import-outside-toplevel
            import plotnine  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise VisualizationError("PlotnineAdapter requires: pip install plotnine") from exc
        self._p9, self._pd = plotnine, pandas  # pylint: disable=attribute-defined-outside-init

    def draw(self, chart: Chart):
        p9 = self._p9
        frame = self._pd.DataFrame(chart.records())
        multi = len(chart.series) > 1
        if chart.plot_type == "hist":
            aes = p9.aes(x="y", fill="series") if multi else p9.aes(x="y")
            plot = p9.ggplot(frame, aes) + p9.geom_histogram(bins=chart.bins)
        else:
            aes = p9.aes(x="x", y="y", color="series") if multi else p9.aes(x="x", y="y")
            if chart.plot_type == "bar":
                aes = p9.aes(x="x", y="y", fill="series") if multi else p9.aes(x="x", y="y")
                plot = p9.ggplot(frame, aes) + p9.geom_col(
                    position="dodge" if multi else "stack")
            elif chart.plot_type == "scatter":
                plot = p9.ggplot(frame, aes) + p9.geom_point()
            else:
                plot = p9.ggplot(frame, aes) + p9.geom_line()
        plot = plot + p9.labs(title=chart.title,
                              x=chart.xlabel or ("value" if chart.plot_type == "hist" else ""),
                              y=chart.ylabel)
        return plot + p9.theme(figure_size=(chart.width / 100, chart.height / 100))

    def export(self, figure, output_path: str, extension: str) -> None:
        figure.save(output_path, dpi=self.defaults.get("dpi", 100), verbose=False)
