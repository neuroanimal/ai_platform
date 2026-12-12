"""
Machine translation with three interchangeable backends.

- ``marian`` (default): MarianMT / OPUS-MT models from Helsinki-NLP via
  ``transformers``, run locally. Polish -> English uses ``opus-mt-pl-en``;
  English -> Polish uses the West-Slavic model ``opus-mt-en-zlw`` with the target
  token ``>>pol<<`` (there is no public ``opus-mt-en-pl``). Other pairs try
  ``Helsinki-NLP/opus-mt-{source}-{target}``; any model can be forced with ``model``.
- ``argos``: Argos Translate (OpenNMT/CTranslate2), fully offline once the
  language package is installed; ``install_missing=True`` downloads it.
- ``llm``: any ai_platform LLM adapter (an object with ``generate(prompt)``),
  e.g. a local Bielik or PLLuM through LocalAI/Ollama.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .._optional import require

BACKENDS = ("marian", "argos", "llm")
#: (source, target) -> (model, target-language token or None)
MARIAN_MODELS: Dict[Tuple[str, str], Tuple[str, Optional[str]]] = {
    ("pl", "en"): ("Helsinki-NLP/opus-mt-pl-en", None),
    ("en", "pl"): ("Helsinki-NLP/opus-mt-en-zlw", ">>pol<<"),
}
LANGUAGE_NAMES = {"pl": "Polish", "en": "English", "de": "German", "fr": "French",
                  "es": "Spanish", "it": "Italian", "uk": "Ukrainian", "cs": "Czech"}
LLM_PROMPT = ("Translate the following text from {source} to {target}. Reply with the "
              "translation only, no comments.\n\n{text}")


class Translator:
    """Translate texts between two languages (ISO 639-1 codes such as "pl", "en")."""

    def __init__(self, backend: str = "marian", model: Optional[str] = None,
                 llm: Any = None, install_missing: bool = False, max_length: int = 512,
                 device: Optional[str] = None):
        if backend not in BACKENDS:
            raise ValueError(f"Unknown translation backend: {backend}; "
                             f"known: {', '.join(BACKENDS)}")
        if backend == "llm" and llm is None:
            raise ValueError("the llm backend needs an LLM adapter (llm=...)")
        self.backend = backend
        self.model = model
        self.llm = llm
        self.install_missing = install_missing
        self.max_length = max_length
        self.device = device
        self._marian: Dict[str, Any] = {}

    def translate(self, texts: Sequence[str], source: str, target: str) -> List[str]:
        """Translate every text from ``source`` to ``target``."""
        single = isinstance(texts, str)
        items = [texts] if single else list(texts)
        if source == target:
            return items
        handler = {"marian": self._marian_translate, "argos": self._argos_translate,
                   "llm": self._llm_translate}[self.backend]
        return handler(items, source, target)

    # ------------------------------------------------------------------ marian
    def marian_model_for(self, source: str, target: str) -> Tuple[str, Optional[str]]:
        """Model name and target token used for a language pair."""
        if self.model:
            return self.model, None
        return MARIAN_MODELS.get((source, target),
                                 (f"Helsinki-NLP/opus-mt-{source}-{target}", None))

    def _marian_translate(self, texts, source, target) -> List[str]:
        """Translate with a locally run MarianMT model."""
        transformers = require("transformers")
        name, token = self.marian_model_for(source, target)
        if name not in self._marian:
            tokenizer = transformers.MarianTokenizer.from_pretrained(name)
            model = transformers.MarianMTModel.from_pretrained(name)
            if self.device:
                model = model.to(self.device)
            self._marian[name] = (tokenizer, model.eval())
        tokenizer, model = self._marian[name]
        prefixed = [f"{token} {t}" if token else t for t in texts]
        batch = tokenizer(prefixed, return_tensors="pt", padding=True, truncation=True,
                          max_length=self.max_length).to(model.device)
        torch = require("torch")
        with torch.no_grad():
            generated = model.generate(**batch, max_length=self.max_length)
        return tokenizer.batch_decode(generated, skip_special_tokens=True)

    # ------------------------------------------------------------------- argos
    def _argos_translate(self, texts, source, target) -> List[str]:
        """Translate with Argos Translate, installing the language package if allowed."""
        package = require("argostranslate.package", "argostranslate")
        translate = require("argostranslate.translate", "argostranslate")
        installed = {(p.from_code, p.to_code) for p in package.get_installed_packages()}
        if (source, target) not in installed:
            if not self.install_missing:
                raise RuntimeError(f"Argos package {source}->{target} is not installed; "
                                   "pass install_missing=True to download it")
            package.update_package_index()
            candidates = [p for p in package.get_available_packages()
                          if p.from_code == source and p.to_code == target]
            if not candidates:
                raise RuntimeError(f"Argos Translate has no package {source}->{target}")
            package.install_from_path(candidates[0].download())
        return [translate.translate(t, source, target) for t in texts]

    # --------------------------------------------------------------------- llm
    def _llm_translate(self, texts, source, target) -> List[str]:
        """Translate with an LLM adapter (one request per text)."""
        names = (LANGUAGE_NAMES.get(source, source), LANGUAGE_NAMES.get(target, target))
        return [str(self.llm.generate(LLM_PROMPT.format(source=names[0], target=names[1],
                                                        text=t))).strip() for t in texts]
