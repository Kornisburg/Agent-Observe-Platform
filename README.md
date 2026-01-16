# Agent-Driven Observability Platform

An intelligent observability platform with autonomous AI agents for monitoring, analyzing, and remediating system issues.

## Current Status: MVP Complete ✅

### Implemented Features

**Phase 1: Foundation**
- ✅ OTEL-compatible telemetry ingestion (HTTP API)
- ✅ Redis message queue for stream processing
- ✅ Threshold-based anomaly detection (>2σ deviation)
- ✅ Error rate spike detection
- ✅ PostgreSQL storage for anomalies and incidents
- ✅ REST API for data access
- ✅ Real-time dashboard

**Phase 2: Intelligence**
- ✅ LLM-powered reasoning engine (Claude integration)
- ✅ Vector DB short-term memory (ChromaDB, 7-day retention)
- ✅ Pattern matching (cascade failures, known signatures)
- ✅ L1 action catalog (restart, scale, cache, circuit break, drain)
- ✅ Confidence-based decision making
- ✅ Action execution framework (dry-run mode)

**Phase 3: Automation**
- ✅ Autonomous execution with 15-min monitoring
- ✅ Permission system (L0/L1/L2/L3)
- ✅ Action audit logging
- ✅ Safety constraints (rate limiting, blast radius, timeouts)

**Phase 4: Human Loop**
- ✅ Approval workflow for L2 actions
- ✅ Slack/PagerDuty escalation integration
- ✅ Feedback mechanism
- ✅ Long-term learning system with pattern analysis

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.11+ (for testing)
- Optional: Anthropic API key for LLM features

### 1. Start Services

```bash
docker compose up -d --build
```

Services will be available at:
- Ingestion API: http://localhost:8080
- REST API: http://localhost:8000
- Dashboard: http://localhost:3000
- Prometheus: http://localhost:9090

### 2. Run Tests

```bash
# Install test dependencies
pip install requests

# Run Phase 1 tests
python test_phase1.py

# Run Phase 2 tests
python test_phase2.py
```

### 3. Enable LLM Features (Optional)

```bash
# Add to docker-compose.yml under agent service:
environment:
  ANTHROPIC_API_KEY: your-api-key-here
  DRY_RUN: "true"  # Set to "false" for real action execution

# Restart agent service
docker compose restart agent
```

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  OTEL SDK   │────▶│  Ingestion   │────▶│    Redis    │
│  (Client)   │     │   Service    │     │    Queue    │
└─────────────┘     └──────────────┘     └─────────────┘
                                                │
                                                ▼
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Dashboard  │◀────│  API Service │     │    Agent    │
│   (Web UI)  │     │   (FastAPI)  │     │   Service   │
└─────────────┘     └──────────────┘     └─────────────┘
                           │                    │
                           ▼                    ▼
                    ┌──────────────┐     ┌─────────────┐
                    │  PostgreSQL  │     │  ChromaDB   │
                    │  (Long-term) │     │ (Short-term)│
                    └──────────────┘     └─────────────┘
```

## API Endpoints

### Ingestion Service (Port 8080)
- `POST /v1/telemetry` - Ingest telemetry data
- `GET /health` - Health check
- `GET /metrics` - Prometheus metrics

### API Service (Port 8000)
- `GET /api/v1/anomalies` - List detected anomalies
- `GET /api/v1/incidents` - List incident history
- `GET /api/v1/actions/history` - List executed actions
- `GET /api/v1/metrics/query?query=<promql>` - Query Prometheus

## Configuration

### Environment Variables

**Ingestion Service:**
- `REDIS_URL` - Redis connection URL

**Agent Service:**
- `REDIS_URL` - Redis connection URL
- `POSTGRES_URL` - PostgreSQL connection URL
- `PROMETHEUS_URL` - Prometheus URL
- `ANTHROPIC_API_KEY` - Claude API key (optional)
- `DRY_RUN` - Enable dry-run mode (default: true)

**API Service:**
- `POSTGRES_URL` - PostgreSQL connection URL
- `PROMETHEUS_URL` - Prometheus URL

## Testing

### Send Test Telemetry

```python
import requests
from datetime import datetime

telemetry = {
    "timestamp": datetime.utcnow().isoformat(),
    "source": "my-service",
    "type": "metric",
    "severity": "info",
    "content": {
        "name": "cpu_usage",
        "value": 85.5
    },
    "context": {
        "environment": "production"
    }
}

requests.post("http://localhost:8080/v1/telemetry", json=telemetry)
```

### View Results

- Dashboard: http://localhost:3000
- Anomalies: http://localhost:8000/api/v1/anomalies
- Actions: http://localhost:8000/api/v1/actions/history

## Development

### Project Structure

```
.
├── services/
│   ├── ingestion/       # Telemetry ingestion service
│   ├── agent/           # AI agent with reasoning engine
│   ├── api/             # REST API service
│   └── dashboard/       # Web dashboard
├── config/
│   └── prometheus.yml   # Prometheus configuration
├── docker-compose.yml   # Service orchestration
└── test_*.py           # Test scripts
```

### Adding New Actions

Edit `services/agent/actions.py` and add to `ActionType` enum and `ActionExecutor.execute()`.

### Customizing Detection

Edit `services/agent/anomaly_detector.py` to adjust thresholds and detection logic.

## Next Steps (Phase 3 & 4)

- [ ] Autonomous execution framework with monitoring
- [ ] Permission system (L0/L1/L2/L3)
- [ ] Action audit logging
- [ ] Safety constraints (rate limiting, blast radius)
- [ ] Approval workflow for L2 actions
- [ ] Slack/PagerDuty integration
- [ ] Feedback mechanism
- [ ] Long-term learning system

## License

MIT
