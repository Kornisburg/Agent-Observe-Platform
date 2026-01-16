import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional
from database import ApprovalRequest


class ApprovalWorkflow:
    def __init__(self, db_session):
        self.db = db_session
        self.approval_timeout_minutes = 5
    
    def create_approval_request(self, action: str, target: str, params: Dict, 
                                confidence: float, reasoning: str, symptoms: Dict) -> str:
        """Create approval request for L2 action"""
        
        request_id = str(uuid.uuid4())
        timeout_at = datetime.utcnow() + timedelta(minutes=self.approval_timeout_minutes)
        
        approval_request = ApprovalRequest(
            id=request_id,
            action_type=action,
            target_service=target,
            parameters=params,
            confidence_score=confidence,
            reasoning=reasoning,
            symptoms=symptoms,
            status='pending',
            timeout_at=timeout_at
        )
        
        self.db.add(approval_request)
        self.db.commit()
        
        print(f"📋 Approval request created: {request_id}")
        print(f"   Action: {action} on {target}")
        print(f"   Confidence: {confidence}%")
        print(f"   Timeout: {self.approval_timeout_minutes} minutes")
        
        return request_id
    
    def approve_request(self, request_id: str, approver: str) -> Dict:
        """Approve an action request"""
        
        request = self.db.query(ApprovalRequest).filter_by(id=request_id).first()
        
        if not request:
            return {"success": False, "error": "Request not found"}
        
        if request.status != 'pending':
            return {"success": False, "error": f"Request already {request.status}"}
        
        if datetime.utcnow() > request.timeout_at:
            request.status = 'timeout'
            self.db.commit()
            return {"success": False, "error": "Request timed out"}
        
        request.status = 'approved'
        request.approved_by = approver
        request.response_timestamp = datetime.utcnow()
        self.db.commit()
        
        print(f"✅ Request {request_id} approved by {approver}")
        
        return {
            "success": True,
            "request": {
                "id": request.id,
                "action": request.action_type,
                "target": request.target_service,
                "params": request.parameters
            }
        }
    
    def deny_request(self, request_id: str, approver: str, reason: str = "") -> Dict:
        """Deny an action request"""
        
        request = self.db.query(ApprovalRequest).filter_by(id=request_id).first()
        
        if not request:
            return {"success": False, "error": "Request not found"}
        
        if request.status != 'pending':
            return {"success": False, "error": f"Request already {request.status}"}
        
        request.status = 'denied'
        request.approved_by = approver
        request.response_timestamp = datetime.utcnow()
        self.db.commit()
        
        print(f"❌ Request {request_id} denied by {approver}: {reason}")
        
        return {"success": True}
    
    def check_timeout(self, request_id: str) -> bool:
        """Check if request has timed out"""
        
        request = self.db.query(ApprovalRequest).filter_by(id=request_id).first()
        
        if not request or request.status != 'pending':
            return False
        
        if datetime.utcnow() > request.timeout_at:
            request.status = 'timeout'
            self.db.commit()
            print(f"⏰ Request {request_id} timed out - escalating")
            return True
        
        return False
    
    def get_pending_requests(self) -> list:
        """Get all pending approval requests"""
        
        requests = self.db.query(ApprovalRequest).filter_by(status='pending').all()
        
        return [{
            "id": r.id,
            "timestamp": r.timestamp.isoformat(),
            "action": r.action_type,
            "target": r.target_service,
            "confidence": r.confidence_score,
            "reasoning": r.reasoning,
            "timeout_at": r.timeout_at.isoformat()
        } for r in requests]
