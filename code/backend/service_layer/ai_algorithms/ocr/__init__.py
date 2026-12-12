"""
OCR (Tesseract, EasyOCR, PaddleOCR) and HTR (TrOCR)
"""
from .ocr import OCR, OCRResult, OCRWord, OCR_ENGINES, segment_lines, to_pil

__all__ = ['OCR', 'OCRResult', 'OCRWord', 'OCR_ENGINES', 'segment_lines', 'to_pil']
