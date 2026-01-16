from datetime import datetime, timedelta
from typing import Dict, Optional
from enum import Enum
import time
import threading


class ExecutionStatus(str, Enum):
    PENDING = "pending"
    EXECUTING = "executing"
    MONITORING = "monitoring"
    SUCCESS = "success"
    FAILURE = "failure"
    ROLLED_BACK = "rolled_back"


class ExecutionRecord:
    def __init__(self, execution_id: str, action: str, target: str, params: Dict):
        self.execution_id = execution_id
        self.action = action
        self.target = target
        self.params = params
        self.status = ExecutionStatus.PENDING
        self.start_time = datetime.utcnow()
        self.end_time = None
        self.monitoring_until = None
        self.outcome_metrics = {}
        self.error = None


class AutonomousExecutionFramework:
    def __init__(self, action_executor, db_session):
        self.action_executor = action_executor
        self.db = db_session
        self.active_executions = {}
        self.monitoring_window_minutes = 15
    
    def execute_with_monitoring(self, execution_id: str, action: str, target: str, 
                                params: Dict, anomaly_context: Dict) -> ExecutionRecord:
        """Execute action and monitor outcome for 15 minutes"""
        
        record = ExecutionRecord(execution_id, action, target, params)
        self.active_executions[execution_id] = record
        
        # 1. Execute action
        record.status = ExecutionStatus.EXECUTING
        from actions import ActionType
        result = self.action_executor.execute(ActionType(action), target, params)
        
        if not result.get('success'):
            record.status = ExecutionStatus.FAILURE
            record.error = result.get('error')
            record.end_time = datetime.utcnow()
            return record
        
        # 2. Start monitoring window
        record.status = ExecutionStatus.MONITORING
        record.monitoring_until = datetime.utcnow() + timedelta(minutes=self.monitoring_window_minutes)
        
        # Start background monitoring thread
        monitor_thread = threading.Thread(
            target=self._monitor_outcome,
            args=(execution_id, target, anomaly_context)
        )
        monitor_thread.daemon = True
        monitor_thread.start()
        
        return record
    
    def _monitor_outcome(self, execution_id: str, target: str, baseline_context: Dict):
        """Monitor service health for 15 minutes after action"""
        record = self.active_executions.get(execution_id)
        if not record:
            return
        
        start_time = datetime.utcnow()
        check_interval = 60  # Check every minute
        
        while datetime.utcnow() < record.monitoring_until:
            time.sleep(check_interval)
            
            # Check if issue persists or worsened
            current_metrics = self._get_current_metrics(target)
            
            if self._issue_resolved(baseline_context, current_metrics):
                record.status = ExecutionStatus.SUCCESS
                record.outcome_metrics = current_metrics
                record.end_time = datetime.utcnow()
                print(f"✅ Action {record.action} succeeded for {target}")
                break
            
            if self._issue_worsened(baseline_context, current_metrics):
                record.status = ExecutionStatus.FAILURE
                record.outcome_metrics = current_metrics
                record.end_time = datetime.utcnow()
                print(f"❌ Action {record.action} failed for {target} - issue worsened")
                break
        
        # Timeout - assume success if no worsening
        if record.status == ExecutionStatus.MONITORING:
            record.status = ExecutionStatus.SUCCESS
            record.end_time = datetime.utcnow()
    
    def _get_current_metrics(self, target: str) -> Dict:
        """Get current metrics for target service"""
        # Simplified - in production would query Prometheus
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "service": target,
            "healthy": True
        }
    
    def _issue_resolved(self, baseline: Dict, current: Dict) -> bool:
        """Check if issue is resolved"""
        return current.get('healthy', False)
    
    def _issue_worsened(self, baseline: Dict, current: Dict) -> bool:
        """Check if issue worsened"""
        return not current.get('healthy', True)
    
    def get_execution_status(self, execution_id: str) -> Optional[ExecutionRecord]:
        """Get status of an execution"""
        return self.active_executions.get(execution_id)
