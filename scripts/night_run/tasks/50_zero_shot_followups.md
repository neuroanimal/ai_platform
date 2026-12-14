TODO "Next" item 0 (zero-shot after run 47): make ONNX fp32 the recommended NLI backend
(20/20 at 0.15 s/sentence vs torch 1.63 s); investigate the flat scores of the int8 model (19/20):
try per-channel / QDQ static quantization with a small calibration set, or keep int8 documented as
'fast, slightly less accurate'. No new downloads beyond what is in ~/.cache/aip_onnx and the HF cache.