"""pyecharts adapter (Apache ECharts from Python).

Builds a ``Line``, ``Bar`` or ``Scatter`` chart (a histogram is drawn as a
``Bar`` of the bin counts). ``plot`` returns the pyecharts chart object;
``save`` writes .html (self-contained page loading ECharts from a CDN) or
.json (``dump_options``, the ECharts option object). Images need a browser
and are not supported.
"""

from ai_platform.common.visualization.base import VisualizationAdapter
from ai_platform.common.visualization.chart_data import (
    Chart,
    ChartAdapterBase,
    VisualizationError,
    histogram,
)


class PyEchartsAdapter(ChartAdapterBase, VisualizationAdapter):
    """Charts with pyecharts."""

    LIBRARY = "pyecharts"
    FORMATS = (".html", ".json")

    def _setup(self) -> None:
        try:
            from pyecharts import options as opts  # pylint: disable=import-outside-toplevel
            from pyecharts.charts import Bar, Line, Scatter  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise VisualizationError("PyEchartsAdapter requires: pip install pyecharts") from exc
        # pylint: disable=attribute-defined-outside-init
        self._opts, self._classes = opts, {"line": Line, "bar": Bar, "scatter": Scatter,
                                           "hist": Bar}

    def draw(self, chart: Chart):
        opts = self._opts
        init = opts.InitOpts(width=f"{chart.width}px", height=f"{chart.height}px")
        figure = self._classes[chart.plot_type](init_opts=init)
        if chart.plot_type == "hist":
            labels = None
            for name, values in chart.series.items():
                edges, counts = histogram([float(v) for v in values], chart.bins)
                labels = [f"{edges[i]:.3g}-{edges[i + 1]:.3g}" for i in range(chart.bins)]
                figure.add_xaxis(labels)
                figure.add_yaxis(name, counts)
        else:
            figure.add_xaxis([str(v) if isinstance(v, str) else v for v in chart.x])
            for name, values in chart.series.items():
                figure.add_yaxis(name, list(values))
        figure.set_global_opts(
            title_opts=opts.TitleOpts(title=chart.title),
            xaxis_opts=opts.AxisOpts(name=chart.xlabel or None),
            yaxis_opts=opts.AxisOpts(name=chart.ylabel or None))
        figure.set_series_opts(label_opts=opts.LabelOpts(is_show=False))
        return figure

    def export(self, figure, output_path: str, extension: str) -> None:
        if extension == "html":
            figure.render(output_path)
        else:
            with open(output_path, "w", encoding="utf-8") as handle:
                handle.write(figure.dump_options())
