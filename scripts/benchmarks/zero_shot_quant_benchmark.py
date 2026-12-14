# pylint: disable=line-too-long
"""Try other ONNX quantizations of the mDeBERTa NLI model and score them on the 20-sentence Polish set.

Starts from the cached fp32 export (``~/.cache/aip_onnx``, made by ``backend="onnx-fp32"``), writes the
quantized variants to a work directory (default ``/tmp/aip50``) and reports accuracy, mean top score
and size as JSON and Markdown. The calibration sentences are different from the test set.

    python scripts/benchmarks/zero_shot_quant_benchmark.py --out doc/report/benchmarks/2026-12-14
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
from onnxruntime.quantization import (CalibrationDataReader, CalibrationMethod, QuantFormat, QuantType,
                                      quantize_dynamic, quantize_static)
import onnxruntime as ort
from transformers import AutoTokenizer

from ai_platform.backend.service_layer.ai_algorithms.text.zero_shot import (
    DEFAULT_NLI_MODEL, ONNX_CACHE, ZeroShotClassifier)

from polish_nli_benchmark import DATA, LABELS  # pylint: disable=wrong-import-order

#: calibration sentences (not in the test set), 2 per label plus mixed topics
CALIBRATION = [
    "Piłkarze zremisowali w ostatniej minucie meczu pucharowego.",
    "Tenisistka wygrała turniej po trzysetowym finale.",
    "Rząd przedstawił projekt budżetu na przyszły rok.",
    "Minister spraw zagranicznych odwiedził stolicę sąsiedniego kraju.",
    "Bezrobocie w kraju utrzymuje się na niskim poziomie.",
    "Giełda zakończyła sesję niewielkim spadkiem indeksów.",
    "Nowy model telefonu ma lepszy aparat i dłuższą baterię.",
    "Naukowcy opracowali algorytm rozpoznawania mowy dla języków słowiańskich.",
    "Posłowie debatowali nad zmianami w prawie podatkowym.",
    "Zawodnik przedłużył kontrakt z klubem do końca sezonu.",
    "Ceny paliw wzrosły drugi tydzień z rzędu.",
    "Producent chipów ogłosił nową generację układów graficznych.",
]


class Reader(CalibrationDataReader):
    """Feeds the NLI pairs (sentence, hypothesis per label) of the calibration set."""

    def __init__(self, tokenizer):
        """Tokenize every (sentence, label) pair as one batch of four."""
        self._items = []
        for text in CALIBRATION:
            enc = tokenizer([text] * len(LABELS), [f"This text is about {label}." for label in LABELS],
                            return_tensors="np", padding="max_length", max_length=48, truncation=True)
            self._items.append({"input_ids": enc["input_ids"].astype(np.int64),
                                "attention_mask": enc["attention_mask"].astype(np.int64)})
        self._iter = iter(self._items)

    def get_next(self):
        """Next batch or None."""
        return next(self._iter, None)

    def __len__(self):
        """Number of calibration batches."""
        return len(self._items)

    def set_range(self, start_index: int, end_index: int):
        """Restrict the reader to ``[start_index, end_index)``."""
        self._items = self._items[start_index:end_index]
        self._iter = iter(self._items)


def score(path: Path, tokenizer, entail: int):
    """Accuracy, mean top score and seconds per sentence of one ONNX file on the test set."""
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    correct, tops, start = 0, [], time.perf_counter()
    for text, gold in DATA:
        enc = tokenizer([text] * len(LABELS), [f"This text is about {label}." for label in LABELS],
                        return_tensors="np", padding=True, truncation=True)
        logits = session.run(["logits"], {"input_ids": enc["input_ids"].astype(np.int64),
                                          "attention_mask": enc["attention_mask"].astype(np.int64)})[0]
        ent = logits[:, entail]
        probs = np.exp(ent - ent.max())
        probs /= probs.sum()
        correct += LABELS[int(probs.argmax())] == gold
        tops.append(float(probs.max()))
    return correct, round(float(np.mean(tops)), 3), round((time.perf_counter() - start) / len(DATA), 3)


def main() -> None:
    """Build the variants, score them, write the reports."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--work", default="/tmp/aip50")
    args = parser.parse_args()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    fp32 = ONNX_CACHE / DEFAULT_NLI_MODEL.replace("/", "--") / "model_fp32.onnx"
    if not fp32.exists():
        raise SystemExit(f"{fp32} missing: run ZeroShotClassifier(method='nli', backend='onnx-fp32') once")
    tokenizer = AutoTokenizer.from_pretrained(DEFAULT_NLI_MODEL)
    clf = ZeroShotClassifier(method="nli")  # only for the label ids
    del clf
    from transformers import AutoConfig  # pylint: disable=import-outside-toplevel
    ids = {n.lower(): i for n, i in AutoConfig.from_pretrained(DEFAULT_NLI_MODEL).label2id.items()}
    entail = next(i for n, i in ids.items() if n.startswith("entail"))
    rows = [("fp32 (reference)", fp32)]

    def dyn(name, **kw):
        """Dynamic quantization variant."""
        out = work / f"{name}.onnx"
        quantize_dynamic(str(fp32), str(out), **kw)
        rows.append((name, out))

    def static(name, **kw):
        """Static QDQ quantization with the calibration set."""
        out = work / f"{name}.onnx"
        quantize_static(str(fp32), str(out), Reader(tokenizer), quant_format=QuantFormat.QDQ,
                        activation_type=QuantType.QInt8, weight_type=QuantType.QInt8,
                        per_channel=True, **kw)
        rows.append((name, out))

    for name, call, kw in [
            ("dynamic per-channel", dyn, {"weight_type": QuantType.QInt8, "per_channel": True}),
            ("dynamic MatMul only", dyn, {"weight_type": QuantType.QInt8, "op_types_to_quantize": ["MatMul"]}),
            ("dynamic MatMul only, per-channel", dyn, {"weight_type": QuantType.QInt8, "per_channel": True,
                                                       "op_types_to_quantize": ["MatMul"]}),
            ("static QDQ per-channel MatMul, minmax", static,
             {"op_types_to_quantize": ["MatMul"], "calibrate_method": CalibrationMethod.MinMax}),
            ("static QDQ per-channel MatMul, percentile", static,
             {"op_types_to_quantize": ["MatMul"], "calibrate_method": CalibrationMethod.Percentile})]:
        try:
            call(name, **kw)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            print("FAILED", name, repr(exc)[:300])
    result = []
    for name, path in rows:
        try:
            correct, top, spp = score(path, tokenizer, entail)
            result.append({"variant": name, "correct": correct, "total": len(DATA), "mean_top_score": top,
                           "s_per_sentence": spp, "size_mb": round(path.stat().st_size / 1e6)})
        except Exception as exc:  # pylint: disable=broad-exception-caught
            result.append({"variant": name, "error": repr(exc)[:300]})
        print(result[-1], flush=True)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "zero_shot_quantization.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
    lines = ["# Zero-shot NLI: quantization variants of mDeBERTa (ONNX)", "",
             "| variant | correct | mean top score | s/sentence | MB |", "|---|---|---|---|---|"]
    for row in result:
        if "error" in row:
            lines.append(f"| {row['variant']} | error: {row['error']} | | | |")
        else:
            lines.append(f"| {row['variant']} | {row['correct']}/{row['total']} | {row['mean_top_score']} | "
                         f"{row['s_per_sentence']} | {row['size_mb']} |")
    (out / "zero_shot_quantization.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
