#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Tests: batch and streaming analyses under the runtime execution contract."""

import asyncio
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_nlp_provider_execution_contract import (  # noqa: E402  pylint: disable=wrong-import-position
    LegacyProvider,
    build_request,
    build_response,
)

from ai_platform.common.core.execution import CancellationToken  # noqa: E402  pylint: disable=wrong-import-position
from ai_platform.common.core.registry.plugin_registry import PluginRegistry  # noqa: E402  pylint: disable=wrong-import-position
from ai_platform.common.nlp.model.analysis import AnalysisLayer  # noqa: E402  pylint: disable=wrong-import-position
from ai_platform.common.nlp.provider import (  # noqa: E402  pylint: disable=wrong-import-position
    NOT_EXECUTED_CODE,
    NLPProviderBatchItemResult,
    NLPProviderBatchRequest,
    NLPProviderBatchResponse,
    NLPProviderInputError,
    NLPProviderLifecycle,
    NLPProviderStreamEvent,
    NLPProviderStreamEventType,
    ProviderCapabilities,
    validate_provider_batch_response,
    validate_provider_stream_events,
)
from ai_platform.common.core.execution import RuntimePolicy  # noqa: E402  pylint: disable=wrong-import-position

EVENT = NLPProviderStreamEventType


class FailingProvider(LegacyProvider):
    """Fails for request ids listed in ``fail``."""

    def __init__(self, fail=(), delay: float = 0.0) -> None:
        super().__init__("legacy", delay=delay)
        self.fail = set(fail)

    async def analyze(self, request):
        if request.request_id in self.fail:
            raise NLPProviderInputError("bad item", provider_id="legacy")
        return await super().analyze(request)


class NativeProvider(LegacyProvider):
    """Implements analyze_batch and analyze_stream natively."""

    def __init__(self, stream_pause: float = 0.0) -> None:
        super().__init__("native")
        self._capabilities = self._capabilities.model_copy(
            update={"supports_batch": True, "supports_streaming": True})
        self.batch_calls = 0
        self.stream_pause = stream_pause
        self.stream_closed = False

    async def analyze_batch(self, request):
        self.batch_calls += 1
        return NLPProviderBatchResponse(
            batch_id=request.batch_id, provider_id="native",
            results=[NLPProviderBatchItemResult(request_id=r.request_id,
                                                response=build_response("native", r))
                     for r in request.requests])

    async def analyze_stream(self, request, *, stream_id):
        try:
            yield NLPProviderStreamEvent(stream_id=stream_id, request_id=request.request_id,
                                         sequence=0, event_type=EVENT.STARTED)
            await asyncio.sleep(self.stream_pause)
            yield NLPProviderStreamEvent(stream_id=stream_id, request_id=request.request_id,
                                         sequence=1, event_type=EVENT.RESULT,
                                         response=build_response("native", request))
            yield NLPProviderStreamEvent(stream_id=stream_id, request_id=request.request_id,
                                         sequence=2, event_type=EVENT.COMPLETED)
        finally:
            self.stream_closed = True


def capabilities(provider_id: str) -> ProviderCapabilities:
    return ProviderCapabilities(provider_id=provider_id, provider_version="1.0.0",
                                supported_language_codes=["pl"],
                                supported_layers=[AnalysisLayer.SEGMENTATION])


def batch(*ids, **options) -> NLPProviderBatchRequest:
    return NLPProviderBatchRequest(batch_id="b1", requests=[build_request(i) for i in ids],
                                   **options)


def valid(report) -> bool:
    """Valid apart from the shared test fixture's missing provider metadata."""
    return all(issue.code.endswith("missing_provider_metadata") for issue in report.issues)


async def collect(stream):
    return [event async for event in stream]


class TestBatchExecution(unittest.IsolatedAsyncioTestCase):

    async def test_01_fallback_runs_every_item(self) -> None:
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(LegacyProvider())
        request = batch("r1", "r2", "r3")
        result = await lifecycle.analyze_batch_with_context("legacy", request)
        self.assertFalse(result.native)
        self.assertEqual(result.response.succeeded_count, 3)
        self.assertEqual(sorted(result.item_metadata), ["r1", "r2", "r3"])
        self.assertTrue(valid(validate_provider_batch_response(
            request, capabilities("legacy"), result.response)))
        print("BATCH FALLBACK, EVERY ITEM: OK")

    async def test_02_fail_fast_marks_the_rest_not_executed(self) -> None:
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(FailingProvider(fail={"r1"}))
        request = batch("r1", "r2", "r3", fail_fast=True)
        result = await lifecycle.analyze_batch_with_context("legacy", request)
        codes = [item.error.code if item.error else "ok" for item in result.response.results]
        self.assertEqual(codes, ["provider_input_error", NOT_EXECUTED_CODE, NOT_EXECUTED_CODE])
        self.assertTrue(valid(validate_provider_batch_response(
            request, capabilities("legacy"), result.response)))
        print("BATCH FAIL-FAST: OK")

    async def test_03_batch_deadline_binds_items(self) -> None:
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(LegacyProvider(delay=0.1))
        result = await lifecycle.analyze_batch_with_context(
            "legacy", batch("r1", "r2", "r3"), timeout_seconds=0.15)
        codes = [item.error.code if item.error else "ok" for item in result.response.results]
        self.assertEqual(codes, ["ok", "provider_timeout", NOT_EXECUTED_CODE])
        print("BATCH DEADLINE: OK")

    async def test_04_batch_concurrency(self) -> None:
        provider = LegacyProvider(delay=0.05)
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(provider)
        await lifecycle.analyze_batch_with_context(
            "legacy", batch("r1", "r2", "r3", "r4", max_concurrency=2))
        self.assertEqual(provider.max_running, 2)
        print("BATCH CONCURRENCY: OK")

    async def test_05_native_batch(self) -> None:
        provider = NativeProvider()
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(provider)
        result = await lifecycle.analyze_batch_with_context("native", batch("r1", "r2"))
        self.assertTrue(result.native)
        self.assertEqual((provider.batch_calls, result.response.succeeded_count), (1, 2))
        self.assertIsNotNone(result.metadata)
        print("NATIVE BATCH: OK")


class TestStreamExecution(unittest.IsolatedAsyncioTestCase):

    async def test_06_fallback_stream(self) -> None:
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(LegacyProvider())
        request = build_request("r1")
        events = await collect(lifecycle.analyze_stream_with_context(
            "legacy", request, stream_id="s1"))
        self.assertEqual([e.event_type for e in events],
                         [EVENT.STARTED, EVENT.RESULT, EVENT.COMPLETED])
        self.assertTrue(valid(validate_provider_stream_events(
            events, stream_id="s1", request_id="r1", request=request,
            capabilities=capabilities("legacy"))))
        print("STREAM FALLBACK: OK")

    async def test_07_fallback_stream_failure(self) -> None:
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(FailingProvider(fail={"r1"}))
        events = await collect(lifecycle.analyze_stream_with_context(
            "legacy", build_request("r1"), stream_id="s1"))
        self.assertEqual(events[-1].event_type, EVENT.FAILED)
        self.assertEqual(events[-1].error.code, "provider_input_error")
        print("STREAM FALLBACK FAILURE: OK")

    async def test_08_native_stream(self) -> None:
        provider = NativeProvider()
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(provider)
        events = await collect(lifecycle.analyze_stream_with_context(
            "native", build_request("r1"), stream_id="s1"))
        self.assertEqual(len(events), 3)
        self.assertTrue(provider.stream_closed)
        print("NATIVE STREAM: OK")

    async def test_09_native_stream_deadline(self) -> None:
        provider = NativeProvider(stream_pause=1.0)
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(provider)
        events = await collect(lifecycle.analyze_stream_with_context(
            "native", build_request("r1"), stream_id="s1", timeout_seconds=0.1))
        self.assertEqual([e.event_type for e in events], [EVENT.STARTED, EVENT.FAILED])
        self.assertEqual(events[-1].error.code, "provider_timeout")
        self.assertTrue(validate_provider_stream_events(
            events, stream_id="s1", request_id="r1").is_valid)
        self.assertTrue(provider.stream_closed)
        print("NATIVE STREAM DEADLINE -> FAILED: OK")

    async def test_10_native_stream_cancellation(self) -> None:
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(NativeProvider(stream_pause=1.0))
        token = CancellationToken()
        asyncio.get_running_loop().call_later(0.05, token.cancel, "user")
        events = await collect(lifecycle.analyze_stream_with_context(
            "native", build_request("r1"), stream_id="s1", cancellation=token))
        self.assertEqual(events[-1].event_type, EVENT.CANCELLED)
        print("NATIVE STREAM CANCELLATION: OK")

    async def test_11_close_waits_for_an_open_stream(self) -> None:
        lifecycle = NLPProviderLifecycle(PluginRegistry())
        lifecycle.register(NativeProvider(stream_pause=0.3),
                           policy=RuntimePolicy(max_concurrency=1))
        stream = lifecycle.analyze_stream_with_context("native", build_request("r1"),
                                                       stream_id="s1")
        first = await stream.__anext__()
        self.assertEqual(first.event_type, EVENT.STARTED)
        closing = asyncio.ensure_future(lifecycle.close("native"))
        await asyncio.sleep(0.05)
        self.assertFalse(closing.done())
        rest = await collect(stream)
        await asyncio.wait_for(closing, 2)
        self.assertEqual(rest[-1].event_type, EVENT.COMPLETED)
        print("CLOSE WAITS FOR AN OPEN STREAM: OK")


def main() -> None:
    print("=" * 60)
    print("NLP BATCH / STREAMING EXECUTION TESTS")
    print("=" * 60)
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite([loader.loadTestsFromTestCase(TestBatchExecution),
                                loader.loadTestsFromTestCase(TestStreamExecution)])
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print()
    print(f"ALL NLP BATCH / STREAMING EXECUTION TESTS PASSED: "
          f"{result.testsRun}/{result.testsRun}")


if __name__ == "__main__":
    main()
