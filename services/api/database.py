from sqlalchemy import create_engine, Column, String, Float, DateTime, JSON, Boolean, Integer, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

Base = declarative_base()


class Anomaly(Base):
    __tablename__ = 'anomalies'
    
    id = Column(String, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    service = Column(String, nullable=False)
    metric_name = Column(String, nullable=False)
    value = Column(Float, nullable=False)
    baseline_mean = Column(Float, nullable=False)
    baseline_std = Column(Float, nullable=False)
    deviation = Column(Float, nullable=False)
    severity = Column(String, nullable=False)
    resolved = Column(Boolean, default=False)


class IncidentMemory(Base):
    __tablename__ = 'incident_memory'
    
    id = Column(String, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    pattern_signature = Column(String)
    symptoms = Column(JSON)
    root_cause = Column(String, nullable=True)
    remediation_action = Column(String, nullable=True)
    outcome = Column(String)
    human_feedback = Column(String, nullable=True)
    confidence_at_decision = Column(Float)


class ActionAuditLog(Base):
    __tablename__ = 'action_audit_log'
    
    id = Column(String, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    action_type = Column(String, nullable=False)
    target_service = Column(String, nullable=False)
    parameters = Column(JSON)
    permission_level = Column(String, nullable=False)
    confidence_score = Column(Float, nullable=False)
    approved_by = Column(String, nullable=True)
    execution_status = Column(String, nullable=False)
    execution_result = Column(JSON)
    monitoring_outcome = Column(String, nullable=True)
    execution_time_seconds = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    rollback_performed = Column(Boolean, default=False)


class ApprovalRequest(Base):
    __tablename__ = 'approval_requests'
    
    id = Column(String, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    action_type = Column(String, nullable=False)
    target_service = Column(String, nullable=False)
    parameters = Column(JSON)
    confidence_score = Column(Float, nullable=False)
    reasoning = Column(Text, nullable=False)
    symptoms = Column(JSON)
    status = Column(String, default='pending')  # pending, approved, denied, timeout
    approved_by = Column(String, nullable=True)
    response_timestamp = Column(DateTime, nullable=True)
    timeout_at = Column(DateTime, nullable=False)


def get_db():
    engine = create_engine(os.getenv("POSTGRES_URL", "postgresql://agent:agent_pass@localhost:5432/agent_observe"))
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()
