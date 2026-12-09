import pytest

from providers.google.mapper import gmail_message_to_ingested

pytestmark = pytest.mark.unit


def test_gmail_message_to_ingested_parses_headers():
    resource = {
        'id': 'msg1',
        'threadId': 'thread1',
        'snippet': 'Hello world',
        'labelIds': ['INBOX'],
        'internalDate': '1700000000000',
        'payload': {
            'headers': [
                {'name': 'Subject', 'value': 'Test'},
                {'name': 'From', 'value': 'from@example.com'},
                {'name': 'To', 'value': 'to@example.com'},
            ],
            'mimeType': 'text/plain',
            'body': {'data': 'SGVsbG8='},
        },
    }
    ingested = gmail_message_to_ingested(resource, folder='INBOX')
    assert ingested.provider_message_id == 'msg1'
    assert ingested.provider_thread_key == 'thread1'
    assert ingested.subject == 'Test'
    assert ingested.read is True
