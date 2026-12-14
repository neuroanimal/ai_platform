"""
A small AllenNLP text classifier (AllenNLP 2.10, Python 3.9 venv ``~/repo/.venv.ai39``).

AllenNLP is archived and pins ``torch<1.13``, ``spacy<3.3`` and ``pydantic<1.9``, so it only
installs in the old-Python venv (see ``PYTHON_VERSIONS.md``). The library's own pretrained
predictors live in ``allennlp-models`` and download large archives; this wrapper therefore
trains a minimal model on the texts it is given: ``WhitespaceTokenizer`` ->
``BasicTextFieldEmbedder`` -> ``BagOfEmbeddingsEncoder`` -> ``BasicClassifier``, trained with
``GradientDescentTrainer``. Nothing is downloaded. AllenNLP is imported on first use.
"""
# pylint: disable=import-outside-toplevel,invalid-name,too-many-locals
import tempfile
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from .._optional import require


@dataclass
class AllenNLPPrediction:
    """The label of one text with the probability of every label."""
    label: str
    probabilities: Dict[str, float] = field(default_factory=dict)


class AllenNLPTextClassifier:
    """Train and use a bag-of-embeddings text classifier built from AllenNLP components."""

    def __init__(self, embedding_dim: int = 16, epochs: int = 30, seed: int = 0,
                 random_state: Optional[int] = None):
        # ``random_state`` is the common name for ``seed`` and wins when given.
        if random_state is not None:
            seed = random_state
        self.embedding_dim = embedding_dim
        self.epochs = epochs
        self.seed = seed
        self.model_ = None
        self.vocab_ = None
        self._indexers = None
        self._tokenizer = None

    def _instance(self, text: str, label: str = None):
        """Build one AllenNLP ``Instance`` from a text (and a label while training)."""
        from allennlp.data import Instance
        from allennlp.data.fields import LabelField, TextField
        fields = {"tokens": TextField(self._tokenizer.tokenize(text.lower()), self._indexers)}
        if label is not None:
            fields["label"] = LabelField(label)
        return Instance(fields)

    def fit(self, texts: Sequence[str], labels: Sequence[str]) -> "AllenNLPTextClassifier":
        """Train on ``texts`` with their ``labels``; returns ``self``."""
        require("allennlp", "allennlp")
        import torch
        from allennlp.data import Vocabulary
        from allennlp.data.data_loaders import SimpleDataLoader
        from allennlp.data.token_indexers import SingleIdTokenIndexer
        from allennlp.data.tokenizers import WhitespaceTokenizer
        from allennlp.models import BasicClassifier
        from allennlp.modules.seq2vec_encoders import BagOfEmbeddingsEncoder
        from allennlp.modules.text_field_embedders import BasicTextFieldEmbedder
        from allennlp.modules.token_embedders import Embedding
        from allennlp.training import GradientDescentTrainer
        from allennlp.training.optimizers import AdamOptimizer
        torch.manual_seed(self.seed)
        self._tokenizer = WhitespaceTokenizer()
        self._indexers = {"tokens": SingleIdTokenIndexer()}
        instances = [self._instance(t, str(y)) for t, y in zip(texts, labels)]
        self.vocab_ = Vocabulary.from_instances(instances)
        embedder = BasicTextFieldEmbedder({"tokens": Embedding(
            embedding_dim=self.embedding_dim, num_embeddings=self.vocab_.get_vocab_size("tokens"))})
        self.model_ = BasicClassifier(self.vocab_, embedder,
                                      BagOfEmbeddingsEncoder(self.embedding_dim, averaged=True))
        loader = SimpleDataLoader(instances, batch_size=8, shuffle=True)
        loader.index_with(self.vocab_)
        optimizer = AdamOptimizer(list(self.model_.named_parameters()), lr=0.05)
        with tempfile.TemporaryDirectory() as tmp:
            GradientDescentTrainer(self.model_, optimizer, loader, num_epochs=self.epochs,
                                   serialization_dir=tmp).train()
        return self

    def predict(self, texts: Sequence[str]) -> List[AllenNLPPrediction]:
        """Label and label probabilities of every text (``fit`` first)."""
        if self.model_ is None:
            raise RuntimeError("call fit() first")
        import torch
        from allennlp.data import Batch
        names = self.vocab_.get_index_to_token_vocabulary("labels")
        self.model_.eval()
        result = []
        for text in texts:
            batch = Batch([self._instance(text)])
            batch.index_instances(self.vocab_)
            with torch.no_grad():
                probs = self.model_(**batch.as_tensor_dict())["probs"][0].tolist()
            best = max(range(len(probs)), key=probs.__getitem__)
            result.append(AllenNLPPrediction(names[best], {names[i]: p for i, p in enumerate(probs)}))
        return result
