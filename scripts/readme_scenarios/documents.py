import tempfile, pathlib
from ai_platform.backend.service_layer.ai_algorithms.text.documents import to_markdown

p = pathlib.Path(tempfile.mkdtemp()) / "page.html"
p.write_text("<h1>Title</h1><p>Hello <b>world</b></p><ul><li>one</li><li>two</li></ul>")
print(to_markdown(p))
