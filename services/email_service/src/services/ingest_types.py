from typing import Literal

IngestSource = Literal['backfill', 'sync', 'webhook', 'user']
IngestChange = Literal['inserted', 'updated', 'unchanged']
