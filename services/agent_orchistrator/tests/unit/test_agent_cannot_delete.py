import inspect
import re

import pytest

from clients import email_client
from services.tools.github_tools import GITHUB_TOOL_DESCRIPTIONS
from services.tools.registry import BUILTIN_TOOLS

pytestmark = pytest.mark.unit

DESTRUCTIVE = re.compile(r'delete|trash|purge|empty|remove', re.IGNORECASE)


def test_agent_has_no_tool_that_deletes_mail():
    # Deleting mail is a user-only action (email-api also enforces this with a token only the
    # gateway holds). The agent must not even have a tool for it.
    names = set(BUILTIN_TOOLS) | set(GITHUB_TOOL_DESCRIPTIONS)
    assert not [n for n in names if DESTRUCTIVE.search(n)]


def test_agent_email_client_cannot_delete():
    source = inspect.getsource(email_client)
    assert '.delete(' not in source
    assert 'X-User-Action-Token' not in source
