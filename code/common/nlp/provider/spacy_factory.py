#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Configuration adapter for the spaCy provider (Polish and English)."""

from __future__ import annotations

from typing import Any

from ai_platform.common.nlp.provider.configuration_v2 import (
    NLPDownloadPolicy,
    NLPProviderConfigurationV2,
)
from ai_platform.common.nlp.provider.errors import (
    NLPProviderConfigurationError,
)
from ai_platform.common.nlp.provider.spacy_provider import (
    DEFAULT_MODELS,
    PROVIDER_ID_PREFIX,
    SUPPORTED_LANGUAGES,
    SpacyProvider,
)


SUPPORTED_ENGINE_OPTIONS = frozenset({"morfeusz"})


class SpacyEngineAdapter:
    """
    Translate canonical NLP configuration into spaCy provider settings.

    Applied engine options:
    - morfeusz (bool, Polish only)

    Applied model settings:
    - package (installed spaCy package, default: the small model)
    - language ('pl' or 'en', must agree with the provider id)
    - model_id consistency (the package name or "<package>-<version>")

    Unsupported settings are rejected explicitly: model_dir, version,
    downloads, GPU devices, threads, batch size.
    """

    @property
    def engine_name(self) -> str:
        """Canonical engine identifier."""
        return "spacy"

    @staticmethod
    def _error(
        message: str,
        provider_id: str,
        details: dict[str, Any] | None = None,
    ) -> NLPProviderConfigurationError:
        return NLPProviderConfigurationError(
            message,
            provider_id=provider_id,
            details=details or {},
        )

    def create_provider(
        self,
        configuration: NLPProviderConfigurationV2,
    ) -> SpacyProvider:
        """Validate the configuration and build an uninitialized provider."""
        # pylint: disable=too-many-branches
        if not isinstance(configuration, NLPProviderConfigurationV2):
            raise TypeError(
                "configuration must be NLPProviderConfigurationV2."
            )

        provider_id = configuration.provider_id
        valid_ids = {f"{PROVIDER_ID_PREFIX}{lang}" for lang in SUPPORTED_LANGUAGES}
        if provider_id not in valid_ids:
            raise self._error(
                f"spaCy adapter only supports provider_id {sorted(valid_ids)}.",
                provider_id,
            )
        language = provider_id[len(PROVIDER_ID_PREFIX):]

        engine = configuration.engine
        model = configuration.model
        runtime = configuration.runtime

        if engine.engine_name.casefold() != self.engine_name:
            raise self._error(
                "spaCy adapter received a different engine_name.",
                provider_id,
            )
        if engine.api_key_env is not None:
            raise self._error("spaCy does not use an API key.", provider_id)

        unknown = set(engine.options).difference(SUPPORTED_ENGINE_OPTIONS)
        if unknown:
            raise self._error(
                "spaCy adapter received unsupported engine options.",
                provider_id,
                {
                    "unsupported_fields": sorted(unknown),
                    "supported_fields": sorted(SUPPORTED_ENGINE_OPTIONS),
                },
            )
        morfeusz = engine.options.get("morfeusz", False)
        if not isinstance(morfeusz, bool):
            raise self._error(
                "spaCy option 'morfeusz' must be a boolean.", provider_id
            )
        if morfeusz and language != "pl":
            raise self._error(
                "Morfeusz is available for Polish only.", provider_id
            )

        if model is None:
            raise self._error(
                "spaCy requires an explicit model configuration.", provider_id
            )
        if (
            model.language is not None
            and model.language.casefold() != language
        ):
            raise self._error(
                f"Provider '{provider_id}' only supports language "
                f"'{language}'.",
                provider_id,
                {"configured_language": model.language},
            )

        # A bare model_id that names a package of this language selects it.
        package = model.package or (
            model.model_id
            if model.model_id and model.model_id.startswith(f"{language}_")
            else DEFAULT_MODELS[language]
        )
        if not package.startswith(f"{language}_"):
            raise self._error(
                f"spaCy package '{package}' is not a '{language}' model.",
                provider_id,
                {"package": package},
            )
        if model.model_id is not None and not (
            model.model_id == package
            or model.model_id.startswith(f"{package}-")
        ):
            raise self._error(
                "Configured model_id does not match the selected "
                "spaCy package.",
                provider_id,
                {
                    "configured_model_id": model.model_id,
                    "package": package,
                },
            )
        if model.version is not None:
            raise self._error(
                "Explicit spaCy model version selection is not supported; "
                "the installed package version is used.",
                provider_id,
                {"configured_version": model.version},
            )
        if model.model_dir is not None:
            raise self._error(
                "spaCy models are loaded as installed packages; "
                "model_dir is not supported.",
                provider_id,
                {"model_dir": str(model.model_dir)},
            )
        if model.download_policy != NLPDownloadPolicy.NEVER:
            raise self._error(
                "spaCy adapter requires download_policy='never'. "
                "Model downloads must be performed explicitly.",
                provider_id,
                {"download_policy": model.download_policy.value},
            )

        if runtime.device not in {"cpu", "auto"}:
            raise self._error(
                "spaCy adapter supports runtime.device 'cpu' and 'auto' "
                "(auto always runs on the CPU).",
                provider_id,
                {"configured_device": runtime.device},
            )
        if runtime.threads is not None:
            raise self._error(
                "spaCy adapter does not currently apply runtime.threads.",
                provider_id,
                {"configured_threads": runtime.threads},
            )
        if runtime.batch_size is not None:
            raise self._error(
                "spaCy provider does not support runtime.batch_size.",
                provider_id,
                {"configured_batch_size": runtime.batch_size},
            )

        return SpacyProvider(
            language=language,
            model_name=package,
            morfeusz=morfeusz,
            provenance=configuration.provenance,
        )


__all__ = [
    "SUPPORTED_ENGINE_OPTIONS",
    "SpacyEngineAdapter",
]
