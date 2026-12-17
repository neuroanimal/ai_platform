Import time and memory of the package: measure `python -X importtime -c "import ai_platform.backend
.service_layer.ai_algorithms"` and of each subpackage; make heavy imports lazy where they are still eager
(follow `_optional.require`/`installed`), keep behaviour identical; a test asserting that importing
ai_algorithms does not import torch, tensorflow, transformers, spacy or pgmpy. Record before/after.