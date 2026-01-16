import os
import requests
from typing import Dict


class EscalationIntegration:
    def __init__(self):
        self.slack_webhook = os.getenv("SLACK_WEBHOOK_URL", "")
        self.pagerduty_key = os.getenv("PAGERDUTY_INTEGRATION_KEY", "")
        self.dashboard_url = os.getenv("DASHBOARD_URL", "http://localhost:3000")
    
    def send_approval_request(self, request_id: str, action: str, target: str, 
                             confidence: float, reasoning: str, symptoms: Dict):
        """Send approval request notification"""
        
        message = self._format_approval_message(request_id, action, target, confidence, reasoning)
        
        if self.slack_webhook:
            self._send_slack(message, request_id)
        else:
            print(f"🔔 ESCALATION (Slack not configured):\n{message}")
    
    def send_timeout_escalation(self, request_id: str, action: str, target: str):
        """Escalate when approval times out"""
        
        message = f"⚠️ ESCALATION: Approval request {request_id} timed out\n"
        message += f"Action: {action} on {target}\n"
        message += f"Requires senior on-call review"
        
        if self.pagerduty_key:
            self._send_pagerduty(message, request_id)
        else:
            print(f"🚨 ESCALATION (PagerDuty not configured):\n{message}")
    
    def send_incident_alert(self, incident_id: str, service: str, severity: str, summary: str):
        """Send incident alert"""
        
        message = f"🚨 INCIDENT DETECTED\n"
        message += f"Service: {service}\n"
        message += f"Severity: {severity}\n"
        message += f"Summary: {summary}\n"
        message += f"Dashboard: {self.dashboard_url}"
        
        if self.slack_webhook:
            self._send_slack(message, incident_id)
        else:
            print(f"🔔 ALERT (Slack not configured):\n{message}")
    
    def _format_approval_message(self, request_id: str, action: str, target: str, 
                                 confidence: float, reasoning: str) -> str:
        """Format approval request message"""
        
        message = f"🤖 APPROVAL REQUIRED\n\n"
        message += f"Request ID: {request_id}\n"
        message += f"Action: {action}\n"
        message += f"Target: {target}\n"
        message += f"Confidence: {confidence}%\n\n"
        message += f"Reasoning:\n{reasoning}\n\n"
        message += f"Approve: {self.dashboard_url}/approve/{request_id}\n"
        message += f"Deny: {self.dashboard_url}/deny/{request_id}\n"
        message += f"Timeout: 5 minutes"
        
        return message
    
    def _send_slack(self, message: str, reference_id: str):
        """Send Slack notification"""
        try:
            payload = {
                "text": message,
                "blocks": [
                    {
                        "type": "section",
                        "text": {"type": "mrkdwn", "text": message}
                    }
                ]
            }
            response = requests.post(self.slack_webhook, json=payload, timeout=5)
            if response.status_code == 200:
                print(f"✅ Slack notification sent: {reference_id}")
            else:
                print(f"❌ Slack notification failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Slack error: {e}")
    
    def _send_pagerduty(self, message: str, reference_id: str):
        """Send PagerDuty alert"""
        try:
            payload = {
                "routing_key": self.pagerduty_key,
                "event_action": "trigger",
                "payload": {
                    "summary": message,
                    "severity": "critical",
                    "source": "agent-observe-platform",
                    "custom_details": {"reference_id": reference_id}
                }
            }
            response = requests.post(
                "https://events.pagerduty.com/v2/enqueue",
                json=payload,
                timeout=5
            )
            if response.status_code == 202:
                print(f"✅ PagerDuty alert sent: {reference_id}")
            else:
                print(f"❌ PagerDuty alert failed: {response.status_code}")
        except Exception as e:
            print(f"❌ PagerDuty error: {e}")
