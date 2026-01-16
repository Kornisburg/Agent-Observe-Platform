from enum import Enum
from typing import Dict, Optional
from datetime import datetime, timedelta
from collections import defaultdict


class PermissionLevel(str, Enum):
    L0_ALWAYS = "L0"  # Always allowed, no restrictions
    L1_AUTONOMOUS = "L1"  # Autonomous with conditions
    L2_APPROVAL = "L2"  # Requires human approval
    L3_BLOCKED = "L3"  # Never allowed


class PermissionSystem:
    def __init__(self):
        # Action permission mapping
        self.action_permissions = {
            "alert_human": PermissionLevel.L0_ALWAYS,
            "log_observation": PermissionLevel.L0_ALWAYS,
            "restart_container": PermissionLevel.L1_AUTONOMOUS,
            "clear_cache": PermissionLevel.L1_AUTONOMOUS,
            "circuit_break": PermissionLevel.L1_AUTONOMOUS,
            "drain_traffic": PermissionLevel.L1_AUTONOMOUS,
            "scale_horizontal": PermissionLevel.L1_AUTONOMOUS,
            "restart_service": PermissionLevel.L2_APPROVAL,
            "rollback_deployment": PermissionLevel.L2_APPROVAL,
            "database_operations": PermissionLevel.L3_BLOCKED,
            "infrastructure_changes": PermissionLevel.L3_BLOCKED,
        }
        
        # Rate limiting: track actions per service
        self.action_history = defaultdict(list)  # service -> [(timestamp, action)]
        self.rate_limit_window = timedelta(hours=1)
        self.max_actions_per_service = 3
    
    def check_permission(self, action: str, service: str, confidence: float) -> Dict:
        """Check if action is permitted"""
        
        permission_level = self.action_permissions.get(action, PermissionLevel.L3_BLOCKED)
        
        # L3: Always blocked
        if permission_level == PermissionLevel.L3_BLOCKED:
            return {
                "allowed": False,
                "reason": "Action is blocked by policy",
                "requires_approval": False
            }
        
        # L0: Always allowed
        if permission_level == PermissionLevel.L0_ALWAYS:
            return {
                "allowed": True,
                "reason": "L0 action - always permitted",
                "requires_approval": False
            }
        
        # L2: Requires approval
        if permission_level == PermissionLevel.L2_APPROVAL:
            return {
                "allowed": False,
                "reason": "L2 action requires human approval",
                "requires_approval": True
            }
        
        # L1: Check conditions
        if permission_level == PermissionLevel.L1_AUTONOMOUS:
            # Check confidence threshold
            if confidence < 90:
                return {
                    "allowed": False,
                    "reason": f"Confidence {confidence}% below threshold (90%)",
                    "requires_approval": True
                }
            
            # Check rate limiting
            if not self._check_rate_limit(service):
                return {
                    "allowed": False,
                    "reason": f"Rate limit exceeded ({self.max_actions_per_service} actions/hour)",
                    "requires_approval": True
                }
            
            # Check recent failures
            if self._has_recent_failure(service, action):
                return {
                    "allowed": False,
                    "reason": "Same action failed recently (1 hour window)",
                    "requires_approval": True
                }
            
            return {
                "allowed": True,
                "reason": "L1 conditions met",
                "requires_approval": False
            }
        
        return {
            "allowed": False,
            "reason": "Unknown permission level",
            "requires_approval": False
        }
    
    def record_action(self, service: str, action: str, success: bool):
        """Record action execution for rate limiting"""
        self.action_history[service].append({
            "timestamp": datetime.utcnow(),
            "action": action,
            "success": success
        })
        
        # Cleanup old entries
        cutoff = datetime.utcnow() - self.rate_limit_window * 2
        self.action_history[service] = [
            entry for entry in self.action_history[service]
            if entry["timestamp"] > cutoff
        ]
    
    def _check_rate_limit(self, service: str) -> bool:
        """Check if service is within rate limit"""
        cutoff = datetime.utcnow() - self.rate_limit_window
        recent_actions = [
            entry for entry in self.action_history[service]
            if entry["timestamp"] > cutoff
        ]
        return len(recent_actions) < self.max_actions_per_service
    
    def _has_recent_failure(self, service: str, action: str) -> bool:
        """Check if same action failed recently"""
        cutoff = datetime.utcnow() - self.rate_limit_window
        recent_failures = [
            entry for entry in self.action_history[service]
            if entry["timestamp"] > cutoff 
            and entry["action"] == action 
            and not entry["success"]
        ]
        return len(recent_failures) > 0
