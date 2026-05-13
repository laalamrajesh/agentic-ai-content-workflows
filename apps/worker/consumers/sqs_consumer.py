"""Async SQS long-polling consumer.

The consumer is intentionally simple: it pulls a batch, processes each
message in parallel up to ``WORKER_CONCURRENCY``, and deletes only the
messages that processed successfully. Failed messages are left in the
queue for SQS visibility-timeout retries (and DLQ if configured at the
queue level).
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any

import aioboto3

from platform_core.observability.logging.logger import get_logger
from platform_core.shared.settings import settings

log = get_logger(__name__)

# Updated: handler now receives (body: str, attrs: dict[str, str])
MessageHandler = Callable[[str, dict[str, str]], Awaitable[None]]


class SQSConsumer:
    def __init__(
        self,
        *,
        handler: MessageHandler,
        queue_url: str | None = None,
        concurrency: int | None = None,
        wait_time_seconds: int | None = None,
        max_messages: int | None = None,
        visibility_timeout: int | None = None,
        session: aioboto3.Session | None = None,
    ) -> None:
        self._handler = handler
        self._queue_url = queue_url or settings.SQS_QUEUE_URL
        if not self._queue_url:
            raise RuntimeError("SQS_QUEUE_URL is not configured")
        self._concurrency = concurrency or settings.WORKER_CONCURRENCY
        self._wait = wait_time_seconds or settings.WORKER_WAIT_TIME_SECONDS
        self._max = max_messages or settings.WORKER_MAX_MESSAGES
        self._visibility = visibility_timeout or settings.WORKER_VISIBILITY_TIMEOUT
        self._session = session or aioboto3.Session(
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        self._semaphore = asyncio.Semaphore(self._concurrency)
        self._stop = asyncio.Event()

    def stop(self) -> None:
        self._stop.set()

    async def run(self) -> None:
        log.info(
            "worker.start",
            queue_url=self._queue_url,
            concurrency=self._concurrency,
        )
        async with self._session.client("sqs") as sqs:
            while not self._stop.is_set():
                try:
                    response = await sqs.receive_message(
                        QueueUrl=self._queue_url,
                        MaxNumberOfMessages=self._max,
                        WaitTimeSeconds=self._wait,
                        VisibilityTimeout=self._visibility,
                        MessageAttributeNames=["All"],
                    )
                except Exception as exc:
                    log.error("worker.receive_failed", error=str(exc))
                     # Backoff briefly before retrying so a misconfigured
                    # queue URL doesn't spin a hot loop.
                    await asyncio.sleep(2)
                    continue

                messages: list[dict[str, Any]] = response.get("Messages", []) or []
                if not messages:
                    continue

                tasks = [self._dispatch(sqs, msg) for msg in messages]
                await asyncio.gather(*tasks, return_exceptions=False)

        log.info("worker.stop")

    async def _dispatch(self, sqs: Any, message: dict[str, Any]) -> None:
        async with self._semaphore:
            body: str = message["Body"]
            receipt: str = message["ReceiptHandle"]
            # Extract all string-type message attributes.
            attrs: dict[str, str] = {
                k: v["StringValue"]
                for k, v in (message.get("MessageAttributes") or {}).items()
                if v.get("DataType") == "String"
            }
            try:
                json.loads(body)
                await self._handler(body, attrs)
            except Exception as exc:
                log.error("worker.message_failed", error=str(exc))
                 # Leave message in queue for retry / DLQ.
                return
            try:
                await sqs.delete_message(QueueUrl=self._queue_url, ReceiptHandle=receipt)
            except Exception as exc:
                log.error("worker.delete_failed", error=str(exc))
