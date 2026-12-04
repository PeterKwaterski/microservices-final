import pytest

from providers.microsoft.provider import MicrosoftMailProvider

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_process_webhook_extracts_message_ids():
    provider = MicrosoftMailProvider()
    payload = {
        'value': [
            {
                'subscriptionId': 'sub-1',
                'resource': "Users('x')/Messages('msg-abc')",
                'changeType': 'created',
            }
        ]
    }
    result = await provider.process_webhook(payload)
    assert result.message_ids == ['msg-abc']