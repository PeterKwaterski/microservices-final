from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from middleware.internal_auth import CallerContext
from services.move_service import folder_name_for_category, move_message_by_category

pytestmark = pytest.mark.unit


def test_folder_name_for_category():
    assert folder_name_for_category('junk') is not None
    assert folder_name_for_category('draft_ready') is not None
    assert folder_name_for_category('needs_attention') is None


@pytest.mark.asyncio
async def test_move_needs_attention_records_category_without_moving():
    caller = CallerContext(user_id='user-1', email=None, authorization=None)
    session = MagicMock()
    session.flush = AsyncMock()
    email_id = uuid4()
    row = MagicMock()
    row.summary.agent_category = None

    with patch('services.move_service.get_email', new=AsyncMock(return_value=row)):
        result = await move_message_by_category(caller, session, email_id, 'needs_attention')

    assert result.action == 'none'
    assert result.category == 'needs_attention'
    # The decision is stored so the "Needs attention" view and badge reflect it.
    assert row.summary.agent_category == 'needs_attention'
