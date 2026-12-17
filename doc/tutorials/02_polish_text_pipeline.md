# Tutorial 2: a Polish text pipeline

One document goes through five steps: conversion to Markdown, anonymisation of personal data,
keywords, zero-shot topic classification, and linguistic analysis (spaCy and Morfeusz). Each step
uses the output of the one before it. Needs `.venv.ai313`; the spaCy Polish model, the multilingual
MiniLM embedding model (458 MB, downloaded once into the Hugging Face cache) and Morfeusz must be
installed. No server, no paid API. The PESEL, NIP and phone number below are well-known test
values (their checksums are valid), not a real person's.

Run it: `python scripts/run_tutorial.py doc/tutorials/02_polish_text_pipeline.md` executes every
block top to bottom and writes the real output under it.

## 1. Document to Markdown

`to_markdown` (MarkItDown) reads PDF, DOCX, XLSX, PPTX, HTML or a URL. An HTML file is used here
so the tutorial needs no binary sample.

```python
import pathlib, tempfile
from ai_platform.backend.service_layer.ai_algorithms.text.documents import to_markdown

html = """<h1>Informacja prasowa</h1>
<p>Jan Kowalski (PESEL 44051401359, e-mail jan.kowalski@example.com, tel. +48 601 234 567)
złożył reklamację dotyczącą faktury firmy z NIP 123-456-32-18.</p>
<p>Bank centralny podniósł stopy procentowe, bo inflacja w kraju wciąż rośnie.
Ekonomiści spodziewają się dalszych podwyżek w przyszłym kwartale.</p>"""
path = pathlib.Path(tempfile.mkdtemp()) / "informacja.html"
path.write_text(html, encoding="utf-8")
markdown = to_markdown(path)
print(markdown)
```

```text
# Informacja prasowa

Jan Kowalski (PESEL 44051401359, e-mail jan.kowalski@example.com, tel. +48 601 234 567)
złożył reklamację dotyczącą faktury firmy z NIP 123-456-32-18.

Bank centralny podniósł stopy procentowe, bo inflacja w kraju wciąż rośnie.
Ekonomiści spodziewają się dalszych podwyżek w przyszłym kwartale.
```

## 2. Anonymise personal data

`PIIDetector` is Presidio with extra Polish recognizers (PESEL, NIP, REGON, IBAN, phone), each
checked by its checksum. `detect` shows what was found, `anonymize` replaces it. Anonymise
**before** the text goes anywhere else (a model, a log, a search index).

```python
from ai_platform.backend.service_layer.ai_algorithms.text.pii import PIIDetector

pii = PIIDetector()
for f in pii.detect(markdown, language="pl", merge_overlaps=True):
    print(f"{f.entity_type:16s} {f.text!r}")
clean = pii.anonymize(markdown, language="pl")
print()
print(clean)
```

```text
PERSON           'Jan Kowalski'
PL_PESEL         '44051401359'
EMAIL_ADDRESS    'jan.kowalski@example.com'
PL_PHONE_NUMBER  '+48 601 234 567'
PL_NIP           '123-456-32-18'

# Informacja prasowa

<PERSON> (PESEL <PL_PESEL>, e-mail <EMAIL_ADDRESS>, tel. <PL_PHONE_NUMBER>)
złożył reklamację dotyczącą faktury firmy z NIP <PL_NIP>.

Bank centralny podniósł stopy procentowe, bo inflacja w kraju wciąż rośnie.
Ekonomiści spodziewają się dalszych podwyżek w przyszłym kwartale.
```

Which entities are found depends on the recognizers of the chosen language, so check the result
on your own data: a recognizer that is not there fails silently, not loudly.

## 3. Keywords

YAKE needs no model and works per document.

```python
from ai_platform.backend.service_layer.ai_algorithms import TextMining

body = clean.strip().split("\n\n")[-1]   # the news paragraph, without the anonymised <TAGS>
for keyword, score in TextMining().keywords(body, method="yake", top_n=5, language="pl"):
    print(f"{score:.2f}  {keyword}")
```

```text
0.98  Bank centralny
0.98  stopy procentowe
0.98  wciąż rośnie
0.96  centralny podniósł
0.96  podniósł stopy
```

## 4. Zero-shot classification

No training data: each sentence is compared with the label names in a multilingual embedding
space. Labels can be written in Polish.

```python
from ai_platform.backend.service_layer.ai_algorithms import ZeroShotClassifier

sentences = ["Bank centralny podniósł stopy procentowe, bo inflacja w kraju wciąż rośnie.",
             "Klient złożył reklamację dotyczącą faktury.",
             "Drużyna wygrała mecz 3:1."]
labels = ["ekonomia", "reklamacja", "sport"]
zs = ZeroShotClassifier(method="embedding")
for sentence, result in zip(sentences, zs.classify(sentences, labels=labels)):
    print(f"{result.label:11s} {max(result.scores):.2f}  {sentence[:55]}")
```

```text
ekonomia    0.99  Bank centralny podniósł stopy procentowe, bo inflacja w
reklamacja  1.00  Klient złożył reklamację dotyczącą faktury.
sport       0.99  Drużyna wygrała mecz 3:1.
```

## 5. Linguistic analysis

spaCy gives sentences, lemmas, parts of speech, dependencies and entities. Morfeusz 2 is the
Polish morphological analyser and shows **every** possible reading of a form, which is what you
want when one spelling has several lemmas.

```python
from ai_platform.backend.service_layer.ai_algorithms import LinguisticAnalyzer

analyzer = LinguisticAnalyzer()
analysis = analyzer.spacy_analyze("Bank centralny podniósł stopy procentowe.", language="pl")
for t in analysis.tokens:
    print(f"{t['text']:12s} {t['lemma']:12s} {t['pos']:6s} {t['dep']}")
print()
for word in ["stopy", "zamek", "piją"]:
    print(f"{word:6s} -> {analyzer.morfeusz_lemmas(word)}")
```

```text
Bank         bank         NOUN   nsubj
centralny    centralny    ADJ    amod
podniósł     podnieść     VERB   ROOT
stopy        stopa        NOUN   obj
procentowe   procentowy   ADJ    amod
.            .            PUNCT  punct

stopy  -> ['stop', 'stopa']
zamek  -> ['zamek']
piją   -> ['pić']
```

`zamek` and `piją` have one lemma each. `stopy` is both "stopa" (foot, rate) and "stop" (alloy): spaCy picks one reading in context,
Morfeusz lists all of them. Use spaCy for running text and Morfeusz for dictionary-style questions.
