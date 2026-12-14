"""
Optical character recognition (OCR) and handwritten text recognition (HTR).

OCR engines (printed text, whole pages, with word boxes and confidences):

- ``tesseract`` (default): Tesseract 5 via ``pytesseract``; languages installed
  on this machine: ``pol``, ``eng`` (``lang="pol+eng"`` combines them);
- ``easyocr``: deep-learning OCR (CRAFT detector + CRNN recogniser), 80+ languages;
- ``paddleocr``: PaddleOCR (PP-OCR detector + recogniser).

HTR (``recognize_handwriting``): TrOCR (Li et al. 2021), a transformer
encoder-decoder over image patches, via ``transformers``. TrOCR reads ONE TEXT
LINE per image, so a page must be segmented into lines first
(``segment_lines`` does a simple horizontal projection split). The default
model ``microsoft/trocr-small-handwritten`` is trained on English handwriting
(IAM); Polish diacritics need a model fine-tuned on Polish.

Images are file paths, PIL images or numpy arrays (H x W or H x W x 3).
"""
from dataclasses import dataclass, field
import sys
from typing import Any, List, Optional, Tuple

import numpy as np

from .._optional import require

OCR_ENGINES = ("tesseract", "easyocr", "paddleocr")
DEFAULT_HTR_MODEL = "microsoft/trocr-small-handwritten"
#: Short names accepted by ``OCR(htr_model=...)``; any other value is a Hub id or a path.
#: ``polish``: TrOCR-base fine-tuned on Polish handwriting (1.3 GB safetensors, MIT, no model
#: card - the training data is not documented, so check results before relying on it).
HTR_MODELS = {"english": DEFAULT_HTR_MODEL, "polish": "PET3R12/trocr-base-polish-handwriting"}
#: Tesseract language codes -> EasyOCR codes
EASYOCR_LANGS = {"pol": "pl", "eng": "en", "deu": "de", "fra": "fr", "ukr": "uk"}


@dataclass
class OCRWord:
    """One recognised word or line with its box (x, y, width, height) and confidence 0-1."""
    text: str
    box: Tuple[int, int, int, int]
    confidence: float


@dataclass
class OCRResult:
    """Recognised text of an image and its parts."""
    text: str
    words: List[OCRWord] = field(default_factory=list)
    engine: str = ""


def to_pil(image: Any):
    """PIL RGB image from a path, a PIL image or a numpy array."""
    pil = require("PIL.Image", "pillow")
    if isinstance(image, (str, bytes)) or hasattr(image, "__fspath__"):
        return pil.open(image).convert("RGB")
    if isinstance(image, np.ndarray):
        array = image if image.dtype == np.uint8 else np.clip(image, 0, 255).astype(np.uint8)
        return pil.fromarray(array).convert("RGB")
    return image.convert("RGB")


class OCR:
    """Printed-text OCR with several engines and TrOCR handwriting recognition."""

    def __init__(self, engine: str = "tesseract", lang: str = "pol+eng",
                 htr_model: Optional[str] = None, device: Optional[str] = None):
        if engine not in OCR_ENGINES:
            raise ValueError(f"Unknown OCR engine: {engine}; known: {', '.join(OCR_ENGINES)}")
        self.engine = engine
        self.lang = lang
        self.htr_model = HTR_MODELS.get(htr_model, htr_model) if htr_model else DEFAULT_HTR_MODEL
        self.device = device
        self._reader = None
        self._htr = None

    def recognize(self, image: Any) -> OCRResult:
        """Recognise printed text with the configured engine."""
        return {"tesseract": self._tesseract, "easyocr": self._easyocr,
                "paddleocr": self._paddleocr}[self.engine](to_pil(image))

    def _tesseract(self, img) -> OCRResult:
        """Tesseract: full text plus word boxes from image_to_data."""
        pytesseract = require("pytesseract")
        text = pytesseract.image_to_string(img, lang=self.lang).strip()
        data = pytesseract.image_to_data(img, lang=self.lang,
                                         output_type=pytesseract.Output.DICT)
        words = [OCRWord(w, (data["left"][i], data["top"][i], data["width"][i],
                             data["height"][i]), max(float(data["conf"][i]), 0.0) / 100.0)
                 for i, w in enumerate(data["text"]) if w.strip()]
        return OCRResult(text, words, "tesseract")

    def _easyocr(self, img) -> OCRResult:
        """EasyOCR: lines with polygon boxes, converted to x, y, w, h."""
        if self._reader is None:
            easyocr = require("easyocr")
            langs = [EASYOCR_LANGS.get(code, code) for code in self.lang.split("+")]
            self._reader = easyocr.Reader(langs, gpu=False, verbose=False)
        words = []
        for polygon, text, conf in self._reader.readtext(np.asarray(img)):
            xs, ys = [p[0] for p in polygon], [p[1] for p in polygon]
            words.append(OCRWord(text, (int(min(xs)), int(min(ys)), int(max(xs) - min(xs)),
                                        int(max(ys) - min(ys))), float(conf)))
        return OCRResult("\n".join(w.text for w in words), words, "easyocr")

    def _paddleocr(self, img) -> OCRResult:
        """PaddleOCR 3: rec_texts / rec_scores / rec_boxes of the predict() result."""
        if self._reader is None:
            if sys.modules.get("tensorflow") is not None and "paddle" not in sys.modules:
                # Measured 2026-12-12: ``import tensorflow`` then ``import paddle``
                # segfaults the interpreter (the other order works). Fail cleanly.
                raise RuntimeError("PaddleOCR cannot be loaded after TensorFlow in the same "
                                   "process (it segfaults); import paddle first or use "
                                   "another engine")
            paddleocr = require("paddleocr")
            lang = EASYOCR_LANGS.get(self.lang.split("+")[0], "en")
            # enable_mkldnn=False: with oneDNN, PaddlePaddle 3.3 on CPU fails with
            # "ConvertPirAttribute2RuntimeAttribute not support" (checked 2026-12-12).
            self._reader = paddleocr.PaddleOCR(lang=lang, use_doc_orientation_classify=False,
                                               use_doc_unwarping=False,
                                               use_textline_orientation=False,
                                               enable_mkldnn=False)
        words = []
        for page in self._reader.predict(np.asarray(img)):
            for text, score, box in zip(page["rec_texts"], page["rec_scores"],
                                        page["rec_boxes"]):
                x1, y1, x2, y2 = (int(v) for v in box)
                words.append(OCRWord(text, (x1, y1, x2 - x1, y2 - y1), float(score)))
        return OCRResult("\n".join(w.text for w in words), words, "paddleocr")

    # ------------------------------------------------------------------- HTR
    def recognize_handwriting(self, image: Any, segment: bool = False,
                              max_new_tokens: int = 64) -> OCRResult:
        """TrOCR on one text line, or on every line found when ``segment`` is set."""
        img = to_pil(image)
        lines = segment_lines(img) if segment else [(img, (0, 0, img.width, img.height))]
        processor, model = self._load_htr()
        torch = require("torch")
        words = []
        for line, box in lines:
            pixels = processor(images=line, return_tensors="pt").pixel_values.to(model.device)
            with torch.no_grad():
                ids = model.generate(pixels, max_new_tokens=max_new_tokens)
            words.append(OCRWord(processor.batch_decode(ids, skip_special_tokens=True)[0].strip(),
                                 box, float("nan")))
        return OCRResult("\n".join(w.text for w in words), words, f"trocr:{self.htr_model}")

    def _load_htr(self):
        """TrOCR processor and model, loaded once."""
        if self._htr is None:
            transformers = require("transformers")
            processor = transformers.TrOCRProcessor.from_pretrained(self.htr_model)
            model = transformers.VisionEncoderDecoderModel.from_pretrained(self.htr_model)
            if self.device:
                model = model.to(self.device)
            self._htr = (processor, model.eval())
        return self._htr


def segment_lines(image: Any, threshold: int = 128, min_height: int = 5,
                  padding: int = 4) -> List[Tuple[Any, Tuple[int, int, int, int]]]:
    """Split a page into text lines by the horizontal projection of dark pixels.

    Good enough for clean scans with horizontal lines; skewed or touching lines
    need a real layout analysis (e.g. kraken or PaddleOCR's detector).
    """
    img = to_pil(image)
    gray = np.asarray(img.convert("L"))
    ink = (gray < threshold).sum(axis=1) > 0
    lines, start = [], None
    for y, has_ink in enumerate(list(ink) + [False]):
        if has_ink and start is None:
            start = y
        elif not has_ink and start is not None:
            if y - start >= min_height:
                top, bottom = max(0, start - padding), min(img.height, y + padding)
                cols = np.flatnonzero((gray[top:bottom] < threshold).sum(axis=0))
                left, right = max(0, cols[0] - padding), min(img.width, cols[-1] + 1 + padding)
                lines.append((img.crop((left, top, right, bottom)),
                              (int(left), int(top), int(right - left), int(bottom - top))))
            start = None
    return lines
