# Tutorial 3: RAG with a local model, and how to evaluate it

Ingest a few documents, retrieve passages, answer from them with a local LLM, then measure the
result twice: retrieval (did the right document come back?) and answer quality (RAGAS and
DeepEval with a local judge). Everything runs on this machine through Ollama, so nothing is sent
to a paid API.

Needs `.venv.ai313` and a running Ollama with `bge-m3` (embeddings, 1.2 GB), `qwen2.5:3b` (answers,
1.9 GB) and `gemma3:4b` (judge, 3.4 GB); `ollama pull <name>` if one is missing. The corpus is five
short invented notes, so you can read all of it and check every answer yourself.

Run it: `python scripts/run_tutorial.py doc/tutorials/03_rag_local_model.md` executes every block
top to bottom and writes the real output under it. A 3B model and a 4B judge are small: answers
and judge scores vary between runs, so read the **ordering** of scores, not their decimals.

## 1. Documents and the pipeline

`NativeRAGAdapter` is chunk, embed, vector store, retrieve, LLM. The embedder is given as a spec
string (`ollama:bge-m3`), the store defaults to in-memory SQLite.

```python
from ai_platform.common.llm.ollama_adapter import OllamaAdapter
from ai_platform.common.rag.native_rag_adapter import NativeRAGAdapter

DOCS = [
    {"id": "vpn", "text": "To use the VPN, install the Cloudflare client and sign in with your company "
                          "account. Split tunnelling means only company subnets go through the VPN."},
    {"id": "gerrit", "text": "Code changes are reviewed in Gerrit. A change needs Code-Review +2 and a "
                             "passing Verified vote before it can be submitted."},
    {"id": "backup", "text": "The nightly backup runs at 02:30 and keeps the last 14 copies. "
                             "Restoring a copy takes about 20 minutes."},
    {"id": "holiday", "text": "Employees have 26 days of paid leave per year. Leave requests are "
                              "approved by the line manager in the HR portal."},
    {"id": "printer", "text": "The third-floor printer is named PRN-3 and needs a badge to release a job. "
                              "Colour printing is only available on PRN-5."},
]
llm = OllamaAdapter()
llm.initialize({"model": "qwen2.5:3b", "max_tokens": 120, "temperature": 0})
rag = NativeRAGAdapter()
rag.initialize({"embedder": "ollama:bge-m3", "llm": llm, "top_k": 2, "chunk_size": 400,
                "max_tokens": 120, "temperature": 0})
rag.ingest(DOCS)
print("ingested", len(DOCS), "documents")
```

```text
ingested 5 documents
```

## 2. Retrieve and answer

`query` returns the answer and the sources it was built from, with scores. Always look at the
sources: a wrong answer is usually a wrong passage.

```python
question = "How many copies does the nightly backup keep?"
result = rag.query(question)
print("answer :", result["answer"].strip())
for s in result["sources"]:
    print(f"source : {s['document_id']:8s} {s['score']:.2f}")
```

```text
answer : The nightly backup keeps the last 14 copies. [1]
source : backup   0.79
source : holiday  0.37
```

## 3. Evaluate retrieval

A small question set with the document that answers each. `score_query` gives hit@k, recall@k
and the reciprocal rank; the mean of the last one over the set is MRR.

```python
from ai_platform.common.evaluation.retrieval_metrics import score_query, aggregate_retrieval

QA = [("How many copies does the nightly backup keep?", "backup", "14"),
      ("What do I need before I can submit a change in Gerrit?", "gerrit", "Code-Review +2 and a passing Verified vote"),
      ("How many days of paid leave do employees get?", "holiday", "26 days"),
      ("Which printer can print in colour?", "printer", "PRN-5"),
      ("What is split tunnelling?", "vpn", "Only company subnets go through the VPN")]
per_query = []
for q, doc_id, _ in QA:
    ranked = [s["document_id"] for s in rag.retrieve(q)]
    per_query.append(score_query(ranked, [doc_id], ks=(1, 2)))
    print(f"{doc_id:8s} -> {ranked}")
print({k: round(v, 2) for k, v in aggregate_retrieval(per_query).items()})
```

```text
backup   -> ['backup', 'holiday']
gerrit   -> ['gerrit', 'backup']
holiday  -> ['holiday', 'backup']
printer  -> ['printer', 'vpn']
vpn      -> ['vpn', 'printer']
{'hit@1': 1.0, 'hit@2': 1.0, 'recall@1': 1.0, 'recall@2': 1.0, 'mrr': 1.0}
```

## 4. Generate the answers to judge

The same questions, answered by the pipeline; the retrieved passages are kept because the
judge needs them.

```python
questions = [q for q, _, _ in QA]
references = [r for _, _, r in QA]
answers, contexts = [], []
for q in questions:
    res = rag.query(q)
    answers.append(res["answer"].strip())
    contexts.append([s["text"] for s in res["sources"]])
for q, a in zip(questions, answers):
    print(f"Q: {q}\nA: {a}\n")
```

```text
Q: How many copies does the nightly backup keep?
A: The nightly backup keeps the last 14 copies. [1]

Q: What do I need before I can submit a change in Gerrit?
A: Before you can submit a change in Gerrit, you need a Code-Review +2 and a passing Verified vote. [1]

Q: How many days of paid leave do employees get?
A: Employees have 26 days of paid leave per year. [1]

Q: Which printer can print in colour?
A: PRN-5 can print in colour. This is derived from the passage [1] which states "Colour printing is only available on PRN-5."

Q: What is split tunnelling?
A: Split tunnelling means only company subnets go through the VPN. This is stated in [1] of the provided context.
```

## 5. RAGAS with a local judge

RAGAS metrics are scored by an LLM. The judge is `gemma3:4b` through Ollama's OpenAI-compatible
endpoint, with `bge-m3` for the embedding part. `faithfulness` asks whether the answer is
supported by the retrieved passages; `answer_correctness` compares it with the reference.

```python
from openai import AsyncOpenAI
from ragas.embeddings import OpenAIEmbeddings
from ragas.llms import llm_factory
from ragas.metrics.collections import AnswerCorrectness, Faithfulness
from ai_platform.common.evaluation.ragas_adapter import RAGASAdapter

client = AsyncOpenAI(base_url="http://127.0.0.1:11434/v1", api_key="ollama")
judge = llm_factory("gemma3:4b", provider="openai", client=client, temperature=0)
emb = OpenAIEmbeddings(client=client, model="bge-m3")
ragas = RAGASAdapter()
ragas.initialize({"metrics_objects": [Faithfulness(llm=judge),
                                      AnswerCorrectness(llm=judge, embeddings=emb)]})
rr = ragas.evaluate(answers, references, questions=questions, contexts=contexts)
print({k: round(v, 2) for k, v in rr["metrics"].items()})
for name, scores in rr["per_example"].items():
    print(f"{name:20s}", [round(x, 2) for x in scores])
```

```text
{'faithfulness': 1.0, 'answer_correctness': 0.68}
faithfulness         [1.0, 1.0, 1.0, 1.0, 1.0]
answer_correctness   [0.61, 0.56, 0.89, 0.64, 0.69]
```

## 6. DeepEval with the same judge

DeepEval has its own metric objects; `AnswerRelevancyMetric` asks whether the answer is on the
question, `FaithfulnessMetric` whether it is backed by the context.

```python
import os
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
from deepeval.models import OllamaModel
from ai_platform.common.evaluation.deepeval_adapter import DeepEvalAdapter

dj = OllamaModel(model="gemma3:4b", base_url="http://127.0.0.1:11434", temperature=0)
deep = DeepEvalAdapter()
deep.initialize({"metrics_objects": [
    AnswerRelevancyMetric(threshold=0.5, model=dj, async_mode=False, include_reason=False),
    FaithfulnessMetric(threshold=0.5, model=dj, async_mode=False, include_reason=False)]})
dr = deep.evaluate(answers, references, questions=questions, contexts=contexts)
print({k: round(v, 2) for k, v in dr["metrics"].items()})
print("passing share:", {k: round(v, 2) for k, v in dr["passed"].items()})
```

```text
{'Answer Relevancy': 0.7, 'Faithfulness': 0.57}
passing share: {'Answer Relevancy': 1.0, 'Faithfulness': 0.8}
```

Read these two sets of numbers with care. The answers in section 4 are all correct, yet
`answer_correctness` is only 0.56 to 0.89 (it mixes a statement check with embedding similarity to
a very short reference such as "14"), and the two tools disagree on faithfulness (1.0 against
0.57) for the same answers, because each asks the small judge a different question. A 4B judge is
good enough to rank a good answer above an off-topic one (see
`test/functional/integration_test/test_eval_live.py`), not to give absolute grades. Use the scores
to compare two configurations of the same pipeline with the same judge, never across tools.

## 7. A question the documents cannot answer

The default prompt tells the model to say it does not know. Check that it does: a RAG that
invents an answer to this is worse than one that fails the questions above.

```python
res = rag.query("What is the CEO's favourite colour?")
print("answer :", res["answer"].strip())
print("sources:", [(s["document_id"], round(s["score"], 2)) for s in res["sources"]])
rag.shutdown()
llm.shutdown()
```

```text
answer : I do not know.
sources: [('printer', 0.43), ('holiday', 0.31)]
```

When retrieval metrics are good and the judge scores are bad, look at the prompt and the model;
when retrieval metrics are bad, no model will fix it: change the chunk size, the embedder or
`top_k` first.
