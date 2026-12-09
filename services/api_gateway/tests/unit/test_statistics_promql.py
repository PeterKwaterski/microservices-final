import pytest

from gateway_statistics.promql import PromQLBuilder, builder_for_service

pytestmark = pytest.mark.unit


def test_request_counts_query_contains_metric_prefix():
    builder = builder_for_service('api-gateway')
    query = builder.request_counts_by_endpoint('24h')
    assert 'api_gateway_http_requests_total' in query
    assert '[24h]' in query


def test_invalid_window_raises():
    builder = PromQLBuilder('api_gateway')
    with pytest.raises(ValueError):
        builder.request_counts_by_endpoint('30m')


def test_unknown_service_raises():
    with pytest.raises(ValueError):
        builder_for_service('not-a-service')


def test_latency_quantile_is_reported_in_milliseconds():
    query = PromQLBuilder('api_gateway').latency_quantile('1h', 0.95)
    assert query.startswith('1000 * histogram_quantile(0.95,')
    assert 'api_gateway_http_request_duration_seconds_bucket' in query


def test_idle_series_values_become_zero():
    from gateway_statistics.aggregator import _metric_value

    assert _metric_value({'value': [0, 'NaN']}) == 0.0
    assert _metric_value({'value': [0, '+Inf']}) == 0.0
    assert _metric_value({'value': [0, '0.4244']}) == 0.4244
