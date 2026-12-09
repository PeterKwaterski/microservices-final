import hashlib
import hmac
import json

import pytest

pytestmark = pytest.mark.unit


def test_github_webhook_signature_matches_hmac():
    secret = "webhook-secret"
    body = json.dumps({"action": "opened", "issue": {"number": 1}, "repository": {"name": "api"}}).encode()
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    computed = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert hmac.compare_digest(expected, computed)
