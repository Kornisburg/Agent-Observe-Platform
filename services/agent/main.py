import json
import os
import time
import uuid
from datetime import datetime
from redis import Redis
from database import get_db, Anomaly, IncidentMemory
from anomaly_detector import AnomalyDetector, ErrorRateDetector, CascadeFailureDetector, PatternMatcher
from reasoning_engine import ReasoningEngine
from memory import ShortTermMemory
from actions import ActionExecutor, ActionType

redis_client = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"), decode_responses=True)
anomaly_detector = AnomalyDetector()
error_rate_detector = ErrorRateDetector()
cascade_detector = CascadeFailureDetector()

# Phase 2 components
memory_system = ShortTermMemory()
pattern_matcher = PatternMatcher(memory_system)
reasoning_engine = ReasoningEngine()
action_executor = ActionExecutor(dry_run=os.getenv("DRY_RUN", "true").lower() == "true")


def process_telemetry():
    print("Agent service started - processing telemetry stream")
    print(f"LLM enabled: {reasoning_engine.use_llm}")
    print(f"Dry run mode: {action_executor.dry_run}")
    
    db = get_db()
    
    while True:
        try:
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
                        
                        # Phase 2: Intelligent decision making
                        handle_anomaly(db, anomaly, telemetry['source'])
                
                elif telemetry['type'] == 'log' and telemetry['severity'] in ['error', 'critical']:
                    error_rate_detector.add_error(telemetry['source'], datetime.fromisoformat(telemetry['timestamp']))
                    cascade_detector.record_failure(telemetry['source'], datetime.fromisoformat(telemetry['timestamp']))
                    
                    spike = error_rate_detector.detect_spike(telemetry['source'])
                    if spike:
                        print(f"Error rate spike detected: {spike}")
                        handle_error_spike(db, spike, telemetry['source'])
                    
                    cascade = cascade_detector.detect_cascade()
                    if cascade:
                        print(f"Cascade failure detected: {cascade}")
        
        except Exception as e:
            print(f"Error processing telemetry: {e}")
            time.sleep(1)


def handle_anomaly(db, anomaly: dict, service: str):
    """Handle detected anomaly with intelligent decision making"""
    symptoms = {
        "type": "metric_anomaly",
        "metric": anomaly.get('metric_key'),
        "deviation": anomaly.get('deviation'),
        "severity": anomaly.get('severity')
    }
    
    # Check for known patterns
    pattern_match = pattern_matcher.match_known_pattern(symptoms)
    
    # Find similar historical incidents
    similar_incidents = memory_system.find_similar_incidents(symptoms, limit=5)
    
    # Use reasoning engine to analyze
    decision = reasoning_engine.analyze_anomaly(anomaly, similar_incidents)
    
    print(f"Decision: {decision}")
    
    # Execute action if confidence is high enough
    if decision['confidence'] >= 90:
        action_type = ActionType(decision['recommended_action'])
        result = action_executor.execute(action_type, service, {})
        
        # Record incident in memory
        incident_id = str(uuid.uuid4())
        outcome = "success" if result.get('success') else "failure"
        
        memory_system.store_incident(
            incident_id=incident_id,
            symptoms=symptoms,
            outcome=outcome,
            metadata={
                "service": service,
                "action": decision['recommended_action'],
                "confidence": decision['confidence']
            }
        )
        
        # Store in long-term memory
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
        print(f"Confidence too low ({decision['confidence']}%), alerting human")
        action_executor.execute(ActionType.ALERT_HUMAN, service, {
            "message": f"Anomaly detected: {decision['reasoning']}"
        })


def handle_error_spike(db, spike: dict, service: str):
    """Handle error rate spike"""
    symptoms = {
        "type": "error_spike",
        "service": service,
        "increase_rate": spike.get('increase_rate'),
        "severity": spike.get('severity')
    }
    
    similar_incidents = memory_system.find_similar_incidents(symptoms, limit=3)
    
    decision = reasoning_engine.analyze_anomaly(spike, similar_incidents)
    
    if decision['confidence'] >= 90:
        action_type = ActionType(decision['recommended_action'])
        result = action_executor.execute(action_type, service, {})
        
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
