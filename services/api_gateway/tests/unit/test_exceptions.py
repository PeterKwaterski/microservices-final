import pytest
from fastapi import status

from exceptions import UpstreamEmailError, code_status_map


pytestmark = pytest.mark.unit


def test_upstream_email_error_stores_message_and_status():
    err = UpstreamEmailError("upstream failed", 503)
    assert err.message == "upstream failed"
    assert err.status_code == 503


def test_code_status_map_covers_expected_upstream_codes():
    assert code_status_map[503] == status.HTTP_503_SERVICE_UNAVAILABLE
    assert code_status_map[504] == status.HTTP_504_GATEWAY_TIMEOUT
    assert code_status_map[404] == status.HTTP_404_NOT_FOUND
    assert code_status_map[502] == status.HTTP_502_BAD_GATEWAY
