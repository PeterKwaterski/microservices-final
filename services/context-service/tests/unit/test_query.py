import uuid

import pytest

from schemas.context import ContextQueryItem
from services.query import build_prompt_block

pytestmark = pytest.mark.unit


def test_build_prompt_block_empty():
    assert build_prompt_block([]) == ''


def test_build_prompt_block_formats_items():
    block = build_prompt_block(
        [
            ContextQueryItem(
                id=uuid.UUID('11111111-1111-4111-8111-111111111111'),
                fact_type='preference',
                summary='Prefers async updates',
                entity='Sam',
                score=0.9,
            )
        ]
    )
    assert 'Sam' in block
    assert 'Prefers async updates' in block
