#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Batch and streaming analyses under the runtime execution contract.

Called by ``NLPProviderLifecycle.analyze_batch_with_context`` and
``NLPProviderLifecycle.analyze_stream_with_context``. Every provider gets
both, whether or not it implements them natively:

Batch
    - native (provider implements ``NLPProviderBatch`` and declares
      ``supports_batch``): one ``analyze_batch`` call under ``execute()`` -
      one slot, one deadline, metadata; a timeout raises as for analyze;
    - otherwise the lifecycle runs the items itself, each through
      ``analyze_with_context`` in a child of the batch context (so the batch
      deadline and cancellation bind every item), at most
      ``batch.max_concurrency`` at once (default 1), and the provider's
      own slot limit still applies. Every requested item gets exactly one
      outcome: a response; an error (``ErrorInfo`` code, retryable); or
      ``not_executed`` for items never started (after a failure with
      ``fail_fast``, after the deadline, or after cancellation).

Streaming
    - native (``NLPProviderStreaming`` and ``supports_streaming``): the
      provider's events are passed on; each next event is awaited only until
      the deadline / cancellation, then the provider's generator is closed and
      a terminal FAILED (code ``provider_timeout``) or CANCELLED event is
      added - unless the provider already ended the stream. The slot is held
      for the whole stream;
    - otherwise STARTED, then one ``analyze_with_context`` call, then RESULT
      and COMPLETED - or FAILED / CANCELLED.
    Every stream therefore ends with exactly one terminal event.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from ai_platform.common.core.execution import (
    ErrorInfo,
    ExecutionCancelledError,
    ExecutionContext,
    ExecutionMetadata,
    ExecutionTimeoutError,
)

from .batch import (
    NLPProviderBatchItemError,
    NLPProviderBatchItemResult,
    NLPProviderBatchRequest,
    NLPProviderBatchResponse,
    not_executed_result,
)
from .batch_protocol import NLPProviderBatch
from .request import NLPProviderRequest
from .streaming import (
    NLPProviderStreamError,
    NLPProviderStreamEvent,
    NLPProviderStreamEventType,
)
from .streaming_protocol import NLPProviderStreaming

BATCH_OPERATION = "nlp.analyze_batch"
STREAM_OPERATION = "nlp.analyze_stream"
_TERMINAL = {
    NLPProviderStreamEventType.COMPLETED,
    NLPProviderStreamEventType.FAILED,
    NLPProviderStreamEventType.CANCELLED,
}


@dataclass(frozen=True)
class NLPBatchExecutionResult:
    """Batch response plus the execution metadata of the batch and of each item."""

    response: NLPProviderBatchResponse
    native: bool
    metadata: ExecutionMetadata | None = None
    item_metadata: dict[str, ExecutionMetadata] | None = None


def _item_error(exc: BaseException) -> NLPProviderBatchItemError:
    info = ErrorInfo.from_exception(exc)
    return NLPProviderBatchItemError(
        code=info.code,
        message=info.message or info.type,
        retryable=info.retryable,
        details={"type": info.type, "stage": info.stage},
    )


async def run_batch(  # pylint: disable=too-many-locals,too-many-arguments,too-many-positional-arguments
    lifecycle: Any,
    provider_id: str,
    batch: NLPProviderBatchRequest,
    context: ExecutionContext,
    record: Any,
    fingerprint: str | None,
) -> NLPBatchExecutionResult:
    """Batch under the contract; see the module docstring."""
    provider = lifecycle.provider_for(provider_id)
    if isinstance(provider, NLPProviderBatch) and provider.capabilities.supports_batch:
        result = await lifecycle.run_under_contract(
            provider_id,
            record,
            context,
            fingerprint,
            plain_call=lambda: provider.analyze_batch(batch),
        )
        return NLPBatchExecutionResult(result.value, True, result.metadata)

    limit = asyncio.Semaphore(batch.max_concurrency or 1)
    failed = asyncio.Event()
    outcomes: dict[str, NLPProviderBatchItemResult] = {}
    item_metadata: dict[str, ExecutionMetadata] = {}

    async def run_item(item: NLPProviderRequest) -> None:
        async with limit:
            reason = None
            if context.cancellation.cancelled:
                reason = f"not started: the batch was cancelled ({context.cancellation.reason})"
            elif context.expired:
                reason = "not started: the batch deadline passed"
            elif batch.fail_fast and failed.is_set():
                reason = "not started: the batch stopped after a failure (fail_fast)"
            if reason:
                outcomes[item.request_id] = not_executed_result(item.request_id, reason)
                return
            try:
                result = await lifecycle.analyze_with_context(
                    provider_id, item, context=context
                )
            except Exception as exc:  # pylint: disable=broad-exception-caught
                failed.set()
                outcomes[item.request_id] = NLPProviderBatchItemResult(
                    request_id=item.request_id, error=_item_error(exc)
                )
                metadata = getattr(exc, "execution_metadata", None)
                if metadata is not None:
                    item_metadata[item.request_id] = metadata
                return
            outcomes[item.request_id] = NLPProviderBatchItemResult(
                request_id=item.request_id, response=result.response
            )
            item_metadata[item.request_id] = result.metadata

    await asyncio.gather(*(run_item(item) for item in batch.requests))
    response = NLPProviderBatchResponse(
        batch_id=batch.batch_id,
        provider_id=provider_id,
        results=[outcomes[item.request_id] for item in batch.requests],
    )
    return NLPBatchExecutionResult(response, False, None, item_metadata)


def _event(
    stream_id: str,
    request_id: str,
    sequence: int,
    event_type: NLPProviderStreamEventType,
    **payload: Any,
) -> NLPProviderStreamEvent:
    return NLPProviderStreamEvent(
        stream_id=stream_id,
        request_id=request_id,
        sequence=sequence,
        event_type=event_type,
        **payload,
    )


def _terminal_for(
    exc: BaseException, stream_id: str, request_id: str, sequence: int
) -> NLPProviderStreamEvent:
    if isinstance(exc, ExecutionCancelledError):
        return _event(stream_id, request_id, sequence, NLPProviderStreamEventType.CANCELLED,
                      message=str(exc))
    info = ErrorInfo.from_exception(exc)
    code = "provider_timeout" if isinstance(exc, ExecutionTimeoutError) else info.code
    return _event(stream_id, request_id, sequence, NLPProviderStreamEventType.FAILED,
                  error=NLPProviderStreamError(code=code, message=info.message or info.type,
                                               retryable=info.retryable))


async def run_stream(  # pylint: disable=too-many-arguments,too-many-positional-arguments,too-many-branches,too-many-locals,too-many-statements
    lifecycle: Any,
    provider_id: str,
    request: NLPProviderRequest,
    stream_id: str,
    context: ExecutionContext,
    record: Any,
) -> AsyncIterator[NLPProviderStreamEvent]:
    """Stream under the contract; see the module docstring."""
    provider = lifecycle.provider_for(provider_id)
    rid = request.request_id
    if not (isinstance(provider, NLPProviderStreaming)
            and provider.capabilities.supports_streaming):
        yield _event(stream_id, rid, 0, NLPProviderStreamEventType.STARTED)
        try:
            result = await lifecycle.analyze_with_context(provider_id, request, context=context)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            yield _terminal_for(exc, stream_id, rid, 1)
            return
        yield _event(stream_id, rid, 1, NLPProviderStreamEventType.RESULT,
                     response=result.response)
        yield _event(stream_id, rid, 2, NLPProviderStreamEventType.COMPLETED)
        return

    slot = lifecycle.resources.slot(f"nlp:{provider_id}", context.policy.max_concurrency or 1,
                                    context, context.policy.queue_timeout_seconds) \
        if context.policy.max_concurrency else None
    if slot is not None:
        await asyncio.to_thread(slot.__enter__)
    await lifecycle.begin_activity(record)
    stream = provider.analyze_stream(request, stream_id=stream_id)
    next_sequence, ended = 0, False
    cancelled = asyncio.Event()
    loop = asyncio.get_running_loop()
    context.cancellation.add_callback(lambda _: loop.call_soon_threadsafe(cancelled.set))
    try:
        while True:
            step = asyncio.ensure_future(anext(stream))
            stopper = asyncio.ensure_future(cancelled.wait())
            done, _ = await asyncio.wait({step, stopper}, timeout=context.remaining_seconds(),
                                         return_when=asyncio.FIRST_COMPLETED)
            stopper.cancel()
            if step in done:
                try:
                    event = step.result()
                except StopAsyncIteration:
                    break
                except Exception as exc:  # pylint: disable=broad-exception-caught
                    if not ended:
                        yield _terminal_for(exc, stream_id, rid, next_sequence)
                        ended = True
                    break
                next_sequence = event.sequence + 1
                ended = ended or event.event_type in _TERMINAL
                yield event
                continue
            step.cancel()
            # Let the cancellation reach the provider's generator (its
            # finally blocks run) before it is closed below.
            await asyncio.gather(step, return_exceptions=True)
            if not ended:
                reason = (ExecutionCancelledError(
                    f"stream cancelled: {context.cancellation.reason}")
                          if context.cancellation.cancelled else
                          ExecutionTimeoutError(f"{STREAM_OPERATION} passed its deadline"))
                yield _terminal_for(reason, stream_id, rid, next_sequence)
                ended = True
            break
    finally:
        try:
            await stream.aclose()
        except Exception:  # pylint: disable=broad-exception-caught
            pass  # the provider's generator failed while closing: nothing left to do
        await lifecycle.end_activity(record)
        if slot is not None:
            slot.__exit__(None, None, None)


__all__ = [
    "BATCH_OPERATION",
    "STREAM_OPERATION",
    "NLPBatchExecutionResult",
    "run_batch",
    "run_stream",
]
