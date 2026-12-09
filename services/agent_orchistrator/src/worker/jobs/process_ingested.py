import logging

from services.ingest_dispatcher import dispatch_ingest_workflows

logger = logging.getLogger(__name__)


async def process_ingested_event(raw: dict) -> None:
    await dispatch_ingest_workflows(raw)
