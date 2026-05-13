"""Worker entrypoint. Run with: ``python -m apps.worker.worker``."""

from __future__ import annotations

import asyncio
import signal

from apps.worker.consumers.sqs_consumer import SQSConsumer
from apps.worker.execution.workflow_executor import WorkflowExecutor
from platform_core.observability.logging.logger import configure_logging, get_logger
from platform_core.observability.tracing.langfuse_tracer import get_langfuse_tracer

log = get_logger(__name__)


async def _main() -> None:
    configure_logging()
    log.info("worker.boot")

    executor = WorkflowExecutor()
    consumer = SQSConsumer(handler=executor.execute)

    loop = asyncio.get_running_loop()

    def _shutdown(signum: int) -> None:
        log.info("worker.signal", signum=signum)
        consumer.stop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _shutdown, sig)
        except NotImplementedError:
            # Windows / non-asyncio-signal platforms.
            pass

    try:
        await consumer.run()
    finally:
        get_langfuse_tracer().flush()
        log.info("worker.shutdown")


def main() -> None:
    asyncio.run(_main())


if __name__ == "__main__":
    main()
