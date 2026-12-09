from gateway_statistics.registry import KNOWN_SERVICES, VALID_WINDOWS


class PromQLBuilder:
    def __init__(self, metric_prefix: str) -> None:
        self._requests = f'{metric_prefix}_http_requests_total'
        self._duration_bucket = f'{metric_prefix}_http_request_duration_seconds_bucket'
        self._duration_sum = f'{metric_prefix}_http_request_duration_seconds_sum'
        self._duration_count = f'{metric_prefix}_http_request_duration_seconds_count'

    def request_counts_by_endpoint(self, window: str) -> str:
        self._validate_window(window)
        return (
            f'sum by (handler, method) (increase({self._requests}[{window}]))'
        )

    def status_counts_by_endpoint(self, window: str) -> str:
        self._validate_window(window)
        return (
            f'sum by (handler, method, status) (increase({self._requests}[{window}]))'
        )

    def error_rate_by_endpoint(self, window: str) -> str:
        self._validate_window(window)
        return (
            f'sum by (handler, method) (increase({self._requests}'
            f'{{status=~"5.."}}[{window}]))'
            f' / sum by (handler, method) (increase({self._requests}[{window}]))'
        )

    def latency_quantile(self, window: str, quantile: float, rate_window: str = '5m') -> str:
        self._validate_window(window)
        q = quantile
        # Histograms are in seconds; the API reports milliseconds.
        return (
            f'1000 * histogram_quantile({q}, sum by (le, handler, method) '
            f'(rate({self._duration_bucket}[{rate_window}])))'
        )

    def latency_avg_ms(self, window: str) -> str:
        self._validate_window(window)
        return (
            f'1000 * sum by (handler, method) (increase({self._duration_sum}[{window}]))'
            f' / sum by (handler, method) (increase({self._duration_count}[{window}]))'
        )

    def hourly_request_series(self, window: str) -> str:
        self._validate_window(window)
        step = '1h' if window in {'24h', '7d'} else '15m'
        return (
            f'sum by (handler, method) (increase({self._requests}[{step}]))',
            window,
            step,
        )

    @staticmethod
    def _validate_window(window: str) -> None:
        if window not in VALID_WINDOWS:
            raise ValueError(f'unsupported window: {window}')


def builder_for_service(service_id: str) -> PromQLBuilder:
    prefix = KNOWN_SERVICES.get(service_id)
    if prefix is None:
        raise ValueError(f'unknown service: {service_id}')
    return PromQLBuilder(prefix)


def kafka_error_topics(service_id: str, window: str) -> str:
    if window not in VALID_WINDOWS:
        raise ValueError(f'unsupported window: {window}')
    return (
        f'sum by (topic) (increase(kafka_messages_processed_total'
        f'{{service="{service_id}",status!="success"}}[{window}]))'
    )
