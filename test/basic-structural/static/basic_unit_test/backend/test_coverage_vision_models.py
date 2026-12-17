# pylint: disable=line-too-long
"""Behaviour of the image and fine-tuning modules of ai_algorithms, with tiny fakes instead of models.

Covers ``transfer_learning``, ``fine_tuning`` (LoRA), ``computer_vision`` and ``ocr``. A small torch network
stands in for the timm backbone and for the transformer, so training, freezing of layers and prediction are
really executed; nothing is downloaded. The Tesseract, EasyOCR, PaddleOCR and TrOCR engines are replaced by
fakes that return what the real ones return, so the conversion of their output is checked.
"""
# pylint: disable=missing-function-docstring,missing-class-docstring,unused-argument,protected-access
# pylint: disable=too-few-public-methods,invalid-name,import-error,no-name-in-module
import sys
import types

import numpy as np
import pytest
import torch
from PIL import Image, ImageFilter

from ai_platform.backend.service_layer.ai_algorithms import _optional
from ai_platform.backend.service_layer.ai_algorithms.computer_vision import computer_vision as cv
from ai_platform.backend.service_layer.ai_algorithms.deep_learning import fine_tuning, transfer_learning
from ai_platform.backend.service_layer.ai_algorithms.ocr import ocr


# ----------------------------------------------------------------------------- transfer learning
class TinyNet(torch.nn.Module):
    """conv -> global mean -> linear: a two-stage stand-in for a timm backbone."""

    num_features = 4

    def __init__(self):
        super().__init__()
        self.conv = torch.nn.Conv2d(3, 4, 3)
        self.fc = torch.nn.Linear(4, 4)

    def forward(self, x):
        return self.fc(self.conv(x).mean(dim=(2, 3)))


def _to_tensor(pil):
    return torch.from_numpy(np.asarray(pil.resize((8, 8)), dtype=np.float32) / 255.0).permute(2, 0, 1)


def _images():
    dark = [np.full((8, 8, 3), 10 + i, np.uint8) for i in range(6)]
    bright = [np.full((8, 8, 3), 230 - i, np.uint8) for i in range(6)]
    return dark + bright, [0] * 6 + [1] * 6


def _classifier(**kwargs):
    torch.manual_seed(0)
    clf = transfer_learning.TransferLearningClassifier(**kwargs)
    clf._model = TinyNet().eval()
    clf._transform = _to_tensor
    return clf


def test_transfer_learning_rejects_unknown_mode():
    with pytest.raises(ValueError, match="Unknown mode"):
        transfer_learning.TransferLearningClassifier(mode="magic")


def test_transfer_learning_predict_before_fit_fails():
    with pytest.raises(RuntimeError, match="not trained"):
        _classifier().predict(_images()[0])


def test_transfer_learning_features_mode_separates_dark_from_bright():
    images, y = _images()
    clf = _classifier(batch_size=5).fit(images, y)          # batch of 5 over 12 images: the last batch is short
    assert list(clf.classes_) == [0, 1]
    assert clf.extract_features(images).shape == (12, 4)
    assert list(clf.predict([images[0], images[-1]])) == [0, 1]
    assert clf.predict_proba(images[:2]).sum(axis=1) == pytest.approx([1.0, 1.0])


def test_transfer_learning_keeps_original_label_values():
    images, _ = _images()
    clf = _classifier().fit(images, ["dark"] * 6 + ["bright"] * 6)
    assert list(clf.classes_) == ["bright", "dark"] and clf.predict([images[0]])[0] == "dark"


def _weights(net):
    return {n: p.detach().clone() for n, p in net.named_parameters()}


def test_fine_tune_last_stage_only_changes_the_last_stage_and_loss_falls():
    images, y = _images()
    clf = _classifier(mode="fine_tune", train_backbone="last", epochs=12, lr=1e-2, batch_size=4)
    before = _weights(clf._model)
    clf.fit(images, y)
    after = _weights(clf._model)
    assert torch.equal(before["conv.weight"], after["conv.weight"])        # frozen stage
    assert not torch.equal(before["fc.weight"], after["fc.weight"])        # trained stage
    assert len(clf.loss_history_) == 12 and clf.loss_history_[-1] < clf.loss_history_[0]
    assert list(clf.predict([images[0], images[-1]])) == [0, 1]
    assert clf.predict_proba(images[:3]).shape == (3, 2)


def test_fine_tune_all_trains_the_whole_backbone():
    images, y = _images()
    clf = _classifier(mode="fine_tune", train_backbone="all", epochs=3, lr=1e-2)
    before = _weights(clf._model)
    clf.fit(images, y)
    assert not torch.equal(before["conv.weight"], _weights(clf._model)["conv.weight"])


def test_transfer_learning_loads_backbone_once_through_timm(monkeypatch):
    created = []
    timm = types.SimpleNamespace(
        create_model=lambda name, pretrained, num_classes: created.append((name, pretrained, num_classes)) or TinyNet(),
        data=types.SimpleNamespace(resolve_data_config=lambda cfg, model: {"c": 1},
                                   create_transform=lambda **cfg: _to_tensor))
    real = _optional.require
    monkeypatch.setattr(transfer_learning, "require", lambda name, pip=None: timm if name == "timm" else real(name, pip))
    clf = transfer_learning.TransferLearningClassifier(backbone="tiny")
    first = clf._load()
    assert clf._load() is first and created == [("tiny", True, 0)]


# ----------------------------------------------------------------------------- LoRA text classifier
class _TextNet(torch.nn.Module):
    """Linear model over a 2-feature 'embedding'; behaves like a sequence-classification head."""

    def __init__(self, labels):
        super().__init__()
        self.lin = torch.nn.Linear(2, labels)

    def forward(self, x, labels=None):
        logits = self.lin(x)
        loss = torch.nn.functional.cross_entropy(logits, labels) if labels is not None else None
        return types.SimpleNamespace(loss=loss, logits=logits)


def _fake_tokenizer(texts, padding, truncation, max_length, return_tensors):
    return {"x": torch.tensor([[1.0, 0.0] if "pos" in t else [0.0, 1.0] for t in texts])}


def _fake_stack(monkeypatch, saved):
    lora_args = {}
    transformers = types.SimpleNamespace(
        AutoTokenizer=types.SimpleNamespace(from_pretrained=lambda name: _fake_tokenizer),
        AutoModelForSequenceClassification=types.SimpleNamespace(
            from_pretrained=lambda name, num_labels: _TextNet(num_labels)))

    class Peft(torch.nn.Module):
        def __init__(self, base):
            super().__init__()
            self.base = base

        def forward(self, **kwargs):
            return self.base(**kwargs)

        def save_pretrained(self, path):
            saved.append(path)

    peft = types.SimpleNamespace(
        LoraConfig=lambda **kwargs: lora_args.update(kwargs) or kwargs,
        TaskType=types.SimpleNamespace(SEQ_CLS="SEQ_CLS"), get_peft_model=lambda base, cfg: Peft(base))
    mods = {"transformers": transformers, "peft": peft}
    real = _optional.require
    monkeypatch.setattr(fine_tuning, "require", lambda name, pip=None: mods[name] if name in mods else real(name, pip))
    return lora_args


def test_lora_methods_need_a_trained_model():
    clf = fine_tuning.LoRATextClassifier()
    for call in (clf.trainable_parameters, lambda: clf.predict_proba(["x"]), lambda: clf.save("/tmp/none")):
        with pytest.raises(RuntimeError, match="not trained"):
            call()


def test_lora_fit_predict_save_with_a_small_stand_in(monkeypatch):
    saved = []
    lora_args = _fake_stack(monkeypatch, saved)
    texts = ["pos a", "pos b", "neg a", "neg b"] * 3
    clf = fine_tuning.LoRATextClassifier(r=2, lora_alpha=4, epochs=40, lr=0.1, batch_size=5, seed=1)
    clf.fit(texts, ["pos", "pos", "neg", "neg"] * 3)
    assert lora_args["r"] == 2 and lora_args["lora_alpha"] == 4 and lora_args["task_type"] == "SEQ_CLS"
    assert len(clf.loss_history_) == 40 and clf.loss_history_[-1] < clf.loss_history_[0]
    assert list(clf.classes_) == ["neg", "pos"]
    assert list(clf.predict(["pos z", "neg z"])) == ["pos", "neg"]
    assert clf.predict_proba("pos z").shape == (1, 2)             # a bare string is one text
    assert len(clf.predict_proba(["pos z"] * 70)) == 70           # more than one batch of 64
    stats = clf.trainable_parameters()
    assert stats["trainable"] == stats["total"] and stats["ratio"] == 1.0
    clf.save("/some/dir")
    assert saved == ["/some/dir"]


# ----------------------------------------------------------------------------- computer vision
def _vertical_edge():
    image = np.zeros((24, 24), np.uint8)
    image[:, 12:] = 200
    return image


def test_sobel_x_responds_to_a_vertical_edge_and_y_does_not():
    comp = cv.ComputerVision()
    gx = comp.sobel_filter(_vertical_edge(), "x")
    gy = comp.sobel_filter(_vertical_edge(), "y")
    assert gx.metadata == {"direction": "x"} and gx.filtered_image.max() > 0
    assert gy.filtered_image.max() == 0
    assert comp.sobel_filter(_vertical_edge(), "both").filtered_image.max() > 0


def test_sobel_accepts_a_colour_image():
    colour = np.dstack([_vertical_edge()] * 3)
    assert cv.ComputerVision().sobel_filter(colour).filtered_image.shape == (24, 24)


@pytest.mark.xfail(strict=True, reason="sobel_filter casts to uint8 without abs/clip: a falling edge wraps "
                                       "to a tiny value and a strong edge (1020) wraps to 252")
def test_sobel_x_treats_rising_and_falling_edges_alike():
    image = np.zeros((24, 24), np.uint8)
    image[:, 8:16] = 200                                        # one rising and one falling edge
    response = cv.ComputerVision().sobel_filter(image, "x").filtered_image
    assert response[:, 7:9].max() == response[:, 15:17].max()


def test_canny_finds_the_edge_and_reports_thresholds():
    result = cv.ComputerVision().canny_edge(_vertical_edge(), 20, 60)
    assert result.metadata == {"low_threshold": 20, "high_threshold": 60}
    assert set(np.flatnonzero(result.filtered_image.any(axis=0))) <= {11, 12, 13}
    assert result.filtered_image.any()


def test_morphology_erosion_shrinks_and_dilation_grows_a_square():
    image = np.zeros((20, 20), np.uint8)
    image[5:15, 5:15] = 255
    comp = cv.ComputerVision()
    eroded = comp.morphological_operations(image, "erosion", 3, "rect").filtered_image
    dilated = comp.morphological_operations(image, "dilation", 3, "rect").filtered_image
    assert (eroded > 0).sum() < (image > 0).sum() < (dilated > 0).sum()
    for operation in ("opening", "closing", "gradient", "tophat", "blackhat"):
        assert comp.morphological_operations(image, operation, 3, "cross").metadata["operation"] == operation
    assert comp.morphological_operations(image, kernel_shape="ellipse").metadata["kernel_shape"] == "ellipse"


def test_morphology_rejects_unknown_operation():
    with pytest.raises(ValueError, match="Unknown operation"):
        cv.ComputerVision().morphological_operations(_vertical_edge(), "melt")


def test_blur_and_median_remove_a_single_hot_pixel_in_a_flat_image():
    image = np.full((15, 15), 50, np.uint8)
    image[7, 7] = 255
    comp = cv.ComputerVision()
    assert comp.median_filter(image, 3).filtered_image[7, 7] == 50
    blurred = comp.gaussian_blur(image, 5, 1.0)
    assert blurred.filtered_image[7, 7] < 255 and blurred.metadata == {"kernel_size": 5, "sigma": 1.0}


def test_corner_detection_finds_the_corners_of_a_square_and_rejects_unknown_method():
    image = np.zeros((40, 40), np.uint8)
    image[10:30, 10:30] = 255
    comp = cv.ComputerVision()
    corners = comp.corner_detection(image, "shi_tomasi").keypoints
    assert len(corners) >= 4
    for x, y in [(10, 10), (29, 10), (10, 29), (29, 29)]:
        assert min(abs(cx - x) + abs(cy - y) for cx, cy in corners) <= 3
    assert len(comp.corner_detection(np.dstack([image] * 3), "harris").keypoints) > 0
    assert comp.corner_detection(np.zeros((20, 20), np.uint8), "shi_tomasi").keypoints == []
    with pytest.raises(ValueError, match="Unknown corner detection method"):
        comp.corner_detection(image, "fast")


def test_lucas_kanade_measures_a_two_pixel_shift_to_the_right():
    rng = np.random.default_rng(0)
    base = (rng.random((60, 60)) * 255).astype(np.uint8)
    base = np.asarray(Image.fromarray(base).filter(ImageFilter.GaussianBlur(2)))
    shifted = np.roll(base, 2, axis=1)
    flow = cv.ComputerVision().lucas_kanade_flow(base, shifted)
    assert flow.flow_vectors.shape[1] == 2 and len(flow.flow_vectors) > 0
    assert np.median(flow.flow_vectors[:, 0]) == pytest.approx(2.0, abs=0.7)
    assert flow.magnitude.shape == flow.angle.shape == (len(flow.flow_vectors),)


def test_lucas_kanade_without_corners_returns_empty_flow():
    flat = np.full((30, 30), 100, np.uint8)
    assert cv.ComputerVision().lucas_kanade_flow(flat, flat).flow_vectors.size == 0


def test_sift_on_a_flat_image_has_no_features_and_surf_is_reported_missing():
    flat = np.full((40, 40), 100, np.uint8)
    result = cv.ComputerVision().sift_features(flat)
    assert result.features.size == 0 and result.keypoints == []
    if not hasattr(cv.cv2, "xfeatures2d"):
        with pytest.raises(ImportError, match="SURF"):
            cv.ComputerVision().surf_features(flat)


def test_opencv_methods_name_the_missing_package(monkeypatch):
    monkeypatch.setattr(cv, "OPENCV_AVAILABLE", False)
    comp = cv.ComputerVision()
    image = _vertical_edge()
    for call in (lambda: comp.canny_edge(image), lambda: comp.sift_features(image),
                 lambda: comp.lucas_kanade_flow(image, image), lambda: comp.gaussian_blur(image),
                 lambda: comp.median_filter(image), lambda: comp.corner_detection(image),
                 lambda: comp.morphological_operations(image)):
        with pytest.raises(ImportError, match="opencv"):
            call()


def test_sobel_falls_back_to_skimage_without_opencv(monkeypatch):
    monkeypatch.setattr(cv, "OPENCV_AVAILABLE", False)
    comp = cv.ComputerVision()
    image = _vertical_edge().astype(float) / 255
    for direction in ("x", "y", "both"):
        assert comp.sobel_filter(image, direction).filtered_image.shape == (24, 24)
    monkeypatch.setattr(cv, "SKIMAGE_AVAILABLE", False)
    with pytest.raises(ImportError, match="opencv-python or scikit-image"):
        comp.sobel_filter(image)


def test_hog_needs_skimage_and_averages_colour_channels(monkeypatch):
    image = np.random.default_rng(0).random((32, 32, 3))
    assert cv.ComputerVision().hog_features(image, orientations=6).metadata["orientations"] == 6
    monkeypatch.setattr(cv, "SKIMAGE_AVAILABLE", False)
    with pytest.raises(ImportError, match="scikit-image"):
        cv.ComputerVision().hog_features(image)


# ----------------------------------------------------------------------------- OCR
def _fake_require(monkeypatch, **modules):
    """Replace only the named optional modules in ``ocr.require``; PIL and torch stay real."""
    real = _optional.require
    monkeypatch.setattr(ocr, "require", lambda name, pip=None: modules[name] if name in modules else real(name, pip))


def _page():
    image = np.full((60, 80), 255, np.uint8)
    image[8:20, 10:60] = 0                                       # line one
    image[35:47, 20:70] = 0                                      # line two
    image[50:52, 5:9] = 0                                        # speck, below min_height
    return image


def test_to_pil_accepts_path_array_float_array_and_pil(tmp_path):
    path = tmp_path / "a.png"
    Image.fromarray(np.zeros((4, 6), np.uint8)).save(path)
    assert ocr.to_pil(str(path)).size == (6, 4)
    assert ocr.to_pil(path).mode == "RGB"
    assert ocr.to_pil(np.full((3, 3), 300.0)).getpixel((0, 0)) == (255, 255, 255)     # clipped, not wrapped
    assert ocr.to_pil(Image.new("L", (2, 2))).mode == "RGB"


def test_segment_lines_finds_two_lines_with_boxes_and_ignores_a_speck():
    lines = ocr.segment_lines(_page(), padding=2)
    assert len(lines) == 2
    (first, box1), (_, box2) = lines
    assert box1[1] < box2[1] and box1[0] == 8 and first.size == (box1[2], box1[3])
    assert ocr.segment_lines(np.full((10, 10), 255, np.uint8)) == []
    assert len(ocr.segment_lines(_page(), min_height=1)) == 3


def test_ocr_rejects_unknown_engine_and_resolves_htr_names():
    with pytest.raises(ValueError, match="Unknown OCR engine"):
        ocr.OCR(engine="abbyy")
    assert ocr.OCR(htr_model="polish").htr_model == ocr.HTR_MODELS["polish"]
    assert ocr.OCR(htr_model="my/own").htr_model == "my/own"
    assert ocr.OCR().htr_model == ocr.DEFAULT_HTR_MODEL


def test_tesseract_result_skips_blank_words_and_clamps_negative_confidence(monkeypatch):
    data = {"text": ["", "Hello", " ", "world"], "left": [0, 1, 2, 3], "top": [0, 4, 5, 6],
            "width": [9, 10, 11, 12], "height": [8, 7, 6, 5], "conf": [-1, 91.0, -1, -1]}
    fake = types.SimpleNamespace(image_to_string=lambda img, lang: " Hello world \n",
                                 image_to_data=lambda img, lang, output_type: data,
                                 Output=types.SimpleNamespace(DICT="dict"))
    _fake_require(monkeypatch, pytesseract=fake)
    result = ocr.OCR(lang="eng").recognize(np.zeros((5, 5), np.uint8))
    assert result.text == "Hello world" and result.engine == "tesseract"
    assert [(w.text, w.box, w.confidence) for w in result.words] == [
        ("Hello", (1, 4, 10, 7), 0.91), ("world", (3, 6, 12, 5), 0.0)]


def test_easyocr_polygons_become_boxes_and_languages_are_mapped(monkeypatch):
    seen = {}

    class Reader:
        def __init__(self, langs, gpu, verbose):
            seen["langs"] = langs

        def readtext(self, array):
            return [([[10, 20], [50, 20], [50, 40], [10, 40]], "abc", 0.9)]

    _fake_require(monkeypatch, easyocr=types.SimpleNamespace(Reader=Reader))
    engine = ocr.OCR(engine="easyocr", lang="pol+eng+xyz")
    result = engine.recognize(np.zeros((50, 60, 3), np.uint8))
    assert seen["langs"] == ["pl", "en", "xyz"]
    assert result.text == "abc" and result.words[0].box == (10, 20, 40, 20)
    engine.recognize(np.zeros((5, 5), np.uint8))                  # the reader is created once
    assert engine._reader is not None


def test_paddleocr_boxes_are_converted_and_tensorflow_guard_fails_cleanly(monkeypatch):
    class Paddle:
        def __init__(self, **kwargs):
            assert kwargs["lang"] == "pl" and kwargs["enable_mkldnn"] is False

        def predict(self, array):
            return [{"rec_texts": ["x", "y"], "rec_scores": [0.5, 0.25], "rec_boxes": [(1, 2, 11, 12), (0, 0, 4, 2)]}]

    engine = ocr.OCR(engine="paddleocr", lang="pol")
    monkeypatch.setitem(sys.modules, "tensorflow", types.ModuleType("tensorflow"))
    monkeypatch.delitem(sys.modules, "paddle", raising=False)
    with pytest.raises(RuntimeError, match="segfaults"):
        engine.recognize(np.zeros((5, 5), np.uint8))
    monkeypatch.setitem(sys.modules, "paddle", types.ModuleType("paddle"))
    _fake_require(monkeypatch, paddleocr=types.SimpleNamespace(PaddleOCR=Paddle))
    result = engine.recognize(np.zeros((5, 5), np.uint8))
    assert [w.box for w in result.words] == [(1, 2, 10, 10), (0, 0, 4, 2)] and result.text == "x\ny"


def test_handwriting_recognition_runs_per_line_when_segmenting(monkeypatch):
    class Processor:
        def __call__(self, images, return_tensors):
            return types.SimpleNamespace(pixel_values=torch.full((1, 1), float(images.height)))

        def batch_decode(self, ids, skip_special_tokens):
            return [f" h{int(ids[0, 0])} "]

    class Model:
        device = "cpu"

        def generate(self, pixels, max_new_tokens):
            assert max_new_tokens == 7
            return pixels

    engine = ocr.OCR(htr_model="english")
    engine._htr = (Processor(), Model())
    whole = engine.recognize_handwriting(Image.new("RGB", (30, 9), "white"), max_new_tokens=7)
    assert whole.text == "h9" and whole.words[0].box == (0, 0, 30, 9) and np.isnan(whole.words[0].confidence)
    assert whole.engine == f"trocr:{ocr.DEFAULT_HTR_MODEL}"
    lines = engine.recognize_handwriting(_page(), segment=True, max_new_tokens=7)
    assert len(lines.words) == 2 and lines.text.count("\n") == 1


def test_load_htr_moves_model_to_device_and_loads_once(monkeypatch):
    calls = []

    class Model:
        def to(self, device):
            calls.append(("to", device))
            return self

        def eval(self):
            return self

    transformers = types.SimpleNamespace(
        TrOCRProcessor=types.SimpleNamespace(from_pretrained=lambda name: calls.append(("proc", name)) or "P"),
        VisionEncoderDecoderModel=types.SimpleNamespace(from_pretrained=lambda name: Model()))
    _fake_require(monkeypatch, transformers=transformers)
    engine = ocr.OCR(device="cpu", htr_model="m")
    first = engine._load_htr()
    assert engine._load_htr() is first and calls == [("proc", "m"), ("to", "cpu")]
