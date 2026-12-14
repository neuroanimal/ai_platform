README on the repository front page: example scenarios of every basic functionality.
- One short section per area, each a 3-8 line runnable scenario with its expected output shape:
  supervised + model selection, unsupervised / dimension reduction, anomaly detection, time series,
  text (zero-shot, few-shot, translation, keywords, linguistic analysis, PII, documents), OCR/HTR,
  knowledge graph + ontology, RL, genetic algorithm, AutoML, diffusion, CNN/transfer/LoRA, CLIP,
  LLM adapters + structured output, agents, RAG, vector DBs, evaluation, data frames, charts/LaTeX,
  and the access points (CLI, MCP, REST, Streamlit).
- RUN every scenario (in the right venv) before writing it; a scenario that does not run is not
  included. Keep the README readable: short intro, a contents list, scenarios, then links to details.
- This will later feed a GitHub Pages demo page on neuroanimal.github.io - keep the scenarios
  self-contained so they can be copied there.