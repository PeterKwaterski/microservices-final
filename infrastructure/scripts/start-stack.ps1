$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InfraDir = Split-Path -Parent $ScriptDir
$RootDir = Split-Path -Parent $InfraDir
$EnvFile = Join-Path $RootDir ".env"
if (-not (Test-Path $EnvFile)) {
  $EnvFile = Join-Path $InfraDir ".env.example"
  Write-Host "Using $EnvFile (copy to repo root .env and customize)"
}

Push-Location $InfraDir
try {
  docker compose -f docker-compose.dev.yml --env-file $EnvFile up --build -d
} finally {
  Pop-Location
}

Write-Host ""
Write-Host "Stack is up:"
Write-Host "  UI:        http://localhost:3000"
Write-Host "  Gateway:   http://localhost:8080"
Write-Host "  Email API: http://localhost:8000"
Write-Host "  Sync:      http://localhost:8001 (webhooks)"
Write-Host "  Agent:     http://localhost:8002"
Write-Host "  Kafka:     localhost:9092"
Write-Host ""
Write-Host "Follow logs: docker compose -f docker-compose.dev.yml logs -f"