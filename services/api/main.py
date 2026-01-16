import os
import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, desc
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta

app = FastAPI(title="Agent Observe API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = create_engine(os.getenv("POSTGRES_URL", "postgresql://agent:agent_pass@localhost:5432/agent_observe"))
SessionLocal = sessionmaker(bind=engine)


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/api/v1/anomalies")
async def get_anomalies(limit: int = 50):
    from database import Anomaly
    db = SessionLocal()
    anomalies = db.query(Anomaly).order_by(desc(Anomaly.timestamp)).limit(limit).all()
    return [{
        "id": a.id,
        "timestamp": a.timestamp.isoformat(),
        "service": a.service,
        "metric_name": a.metric_name,
        "value": a.value,
        "baseline_mean": a.baseline_mean,
        "deviation": a.deviation,
        "severity": a.severity,
        "resolved": a.resolved
    } for a in anomalies]


@app.get("/api/v1/incidents")
async def get_incidents(limit: int = 50):
    from database import IncidentMemory
    db = SessionLocal()
    incidents = db.query(IncidentMemory).order_by(desc(IncidentMemory.timestamp)).limit(limit).all()
    return [{
        "id": i.id,
        "timestamp": i.timestamp.isoformat(),
        "symptoms": i.symptoms,
        "root_cause": i.root_cause,
        "remediation_action": i.remediation_action,
        "outcome": i.outcome,
        "confidence": i.confidence_at_decision
    } for i in incidents]


@app.get("/api/v1/actions/history")
async def get_action_history(limit: int = 50):
    """Get action execution history"""
    from database import IncidentMemory
    db = SessionLocal()
    actions = db.query(IncidentMemory).filter(
        IncidentMemory.remediation_action.isnot(None)
    ).order_by(desc(IncidentMemory.timestamp)).limit(limit).all()
    
    return [{
        "id": a.id,
        "timestamp": a.timestamp.isoformat(),
        "action": a.remediation_action,
        "symptoms": a.symptoms,
        "outcome": a.outcome,
        "confidence": a.confidence_at_decision
    } for a in actions]


@app.get("/api/v1/metrics/query")
async def query_metrics(query: str):
    prometheus_url = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
    try:
        response = requests.get(f"{prometheus_url}/api/v1/query", params={"query": query})
        return response.json()
    except Exception as e:
        return {"error": str(e)}
