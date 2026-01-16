import json
import os
from datetime import datetime
from fastapi import FastAPI, HTTPException
from redis import Redis
from prometheus_client import Counter, Histogram, generate_latest
from fastapi.responses import Response
from models import Telemetry

app = FastAPI(title="Ingestion Service")

redis_client = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"), decode_responses=True)

telemetry_counter = Counter('telemetry_ingested_total', 'Total telemetry ingested', ['type', 'severity'])
ingestion_latency = Histogram('telemetry_ingestion_seconds', 'Ingestion latency')


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/v1/telemetry")
@ingestion_latency.time()
async def ingest_telemetry(telemetry: Telemetry):
    try:
        telemetry_dict = telemetry.model_dump(mode='json')
        telemetry_dict['timestamp'] = telemetry.timestamp.isoformat()
        
        redis_client.lpush("telemetry:stream", json.dumps(telemetry_dict))
        
        telemetry_counter.labels(type=telemetry.type.value, severity=telemetry.severity.value).inc()
        
        return {"status": "accepted", "timestamp": datetime.utcnow().isoformat()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type="text/plain")
