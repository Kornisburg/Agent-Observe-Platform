import json
import os
import time
import uuid
from datetime import datetime
from redis import Redis
from database import get_db, Anomaly
from anomaly_detector import AnomalyDetector, ErrorRateDetector

redis_client = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"), decode_responses=True)
anomaly_detector = AnomalyDetector()
error_rate_detector = ErrorRateDetector()


def process_telemetry():
    print("Agent service started - processing telemetry stream")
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
                
                elif telemetry['type'] == 'log' and telemetry['severity'] in ['error', 'critical']:
                    error_rate_detector.add_error(telemetry['source'], datetime.fromisoformat(telemetry['timestamp']))
                    spike = error_rate_detector.detect_spike(telemetry['source'])
                    
                    if spike:
                        print(f"Error rate spike detected: {spike}")
        
        except Exception as e:
            print(f"Error processing telemetry: {e}")
            time.sleep(1)


if __name__ == "__main__":
    process_telemetry()
