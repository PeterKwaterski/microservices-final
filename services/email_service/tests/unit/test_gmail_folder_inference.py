import pytest

from config import AGENT_FOLDER_JUNK, AGENT_FOLDER_REVIEW
from providers.google.mapper import infer_gmail_folder_name

pytestmark = pytest.mark.unit

NAMES = {'Label_1': AGENT_FOLDER_REVIEW, 'Label_2': AGENT_FOLDER_JUNK, 'Label_3': 'Receipts'}


def test_review_label_wins_over_inbox():
    # Draft-ready mail keeps INBOX and gains the Review label; a later sync must not
    # move it back to the inbox.
    assert infer_gmail_folder_name(['INBOX', 'UNREAD', 'Label_1'], NAMES) == AGENT_FOLDER_REVIEW


def test_junk_label_maps_to_junk():
    assert infer_gmail_folder_name(['UNREAD', 'Label_2'], NAMES) == AGENT_FOLDER_JUNK


def test_plain_and_unrelated_labels_fall_back_to_system_folders():
    assert infer_gmail_folder_name(['INBOX', 'Label_3'], NAMES) == 'INBOX'
    assert infer_gmail_folder_name(['SENT'], NAMES) == 'SENT'
    assert infer_gmail_folder_name(['INBOX']) == 'INBOX'
