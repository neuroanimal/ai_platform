#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Conformance, mapping and factory tests for the spaCy NLP provider.

The conformance part runs the same checks the Stanza provider is held to
(request / response conformance, structural and graph validation) over every
installed spaCy model of Polish and English. A model that is not installed is
skipped, never downloaded.
"""

# pylint: disable=missing-function-docstring  # test names are the description

import importlib.util
import unittest

from ai_platform.common.core.registry.plugin_registry import PluginRegistry
from ai_platform.common.nlp.model import (
    AnalysisLayer,
    NLPDocument,
    SourceDescriptor,
    TextRepresentation,
    TextVersion,
)
from ai_platform.common.nlp.provider import (
    NLPProviderConfigurationLoader,
    NLPProviderLifecycle,
    NLPProviderRequest,
    SpacyEngineAdapter,
    SpacyProvider,
)
from ai_platform.common.nlp.provider.errors import (
    NLPProviderConfigurationError,
)
from ai_platform.common.nlp.validation.graph_validator import (
    validate_graph_consistency,
)
from ai_platform.common.nlp.validation.structural_validator import (
    validate_document_analysis,
)


TEXTS = {
    "pl": "Jan Kowalski mieszka w Warszawie.\nMa kota, który śpi na kanapie.",
    "en": "Apple buys London startup.  It is big.",
}

MODELS = [
    ("pl", "pl_core_news_sm"),
    ("pl", "pl_core_news_md"),
    ("en", "en_core_web_sm"),
    ("en", "en_core_web_lg"),
]

ALL_LAYERS = [
    AnalysisLayer.SEGMENTATION,
    AnalysisLayer.MORPHOLOGY,
    AnalysisLayer.DEPENDENCY_SYNTAX,
]


def installed(module: str) -> bool:
    """True when the module (a spaCy model package) is importable."""
    return importlib.util.find_spec(module) is not None


def build_request(
    text: str,
    layers: list[AnalysisLayer] | None = None,
    *,
    allow_partial: bool = True,
) -> NLPProviderRequest:
    """One-document request with the given layers (default: all three)."""
    document = NLPDocument(
        document_id="spacy-document",
        source=SourceDescriptor(source_id="spacy-source", source_type="text"),
        text_versions=[
            TextVersion(
                text_version_id="spacy-version",
                representation=TextRepresentation.DIPLOMATIC,
                text=text,
            )
        ],
        primary_text_version_id="spacy-version",
    )
    return NLPProviderRequest(
        request_id="spacy-request",
        document=document,
        text_version_id="spacy-version",
        requested_layers=layers or ALL_LAYERS,
        allow_partial=allow_partial,
    )


def spacy_configuration(
    *,
    provider_id: str = "spacy-pl",
    package: str | None = "pl_core_news_sm",
    model_id: str | None = None,
    language: str = "pl",
    options: dict | None = None,
    download_policy: str = "never",
    device: str = "cpu",
) -> dict:
    """Canonical configuration dictionary for the spaCy adapter."""
    model = {"language": language, "download_policy": download_policy}
    if package is not None:
        model["package"] = package
    if model_id is not None:
        model["model_id"] = model_id
    return {
        "provider_id": provider_id,
        "engine": {"engine_name": "spacy", "options": options or {}},
        "model": model,
        "runtime": {"device": device},
    }


class TestSpacyProviderConformance(unittest.IsolatedAsyncioTestCase):
    """The provider against the real, installed models."""

    async def test_01_all_installed_models_conform(self) -> None:
        checked = 0
        for language, model_name in MODELS:
            if not installed(model_name):
                continue
            with self.subTest(model=model_name):
                provider = SpacyProvider(
                    language=language, model_name=model_name
                )
                provider.initialize()
                request = build_request(TEXTS[language])
                response = await provider.analyze(request)
                analysis = response.analysis

                self.assertEqual(response.provider_id, f"spacy-{language}")
                self.assertEqual(analysis.completed_layers, ALL_LAYERS)
                self.assertFalse(analysis.unavailable_layers)
                self.assertGreaterEqual(len(analysis.sentences), 2)
                self.assertTrue(analysis.dependencies)

                structural = validate_document_analysis(
                    request.document, analysis
                )
                graph = validate_graph_consistency(analysis)
                self.assertTrue(structural.is_valid, structural)
                self.assertTrue(graph.is_valid, graph)

                text = TEXTS[language]
                for token in analysis.tokens:
                    span = token.anchor.span
                    self.assertEqual(text[span.start:span.end], token.text)
                    self.assertFalse(token.text.isspace())
                checked += 1
                provider.close()
        if not checked:
            self.skipTest("no spaCy pl/en model is installed")

    @unittest.skipUnless(installed("pl_core_news_sm"), "model missing")
    async def test_02_polish_uses_ud_and_exposes_entities(self) -> None:
        provider = SpacyProvider(language="pl", model_name="pl_core_news_sm")
        provider.initialize()
        analysis = (await provider.analyze(
            build_request(TEXTS["pl"])
        )).analysis

        self.assertEqual(analysis.dependencies[0].scheme, "UD")
        entities = analysis.metadata["named_entities"]
        self.assertTrue(analysis.metadata["named_entities_available"])
        self.assertIn("Jan Kowalski", [item["text"] for item in entities])
        for entity in entities:
            self.assertEqual(
                TEXTS["pl"][entity["start"]:entity["end"]], entity["text"]
            )
        self.assertEqual(
            {t.lemma for t in analysis.tokens if t.text == "kota"}, {"kot"}
        )
        # Entities are metadata, not a declared layer.
        self.assertNotIn(
            AnalysisLayer.SEMANTICS, provider.capabilities.supported_layers
        )

    @unittest.skipUnless(installed("en_core_web_sm"), "model missing")
    async def test_03_english_dependencies_are_not_labelled_ud(self) -> None:
        provider = SpacyProvider(language="en", model_name="en_core_web_sm")
        provider.initialize()
        analysis = (await provider.analyze(
            build_request(TEXTS["en"])
        )).analysis

        self.assertTrue(
            all(item.scheme == "ClearNLP" for item in analysis.dependencies)
        )
        self.assertEqual(
            provider.capabilities.metadata["dependency_scheme"], "ClearNLP"
        )
        self.assertEqual(len(analysis.metadata["dependency_roots"]), 2)

    @unittest.skipUnless(
        installed("pl_core_news_sm") and installed("morfeusz2"),
        "model or morfeusz2 missing",
    )
    async def test_04_morfeusz_alternatives(self) -> None:
        provider = SpacyProvider(
            language="pl", model_name="pl_core_news_sm", morfeusz=True
        )
        provider.initialize()
        analysis = (await provider.analyze(
            build_request("Ala ma kota.")
        )).analysis

        kota = next(t for t in analysis.tokens if t.text == "kota")
        alternatives = kota.provider_native["morfeusz_alternatives"]
        self.assertGreater(len(alternatives), 1)
        self.assertIn("kota", {item["lemma"] for item in alternatives})

        without = SpacyProvider(language="pl", model_name="pl_core_news_sm")
        without.initialize()
        plain = (await without.analyze(
            build_request("Ala ma kota.")
        )).analysis
        self.assertNotIn(
            "morfeusz_alternatives", plain.tokens[0].provider_native
        )

    @unittest.skipUnless(installed("pl_core_news_sm"), "model missing")
    async def test_05_partial_and_strict_layer_requests(self) -> None:
        provider = SpacyProvider(language="pl", model_name="pl_core_news_sm")
        provider.initialize()

        partial = await provider.analyze(
            build_request(
                "Ala ma kota.",
                [AnalysisLayer.SEGMENTATION, AnalysisLayer.DISCOURSE],
            )
        )
        self.assertEqual(
            partial.analysis.completed_layers, [AnalysisLayer.SEGMENTATION]
        )
        self.assertEqual(
            partial.analysis.unavailable_layers, [AnalysisLayer.DISCOURSE]
        )
        self.assertTrue(partial.diagnostics)
        # Not requested -> not filled.
        self.assertFalse(partial.analysis.dependencies)
        self.assertIsNone(partial.analysis.tokens[0].lemma)

        with self.assertRaises(Exception):
            await provider.analyze(
                build_request(
                    "Ala ma kota.",
                    [AnalysisLayer.DISCOURSE],
                    allow_partial=False,
                )
            )

    async def test_06_uninitialized_provider_is_refused(self) -> None:
        provider = SpacyProvider(language="pl")
        self.assertIsNone(provider._nlp)  # pylint: disable=protected-access
        with self.assertRaises(NLPProviderConfigurationError):
            await provider.analyze(build_request("Ala ma kota."))

    async def test_07_missing_model_is_a_configuration_error(self) -> None:
        provider = SpacyProvider(language="pl", model_name="pl_no_such_model")
        with self.assertRaises(NLPProviderConfigurationError):
            provider.initialize()

    @unittest.skipUnless(installed("pl_core_news_sm"), "model missing")
    async def test_08_lifecycle_and_registry(self) -> None:
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(SpacyProvider(language="pl"))
        await lifecycle.initialize("spacy-pl")
        response = await lifecycle.analyze(
            "spacy-pl", build_request("Ala ma kota.")
        )
        self.assertEqual(response.provider_id, "spacy-pl")
        await lifecycle.close("spacy-pl")


class TestSpacyEngineAdapter(unittest.TestCase):
    """Factory: canonical configuration to provider."""

    def setUp(self) -> None:
        self.adapter = SpacyEngineAdapter()

    def create(self, **kwargs):
        """Provider built from spacy_configuration(**kwargs)."""
        return self.adapter.create_provider(
            NLPProviderConfigurationLoader.load(
                spacy_configuration(**kwargs), environ={}
            )
        )

    def test_01_identity_and_lazy_provider(self) -> None:
        self.assertEqual(self.adapter.engine_name, "spacy")
        provider = self.create()
        self.assertIsInstance(provider, SpacyProvider)
        self.assertEqual(provider.capabilities.provider_id, "spacy-pl")
        self.assertIsNone(provider._nlp)  # pylint: disable=protected-access

    def test_02_english_and_default_package(self) -> None:
        # The configuration model needs a model_id or a package; a model_id
        # that is a package name selects that package.
        provider = self.create(
            provider_id="spacy-en", package=None, language="en",
            model_id="en_core_web_sm",
        )
        self.assertEqual(provider.capabilities.provider_id, "spacy-en")
        self.assertEqual(
            provider.capabilities.metadata["model_package"],
            "en_core_web_sm",
        )

    def test_03_rejections(self) -> None:
        rejected = [
            {"provider_id": "stanza-pl"},
            {"options": {"unknown": 1}},
            {"options": {"morfeusz": "yes"}},
            {"provider_id": "spacy-en", "language": "en",
             "package": "en_core_web_sm", "options": {"morfeusz": True}},
            {"package": "en_core_web_sm"},
            {"language": "en"},
            {"download_policy": "if_missing"},
            {"device": "cuda:0"},
        ]
        for kwargs in rejected:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(NLPProviderConfigurationError):
                    self.create(**kwargs)

    def test_04_morfeusz_option(self) -> None:
        provider = self.create(options={"morfeusz": True})
        self.assertTrue(provider.capabilities.metadata["morfeusz"])


if __name__ == "__main__":
    unittest.main()
