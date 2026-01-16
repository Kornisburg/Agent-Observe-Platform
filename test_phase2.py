#!/usr/bin/env python3
"""Test script for Phase 2 - Intelligent Agent Features"""

import requests
import json
import time
from datetime import datetime

INGESTION_URL = "http://localhost:8080"
API_URL = "http://localhost:8000"


def send_telemetry(service, metric_name, value, severity="info"):
    """Send telemetry to ingestion service"""
    telemetry = {
        "timestamp": datetime.utcnow().isoformat(),
        "source": service,
        "type": "metric",
        "severity": severity,
        "content": {
            "name": metric_name,
            "value": value
        },
        "context": {
            "environment": "test"
        }
    }
    
    try:
        response = requests.post(f"{INGESTION_URL}/v1/telemetry", json=telemetry)
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending telemetry: {e}")
        return False


def send_error_log(service, message):
    """Send error log"""
    telemetry = {
        "timestamp": datetime.utcnow().isoformat(),
        "source": service,
        "type": "log",
        "severity": "error",
        "content": {
            "message": message
        },
        "context": {
            "environment": "test"
        }
    }
    
    try:
        response = requests.post(f"{INGESTION_URL}/v1/telemetry", json=telemetry)
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending log: {e}")
        return False


def test_anomaly_detection():
    """Test anomaly detection with baseline and spike"""
    print("\n=== Test 1: Anomaly Detection ===")
    service = "test-service-1"
    
    # Send baseline metrics
    print("Sending baseline metrics (50-60 range)...")
    for i in range(20):
        send_telemetry(service, "cpu_usage", 50 + (i % 10))
        time.sleep(0.1)
    
    # Send anomaly
    print("Sending anomaly (value: 150)...")
    send_telemetry(service, "cpu_usage", 150)
    
    time.sleep(2)
    
    # Check anomalies
    response = requests.get(f"{API_URL}/api/v1/anomalies?limit=5")
    anomalies = response.json()
    print(f"Detected anomalies: {len(anomalies)}")
    if anomalies:
        print(f"Latest: {anomalies[0]}")


def test_error_spike_detection():
    """Test error rate spike detection"""
    print("\n=== Test 2: Error Spike Detection ===")
    service = "test-service-2"
    
    # Send normal error rate
    print("Sending baseline errors (2 errors)...")
    for i in range(2):
        send_error_log(service, f"Normal error {i}")
        time.sleep(0.5)
    
    time.sleep(5)
    
    # Send error spike
    print("Sending error spike (10 errors)...")
    for i in range(10):
        send_error_log(service, f"Spike error {i}")
        time.sleep(0.1)
    
    time.sleep(2)
    print("Check agent logs for error spike detection")


def test_intelligent_decision():
    """Test intelligent decision making"""
    print("\n=== Test 3: Intelligent Decision Making ===")
    service = "test-service-3"
    
    # Create high-severity anomaly
    print("Creating critical anomaly...")
    for i in range(15):
        send_telemetry(service, "memory_usage", 40 + i)
        time.sleep(0.1)
    
    send_telemetry(service, "memory_usage", 200)
    
    time.sleep(3)
    
    # Check incidents
    response = requests.get(f"{API_URL}/api/v1/incidents?limit=5")
    incidents = response.json()
    print(f"Incidents created: {len(incidents)}")
    if incidents:
        print(f"Latest incident: {incidents[0]}")
    
    # Check actions
    response = requests.get(f"{API_URL}/api/v1/actions/history?limit=5")
    actions = response.json()
    print(f"Actions executed: {len(actions)}")
    if actions:
        print(f"Latest action: {actions[0]}")


def test_cascade_failure():
    """Test cascade failure detection"""
    print("\n=== Test 4: Cascade Failure Detection ===")
    
    services = ["service-a", "service-b", "service-c", "service-d"]
    
    print("Simulating cascade failure across multiple services...")
    for service in services:
        for i in range(3):
            send_error_log(service, f"Cascade failure error {i}")
            time.sleep(0.2)
    
    time.sleep(2)
    print("Check agent logs for cascade failure detection")


def main():
    print("=" * 60)
    print("Phase 2 Test Suite - Intelligent Agent Features")
    print("=" * 60)
    print("\nPrerequisites:")
    print("1. All services running: docker compose up -d")
    print("2. Wait 10 seconds for services to initialize")
    print("3. Optional: Set ANTHROPIC_API_KEY for LLM features")
    print("\nStarting tests in 3 seconds...")
    time.sleep(3)
    
    try:
        test_anomaly_detection()
        time.sleep(2)
        
        test_error_spike_detection()
        time.sleep(2)
        
        test_intelligent_decision()
        time.sleep(2)
        
        test_cascade_failure()
        
        print("\n" + "=" * 60)
        print("Tests completed!")
        print("View results:")
        print("- Dashboard: http://localhost:3000")
        print("- API Anomalies: http://localhost:8000/api/v1/anomalies")
        print("- API Actions: http://localhost:8000/api/v1/actions/history")
        print("=" * 60)
        
    except Exception as e:
        print(f"\nTest failed: {e}")
        print("Make sure all services are running!")


if __name__ == "__main__":
    main()
