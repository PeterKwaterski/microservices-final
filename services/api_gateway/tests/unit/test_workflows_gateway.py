from unittest.mock import AsyncMock, patch

import pytest

from schemas.emails import UserContext
from services.orchestrator_gateway import proxy_json

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_proxy_json_workflows():
    user = UserContext(
        user_id='sub', email='u@example.com', access_token='tok', scopes=None
    )
    with patch(
        'services.orchestrator_gateway.request',
        new=AsyncMock(
            return_value=type(
                'R',
                (),
                {'content': b'{}', 'json': lambda self: {'items': []}},
            )()
        ),
    ):
        result = await proxy_json(user, 'GET', '/workflows')
    assert result == {'items': []}
