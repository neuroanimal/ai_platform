#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
spaCy provider for Polish and English NLP.

The provider maps spaCy annotations into the canonical NLP model, the same
model classes the Stanza provider fills.

Supported canonical layers:
    - SEGMENTATION
    - MORPHOLOGY (lemma, UPOS, xpos, morphological features)
    - DEPENDENCY_SYNTAX

Named entities:
    The canonical model has no entity class and no entity layer, and adding
    one is a change of the shared model, not of this provider. Entities are
    therefore NOT declared as a layer. When the loaded pipeline has a ``ner``
    component they are returned in ``analysis.metadata["named_entities"]``
    (label, character span, token ids) and capabilities.metadata says so
    (``named_entities``).

Honest limits, declared in the capabilities metadata:
    - spaCy has no multiword tokens: every token is a verifiable surface span.
    - Whitespace-only tokens are not mapped.
    - The Polish models (pl_core_news_*) use Universal Dependencies relations;
      the English models (en_core_web_*) use the ClearNLP / Stanford style
      labels (dobj, acomp, ...), so for English the relations are stored with
      DependencyLayer.PROVIDER_NATIVE and scheme "ClearNLP", not as UD.
    - Polish lemmas come from the model's lemmatizer, ``xpos`` is the NKJP
      style tag of the model. Optionally (``morfeusz=True``) the Morfeusz 2
      analyses of every token are added to provider_native, as alternatives
      WITHOUT disambiguation: they are context free.

No automatic model download is performed.
"""

from __future__ import annotations

import asyncio
import importlib.metadata
import threading
import time
from typing import Any

from ..model.analysis import (
    AnalysisLayer,
    AnalysisStatus,
    NLPAnalysis,
    ProviderMetadata,
)
from ..model.base import (
    OffsetUnit,
    Provenance,
    TextAnchor,
    TextSpan,
)
from ..model.linguistic import (
    DependencyLayer,
    DependencyRelation,
    MorphologicalFeature,
    PartOfSpeech,
    Token,
)
from ..model.segmentation import Sentence
from .capabilities import ProviderCapabilities
from .errors import (
    NLPProviderCapabilityError,
    NLPProviderConfigurationError,
    NLPProviderExecutionError,
    NLPProviderInputError,
    NLPProviderOutputError,
)
from .protocol import NLPProvider
from .provenance_configuration import NLPProvenanceConfigV2
from .request import NLPProviderRequest
from .response import (
    NLPProviderResponse,
    ProviderDiagnostic,
    ProviderDiagnosticSeverity,
)
from .stanza_provider import UPOS_MAPPING
from .validation.conformance import (
    validate_provider_request,
    validate_provider_response,
)


PROVIDER_ID_PREFIX = "spacy-"

SUPPORTED_LANGUAGES = ("pl", "en")

DEFAULT_MODELS = {
    "pl": "pl_core_news_sm",
    "en": "en_core_web_sm",
}

SUPPORTED_LAYERS = [
    AnalysisLayer.SEGMENTATION,
    AnalysisLayer.MORPHOLOGY,
    AnalysisLayer.DEPENDENCY_SYNTAX,
]

# Models whose dependency labels are Universal Dependencies.
UD_LANGUAGES = frozenset({"pl"})


def provider_id_for(language: str) -> str:
    """Return the provider id for a language code (``spacy-pl``, ``spacy-en``)."""
    return f"{PROVIDER_ID_PREFIX}{language}"


class SpacyProvider(NLPProvider):  # pylint: disable=too-many-instance-attributes
    """Polish or English NLP provider backed by a spaCy pipeline."""

    def __init__(
        self,
        *,
        language: str = "pl",
        model_name: str | None = None,
        nlp: Any | None = None,
        morfeusz: bool = False,
        provider_version: str | None = None,
        provenance: NLPProvenanceConfigV2 | None = None,
    ) -> None:
        """
        Initialize the provider.

        Args:
            language:
                "pl" or "en"; selects the default model and the provider id.
            model_name:
                Installed spaCy package, e.g. "pl_core_news_md". Defaults to
                the small model of the language.
            nlp:
                Optional injected pipeline (a ``spacy.Language``), mainly for
                tests. When omitted it is loaded by initialize().
            morfeusz:
                Polish only: add Morfeusz 2 analyses to provider_native.
            provider_version:
                Optional explicit version override.
            provenance:
                Optional provenance configuration.
        """
        if language not in SUPPORTED_LANGUAGES:
            raise ValueError(
                f"language must be one of {SUPPORTED_LANGUAGES}."
            )

        if model_name is not None and (
            not isinstance(model_name, str) or not model_name.strip()
        ):
            raise ValueError("model_name must be a non-empty string.")

        if morfeusz and language != "pl":
            raise ValueError("Morfeusz is available for Polish only.")

        self._language = language
        self._provider_id = provider_id_for(language)
        self._model_name = model_name or DEFAULT_MODELS[language]
        self._morfeusz_enabled = bool(morfeusz)
        self._morfeusz: Any = None

        self._lock = threading.Lock()
        self._initialization_lock = threading.Lock()

        self._provider_version = (
            provider_version or self._detect_spacy_version()
        )

        # Real pipelines are loaded only by Lifecycle.initialize().
        self._nlp = nlp

        self._provenance_config = (
            provenance
            if provenance is not None
            else NLPProvenanceConfigV2()
        )

        if not isinstance(self._provenance_config, NLPProvenanceConfigV2):
            raise TypeError("provenance must be NLPProvenanceConfigV2.")

        self._capabilities = self._build_capabilities()

    @staticmethod
    def _detect_spacy_version() -> str:
        try:
            return importlib.metadata.version("spacy")
        except importlib.metadata.PackageNotFoundError:
            return "unknown"

    def _model_version(self) -> str | None:
        """Version of the loaded model package (spaCy ``meta``), if known."""
        meta = getattr(self._nlp, "meta", None) or {}
        version = meta.get("version")
        return str(version) if version else None

    def _model_id(self) -> str:
        """Model id: package name plus version once the model is loaded."""
        version = self._model_version()
        return f"{self._model_name}-{version}" if version else self._model_name

    def _has_pipe(self, name: str) -> bool:
        return self._nlp is not None and name in self._nlp.pipe_names

    def _build_capabilities(self) -> ProviderCapabilities:
        ud = self._language in UD_LANGUAGES
        return ProviderCapabilities(
            provider_id=self._provider_id,
            provider_version=self._provider_version,
            supported_language_codes=[self._language],
            supported_layers=SUPPORTED_LAYERS,
            supports_diachronic=False,
            supports_batch=False,
            supports_streaming=False,
            metadata={
                "engine": "spaCy",
                "language": self._language,
                "model_package": self._model_name,
                "multiword_tokens": False,
                "dependency_scheme": "UD" if ud else "ClearNLP",
                "dependency_layer": (
                    DependencyLayer.UNIVERSAL_DEPENDENCIES.value
                    if ud
                    else DependencyLayer.PROVIDER_NATIVE.value
                ),
                "named_entities": "metadata.named_entities, only when the "
                                  "pipeline has a 'ner' component; not a "
                                  "canonical layer",
                "morfeusz": self._morfeusz_enabled,
                "device": "cpu",
            },
        )

    def initialize(self) -> None:
        """
        Load the spaCy model exactly once.

        This hook is invoked by NLPProviderLifecycle. It never downloads
        a model.
        """
        with self._initialization_lock:
            if self._nlp is None:
                self._nlp = self._load_model()
            if self._morfeusz_enabled and self._morfeusz is None:
                self._morfeusz = self._load_morfeusz()

    def _load_model(self) -> Any:
        try:
            import spacy  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise NLPProviderConfigurationError(
                "spaCy is not installed.",
                provider_id=self._provider_id,
            ) from exc

        try:
            return spacy.load(self._model_name)
        except Exception as exc:
            raise NLPProviderConfigurationError(
                f"Could not load the spaCy model '{self._model_name}'. "
                "Install it explicitly "
                f"(python -m spacy download {self._model_name}); "
                "models are never downloaded by the provider.",
                provider_id=self._provider_id,
                details={
                    "model_package": self._model_name,
                    "original_error": str(exc),
                },
            ) from exc

    def _load_morfeusz(self) -> Any:
        try:
            import morfeusz2  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise NLPProviderConfigurationError(
                "Morfeusz 2 (morfeusz2) is not installed.",
                provider_id=self._provider_id,
            ) from exc
        return morfeusz2.Morfeusz(generate=False)

    def close(self) -> None:
        """Release the pipeline; invoked by NLPProviderLifecycle.close."""
        self._nlp = None
        self._morfeusz = None

    @property
    def capabilities(self) -> ProviderCapabilities:
        return self._capabilities

    @staticmethod
    def _get_text(request: NLPProviderRequest) -> str:
        for version in request.document.text_versions:
            if version.text_version_id == request.text_version_id:
                return version.text

        raise NLPProviderInputError(
            "Requested text version does not exist.",
        )

    @staticmethod
    def _morphology(token: Any) -> list[MorphologicalFeature]:
        """UD feature=value pairs of one spaCy token."""
        return [
            MorphologicalFeature(
                category=category,
                value=value,
                language_specific=False,
                scheme="UD",
            )
            for category, value in token.morph.to_dict().items()
            if category and value
        ]

    def _morfeusz_alternatives(self, form: str) -> list[dict[str, Any]]:
        """All Morfeusz 2 analyses of one form (context free, not ranked)."""
        result = []
        for start, end, (orth, lemma, tag, names, labels) in (
            self._morfeusz.analyse(form)
        ):
            result.append({
                "start": start,
                "end": end,
                "orth": orth,
                "lemma": lemma,
                "tag": tag,
                "names": list(names),
                "labels": list(labels),
            })
        return result

    def _run_pipeline(self, text: str) -> Any:
        """The spaCy pipeline on one text, serialized by the provider lock."""
        with self._lock:
            return self._nlp(text)

    def _provenance(self, configuration: dict[str, Any]) -> Provenance:
        config = self._provenance_config
        return Provenance(
            actor_type=config.actor_type,
            actor_id=config.actor_id,
            provider_id=self._provider_id,
            provider_version=self._provider_version,
            model_id=self._model_id(),
            method=config.method,
            notes=config.notes,
            configuration=configuration,
        )

    def _map_document(
        self,
        *,
        request: NLPProviderRequest,
        text: str,
        doc: Any,
        requested_layers: set[AnalysisLayer],
        runtime_seconds: float,
    ) -> NLPAnalysis:
        # pylint: disable=too-many-locals,too-many-branches,too-many-statements
        text_version_id = request.text_version_id
        want_morphology = AnalysisLayer.MORPHOLOGY in requested_layers
        want_dependencies = AnalysisLayer.DEPENDENCY_SYNTAX in requested_layers
        ud = self._language in UD_LANGUAGES

        configuration = {
            "language": self._language,
            "model_package": self._model_name,
            "model_id": self._model_id(),
            "pipeline": list(self._nlp.pipe_names),
            "morfeusz": self._morfeusz_enabled,
            "device": "cpu",
        }
        provenance = self._provenance(configuration)

        if not doc.has_annotation("SENT_START"):
            raise NLPProviderOutputError(
                "The spaCy pipeline produced no sentence boundaries "
                "(it has no parser or sentencizer).",
                provider_id=self._provider_id,
            )

        sentences: list[Sentence] = []
        tokens: list[Token] = []
        dependencies: list[DependencyRelation] = []
        roots: list[dict[str, Any]] = []
        token_id_by_index: dict[int, str] = {}
        skipped_relations = 0

        sentence_records = []
        for sentence_index, sent in enumerate(doc.sents, start=1):
            prefix = f"{self._provider_id}:s{sentence_index}"
            words = [word for word in sent if not word.is_space]
            if not words:
                continue
            sentence_records.append((prefix, sentence_index, words))
            for word in words:
                token_id_by_index[word.i] = f"{prefix}:w{word.i - sent.start + 1}"

        for prefix, sentence_index, words in sentence_records:
            ids = []
            for word in words:
                start = word.idx
                end = word.idx + len(word.text)
                if text[start:end] != word.text:
                    raise NLPProviderOutputError(
                        "spaCy token does not match the source text.",
                        provider_id=self._provider_id,
                        details={"token_text": word.text, "start": start},
                    )

                upos_value = word.pos_ or None
                native: dict[str, Any] = {}
                if request.include_provider_native:
                    native = {
                        "engine": "spacy",
                        "sentence_index": sentence_index,
                        "token_index": word.i,
                        "upos": upos_value,
                        "xpos": word.tag_ or None,
                        "feats": str(word.morph) or None,
                        "head": word.head.i,
                        "deprel": word.dep_ or None,
                        "ent_type": word.ent_type_ or None,
                        "ent_iob": word.ent_iob_,
                    }
                    if self._morfeusz is not None and want_morphology:
                        native["morfeusz_alternatives"] = (
                            self._morfeusz_alternatives(word.text)
                        )

                token_id = token_id_by_index[word.i]
                ids.append(token_id)
                tokens.append(
                    Token(
                        token_id=token_id,
                        anchor=TextAnchor(
                            text_version_id=text_version_id,
                            span=TextSpan(
                                start=start,
                                end=end,
                                offset_unit=OffsetUnit.CODEPOINT,
                            ),
                            quoted_text=word.text,
                        ),
                        text=word.text,
                        lemma=(word.lemma_ or None) if want_morphology else None,
                        upos=(
                            UPOS_MAPPING.get(upos_value, PartOfSpeech.UNKNOWN)
                            if want_morphology and upos_value
                            else None
                        ),
                        xpos=(
                            (word.tag_ or None) if want_morphology else None
                        ),
                        pos_scheme="UD" if want_morphology else None,
                        morphology=(
                            self._morphology(word) if want_morphology else []
                        ),
                        is_punctuation=word.is_punct,
                        is_stopword=word.is_stop,
                        sentence_id=prefix,
                        provenance=provenance,
                        provider_native=native,
                    )
                )

                if not want_dependencies:
                    continue
                if word.head.i == word.i:
                    roots.append({
                        "sentence_id": prefix,
                        "token_id": token_id,
                        "relation": word.dep_,
                    })
                    continue
                head_id = token_id_by_index.get(word.head.i)
                if head_id is None or not word.dep_:
                    skipped_relations += 1
                    continue
                relation_parts = word.dep_.split(":", 1)
                dependencies.append(
                    DependencyRelation(
                        relation_id=f"{prefix}:dep:{token_id.rsplit(':', 1)[-1]}",
                        head_token_id=head_id,
                        dependent_token_id=token_id,
                        relation=word.dep_,
                        layer=(
                            DependencyLayer.UNIVERSAL_DEPENDENCIES
                            if ud
                            else DependencyLayer.PROVIDER_NATIVE
                        ),
                        subtype=(
                            relation_parts[1] if len(relation_parts) == 2 else None
                        ),
                        scheme="UD" if ud else "ClearNLP",
                        provenance=provenance,
                    )
                )

            sentence_start = words[0].idx
            sentence_end = words[-1].idx + len(words[-1].text)
            sentence_text = text[sentence_start:sentence_end]
            sentences.append(
                Sentence(
                    sentence_id=prefix,
                    anchor=TextAnchor(
                        text_version_id=text_version_id,
                        span=TextSpan(
                            start=sentence_start,
                            end=sentence_end,
                            offset_unit=OffsetUnit.CODEPOINT,
                        ),
                        quoted_text=sentence_text,
                    ),
                    text=sentence_text,
                    sequence_number=sentence_index - 1,
                    language_code=self._language,
                    token_ids=ids,
                    provenance=provenance,
                )
            )

        entities = self._entities(doc, token_id_by_index)

        completed_layers = [
            layer for layer in SUPPORTED_LAYERS if layer in requested_layers
        ]

        return NLPAnalysis(
            analysis_id=f"{self._provider_id}:{time.time_ns()}",
            document_id=request.document.document_id,
            text_version_id=text_version_id,
            status=AnalysisStatus.COMPLETED,
            provider=ProviderMetadata(
                provider_id=self._provider_id,
                provider_version=self._provider_version,
                model_id=self._model_id(),
                language_code=self._language,
                configuration=configuration,
                runtime_seconds=runtime_seconds,
                hardware={"device": "cpu"},
            ),
            sentences=sentences,
            tokens=tokens,
            dependencies=dependencies,
            completed_layers=completed_layers,
            metadata={
                "engine": "spacy",
                "language": self._language,
                "model_package": self._model_name,
                "pipeline": list(self._nlp.pipe_names),
                "dependency_roots": roots,
                "skipped_dependency_relations": skipped_relations,
                "named_entities": entities,
                "named_entities_available": self._has_pipe("ner"),
                "multiword_tokens": False,
            },
        )

    def _entities(
        self,
        doc: Any,
        token_id_by_index: dict[int, str],
    ) -> list[dict[str, Any]]:
        """Named entities of the document (empty without a ner component)."""
        if not self._has_pipe("ner"):
            return []
        return [
            {
                "entity_id": f"{self._provider_id}:ent{number}",
                "label": ent.label_,
                "text": ent.text,
                "start": ent.start_char,
                "end": ent.end_char,
                "offset_unit": OffsetUnit.CODEPOINT.value,
                "token_ids": [
                    token_id_by_index[index]
                    for index in range(ent.start, ent.end)
                    if index in token_id_by_index
                ],
                "label_scheme": f"spacy:{self._model_name}",
            }
            for number, ent in enumerate(doc.ents, start=1)
        ]

    async def analyze(
        self,
        request: NLPProviderRequest,
    ) -> NLPProviderResponse:
        """Analyze one canonical document request."""
        # pylint: disable=too-many-branches
        if request.configuration:
            raise NLPProviderConfigurationError(
                "Per-request spaCy configuration is not supported. "
                "Configure the provider when constructing it.",
                provider_id=self._provider_id,
                details={"received_configuration": request.configuration},
            )

        text = self._get_text(request)

        request_report = validate_provider_request(request, self.capabilities)
        unsupported = [
            issue for issue in request_report.issues
            if issue.code == "unsupported_requested_layers"
        ]
        other = [
            issue for issue in request_report.issues
            if issue.code != "unsupported_requested_layers"
        ]
        if other:
            raise NLPProviderInputError(
                "Provider request validation failed.",
                provider_id=self._provider_id,
                details={"issues": [i.model_dump() for i in other]},
            )
        if unsupported and not request.allow_partial:
            raise NLPProviderCapabilityError(
                "The request contains layers not supported by spaCy.",
                provider_id=self._provider_id,
                details={"issues": [i.model_dump() for i in unsupported]},
            )

        supported_requested = (
            set(request.requested_layers) & set(SUPPORTED_LAYERS)
        )
        unavailable = set(request.requested_layers) - set(SUPPORTED_LAYERS)

        if supported_requested and self._nlp is None:
            raise NLPProviderConfigurationError(
                "spaCy pipeline has not been initialized. "
                "Initialize the provider through NLPProviderLifecycle.",
                provider_id=self._provider_id,
            )

        diagnostics = [
            ProviderDiagnostic(
                code="layer_not_supported",
                message=(
                    "spaCy provider does not support the requested layer "
                    f"'{layer.value}'."
                ),
                severity=ProviderDiagnosticSeverity.WARNING,
                layer=layer,
            )
            for layer in sorted(unavailable, key=lambda item: item.value)
        ]

        if supported_requested:
            started = time.perf_counter()
            try:
                doc = await asyncio.to_thread(self._run_pipeline, text)
            except Exception as exc:
                raise NLPProviderExecutionError(
                    "spaCy inference failed.",
                    provider_id=self._provider_id,
                    retryable=False,
                    details={"original_error": str(exc)},
                ) from exc
            runtime_seconds = time.perf_counter() - started

            analysis = self._map_document(
                request=request,
                text=text,
                doc=doc,
                requested_layers=supported_requested,
                runtime_seconds=runtime_seconds,
            )
        else:
            analysis = NLPAnalysis(
                analysis_id=f"{self._provider_id}:{time.time_ns()}",
                document_id=request.document.document_id,
                text_version_id=request.text_version_id,
                status=AnalysisStatus.PARTIAL,
                provider=ProviderMetadata(
                    provider_id=self._provider_id,
                    provider_version=self._provider_version,
                    model_id=self._model_id(),
                    language_code=self._language,
                ),
            )

        analysis.unavailable_layers = sorted(
            unavailable, key=lambda item: item.value
        )
        if unavailable:
            analysis.status = AnalysisStatus.PARTIAL

        response = NLPProviderResponse(
            request_id=request.request_id,
            provider_id=self._provider_id,
            analysis=analysis,
            diagnostics=diagnostics,
        )

        conformance = validate_provider_response(
            request, self.capabilities, response
        )
        if not conformance.is_valid:
            raise NLPProviderOutputError(
                "spaCy output does not conform to the provider contract.",
                provider_id=self._provider_id,
                details={
                    "issues": [i.model_dump() for i in conformance.issues]
                },
            )

        return response


__all__ = [
    "DEFAULT_MODELS",
    "PROVIDER_ID_PREFIX",
    "SUPPORTED_LANGUAGES",
    "SUPPORTED_LAYERS",
    "SpacyProvider",
    "provider_id_for",
]
