Zero-shot, all four points approved:
1. keep the embedding method as the default (fast);
2. `method="nli"` default model -> `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` (already in the
   HF cache from run 28; check before downloading);
3. ONNX int8 for the NLI model via `optimum` (export + dynamic quantization, cached under ~/.cache/aip_onnx):
   `ZeroShotClassifier("nli", backend="onnx")`; measure accuracy and seconds on the 20-sentence Polish set
   of run 28 against the torch model;
4. `method="llm"`: zero-shot through any ai_platform LLM adapter (Ollama `qwen3:4b-instruct`), constrained
   to the label set, with a score from the label's position/likelihood if available, else 1.0/0.0.
Report all four on the same set (accuracy, s/sentence) as HTML+MD under `doc/report/benchmarks/<date>/`.