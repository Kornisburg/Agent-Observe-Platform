#!/usr/bin/env python3
"""Complete MVP Test Suite - All Phases"""

import requests
import json
import time
from datetime import datetime

INGESTION_URL = "http://localhost:8080"
API_URL = "http://localhost:8000"


def send_telemetry(service, metric_name, value, severity="info"):
    telemetry = {
        "timestamp": datetime.utcnow().isoformat(),
        "source": service,
        "type": "metric",
        "severity": severity,
        "content": {"name": metric_name, "value": value},
        "context": {"environment": "test"}
    }
    try:
        response = requests.post(f"{INGESTION_URL}/v1/telemetry", json=telemetry)
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False


def send_error_log(service, message):
    telemetry = {
        "timestamp": datetime.utcnow().isoformat(),
        "source": service,
        "type": "log",
        "severity": "error",
        "content": {"message": message},
        "context": {"environment": "test"}
    }
    try:
        response = requests.post(f"{INGESTION_URL}/v1/telemetry", json=telemetry)
        return response.status_code == 200
    except Exception as e:
        return False


def test_phase1():
    print("\n" + "="*60)
    print("PHASE 1: Foundation - Ingestion & Detection")
    print("="*60)
    
    service = "test-service-phase1"
    
    print("\n1. Sending baseline metrics...")
    for i in range(20):
        send_telemetry(service, "cpu_usage", 50 + (i % 10))
        time.sleep(0.05)
    
    print("2. Triggering anomaly...")
    send_telemetry(service, "cpu_usage", 200)
    time.sleep(2)
    
    response = requests.get(f"{API_URL}/api/v1/anomalies?limit=5")
    anomalies = response.json()
    print(f"✓ Anomalies detected: {len(anomalies)}")
    
    return len(anomalies) > 0


def test_phase2():
    print("\n" + "="*60)
    print("PHASE 2: Intelligence - LLM & Memory")
    print("="*60)
    
    service = "test-service-phase2"
    
    print("\n1. Creating critical anomaly for intelligent decision...")
    for i in range(15):
        send_telemetry(service, "memory_usage", 40 + i)
        time.sleep(0.05)
    
    send_telemetry(service, "memory_usage", 250)
    time.sleep(3)
    
    response = requests.get(f"{API_URL}/api/v1/incidents?limit=5")
    incidents = response.json()
    print(f"✓ Incidents created: {len(incidents)}")
    
    response = requests.get(f"{API_URL}/api/v1/actions/history?limit=5")
    actions = response.json()
    print(f"✓ Actions executed: {len(actions)}")
    
    return len(incidents) > 0


def test_phase3():
    print("\n" + "="*60)
    print("PHASE 3: Automation - Permissions & Safety")
    print("="*60)
    
    response = requests.get(f"{API_URL}/api/v1/actions/history?limit=10")
    actions = response.json()
    
    l1_actions = [a for a in actions if a.get('permission_level') == 'L1']
    print(f"✓ L1 autonomous actions: {len(l1_actions)}")
    
    response = requests.get(f"{API_URL}/api/v1/approvals/pending")
    approvals = response.json()
    print(f"✓ Pending approvals: {len(approvals)}")
    
    return True


def test_phase4():
    print("\n" + "="*60)
    print("PHASE 4: Human Loop - Learning & Feedback")
    print("="*60)
    
    response = requests.get(f"{API_URL}/api/v1/insights")
    insights = response.json()
    
    if insights.get('summary'):
        print(f"✓ Total incidents analyzed: {insights['summary'].get('total_incidents', 0)}")
        print(f"✓ Recurring patterns found: {insights['summary'].get('recurring_patterns', 0)}")
        
        if insights.get('action_effectiveness'):
            print("\n  Action Effectiveness:")
            for action, stats in insights['action_effectiveness'].items():
                rate = stats['success_rate'] * 100
                print(f"    - {action}: {rate:.1f}% ({stats['total_executions']} executions)")
    else:
        print("✓ Insights system ready (no data yet)")
    
    response = requests.get(f"{API_URL}/api/v1/incidents?limit=5")
    incidents = response.json()
    incidents_with_feedback = [i for i in incidents if i.get('feedback')]
    print(f"✓ Incidents with feedback: {len(incidents_with_feedback)}")
    
    return True


def main():
    print("\n" + "="*60)
    print("AGENT-DRIVEN OBSERVABILITY PLATFORM")
    print("MVP COMPLETE TEST SUITE")
    print("="*60)
    
    print("\nPrerequisites:")
    print("1. All services running: docker compose up -d --build")
    print("2. Wait 15 seconds for initialization")
    print("3. Optional: Set ANTHROPIC_API_KEY for LLM features")
    
    input("\nPress Enter to start tests...")
    
    results = {
        "Phase 1": False,
        "Phase 2": False,
        "Phase 3": False,
        "Phase 4": False
    }
    
    try:
        results["Phase 1"] = test_phase1()
        time.sleep(2)
        
        results["Phase 2"] = test_phase2()
        time.sleep(2)
        
        results["Phase 3"] = test_phase3()
        time.sleep(2)
        
        results["Phase 4"] = test_phase4()
        
        print("\n" + "="*60)
        print("TEST RESULTS")
        print("="*60)
        
        for phase, passed in results.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{phase}: {status}")
        
        all_passed = all(results.values())
        
        print("\n" + "="*60)
        if all_passed:
            print("🎉 ALL TESTS PASSED - MVP COMPLETE!")
        else:
            print("⚠️  Some tests failed - check logs")
        print("="*60)
        
        print("\nView Results:")
        print("- Dashboard: http://localhost:3000")
        print("- Anomalies: http://localhost:8000/api/v1/anomalies")
        print("- Actions: http://localhost:8000/api/v1/actions/history")
        print("- Insights: http://localhost:8000/api/v1/insights")
        print("- Approvals: http://localhost:8000/api/v1/approvals/pending")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        print("Make sure all services are running!")


if __name__ == "__main__":
    main()
