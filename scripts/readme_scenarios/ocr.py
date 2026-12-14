from PIL import Image, ImageDraw, ImageFont
from ai_platform.backend.service_layer.ai_algorithms import OCR

img = Image.new("RGB", (500, 90), "white")
ImageDraw.Draw(img).text((10, 20), "Hello OCR 2026", fill="black",
                         font=ImageFont.load_default(size=40))
res = OCR().recognize(img)                       # Tesseract by default
print(repr(res.text.strip()))
