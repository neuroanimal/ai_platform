Point 1: quick cleanup.
- `README.md`: add one concise section "AI algorithms" listing the modules under
  `code/backend/service_layer/ai_algorithms/` (supervised + RVM + model selection,
  unsupervised incl. SVD/DL/LLE/t-SNE/UMAP, text, ocr, generative, evolutionary,
  deep_learning, knowledge, reinforcement, data_mining, anomaly incl. PyOD) with a
  3-line usage example and the test commands. Keep the README style.
- `explainable_ai/explainable_ai.py`: import shap, lime, sklearn tree/forest,
  networkx and pgmpy lazily (flags via `_optional.installed`, modules via
  `_optional.require` inside the methods), like TensorFlow in `unsupervised_learning.py`.
  Goal: `import ai_platform.backend.service_layer.ai_algorithms` loads neither torch
  nor pgmpy (check `sys.modules`) and prints no pgmpy FutureWarning. Keep
  `test_ai_algorithms_optional_imports.py` passing and extend it with this check.
