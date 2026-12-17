"""Writes the demo inputs of ``scripts/demo_local.sh`` into a directory.

    python scripts/demo_local_samples.py <directory>

Creates ``ocr_sample.png`` (typed text, for the OCR page and ``POST /ocr``),
``sample_pl.txt``, ``sample_en.txt``, ``sample_pii.txt`` and ``sample.html``
(for the Documents page). Nothing is downloaded.
"""
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

TEXTS = {
    "sample_pl.txt": "Bank centralny podniósł stopy procentowe, bo inflacja wciąż rośnie.\n",
    "sample_en.txt": "The central bank raised interest rates because inflation keeps rising.\n",
    "sample_pii.txt": "Jan Kowalski, PESEL 44051401359, jan.kowalski@example.com, +48 601 234 567.\n",
    "sample.html": "<h1>Demo</h1><p>Hello <b>world</b></p><ul><li>one</li><li>two</li></ul>\n",
}


def main(argv: list) -> int:
    """Create the sample files in the directory given as the first argument."""
    if len(argv) != 2:
        print(__doc__)
        return 2
    out = pathlib.Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (560, 90), "white")
    ImageDraw.Draw(img).text((10, 20), "Hello OCR 2026", fill="black",
                             font=ImageFont.load_default(size=40))
    img.save(out / "ocr_sample.png")
    for name, text in TEXTS.items():
        (out / name).write_text(text, encoding="utf-8")
    print(f"samples written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
