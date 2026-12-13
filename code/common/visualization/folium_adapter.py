"""Folium adapter (Leaflet maps from Python).

A map is not a line or bar chart, so the shared chart model is read as
geographic data: **x = latitude, y = longitude**, one marker per point, one
feature group per series. Only ``plot_type="scatter"`` makes sense; the other
types raise ``VisualizationError``. ``plot`` returns the ``folium.Map``;
``save`` writes .html. Options (kwargs of ``plot`` or config): ``zoom``
(default 6), ``tiles`` (default ``OpenStreetMap``, which needs network access
when the page is opened; ``None`` draws no base map).
"""

from ai_platform.common.visualization.base import VisualizationAdapter
from ai_platform.common.visualization.chart_data import (
    Chart,
    ChartAdapterBase,
    VisualizationError,
)


class FoliumAdapter(ChartAdapterBase, VisualizationAdapter):
    """Maps with folium."""

    LIBRARY = "folium"
    FORMATS = (".html",)

    def _setup(self) -> None:
        try:
            import folium  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise VisualizationError("FoliumAdapter requires: pip install folium") from exc
        self._folium = folium  # pylint: disable=attribute-defined-outside-init

    def draw(self, chart: Chart):
        if chart.plot_type != "scatter":
            raise VisualizationError(
                "FoliumAdapter draws markers only: use plot_type='scatter' "
                "(x = latitude, y = longitude)")
        folium = self._folium
        points = [(float(x), float(y)) for x, y in zip(chart.x, next(iter(chart.series.values())))]
        if not points:
            raise VisualizationError("no points to put on the map")
        for lat, lon in points:
            if not -90 <= lat <= 90 or not -180 <= lon <= 180:
                raise VisualizationError(f"not a coordinate: latitude {lat}, longitude {lon}")
        centre = (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))
        tiles = chart.options.get("tiles", "OpenStreetMap")
        fmap = folium.Map(location=centre, zoom_start=int(chart.options.get("zoom", 6)),
                          tiles=tiles, width=chart.width, height=chart.height)
        for name, values in chart.series.items():
            group = folium.FeatureGroup(name=name)
            for lat, lon in zip(chart.x, values):
                folium.Marker((float(lat), float(lon)),
                              tooltip=f"{name}: {lat}, {lon}").add_to(group)
            group.add_to(fmap)
        if len(chart.series) > 1:
            folium.LayerControl().add_to(fmap)
        if chart.title:
            fmap.get_root().html.add_child(folium.Element(f"<h3>{chart.title}</h3>"))
        return fmap

    def export(self, figure, output_path: str, extension: str) -> None:
        figure.save(output_path)
