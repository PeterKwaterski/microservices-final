from typing import Literal

IngestSource = Literal['backfill', 'sync', 'webhook']
IngestChange = Literal['inserted', 'updated', 'unchanged']