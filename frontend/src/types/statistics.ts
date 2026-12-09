/** Response of GET /admin/statistics (gateway: schemas/statistics.py). */
export type StatisticsWindow = "1h" | "24h" | "7d";

export type EndpointStatistics = {
  method: string;
  route: string;
  request_count: number;
  status_counts: Record<string, number>;
  error_rate: number;
  latency_ms: { avg: number; p50: number; p95: number };
};

export type ServiceStatistics = {
  service_id: string;
  endpoints: EndpointStatistics[];
  kafka_errors: Array<{ source: string; topic: string; count: number; status: string }>;
};

export type StatisticsResponse = {
  generated_at: string;
  window: StatisticsWindow;
  services: ServiceStatistics[];
};
