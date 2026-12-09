import pytest

pytestmark = pytest.mark.integration


def test_metrics_endpoint_after_request(client_no_auth, monkeypatch):
    monkeypatch.setenv('METRICS_ENABLED', 'true')
    monkeypatch.setenv('OTEL_TRACING_ENABLED', 'false')
    # A real (non-excluded) route; health checks are deliberately not instrumented.
    client_no_auth.get('/accounts')
    metrics = client_no_auth.get('/metrics')
    assert metrics.status_code == 200
    body = metrics.text
    # Exact names matter: /admin/statistics and the Grafana dashboards query these.
    assert 'api_gateway_http_requests_total' in body
    assert 'api_gateway_http_request_duration_seconds_bucket' in body
    assert '_http_http_' not in body
