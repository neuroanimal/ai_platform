from PIL import Image, ImageDraw, ImageFont
from ai_platform.backend.service_layer.ai_algorithms import OCR

# One text line in, TrOCR out. Use a scanned handwritten line; htr_model="polish" selects
# the Polish model. Typed text, as here, is only a smoke test: the text is not meaningful.
img = Image.new("RGB", (500, 90), "white")
ImageDraw.Draw(img).text((10, 20), "hello world", fill="black", font=ImageFont.load_default(size=40))
res = OCR().recognize_handwriting(img)
print(type(res).__name__, res.engine, isinstance(res.text, str))
