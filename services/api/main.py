import os
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, desc
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
from pydantic import BaseModel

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


class ApprovalResponse(BaseModel):
    approver: str
    reason: str = ""


class FeedbackSubmission(BaseModel):
    incident_id: str
    correct: bool
    notes: str = ""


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
        "confidence": i.confidence_at_decision,
        "feedback": i.human_feedback
    } for i in incidents]


@app.get("/api/v1/actions/history")
async def get_action_history(limit: int = 50):
    """Get action execution history"""
    from database import ActionAuditLog
    db = SessionLocal()
    actions = db.query(ActionAuditLog).order_by(desc(ActionAuditLog.timestamp)).limit(limit).all()
    
    return [{
        "id": a.id,
        "timestamp": a.timestamp.isoformat(),
        "action": a.action_type,
        "target": a.target_service,
        "permission_level": a.permission_level,
        "confidence": a.confidence_score,
        "status": a.execution_status,
        "execution_time": a.execution_time_seconds,
        "approved_by": a.approved_by,
        "error": a.error_message
    } for a in actions]


@app.get("/api/v1/approvals/pending")
async def get_pending_approvals():
    """Get pending approval requests"""
    from database import ApprovalRequest
    db = SessionLocal()
    requests = db.query(ApprovalRequest).filter_by(status='pending').order_by(desc(ApprovalRequest.timestamp)).all()
    
    return [{
        "id": r.id,
        "timestamp": r.timestamp.isoformat(),
        "action": r.action_type,
        "target": r.target_service,
        "confidence": r.confidence_score,
        "reasoning": r.reasoning,
        "symptoms": r.symptoms,
        "timeout_at": r.timeout_at.isoformat()
    } for r in requests]


@app.post("/api/v1/approvals/{request_id}/approve")
async def approve_request(request_id: str, response: ApprovalResponse):
    """Approve an action request"""
    from database import ApprovalRequest
    from agent.approval_workflow import ApprovalWorkflow
    
    db = SessionLocal()
    workflow = ApprovalWorkflow(db)
    result = workflow.approve_request(request_id, response.approver)
    
    if not result['success']:
        raise HTTPException(status_code=400, detail=result['error'])
    
    return result


@app.post("/api/v1/approvals/{request_id}/deny")
async def deny_request(request_id: str, response: ApprovalResponse):
    """Deny an action request"""
    from database import ApprovalRequest
    from agent.approval_workflow import ApprovalWorkflow
    
    db = SessionLocal()
    workflow = ApprovalWorkflow(db)
    result = workflow.deny_request(request_id, response.approver, response.reason)
    
    if not result['success']:
        raise HTTPException(status_code=400, detail=result['error'])
    
    return result


@app.post("/api/v1/feedback")
async def submit_feedback(feedback: FeedbackSubmission):
    """Submit feedback on incident handling"""
    from database import IncidentMemory
    
    db = SessionLocal()
    incident = db.query(IncidentMemory).filter_by(id=feedback.incident_id).first()
    
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    feedback_text = f"{'Correct' if feedback.correct else 'Incorrect'}"
    if feedback.notes:
        feedback_text += f": {feedback.notes}"
    
    incident.human_feedback = feedback_text
    db.commit()
    
    return {"success": True, "message": "Feedback recorded"}


@app.get("/api/v1/metrics/query")
async def query_metrics(query: str):
    prometheus_url = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
    try:
        response = requests.get(f"{prometheus_url}/api/v1/query", params={"query": query})
        return response.json()
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/v1/insights")
async def get_insights():
    """Get learning insights and recommendations"""
    import sys
    sys.path.append('/app/../agent')
    from learning import LongTermLearning
    
    db = SessionLocal()
    learning = LongTermLearning(db)
    
    return learning.generate_insights_report()
