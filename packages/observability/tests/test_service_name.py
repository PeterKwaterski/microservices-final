import pytest

from observability.metrics import normalize_service_name as _normalize_service_name

pytestmark = pytest.mark.unit


def test_normalize_service_name():
    assert _normalize_service_name('api-gateway') == 'api_gateway'
    assert _normalize_service_name('  Email API  ') == 'email_api'
    assert _normalize_service_name('') == 'service'
