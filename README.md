# AI Platform

All-purpose AI platform: traditional ML, deep learning, NLP, OCR, LLM adapters,
RAG, vector databases, agent frameworks, evaluation, speech and charts, behind
small adapter contracts.

Principles: add-only evolution, strong layer boundaries
([doc/arch/DEPENDENCY_RULES.md](doc/arch/DEPENDENCY_RULES.md)), plugin-based
extensibility, technology agnosticism.

Runnable examples of every area, with the output they printed, are under
[Example scenarios](#example-scenarios); a static [live demo page](https://neuroanimal.github.io/ai_platform/)
shows them with screenshots (built by `scripts/build_demo_page.py`).

**What really works, and what was only tried with fakes, is in
[doc/VERIFIED.md](doc/VERIFIED.md) ([HTML](doc/VERIFIED.html)).** A feature
listed below is not a promise that it was run against the real service: check
that matrix first. Optional libraries are imported lazily, so a missing one
disables only the code that needs it.

## Environments

- `~/repo/.venv.ai313` (Python 3.13): isolated venv with the ML stack, used for
  all development and tests. `pip install` is constrained by the CFG Back-End's
  pins, so a conflicting package fails instead of changing the Back-End venv.
- `~/repo/.venv.ai-free` (Python 3.13): no pins; CrewAI, langchain-openai, AutoGluon.
- All four venvs at a glance, and `make test-all-venvs`: [doc/VENVS.md](doc/VENVS.md).
- Details, failed installs and traps: [PYTHON_VERSIONS.md](PYTHON_VERSIONS.md),
  [INSTALL.md](INSTALL.md), [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

```bash
pip install -e .                 # core
pip install -e ".[llm]"          # extras: llm, ml, vectordb, rag, viz, all
make install-ml                  # other targets: see the Makefile
```

## Example scenarios

Every scenario below was run on 2026-12-14 in `.venv.ai313` (Python 3.13) and the output shown is what it printed. Each one is self-contained and its source is kept in [scripts/readme_scenarios/](scripts/readme_scenarios/); `scripts/readme_scenarios/run_all.sh <python>` runs them all. Random seeds are fixed, but model-based scores can differ a little between machines. Models come from the Hugging Face cache and are downloaded on first use (the sizes are noted where they matter); nothing here calls a paid API.

**Contents**

- Classic machine learning
  - [Supervised learning and model selection](#supervised-learning-and-model-selection)
  - [Unsupervised learning and dimension reduction](#unsupervised-learning-and-dimension-reduction)
  - [Anomaly detection](#anomaly-detection)
  - [Time series](#time-series)
  - [AutoML](#automl)
- Search, evolution, learning from reward, generation
  - [Genetic algorithm](#genetic-algorithm)
  - [Reinforcement learning](#reinforcement-learning)
  - [Diffusion (vectors)](#diffusion-vectors)
  - [Diffusion (images)](#diffusion-images)
- Text
  - [Zero-shot classification](#zero-shot-classification)
  - [Few-shot classification](#few-shot-classification)
  - [Translation](#translation)
  - [Keywords](#keywords)
  - [Linguistic analysis](#linguistic-analysis)
  - [PII detection and anonymization](#pii-detection-and-anonymization)
  - [Documents to Markdown](#documents-to-markdown)
- Images and OCR
  - [OCR](#ocr)
  - [Handwriting (HTR)](#handwriting-htr)
  - [CNN](#cnn)
  - [Transfer learning](#transfer-learning)
  - [CLIP](#clip)
  - [LoRA fine-tuning](#lora-fine-tuning)
- Knowledge
  - [Knowledge graph](#knowledge-graph)
  - [Rules and inference](#rules-and-inference)
  - [Ontology with a reasoner](#ontology-with-a-reasoner)
- LLMs, agents, RAG, vector databases, evaluation
  - [LLM adapter](#llm-adapter)
  - [Typed answers (structured output)](#typed-answers-structured-output)
  - [Agent framework](#agent-framework)
  - [RAG](#rag)
  - [Vector database](#vector-database)
  - [Evaluation](#evaluation)
- Data frames, charts, LaTeX
  - [Data frames](#data-frames)
  - [Charts](#charts)
  - [LaTeX graphics](#latex-graphics)
  - [Access points](#access-points)

### Classic machine learning

#### Supervised learning and model selection

scikit-learn only.

```python
import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import SupervisedLearning
from ai_platform.backend.service_layer.ai_algorithms.supervised import cross_validate_model, grid_search

rng = np.random.default_rng(0)
X = rng.normal(size=(200, 4)); y = (X[:, 0] + X[:, 1] > 0).astype(int)
fit = SupervisedLearning().svm(X, y)                         # SupervisedResult(model, train_score, ...)
print("train score:", round(fit.train_score, 2))
print("5-fold CV:", round(cross_validate_model(fit.model, X, y, n_splits=5, random_state=0).mean["score"], 2))
best = grid_search(SupervisedLearning().svm(X, y).model[-1], {"C": [0.1, 1, 10]}, X, y, random_state=0)
print("best params:", best.best_params, round(best.best_score, 2))
```

```text
train score: 0.98
5-fold CV: 0.94
best params: {'C': 10} 0.95
```

#### Unsupervised learning and dimension reduction

Also DBSCAN, hierarchical, ICA, SVD, t-SNE, UMAP, autoencoder.

```python
import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import UnsupervisedLearning

X = np.vstack([np.random.default_rng(1).normal(c, 0.3, (50, 5)) for c in (0, 3, 6)])
ul = UnsupervisedLearning()
print("clusters:", np.bincount(ul.kmeans(X, n_clusters=3).labels))
pca = ul.pca(X, n_components=2)
print("PCA shape:", pca.transformed_data.shape, "explained:", pca.explained_variance.round(2))
```

```text
clusters: [50 50 50]
PCA shape: (150, 2) explained: [0.99 0.  ]
```

#### Anomaly detection

Also one-class SVM, control charts, change points, PyOD.

```python
import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import AnomalyDetection

x = np.random.default_rng(0).normal(size=(300, 2)); x[:3] += 8   # three planted outliers
res = AnomalyDetection().isolation_forest(x, contamination=0.01)
print("scores:", res.anomaly_scores.shape, "flagged:", int(np.sum(res.anomalies)))
```

```text
scores: (300,) flagged: 3
```

#### Time series

Also SARIMA, Prophet, LSTM, temporal transformer.

```python
import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import TimeSeriesForecasting

t = np.arange(120)
y = 10 + 0.1 * t + np.sin(t / 6) + np.random.default_rng(0).normal(0, 0.1, 120)
fc = TimeSeriesForecasting().arima(y, order=(2, 1, 1), steps=5)
print("next 5:", fc.predictions.round(2))
```

```text
next 5: [23.07 23.28 23.49 23.69 23.88]
```

#### AutoML

Backends found on this machine are listed first; the scenario uses the scikit-learn fallback so it needs nothing else.

```python
import numpy as np
from ai_platform.backend.service_layer.ai_algorithms.automl import AutoML, available_backends

print("backends:", available_backends())
X = np.random.default_rng(0).normal(size=(200, 4)); y = (X[:, 0] > 0).astype(int)
res = AutoML(backend="sklearn").fit(X, y, time_budget_s=10)
print(res.best_model, [(e.model, round(e.score, 2)) for e in res.leaderboard[:3]])
```

```text
backends: ['flaml', 'mljar', 'h2o', 'sklearn']
decision_tree [('decision_tree', 1.0), ('random_forest', 1.0), ('gradient_boosting', 1.0)]
```

### Search, evolution, learning from reward, generation

#### Genetic algorithm

Real-valued or bit-string individuals (DEAP).

```python
from ai_platform.backend.service_layer.ai_algorithms import GeneticAlgorithm

ga = GeneticAlgorithm(lambda v: sum(x * x for x in v), bounds=[(-5, 5)] * 3,
                      generations=40, seed=1)             # minimise the sphere function
res = ga.run()
print("best:", [round(v, 3) for v in res.best], "fitness:", round(res.best_fitness, 5))
```

```text
best: [-0.003, -0.002, -0.032] fitness: 0.00104
```

#### Reinforcement learning

Tabular Q-learning on a Gymnasium environment; `DeepRLAgent` wraps Stable-Baselines3.

```python
from ai_platform.backend.service_layer.ai_algorithms import QLearningAgent

agent = QLearningAgent("FrozenLake-v1", is_slippery=False, seed=0)
agent.train(episodes=1000)
print("mean return (greedy), std:", agent.evaluate(episodes=20))
```

```text
mean return (greedy), std: (1.0, 0.0)
```

#### Diffusion (vectors)

A small DDPM trained from scratch; needs PyTorch.

```python
import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import ToyDDPM

data = np.random.default_rng(0).normal([2, -2], 0.3, size=(500, 2))
ddpm = ToyDDPM(n_steps=50, epochs=300, seed=0).fit(data)
s = ddpm.sample(200, seed=1)
print("samples", s.shape, "mean ~", s.mean(axis=0).round(1))
```

```text
samples (200, 2) mean ~ [ 2. -2.]
```

#### Diffusion (images)

Text to image through diffusers. The model here is a tiny random test pipeline, so the picture is noise; the default is `stabilityai/sd-turbo`, which downloads several GB on first use, so check its size first.

```python
from ai_platform.backend.service_layer.ai_algorithms import DiffusionImageGenerator

# tiny random test pipeline (not a real model: the picture is noise); default is sd-turbo
gen = DiffusionImageGenerator(model="hf-internal-testing/tiny-stable-diffusion-torch")
img = gen.generate("a red apple", steps=2, seed=0)[0]
print(type(img).__name__, img.size)
```

```text
Image (128, 128)
```

### Text

#### Zero-shot classification

Needs the model `paraphrase-multilingual-MiniLM-L12-v2` (458 MB in the Hugging Face cache here, downloaded once). Methods: `embedding`, `nli`, `llm`.

```python
from ai_platform.backend.service_layer.ai_algorithms import ZeroShotClassifier

zs = ZeroShotClassifier(method="embedding")      # also "nli" and "llm"
for r in zs.classify(["Bank centralny podniósł stopy procentowe.", "Drużyna wygrała mecz 3:1."],
                     labels=["ekonomia", "sport", "polityka"]):
    print(r.label, round(max(r.scores), 2))
```

```text
ekonomia 0.86
sport 0.99
```

#### Few-shot classification

Same embedding model; `method="setfit"` fine-tunes it contrastively.

```python
from ai_platform.backend.service_layer.ai_algorithms import FewShotClassifier

texts = ["great film, loved it", "wonderful acting", "terrible plot", "boring and awful"]
clf = FewShotClassifier(method="prototype").fit(texts, ["pos", "pos", "neg", "neg"])
print(clf.predict(["what a lovely movie", "an awful waste of time"]))
print(clf.classes_, clf.predict_proba(["what a lovely movie"]).round(2))   # one column per class
```

```text
['pos', 'neg']
['neg', 'pos'] [[0. 1.]]
```

#### Translation

Marian models, one per language pair (the pair `pl` to `en` takes 593 MB in the cache here).

```python
from ai_platform.backend.service_layer.ai_algorithms import Translator

print(Translator().translate(["Dzień dobry, jak się masz?"], source="pl", target="en"))
```

```text
['Good morning, how are you?']
```

#### Keywords

YAKE needs no model; `method="keybert"` uses embeddings.

```python
from ai_platform.backend.service_layer.ai_algorithms import TextMining

text = "Bank centralny podniósł stopy procentowe, bo inflacja w kraju wciąż rośnie."
print([(k, round(s, 2)) for k, s in TextMining().keywords(text, method="yake", top_n=3)])
```

```text
[('Bank centralny', 0.95), ('stopy procentowe', 0.95), ('wciąż rośnie', 0.95)]
```

#### Linguistic analysis

spaCy with a Polish model; Morfeusz is available as `morfeusz_analyze`.

```python
from ai_platform.backend.service_layer.ai_algorithms import LinguisticAnalyzer

a = LinguisticAnalyzer().spacy_analyze("Koty piją mleko.", language="pl")
print([(t["text"], t["lemma"], t["pos"]) for t in a.tokens])
```

```text
[('Koty', 'Kot', 'NOUN'), ('piją', 'pić', 'VERB'), ('mleko', 'mleko', 'NOUN'), ('.', '.', 'PUNCT')]
```

#### PII detection and anonymization

Presidio with extra Polish recognizers (PESEL, NIP, phone). Note that a phone number can match two recognizers.

```python
from ai_platform.backend.service_layer.ai_algorithms.text.pii import PIIDetector

d = PIIDetector()
text = "Write to jan.kowalski@example.com or call +48 601 234 567."
print([(f.entity_type, text[f.start:f.end]) for f in d.detect(text, language="en")])
print(d.anonymize(text, language="en"))
```

```text
[('EMAIL_ADDRESS', 'jan.kowalski@example.com'), ('URL', 'example.com'), ('PL_PHONE_NUMBER', '+48 601 234 567'), ('PHONE_NUMBER', '+48 601 234 567')]
Write to <EMAIL_ADDRESS> or call <PL_PHONE_NUMBER>.
```

#### Documents to Markdown

MarkItDown: PDF, DOCX, XLSX, PPTX, HTML and URLs.

```python
import tempfile, pathlib
from ai_platform.backend.service_layer.ai_algorithms.text.documents import to_markdown

p = pathlib.Path(tempfile.mkdtemp()) / "page.html"
p.write_text("<h1>Title</h1><p>Hello <b>world</b></p><ul><li>one</li><li>two</li></ul>")
print(to_markdown(p))
```

```text
# Title
Hello **world**
* one
* two
```

### Images and OCR

#### OCR

Needs the `tesseract` program on PATH.

```python
from PIL import Image, ImageDraw, ImageFont
from ai_platform.backend.service_layer.ai_algorithms import OCR

img = Image.new("RGB", (500, 90), "white")
ImageDraw.Draw(img).text((10, 20), "Hello OCR 2026", fill="black",
                         font=ImageFont.load_default(size=40))
res = OCR().recognize(img)                       # Tesseract by default
print(repr(res.text.strip()))
```

```text
'Hello OCR 2026'
```

#### Handwriting (HTR)

TrOCR (471 MB in the cache here), one text line per call (`segment=True` finds the lines). Typed text is only a smoke test.

```python
from PIL import Image, ImageDraw, ImageFont
from ai_platform.backend.service_layer.ai_algorithms import OCR

# One text line in, TrOCR out. Use a scanned handwritten line; htr_model="polish" selects
# the Polish model. Typed text, as here, is only a smoke test: the text is not meaningful.
img = Image.new("RGB", (500, 90), "white")
ImageDraw.Draw(img).text((10, 20), "hello world", fill="black", font=ImageFont.load_default(size=40))
res = OCR().recognize_handwriting(img)
print(type(res).__name__, res.engine, isinstance(res.text, str))
```

```text
OCRResult trocr:microsoft/trocr-small-handwritten True
```

#### CNN

A small PyTorch CNN with a scikit-learn style `fit` / `predict`.

```python
import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import CNNClassifier

rng = np.random.default_rng(0)
X = rng.normal(size=(120, 1, 12, 12)).astype("float32")
y = (np.arange(120) % 2); X[y == 1, :, :6, :] += 2.0       # class 1: bright top half
clf = CNNClassifier(epochs=15, seed=0).fit(X, y)
print("accuracy:", round(clf.score(X, y), 2))
```

```text
accuracy: 1.0
```

#### Transfer learning

A timm ResNet-18 backbone with a logistic head; the backbone is cached after the first run (90 MB in the cache here).

```python
import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import TransferLearningClassifier

rng = np.random.default_rng(0)
imgs = [np.full((64, 64, 3), c, np.uint8) + rng.integers(0, 20, (64, 64, 3), dtype=np.uint8)
        for c in [20] * 6 + [200] * 6]                        # dark vs bright
y = [0] * 6 + [1] * 6
clf = TransferLearningClassifier().fit(imgs, y)               # timm resnet18 features + logistic head
print(clf.predict(imgs[:2] + imgs[-2:]))
```

```text
[0 0 1 1]
```

#### CLIP

Zero-shot image classification and text-to-image search (1.2 GB in the cache here).

```python
import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import CLIPEncoder

red = np.zeros((64, 64, 3), np.uint8); red[..., 0] = 255
blue = np.zeros((64, 64, 3), np.uint8); blue[..., 2] = 255
clip = CLIPEncoder()
print(clip.classify([red, blue], ["a red square", "a blue square"]))
print(clip.search("a blue square", [red, blue], top_k=1))
```

```text
CLIPClassification(labels=['a red square', 'a blue square'], predictions=['a red square', 'a blue square'], probabilities=array([[0.99204904, 0.00795101],
       [0.00980533, 0.9901946 ]], dtype=float32))
[CLIPSearchHit(index=1, score=0.3074566125869751)]
```

#### LoRA fine-tuning

Only the adapters and the head train; the base model is the multilingual MiniLM above.

```python
from ai_platform.backend.service_layer.ai_algorithms import LoRATextClassifier

texts = ["wspaniały film", "świetna gra aktorska", "okropny scenariusz", "nudne i złe"] * 3
labels = ["pos", "pos", "neg", "neg"] * 3
clf = LoRATextClassifier(epochs=15, lr=1e-3).fit(texts, labels)  # only adapters + head train
print(clf.predict(["wspaniała zabawa", "okropna nuda"]))
```

```text
['pos' 'neg']
```

### Knowledge

#### Knowledge graph

rdflib; an Oxigraph backend and SPARQL `query` are available.

```python
from ai_platform.backend.service_layer.ai_algorithms import KnowledgeGraph

kg = KnowledgeGraph()
kg.add_triples([("Warsaw", "capitalOf", "Poland"), ("Poland", "memberOf", "EU")])
print(kg.shortest_path("Warsaw", "EU"))
print(kg.neighbours("Poland"))
```

```text
['Warsaw', 'Poland', 'EU']
[('out', 'memberOf', 'EU'), ('in', 'capitalOf', 'Warsaw')]
```

#### Rules and inference

A small forward-chaining knowledge base with `why` explanations.

```python
from ai_platform.backend.service_layer.ai_algorithms.knowledge import KnowledgeBase

kb = KnowledgeBase()
kb.tell("anna", "parentOf", "bob"); kb.tell("bob", "parentOf", "carl")
kb.add_rule([("?x", "parentOf", "?y"), ("?y", "parentOf", "?z")], ("?x", "grandparentOf", "?z"))
kb.infer()
print(kb.ask(("?who", "grandparentOf", "carl")))
```

```text
[{'?who': 'anna'}]
```

#### Ontology with a reasoner

owlready2; the reasoner (HermiT) needs Java.

```python
from ai_platform.backend.service_layer.ai_algorithms.knowledge.ontology import Ontology

onto = Ontology.create("http://example.org/zoo.owl")
onto.add_class("Animal"); onto.add_class("Dog", "Animal"); onto.add_class("Cat", "Animal")
onto.disjoint("Dog", "Cat")
onto.add_individual("rex", "Dog")
print("consistent:", onto.reason())                       # needs Java (HermiT)
print("classes of rex:", onto.inferred_classes("rex"))
```

```text
consistent: True
classes of rex: ['Dog']
```

### LLMs, agents, RAG, vector databases, evaluation

#### LLM adapter

Needs a running Ollama (`ollama pull qwen2.5:0.5b`). The same `initialize` / `generate` contract serves OpenAI, Anthropic, Google, Mistral and the other adapters; hosted ones need their API key.

```python
from ai_platform.common.llm.ollama_adapter import OllamaAdapter

llm = OllamaAdapter()
llm.initialize({"model": "qwen2.5:0.5b", "max_tokens": 16, "temperature": 0})   # local Ollama
print(repr(llm.generate("Say hello in one word.")))
llm.shutdown()
```

```text
'Hello.'
```

#### Typed answers (structured output)

Pydantic model in, validated object out; re-asks the model when validation fails. Needs Ollama with `qwen2.5:1.5b`.

```python
from pydantic import BaseModel
from ai_platform.common.llm.structured_output import structured_output

class City(BaseModel):
    name: str
    country: str

# Instructor over Ollama's OpenAI-compatible endpoint; re-asks when validation fails
city = structured_output("http://127.0.0.1:11434", "qwen2.5:1.5b", City,
                         "Give the capital of Poland.", temperature=0)
print(city)
```

```text
name='Warsaw' country='Poland'
```

#### Agent framework

One `execute` contract over LangChain, LangGraph, CrewAI, AutoGen, Haystack and others. Needs Ollama with `qwen2.5:1.5b`.

```python
from ai_platform.common.llm.ollama_adapter import OllamaAdapter
from ai_platform.common.framework.langchain_adapter import LangChainAdapter

llm = OllamaAdapter(); llm.initialize({"model": "qwen2.5:1.5b", "max_tokens": 16, "temperature": 0})
agent = LangChainAdapter()          # also: langgraph, crewai, autogen, haystack, ...
agent.initialize({"prompt": "Answer in one word: {q}", "llm": llm})
print(agent.execute({"input": "capital of Poland?"})["output"])
```

```text
Warsaw
```

#### RAG

The native stack here; LlamaIndex, LangChain, Haystack, DSPy, LightRAG, txtai and others share the contract. Without an LLM configured, `query` returns the retrieved sources.

```python
from ai_platform.common.rag.native_rag_adapter import NativeRAGAdapter

rag = NativeRAGAdapter()            # also: llamaindex, langchain, haystack, txtai, lightrag, ...
rag.initialize({"top_k": 1})
rag.ingest([{"id": "cpi", "text": "CPI inflation measures the change in consumer prices."},
            {"id": "fx", "text": "The USD/PLN rate is the price of one dollar in zloty."}])
print([(s["document_id"], round(s["score"], 2)) for s in rag.query("What does CPI measure?")["sources"]])
```

```text
[('cpi', 0.18)]
```

#### Vector database

FAISS runs in-process; Qdrant, Weaviate, Milvus, pgvector and others need a server.

```python
from ai_platform.common.vectordb.faiss_adapter import FAISSAdapter

db = FAISSAdapter()                 # in-process; also chromadb, qdrant, pgvector, lancedb, ...
db.connect({"dimension": 3, "metric": "cosine"})
db.insert([[1, 0, 0], [0, 1, 0], [0.7, 0.7, 0]], [{"id": "x"}, {"id": "y"}, {"id": "xy"}])
print([(r["id"], round(r["score"], 3)) for r in db.search([0.9, 0.1, 0], top_k=2)])
```

```text
[('x', 0.994), ('xy', 0.781)]
```

#### Evaluation

Native metrics; RAGAS, DeepEval, MLflow, W&B and others sit behind the same `evaluate`.

```python
from ai_platform.common.evaluation.native_evaluation_adapter import NativeEvaluationAdapter

ev = NativeEvaluationAdapter(); ev.initialize({})
res = ev.evaluate(["17 times 23 is 391.", "12%"], ["391", "12%"])
print({k: round(v, 3) for k, v in res["metrics"].items()})
```

```text
{'exact_match': 0.5, 'contains': 1.0, 'token_f1': 0.667, 'rouge_l': 0.667, 'numeric_match': 1.0}
```

### Data frames, charts, LaTeX

#### Data frames

Same calls over pandas, Polars, Dask, DuckDB, Ibis and PySpark.

```python
import pandas as pd
from ai_platform.common.engine.df.pandas_adapter import PandasDataFrame  # also polars, dask, duckdb, ...

df = PandasDataFrame()
df.df = pd.DataFrame({"city": ["A", "A", "B"], "sales": [1, 2, 5]})
print(df.group_agg(["city"], {"sales": "sum"}))
```

```text
  city  sales
0    A      3
1    B      5
```

#### Charts

Plotly here; Altair, Bokeh, Matplotlib, Seaborn, plotnine and others share `plot` and `save`.

```python
import os, tempfile
from ai_platform.common.visualization.plotly_adapter import PlotlyAdapter  # also matplotlib, altair, bokeh, ...

chart = PlotlyAdapter(); chart.initialize({})
chart.plot({"x": [1, 2, 3], "series": {"a": [1, 4, 9]}}, "line", title="Squares")
target = os.path.join(tempfile.mkdtemp(), "squares.html"); chart.save(target)
print(os.path.basename(target), os.path.getsize(target) > 1000)
```

```text
squares.html True
```

#### LaTeX graphics

Rendering needs nothing. Compiling needs TeX Live with the `standalone` class: it is not installed in this venv's TinyTeX, so the compile step is left as a comment and was not run.

```python
from ai_platform.common.latex.pgfplots_adapter import PGFPlotsAdapter

tex = PGFPlotsAdapter(); tex.initialize({})
source = tex.render("\\addplot {x^2};")        # a complete LaTeX document
print(source.splitlines()[0], "...", len(source), "chars")
# tex.compile(source, "plot.pdf") runs latexmk: needs TeX Live with the 'standalone' class
```

```text
\documentclass[border=2pt]{standalone} ... 195 chars
```

### Access points

All of them call the same functions (`ai_algorithms/operations.py`), for local use on 127.0.0.1.

**CLI**

```bash
python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli keywords "Bank centralny podniósł stopy." --language pl
python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli lcs ABCBDAB BDCABA
```

```text
0.863	stopy
0.771	centralny
0.771	podniósł
BCBA
```

**REST API** (FastAPI, interactive docs at `/docs`)

```bash
python -m ai_platform.backend.ui_layer.rest.ai_algorithms_api_server --port 8800 &
curl -s -X POST localhost:8800/keywords -H 'Content-Type: application/json' \
     -d '{"text": "Bank centralny podniósł stopy.", "language": "pl"}'
```

```text
{"method":"yake","keywords":[{"keyword":"Bank centralny","score":0.9529},{"keyword":"podniósł stopy","score":0.9529}, ...
```

With `AIP_REST_API_KEY` set, every request needs the header `X-API-Key`.

**MCP server** (FastMCP over stdio), here called with the official `mcp` client:

```python
import asyncio, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print(len(tools.tools), "tools, e.g.", [t.name for t in tools.tools][:4])
asyncio.run(main())
```

```text
17 tools, e.g. ['ocr', 'translate', 'zero_shot', 'keywords']
```

**Streamlit app**

```bash
streamlit run code/backend/ui_layer/web/streamlit_app/ai_algorithms_app.py
```

Checked by starting it headless and reading `/_stcore/health`, which answered `ok`; the pages themselves were not clicked through.

## Tutorials

Four short walk-throughs in [doc/tutorials/](doc/tutorials/). Each one was run top to bottom by
`scripts/run_tutorial.py`, which writes the real output under every code block.

1. [Tabular classification end to end](doc/tutorials/01_tabular_classification.md): split, cross-validation, grid and Optuna search, AutoML comparison, SHAP.
2. [A Polish text pipeline](doc/tutorials/02_polish_text_pipeline.md): document to Markdown, PII anonymisation, keywords, zero-shot, spaCy and Morfeusz.
3. [RAG with a local model](doc/tutorials/03_rag_local_model.md): ingest, retrieve, answer, evaluate with RAGAS and DeepEval and a local judge.
4. [Knowledge](doc/tutorials/04_knowledge.md): graph, SPARQL, OWL reasoning, SHACL validation.

## What exists (details)

Commands are run from the repository root with the package importable
(`pip install -e .`). Module READMEs hold the details.

| Area | Where | One command | Details |
|---|---|---|---|
| ML adapters (scikit-learn, XGBoost, LightGBM, CatBoost, PyTorch, TensorFlow, Keras, JAX, MXNet) | `code/common/ml/` | `python -m ai_platform.common.example.ml_example` | [ml](code/common/ml/README.md) |
| LLM adapters (local servers, OpenAI-compatible, hosted APIs, LiteLLM, typed answers) | `code/common/llm/` | `python -m ai_platform.common.example.llm_example` | [llm](code/common/llm/README.md) |
| LLM benchmark | `backend/.../llm_benchmark/` | `python -m ai_platform.backend.ui_layer.cli.llm_benchmark_cli list` | [cli](code/backend/ui_layer/cli/README.md) |
| RAG stacks (native, Haystack, LlamaIndex, LangChain, DSPy, LightRAG, txtai, ...) and retrieval benchmark | `code/common/rag/` | `python -m ai_platform.backend.ui_layer.cli.rag_benchmark_cli run --embedders hashing --output /tmp/r.json` | [rag](code/common/rag/README.md) |
| Vector databases | `code/common/vectordb/` | `python -m ai_platform.common.example.vectordb_example` | [vectordb](code/common/vectordb/README.md) |
| Agent frameworks | `code/common/framework/` | `python -m ai_platform.common.example.framework_example` | [framework](code/common/framework/README.md) |
| Evaluation and observability | `code/common/evaluation/` | `python -m ai_platform.common.example.evaluation_example` | [evaluation](code/common/evaluation/README.md) |
| Prompt tools, protocol adapters (MCP, ACP, A2A) | `code/common/prompt/`, `code/common/protocol/` | `python -m ai_platform.common.example.prompt_example` | module READMEs |
| Low-code platforms (n8n, Flowise, ...) | `code/common/lowcode/` | `python -m ai_platform.common.example.lowcode_example` | [lowcode](code/common/lowcode/README.md) |
| Data frame engines (pandas, Polars, Dask, DuckDB, Ibis, PySpark) and pipelines | `code/common/engine/` | `pytest --import-mode=importlib test/functional/integration_test/test_df_engines.py` | [df](code/common/engine/df/README.md) |
| Charts (Altair, Bokeh, Matplotlib, Plotly, Seaborn, plotnine, pyecharts, folium, great_tables, PGF/PGFPlots) | `code/common/visualization/` | `python -m ai_platform.common.example.visualization_example` | [visualization](code/common/visualization/README.md) |
| Speech (TTS, STT, speech-to-speech) | `code/common/speech/` | `python -m ai_platform.backend.ui_layer.cli.speech_cli list` | [speech](code/common/speech/README.md), [SPEECH.md](doc/arch/SPEECH.md) |
| NLP providers (Stanza, spaCy) | `code/common/nlp/` | `pytest --import-mode=importlib test/config/test_env/test_nlp_spacy_provider.py` | - |
| Image, video, scientific and SVG tool adapters (ImageMagick, FFmpeg, MATLAB, Octave, Inkscape, ...) | `code/common/image_tool/`, `video_tool/`, `scientific_tool/`, `svg/` | `python -m ai_platform.common.example.image_tool_example` | wrappers around programs that must be installed; see the matrix |
| LaTeX graphics (TikZ, PGF, PGFPlots, CircuiTikZ, Asymptote, MetaPost) | `code/common/latex/`, `code/common/visualization/pgf_matplotlib_adapter.py` | `python -m ai_platform.common.example.latex_example` | needs TeX on PATH (TinyTeX in `~/.TinyTeX/bin/x86_64-linux`); Asymptote and MetaPost are not installed here |
| YAML and JSON Schema tools | `code/common/engine/`, `code/common/tool/` | `python code/common/tool/yaml_cli.py in.yaml out.yaml --flavor standard-system` | [FORMAT_PROCESSING.md](doc/FORMAT_PROCESSING.md) |

### AI algorithms (`code/backend/service_layer/ai_algorithms/`)

Heavy libraries are imported on first use, so importing the package stays cheap.

| Module | Content |
|---|---|
| `supervised`, `unsupervised` | SVM, kNN, naive Bayes, perceptron, model selection; clustering, PCA, ICA, t-SNE, UMAP, autoencoder |
| `deep_learning` | CNN (torch or Lightning), RNN/GRU/LSTM, SimCLR, CLIP, LoRA, transfer learning, fastai tabular |
| `text` | zero-shot, translation, keywords, linguistic analysis, documents, PII (Polish recognizers), corpora, sentiment, diachrony (first slice), web text |
| `ocr` | Tesseract, TrOCR (`htr_model="polish"` for Polish handwriting) |
| `knowledge` | knowledge graph (rdflib, Oxigraph), ontology with reasoning, SHACL, LinkML, Wikimedia |
| `automl` | FLAML, MLJAR, H2O, AutoGluon (free venv), sklearn fallback |
| `explainable_ai`, `anomaly_detection`, `time_series`, `computer_vision`, `data_mining`, `reinforcement`, `generative`, `evolutionary`, `algorithms` | see the module docstrings |

```python
from ai_platform.backend.service_layer.ai_algorithms import SupervisedLearning
import numpy as np
X = np.random.randn(100, 4); y = (X[:, 0] > 0).astype(int)
print(SupervisedLearning().svm(X, y).train_score)
```

### Ways to reach ai_algorithms

All use the same functions (`ai_algorithms/operations.py`). They are for local use and bind
to 127.0.0.1. Only the REST API has an optional key: with `AIP_REST_API_KEY` set, every request
needs the header `X-API-Key`.

| Interface | Command |
|---|---|
| CLI (`ocr`, `translate`, `zero-shot`, `keywords`, `analyze`, `kg-query`, `greedy`, `knapsack`, `lcs`, `viterbi`, `perceptron`, `rnn`, `clip`, `simclr`, `pii`, `documents`) | `python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli keywords "Bank centralny podniósł stopy." --language pl` |
| MCP server (FastMCP, stdio) | `python -m ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server` (always with `-m`; verified over stdio with the official `mcp` client by `test/functional/integration_test/test_interfaces_live.py`; not registered in a real kiro-cli session, whose non-interactive mode disables MCP here) |
| REST API (FastAPI, `/docs`) | `python -m ai_platform.backend.ui_layer.rest.ai_algorithms_api_server --port 8800` |
| Streamlit app | `streamlit run code/backend/ui_layer/web/streamlit_app/ai_algorithms_app.py` |
| Browser chat (streaming, documents, tools; algorithm tools with `--allow-algorithms`) | `python3 -m ai_platform.backend.ui_layer.web.chat_server`, see [chat README](code/frontend/channel/web/chat/README.md) |

MCP registration example (`~/.kiro/settings/mcp.json`):

```json
{"mcpServers": {"ai-algorithms": {
  "command": "/home/estagrz/repo/.venv.ai313/bin/python",
  "args": ["-m", "ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server"],
  "env": {"OMP_NUM_THREADS": "2", "TF_CPP_MIN_LOG_LEVEL": "3"}}}}
```

### Other CLIs

- `api_keys_cli`: checks provider keys through free metadata endpoints; `--live`
  sends one tiny completion per provider (costs money, opt-in).
- `llm_benchmark_cli`, `rag_benchmark_cli`, `agent_benchmark_cli`,
  `benchmark_overview_cli`: benchmarks with HTML and Markdown reports
  (reports under `doc/report/benchmarks/`).
- `scripts/night_run/`: the unattended night runs; one result file per task in
  `scripts/night_run/results/`.

## Architecture

```text
ai_platform/
├── code/
│   ├── common/      # adapters and shared components (ml, llm, rag, vectordb, framework, ...)
│   ├── backend/     # service_layer (ai_algorithms, macro) and ui_layer (cli, mcp, rest, web)
│   └── frontend/    # frontend channels (may not import backend)
├── test/            # test suites
├── doc/             # architecture, reports, VERIFIED.md
└── scripts/         # benchmarks, demos, night run
```

See [ARCHITECTURE.md](doc/arch/ARCHITECTURE.md) and
[DEPENDENCY_RULES.md](doc/arch/DEPENDENCY_RULES.md). The adapter registries
(`ml_registry`, `llm_registry`, ...) start empty: adapters are not registered
automatically, import the adapter class or register it yourself, e.g.
`get_registry().register("pytorch", PyTorchAdapter)` from `ai_platform.common.ml.ml_registry`.

## Testing

```bash
# all of it (hyphens in test directory names need --import-mode=importlib)
OMP_NUM_THREADS=2 TF_CPP_MIN_LOG_LEVEL=3 pytest --import-mode=importlib -q -n 8 test/

# unit tests of adapters, no servers needed
pytest --import-mode=importlib test/basic-structural/

# architecture rule (layer imports)
pytest --import-mode=importlib test/basic-structural/white-box/architecture_rule/

# live tests: skip by themselves when the model, library or server is missing
pytest --import-mode=importlib test/functional/integration_test/

# environment checks (standalone scripts, one process each)
python test/non-functional/compatibility_test/environment/run_env_checks.py

# static checks of ai_algorithms (findings are listed in TODO.md)
make lint-ruff typecheck-ty typecheck-pyrefly
```

Servers used by the live tests (Qdrant, Weaviate, Milvus, pgvector, Chroma, n8n,
Langfuse) run in Docker as `aip-<name>` and are removed after each run; the
`docker run` commands are in the night-run result files. Ollama must be running
for the LLM live tests.

## Regenerating the demo page

The code cards of the [live demo page](https://neuroanimal.github.io/ai_platform/) are rendered
from the section "Example scenarios" of this README, so a README change is carried to the page by
regenerating it (screenshots in `<out>/assets/` and the layout stay as they are):

```bash
python scripts/build_demo_page.py ~/repo/github/neuroanimal.github.io/ai_platform
```

Then commit `index.html` in the Pages repository. The interactive sub-page is built separately by
`scripts/build_interactive_demo.py`. Checked 2026-12-17: the output is identical to the published page.

## Regenerating the verification matrix

`python scripts/build_verified.py` rewrites `doc/VERIFIED.md` and
`doc/VERIFIED.html` from the rows in that script. Edit the rows when a night run
or a test changes what is known.

## Contributing

1. Follow add-only evolution and respect layer boundaries.
2. Add tests for new features; a live test must skip when its dependency is absent.
3. Pylint 10.00/10 for new Python files, docstrings on every function.
4. Update the module README and the rows of `scripts/build_verified.py`.

## License

See [LICENSE](LICENSE).
