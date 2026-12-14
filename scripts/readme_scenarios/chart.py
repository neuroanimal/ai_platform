import os, tempfile
from ai_platform.common.visualization.plotly_adapter import PlotlyAdapter  # also matplotlib, altair, bokeh, ...

chart = PlotlyAdapter(); chart.initialize({})
chart.plot({"x": [1, 2, 3], "series": {"a": [1, 4, 9]}}, "line", title="Squares")
target = os.path.join(tempfile.mkdtemp(), "squares.html"); chart.save(target)
print(os.path.basename(target), os.path.getsize(target) > 1000)
