#!/usr/bin/env python3
"""Test script to verify Phase 1 implementation"""

import requests
import json
from datetime import datetime

API_URL = "http://localhost:8080"

def test_ingestion():
    """Test telemetry ingestion"""
    telemetry = {
        "timestamp": datetime.utcnow().isoformat(),
        "source": "test-service",
        "type": "metric",
        "severity": "info",
        "content": {
            "name": "cpu_usage",
            "value": 85.5
        },
        "context": {
            "trace_id": "test-trace-123",
            "environment": "test"
        }
    }
    
    response = requests.post(f"{API_URL}/v1/telemetry", json=telemetry)
    print(f"Ingestion test: {response.status_code} - {response.json()}")

if __name__ == "__main__":
    print("Phase 1 Test Script")
    print("=" * 50)
    print("To run tests:")
    print("1. Start services: docker compose up -d --build")
    print("2. Wait 10 seconds for services to start")
    print("3. Run: python test_phase1.py")
    print("4. Open dashboard: http://localhost:3000")
    print("=" * 50)
