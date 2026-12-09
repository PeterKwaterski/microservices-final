from observability.metrics import normalize_service_name

# Logical service id (compose / OTEL name) -> Prometheus metric namespace prefix.
KNOWN_SERVICES: dict[str, str] = {
    'api-gateway': normalize_service_name('api-gateway'),
    'email-api': normalize_service_name('email-api'),
    'email-sync': normalize_service_name('email-sync'),
    'agent-orchestrator': normalize_service_name('agent-orchestrator'),
    'context-service': normalize_service_name('context-service'),
    'connection-service': normalize_service_name('connection-service'),
    'teams-api': normalize_service_name('teams-api'),
    'teams-sync': normalize_service_name('teams-sync'),
    'github-service': normalize_service_name('github-service'),
}

VALID_WINDOWS = frozenset({'1h', '24h', '7d'})
