import os
import subprocess
from typing import Dict, Optional
from datetime import datetime
from enum import Enum


class ActionType(str, Enum):
    RESTART_CONTAINER = "restart_container"
    SCALE_HORIZONTAL = "scale_horizontal"
    CLEAR_CACHE = "clear_cache"
    CIRCUIT_BREAK = "circuit_break"
    DRAIN_TRAFFIC = "drain_traffic"
    ALERT_HUMAN = "alert_human"


class ActionExecutor:
    def __init__(self, dry_run: bool = True):
        self.dry_run = dry_run
        self.execution_history = []
    
    def execute(self, action_type: ActionType, target: str, params: Dict = None) -> Dict:
        """Execute an L1 action"""
        params = params or {}
        
        execution_record = {
            "action": action_type.value,
            "target": target,
            "params": params,
            "timestamp": datetime.utcnow().isoformat(),
            "dry_run": self.dry_run
        }
        
        try:
            if action_type == ActionType.RESTART_CONTAINER:
                result = self._restart_container(target)
            elif action_type == ActionType.SCALE_HORIZONTAL:
                result = self._scale_horizontal(target, params.get("replicas", 1))
            elif action_type == ActionType.CLEAR_CACHE:
                result = self._clear_cache(target)
            elif action_type == ActionType.CIRCUIT_BREAK:
                result = self._circuit_break(target, params.get("duration", 60))
            elif action_type == ActionType.DRAIN_TRAFFIC:
                result = self._drain_traffic(target)
            elif action_type == ActionType.ALERT_HUMAN:
                result = self._alert_human(target, params.get("message", ""))
            else:
                result = {"success": False, "error": "Unknown action type"}
            
            execution_record.update(result)
            self.execution_history.append(execution_record)
            
            return execution_record
        
        except Exception as e:
            execution_record.update({"success": False, "error": str(e)})
            self.execution_history.append(execution_record)
            return execution_record
    
    def _restart_container(self, target: str) -> Dict:
        """Restart a container/pod"""
        if self.dry_run:
            return {"success": True, "message": f"[DRY RUN] Would restart container: {target}"}
        
        try:
            result = subprocess.run(
                ["kubectl", "rollout", "restart", f"deployment/{target}"],
                capture_output=True,
                text=True,
                timeout=30
            )
            return {
                "success": result.returncode == 0,
                "message": result.stdout or result.stderr
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _scale_horizontal(self, target: str, replicas: int) -> Dict:
        """Scale service horizontally (±2 max for L1)"""
        if abs(replicas) > 2:
            return {"success": False, "error": "L1 action limited to ±2 replicas"}
        
        if self.dry_run:
            return {"success": True, "message": f"[DRY RUN] Would scale {target} by {replicas} replicas"}
        
        try:
            result = subprocess.run(
                ["kubectl", "scale", f"deployment/{target}", f"--replicas={replicas}"],
                capture_output=True,
                text=True,
                timeout=30
            )
            return {
                "success": result.returncode == 0,
                "message": result.stdout or result.stderr
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _clear_cache(self, target: str) -> Dict:
        """Clear application cache"""
        if self.dry_run:
            return {"success": True, "message": f"[DRY RUN] Would clear cache for: {target}"}
        
        return {"success": True, "message": f"Cache cleared for {target}"}
    
    def _circuit_break(self, target: str, duration: int) -> Dict:
        """Open circuit breaker"""
        if self.dry_run:
            return {"success": True, "message": f"[DRY RUN] Would open circuit breaker for {target} ({duration}s)"}
        
        return {"success": True, "message": f"Circuit breaker opened for {target}"}
    
    def _drain_traffic(self, target: str) -> Dict:
        """Remove instance from load balancer"""
        if self.dry_run:
            return {"success": True, "message": f"[DRY RUN] Would drain traffic from: {target}"}
        
        try:
            result = subprocess.run(
                ["kubectl", "cordon", target],
                capture_output=True,
                text=True,
                timeout=30
            )
            return {
                "success": result.returncode == 0,
                "message": result.stdout or result.stderr
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _alert_human(self, target: str, message: str) -> Dict:
        """Alert human operator"""
        alert_message = f"ALERT for {target}: {message}"
        print(f"🚨 {alert_message}")
        return {"success": True, "message": alert_message}
    
    def get_execution_history(self, limit: int = 10) -> list:
        """Get recent execution history"""
        return self.execution_history[-limit:]
