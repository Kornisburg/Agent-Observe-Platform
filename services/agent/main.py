import json
import os
import time
import uuid
from datetime import datetime
from redis import Redis
from database import get_db, Anomaly, IncidentMemory, ActionAuditLog
from anomaly_detector import AnomalyDetector, ErrorRateDetector, CascadeFailureDetector, PatternMatcher
from reasoning_engine import ReasoningEngine
from memory import ShortTermMemory
from actions import ActionExecutor, ActionType
from permissions import PermissionSystem
from approval_workflow import ApprovalWorkflow
from escalation import EscalationIntegration
from learning import LongTermLearning

redis_client = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"), decode_responses=True)
anomaly_detector = AnomalyDetector()
error_rate_detector = ErrorRateDetector()
cascade_detector = CascadeFailureDetector()

# Phase 2 components
memory_system = ShortTermMemory()
pattern_matcher = PatternMatcher(memory_system)
reasoning_engine = ReasoningEngine()
action_executor = ActionExecutor(dry_run=os.getenv("DRY_RUN", "true").lower() == "true")

# Phase 3 components
permission_system = PermissionSystem()
escalation = EscalationIntegration()


def process_telemetry():
    print("Agent service started - processing telemetry stream")
    print(f"LLM enabled: {reasoning_engine.use_llm}")
    print(f"Dry run mode: {action_executor.dry_run}")
    
    db = get_db()
    approval_workflow = ApprovalWorkflow(db)
    learning_system = LongTermLearning(db)
    
    # Periodic learning update (every hour)
    last_learning_update = datetime.utcnow()
    learning_interval = timedelta(hours=1)
    
    while True:
        try:
            # Periodic learning update
            if datetime.utcnow() - last_learning_update > learning_interval:
                learning_system.update_pattern_catalog()
                last_learning_update = datetime.utcnow()
            
            result = redis_client.brpop("telemetry:stream", timeout=1)
            
            if result:
                _, telemetry_json = result
                telemetry = json.loads(telemetry_json)
                
                if telemetry['type'] == 'metric':
                    metric_key = f"{telemetry['source']}:{telemetry['content'].get('name', 'unknown')}"
                    value = telemetry['content'].get('value', 0)
                    
                    anomaly = anomaly_detector.detect_anomaly(metric_key, value)
                    
                    if anomaly:
                        anomaly_record = Anomaly(
                            id=str(uuid.uuid4()),
                            timestamp=datetime.fromisoformat(telemetry['timestamp']),
                            service=telemetry['source'],
                            metric_name=telemetry['content'].get('name', 'unknown'),
                            value=anomaly['value'],
                            baseline_mean=anomaly['baseline_mean'],
                            baseline_std=anomaly['baseline_std'],
                            deviation=anomaly['deviation'],
                            severity=anomaly['severity']
                        )
                        db.add(anomaly_record)
                        db.commit()
                        print(f"Anomaly detected: {anomaly}")
                        
                        handle_anomaly(db, approval_workflow, anomaly, telemetry['source'])
                
                elif telemetry['type'] == 'log' and telemetry['severity'] in ['error', 'critical']:
                    error_rate_detector.add_error(telemetry['source'], datetime.fromisoformat(telemetry['timestamp']))
                    cascade_detector.record_failure(telemetry['source'], datetime.fromisoformat(telemetry['timestamp']))
                    
                    spike = error_rate_detector.detect_spike(telemetry['source'])
                    if spike:
                        print(f"Error rate spike detected: {spike}")
                        handle_error_spike(db, approval_workflow, spike, telemetry['source'])
                    
                    cascade = cascade_detector.detect_cascade()
                    if cascade:
                        print(f"Cascade failure detected: {cascade}")
                        escalation.send_incident_alert(
                            str(uuid.uuid4()),
                            ", ".join(cascade['affected_services']),
                            "critical",
                            f"Cascade failure across {cascade['service_count']} services"
                        )
        
        except Exception as e:
            print(f"Error processing telemetry: {e}")
            time.sleep(1)


def handle_anomaly(db, approval_workflow, anomaly: dict, service: str):
    """Handle detected anomaly with Phase 3 permission system"""
    symptoms = {
        "type": "metric_anomaly",
        "metric": anomaly.get('metric_key'),
        "deviation": anomaly.get('deviation'),
        "severity": anomaly.get('severity')
    }
    
    similar_incidents = memory_system.find_similar_incidents(symptoms, limit=5)
    decision = reasoning_engine.analyze_anomaly(anomaly, similar_incidents)
    
    # Apply learning-based confidence boost
    learning_system = LongTermLearning(db)
    confidence_boost = learning_system.get_confidence_boost(decision['recommended_action'], symptoms)
    adjusted_confidence = min(100, decision['confidence'] + confidence_boost)
    
    if confidence_boost != 0:
        print(f"Confidence adjusted: {decision['confidence']}% -> {adjusted_confidence}% (learning boost: {confidence_boost:+.1f}%)")
    
    decision['confidence'] = adjusted_confidence
    
    print(f"Decision: {decision}")
    
    # Check permissions
    permission_check = permission_system.check_permission(
        decision['recommended_action'],
        service,
        decision['confidence']
    )
    
    audit_id = str(uuid.uuid4())
    
    if permission_check['requires_approval']:
        # Create approval request
        request_id = approval_workflow.create_approval_request(
            action=decision['recommended_action'],
            target=service,
            params={},
            confidence=decision['confidence'],
            reasoning=decision['reasoning'],
            symptoms=symptoms
        )
        
        escalation.send_approval_request(
            request_id,
            decision['recommended_action'],
            service,
            decision['confidence'],
            decision['reasoning'],
            symptoms
        )
        
        # Log audit entry
        audit_log = ActionAuditLog(
            id=audit_id,
            action_type=decision['recommended_action'],
            target_service=service,
            parameters={},
            permission_level="L2",
            confidence_score=decision['confidence'],
            execution_status="pending_approval"
        )
        db.add(audit_log)
        db.commit()
        
    elif permission_check['allowed']:
        # Execute autonomous action
        start_time = datetime.utcnow()
        action_type = ActionType(decision['recommended_action'])
        result = action_executor.execute(action_type, service, {})
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Record in permission system
        permission_system.record_action(service, decision['recommended_action'], result.get('success'))
        
        # Log audit entry
        audit_log = ActionAuditLog(
            id=audit_id,
            action_type=decision['recommended_action'],
            target_service=service,
            parameters={},
            permission_level="L1",
            confidence_score=decision['confidence'],
            execution_status="success" if result.get('success') else "failure",
            execution_result=result,
            execution_time_seconds=execution_time,
            error_message=result.get('error')
        )
        db.add(audit_log)
        db.commit()
        
        # Record incident
        incident_id = str(uuid.uuid4())
        outcome = "success" if result.get('success') else "failure"
        
        memory_system.store_incident(incident_id, symptoms, outcome, {
            "service": service,
            "action": decision['recommended_action'],
            "confidence": decision['confidence']
        })
        
        incident_record = IncidentMemory(
            id=incident_id,
            timestamp=datetime.utcnow(),
            pattern_signature=json.dumps(symptoms),
            symptoms=symptoms,
            remediation_action=decision['recommended_action'],
            outcome=outcome,
            confidence_at_decision=decision['confidence']
        )
        db.add(incident_record)
        db.commit()
    else:
        print(f"Action blocked: {permission_check['reason']}")
        escalation.send_incident_alert(
            audit_id,
            service,
            anomaly.get('severity', 'warning'),
            f"Action blocked: {permission_check['reason']}"
        )


def handle_error_spike(db, approval_workflow, spike: dict, service: str):
    """Handle error rate spike"""
    symptoms = {
        "type": "error_spike",
        "service": service,
        "increase_rate": spike.get('increase_rate'),
        "severity": spike.get('severity')
    }
    
    similar_incidents = memory_system.find_similar_incidents(symptoms, limit=3)
    decision = reasoning_engine.analyze_anomaly(spike, similar_incidents)
    
    permission_check = permission_system.check_permission(
        decision['recommended_action'],
        service,
        decision['confidence']
    )
    
    if permission_check['allowed']:
        action_type = ActionType(decision['recommended_action'])
        result = action_executor.execute(action_type, service, {})
        
        permission_system.record_action(service, decision['recommended_action'], result.get('success'))
        
        incident_id = str(uuid.uuid4())
        outcome = "success" if result.get('success') else "failure"
        
        memory_system.store_incident(incident_id, symptoms, outcome, {"service": service})
        
        incident_record = IncidentMemory(
            id=incident_id,
            timestamp=datetime.utcnow(),
            pattern_signature=json.dumps(symptoms),
            symptoms=symptoms,
            remediation_action=decision['recommended_action'],
            outcome=outcome,
            confidence_at_decision=decision['confidence']
        )
        db.add(incident_record)
        db.commit()


if __name__ == "__main__":
    process_telemetry()
