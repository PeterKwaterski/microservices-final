from datetime import datetime

from pydantic import BaseModel, Field


class EndpointLatencyMs(BaseModel):
    avg: float = 0.0
    p50: float = 0.0
    p95: float = 0.0


class EndpointStatistics(BaseModel):
    method: str
    route: str
    request_count: int = 0
    status_counts: dict[str, int] = Field(default_factory=dict)
    error_rate: float = 0.0
    latency_ms: EndpointLatencyMs = Field(default_factory=EndpointLatencyMs)


class EndpointSeriesPoint(BaseModel):
    method: str
    route: str
    timestamp: datetime
    request_count: float


class ErrorSample(BaseModel):
    source: str
    topic: str = ''
    count: int = 0
    status: str = 'error'


class ServiceStatistics(BaseModel):
    service_id: str
    endpoints: list[EndpointStatistics] = Field(default_factory=list)
    kafka_errors: list[ErrorSample] = Field(default_factory=list)
    series: list[EndpointSeriesPoint] = Field(default_factory=list)


class StatisticsResponse(BaseModel):
    generated_at: datetime
    window: str
    services: list[ServiceStatistics] = Field(default_factory=list)
