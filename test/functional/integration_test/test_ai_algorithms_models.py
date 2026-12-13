"""Integration tests of the ai_algorithms wrappers that run real pre-trained models.

Zero-shot (embedding and NLI), few-shot (prototypes and SetFit), machine
translation (MarianMT and Argos Translate), OCR (Tesseract, EasyOCR, PaddleOCR)
and HTR (TrOCR), text-to-image diffusion, transfer learning (timm), LoRA
fine-tuning (peft) and KeyBERT keywords.

A test is skipped when its library is missing or its model is not in the local
Hugging Face cache, so the suite never downloads gigabytes by surprise. Set
``AI_PLATFORM_DOWNLOAD_MODELS=1`` to let the tests download what is missing.
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import os
import subprocess
import sys
import textwrap

import numpy as np
import pytest

AA = "ai_platform.backend.service_layer.ai_algorithms"
DOWNLOAD = os.environ.get("AI_PLATFORM_DOWNLOAD_MODELS") == "1"
MINILM = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def need_model(repo_id: str, filename: str = "config.json") -> None:
    """Skip unless the model is cached locally (or downloads are allowed)."""
    hub = pytest.importorskip("huggingface_hub")
    if DOWNLOAD:
        return
    if not isinstance(hub.try_to_load_from_cache(repo_id, filename), str):
        pytest.skip(f"{repo_id} not in the Hugging Face cache "
                    "(set AI_PLATFORM_DOWNLOAD_MODELS=1 to download)")


TEXTS_PL = ["Mecz zakończył się wynikiem 3:1 dla gospodarzy.",
            "Bank centralny podniósł stopy procentowe."]


# --------------------------------------------------------------- zero-shot

def test_zero_shot_by_embeddings_polish():
    pytest.importorskip("sentence_transformers")
    need_model(MINILM)
    from ai_platform.backend.service_layer.ai_algorithms.text import ZeroShotClassifier
    results = ZeroShotClassifier().classify(TEXTS_PL, ["sport", "ekonomia", "polityka"])
    assert [r.label for r in results] == ["sport", "ekonomia"]
    assert sum(results[0].scores) == pytest.approx(1.0)


def test_zero_shot_by_nli_english():
    pytest.importorskip("transformers")
    need_model("MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli")
    from ai_platform.backend.service_layer.ai_algorithms.text import ZeroShotClassifier
    results = ZeroShotClassifier("nli").classify(
        ["The striker scored twice in the final.", "Inflation rose to 5 percent last month."],
        ["sports", "economy", "politics"])
    assert [r.label for r in results] == ["sports", "economy"]
    multi = ZeroShotClassifier("nli").classify("The striker scored.", ["sports", "goal"],
                                               multi_label=True)[0]
    assert all(0 <= s <= 1 for s in multi.scores)


# ---------------------------------------------------------------- few-shot

TRAIN = ["Świetny produkt, polecam", "Bardzo zadowolony z zakupu", "Rewelacyjna jakość",
         "Fatalna jakość, nie polecam", "Zepsuł się po tygodniu", "Strata pieniędzy"]
LABELS = ["pos", "pos", "pos", "neg", "neg", "neg"]
TEST = ["Polecam każdemu, super", "Nie kupujcie tego, bubel"]


@pytest.mark.parametrize("method", ["prototype", "setfit"])
def test_few_shot_sentiment(method):
    pytest.importorskip("sentence_transformers")
    if method == "setfit":
        pytest.importorskip("setfit")
    need_model(MINILM)
    from ai_platform.backend.service_layer.ai_algorithms.text import FewShotClassifier
    model = FewShotClassifier(method, num_iterations=5).fit(TRAIN, LABELS)
    assert model.predict(TEST) == ["pos", "neg"]
    assert model.predict_proba(TEST).shape == (2, 2)


# ------------------------------------------------------------- translation

def test_marian_translates_both_directions():
    pytest.importorskip("transformers")
    need_model("Helsinki-NLP/opus-mt-pl-en")
    need_model("Helsinki-NLP/opus-mt-en-zlw")
    from ai_platform.backend.service_layer.ai_algorithms.text import Translator
    tr = Translator()
    english = tr.translate(["Kot siedzi na macie."], "pl", "en")[0].lower()
    assert "cat" in english and "mat" in english
    polish = tr.translate(["The cat is sitting on the mat."], "en", "pl")[0].lower()
    assert "kot" in polish and "maci" in polish  # "na macie"


def test_argos_translates_when_its_package_is_installed():
    package = pytest.importorskip("argostranslate.package")
    if ("pl", "en") not in {(p.from_code, p.to_code) for p in package.get_installed_packages()}:
        pytest.skip("Argos package pl->en not installed")
    from ai_platform.backend.service_layer.ai_algorithms.text import Translator
    assert "cat" in Translator("argos").translate(["Kot siedzi na macie."], "pl", "en")[0].lower()


# -------------------------------------------------------------------- OCR

def _sample_image():
    """Two printed lines, one with every Polish diacritic."""
    from PIL import Image, ImageDraw, ImageFont
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if not os.path.exists(font_path):
        pytest.skip("DejaVuSans font not found")
    font = ImageFont.truetype(font_path, 36)
    img = Image.new("RGB", (900, 160), "white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 20), "Zażółć gęślą jaźń 2026", font=font, fill="black")
    draw.text((20, 90), "Hello world OCR test", font=font, fill="black")
    return img


EXPECTED = "Zażółć gęślą jaźń 2026\nHello world OCR test"


def _need_installed(module: str) -> None:
    """Skip unless installed, WITHOUT importing: paddle imported after TensorFlow segfaults."""
    import importlib.util
    if importlib.util.find_spec(module) is None:
        pytest.skip(f"{module} not installed")


def test_segment_lines_finds_both_lines():
    from ai_platform.backend.service_layer.ai_algorithms.ocr import segment_lines
    assert len(segment_lines(_sample_image())) == 2


def test_tesseract_reads_polish():
    pytest.importorskip("pytesseract")
    import shutil
    if not shutil.which("tesseract"):
        pytest.skip("tesseract binary not installed")
    from ai_platform.backend.service_layer.ai_algorithms.ocr import OCR
    result = OCR("tesseract").recognize(_sample_image())
    assert result.text == EXPECTED and len(result.words) == 8


def test_easyocr_reads_polish():
    pytest.importorskip("easyocr")
    if not DOWNLOAD and not os.path.isdir(os.path.expanduser("~/.EasyOCR/model")):
        pytest.skip("EasyOCR models not downloaded")
    from ai_platform.backend.service_layer.ai_algorithms.ocr import OCR
    assert OCR("easyocr").recognize(_sample_image()).text == EXPECTED


def test_paddleocr_reads_text_in_a_fresh_process(tmp_path):
    """Own interpreter: ``import paddle`` after TensorFlow segfaults (see ocr.py)."""
    _need_installed("paddle")
    if not DOWNLOAD and not os.path.isdir(os.path.expanduser("~/.paddlex/official_models")):
        pytest.skip("PaddleOCR models not downloaded")
    path = tmp_path / "sample.png"
    _sample_image().save(path)
    code = textwrap.dedent(f"""
        from {AA}.ocr import OCR
        print(repr(OCR("paddleocr").recognize({str(path)!r}).text))
    """)
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         timeout=600, check=False)
    assert run.returncode == 0, run.stderr[-2000:]
    assert "Hello world OCR test" in run.stdout.strip().splitlines()[-1]


def test_paddleocr_refuses_to_load_after_tensorflow():
    """Own interpreter with TensorFlow imported first: a clear error, not a segfault."""
    _need_installed("paddleocr")
    _need_installed("tensorflow")
    code = textwrap.dedent(f"""
        import tensorflow
        from {AA}.ocr import OCR
        try:
            OCR("paddleocr").recognize(__import__("numpy").zeros((8, 8, 3), "uint8"))
        except RuntimeError as exc:
            print("refused:", exc)
    """)
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         timeout=600, check=False, env={**os.environ, "TF_CPP_MIN_LOG_LEVEL": "3"})
    assert run.returncode == 0, run.stderr[-2000:]
    assert "refused:" in run.stdout and "segfaults" in run.stdout


def test_trocr_reads_segmented_lines():
    pytest.importorskip("transformers")
    need_model("microsoft/trocr-small-handwritten")
    try:  # TrOCR's tokenizer is SentencePiece; its protobuf module must match the runtime
        from sentencepiece import sentencepiece_model_pb2  # noqa: F401  # pylint: disable=unused-import
    except Exception as exc:  # pylint: disable=broad-exception-caught  # protobuf VersionError
        pytest.skip(f"sentencepiece does not match the installed protobuf: {exc}"[:200])
    from ai_platform.backend.service_layer.ai_algorithms.ocr import OCR
    result = OCR().recognize_handwriting(_sample_image(), segment=True)
    assert len(result.words) == 2
    # Trained on English handwriting: reads the English line, loses Polish diacritics.
    assert "Hello world" in result.words[1].text


# --------------------------------------------------------------- diffusion

def test_text_to_image_with_a_tiny_pipeline():
    pytest.importorskip("diffusers")
    need_model("hf-internal-testing/tiny-stable-diffusion-torch", "model_index.json")
    from ai_platform.backend.service_layer.ai_algorithms.generative import DiffusionImageGenerator
    gen = DiffusionImageGenerator("hf-internal-testing/tiny-stable-diffusion-torch")
    first = gen.generate("a cat", steps=2, width=64, height=64, seed=0)[0]
    again = gen.generate("a cat", steps=2, width=64, height=64, seed=0)[0]
    assert first.size == (64, 64)
    assert np.array_equal(np.asarray(first), np.asarray(again))  # seed makes it reproducible


# ------------------------------------------------- transfer learning, LoRA

def _stripes(orientation, n, seed):
    rng = np.random.default_rng(seed)
    images = []
    for _ in range(n):
        img = np.zeros((64, 64, 3), np.uint8)
        step = int(rng.integers(4, 9))
        if orientation == "h":
            img[::step] = 255
        else:
            img[:, ::step] = 255
        images.append(img)
    return images


def test_transfer_learning_features_and_fine_tune():
    pytest.importorskip("timm")
    need_model("timm/resnet18.a1_in1k")
    from ai_platform.backend.service_layer.ai_algorithms.deep_learning import (
        TransferLearningClassifier)
    train = _stripes("h", 12, 0) + _stripes("v", 12, 1)
    labels = ["h"] * 12 + ["v"] * 12
    test = _stripes("h", 5, 5) + _stripes("v", 5, 6)
    frozen = TransferLearningClassifier().fit(train, labels)
    assert list(frozen.predict(test)) == ["h"] * 5 + ["v"] * 5
    tuned = TransferLearningClassifier(mode="fine_tune", epochs=3, lr=1e-3).fit(train, labels)
    assert tuned.loss_history_[-1] < tuned.loss_history_[0]


def test_lora_trains_only_adapters():
    pytest.importorskip("peft")
    need_model("hf-internal-testing/tiny-random-bert")
    from ai_platform.backend.service_layer.ai_algorithms.deep_learning import LoRATextClassifier
    model = LoRATextClassifier("hf-internal-testing/tiny-random-bert", epochs=30,
                               lr=5e-3).fit(TRAIN, LABELS)
    counts = model.trainable_parameters()
    assert 0 < counts["ratio"] < 0.5
    assert model.loss_history_[-1] < model.loss_history_[0]
    assert model.predict(TEST).shape == (2,)


# ------------------------------------------------------------------ KeyBERT

def test_keybert_keywords():
    pytest.importorskip("keybert")
    need_model(MINILM)
    from ai_platform.backend.service_layer.ai_algorithms.text import TextMining
    keywords = TextMining().keywords("Kot siedzi na macie i pije mleko. Kot lubi mleko.",
                                     method="keybert", top_n=3)
    assert len(keywords) == 3 and any("kot" in k or "mleko" in k for k, _ in keywords)


# ------------------------------------------------------------------- CLIP

def test_clip_zero_shot_classification_and_text_to_image_search():
    pytest.importorskip("transformers")
    need_model("openai/clip-vit-base-patch32")
    from ai_platform.backend.service_layer.ai_algorithms.deep_learning import CLIPEncoder
    colours = {"red": (220, 20, 20), "green": (20, 200, 20), "blue": (20, 20, 220)}
    images = [np.full((64, 64, 3), rgb, dtype=np.uint8) for rgb in colours.values()]
    clip = CLIPEncoder()
    result = clip.classify(images, [f"{name} colour" for name in colours], template="a {} image")
    assert result.predictions == [f"{name} colour" for name in colours]
    assert np.allclose(result.probabilities.sum(axis=1), 1.0, atol=1e-5)
    hits = clip.search("a plain blue image", images, top_k=2)
    assert hits[0].index == 2 and hits[0].score > hits[1].score
