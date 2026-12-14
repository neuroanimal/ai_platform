"""
Text mining: terms, n-grams, topics, word vectors, keywords and similarity.

- ``tfidf_top_terms`` / ``document_similarity``: scikit-learn TF-IDF;
- ``ngram_counts``: most frequent word n-grams;
- ``lda_topics``: Latent Dirichlet Allocation topic model (gensim);
- ``train_word2vec``: word embeddings learned from the corpus (gensim);
- ``keywords``: keyword extraction with YAKE (statistical, unsupervised, any
  language) or KeyBERT (embedding-based, multilingual default model).

Tokenisation is a Unicode-aware regex (letters and digits, lower-cased, at least
``min_token_length`` characters), so Polish diacritics are kept. Pass
``stop_words`` to drop function words; nothing is dropped by default.

Every method that takes ``docs`` accepts a list of strings or a ``Corpus`` (its
``texts()`` are used); ``keywords`` takes one text, a ``Corpus`` is joined with newlines.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

import numpy as np

from .._optional import require
from .corpora import Corpus

TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
DEFAULT_KEYBERT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


@dataclass
class TopicModelResult:
    """Topics as (word, weight) lists, the topic mixture of every document, and the model."""
    topics: List[List[Tuple[str, float]]]
    document_topics: List[List[Tuple[int, float]]]
    model: Any = None
    coherence: Optional[float] = None
    extra: Dict[str, Any] = field(default_factory=dict)


Docs = Union[Sequence[str], Corpus]


def as_texts(docs: Docs) -> List[str]:
    """The list of texts of ``docs``: a ``Corpus`` gives its ``texts()``, a sequence is copied."""
    return docs.texts() if isinstance(docs, Corpus) else list(docs)


def tokenize(text: str, min_token_length: int = 2,
             stop_words: Optional[Iterable[str]] = None) -> List[str]:
    """Lower-cased word tokens of ``text``."""
    stops = {w.lower() for w in stop_words} if stop_words else set()
    return [t for t in (m.group(0).lower() for m in TOKEN_RE.finditer(text))
            if len(t) >= min_token_length and t not in stops]


class TextMining:
    """Minimal wrappers for text mining techniques."""

    def __init__(self, min_token_length: int = 2, stop_words: Optional[Iterable[str]] = None):
        self.min_token_length = min_token_length
        self.stop_words = list(stop_words) if stop_words else None

    def _tokens(self, docs: Docs) -> List[List[str]]:
        return [tokenize(d, self.min_token_length, self.stop_words) for d in as_texts(docs)]

    def _vectorizer(self, **kwargs):
        sklearn_text = require("sklearn.feature_extraction.text", "scikit-learn")
        return sklearn_text.TfidfVectorizer(
            tokenizer=lambda d: tokenize(d, self.min_token_length, self.stop_words),
            lowercase=False, token_pattern=None, **kwargs)

    def tfidf_top_terms(self, docs: Docs, top_n: int = 10,
                        ngram_range: Tuple[int, int] = (1, 1)) -> List[List[Tuple[str, float]]]:
        """Highest TF-IDF terms of every document."""
        vectorizer = self._vectorizer(ngram_range=ngram_range)
        matrix = vectorizer.fit_transform(as_texts(docs))
        vocab = np.asarray(vectorizer.get_feature_names_out())
        result = []
        for row in matrix:
            dense = row.toarray().ravel()
            order = np.argsort(-dense)[:top_n]
            result.append([(str(vocab[i]), float(dense[i])) for i in order if dense[i] > 0])
        return result

    def document_similarity(self, docs: Docs) -> np.ndarray:
        """Cosine similarity matrix of the documents' TF-IDF vectors."""
        matrix = self._vectorizer().fit_transform(as_texts(docs))
        return (matrix @ matrix.T).toarray()  # rows are L2-normalised by TfidfVectorizer

    def ngram_counts(self, docs: Docs, n: int = 2,
                     top_n: int = 20) -> List[Tuple[str, int]]:
        """Most frequent word n-grams over the corpus."""
        counter: Counter = Counter()
        for tokens in self._tokens(docs):
            counter.update(" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1))
        return counter.most_common(top_n)

    def lda_topics(self, docs: Docs, n_topics: int = 5, passes: int = 10,
                   top_words: int = 10, random_state: int = 0,
                   coherence: bool = True) -> TopicModelResult:
        """LDA topic model; ``coherence`` adds the u_mass topic coherence."""
        corpora = require("gensim.corpora", "gensim")
        models = require("gensim.models", "gensim")
        tokens = self._tokens(docs)
        dictionary = corpora.Dictionary(tokens)
        bow = [dictionary.doc2bow(t) for t in tokens]
        lda = models.LdaModel(bow, num_topics=n_topics, id2word=dictionary, passes=passes,
                              random_state=random_state)
        topics = [[(w, float(p)) for w, p in lda.show_topic(k, topn=top_words)]
                  for k in range(n_topics)]
        doc_topics = [[(int(k), float(p)) for k, p in lda.get_document_topics(b)] for b in bow]
        score = None
        if coherence:
            score = float(models.CoherenceModel(model=lda, corpus=bow, dictionary=dictionary,
                                                coherence="u_mass").get_coherence())
        return TopicModelResult(topics, doc_topics, lda, score)

    def train_word2vec(self, docs: Docs, vector_size: int = 100, window: int = 5,
                       min_count: int = 1, epochs: int = 20, sg: int = 1, seed: int = 0):
        """Word2vec model trained on the corpus (``sg=1`` skip-gram, 0 CBOW)."""
        models = require("gensim.models", "gensim")
        return models.Word2Vec(self._tokens(docs), vector_size=vector_size, window=window,
                               min_count=min_count, epochs=epochs, sg=sg, seed=seed, workers=1)

    def keywords(self, text: Union[str, Corpus], method: str = "yake", top_n: int = 10,
                 language: str = "pl",
                 ngram_max: int = 2, model: Optional[str] = None) -> List[Tuple[str, float]]:
        """Keywords of one text, best first, with a score where higher is better."""
        if isinstance(text, Corpus):
            text = "\n".join(text.texts())
        if method == "yake":
            yake = require("yake")
            extractor = yake.KeywordExtractor(lan=language, n=ngram_max, top=top_n)
            # YAKE scores are "lower is better"; inverted so every method agrees.
            return [(k, float(1.0 / (1.0 + s))) for k, s in extractor.extract_keywords(text)]
        if method == "keybert":
            keybert = require("keybert")
            extractor = keybert.KeyBERT(model=model or DEFAULT_KEYBERT_MODEL)
            return [(k, float(s)) for k, s in extractor.extract_keywords(
                text, keyphrase_ngram_range=(1, ngram_max), top_n=top_n,
                stop_words=self.stop_words)]
        raise ValueError(f"Unknown keyword method: {method}; known: yake, keybert")
