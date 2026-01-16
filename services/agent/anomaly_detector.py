import json
import numpy as np
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional


class AnomalyDetector:
    def __init__(self, window_size: int = 100, threshold_sigma: float = 2.0):
        self.window_size = window_size
        self.threshold_sigma = threshold_sigma
        self.metric_history: Dict[str, List[float]] = defaultdict(list)
    
    def add_metric(self, metric_key: str, value: float):
        history = self.metric_history[metric_key]
        history.append(value)
        if len(history) > self.window_size:
            history.pop(0)
    
    def detect_anomaly(self, metric_key: str, value: float) -> Optional[Dict]:
        history = self.metric_history.get(metric_key, [])
        
        if len(history) < 10:
            self.add_metric(metric_key, value)
            return None
        
        mean = np.mean(history)
        std = np.std(history)
        
        if std == 0:
            self.add_metric(metric_key, value)
            return None
        
        deviation = abs(value - mean) / std
        
        if deviation > self.threshold_sigma:
            severity = "critical" if deviation > 3 else "warning"
            return {
                "metric_key": metric_key,
                "value": value,
                "baseline_mean": mean,
                "baseline_std": std,
                "deviation": deviation,
                "severity": severity
            }
        
        self.add_metric(metric_key, value)
        return None


class ErrorRateDetector:
    def __init__(self, window_minutes: int = 5, spike_threshold: float = 0.05):
        self.window_minutes = window_minutes
        self.spike_threshold = spike_threshold
        self.error_counts: Dict[str, List[tuple]] = defaultdict(list)
    
    def add_error(self, service: str, timestamp: datetime):
        self.error_counts[service].append((timestamp, 1))
        cutoff = datetime.utcnow() - timedelta(minutes=self.window_minutes * 2)
        self.error_counts[service] = [(ts, cnt) for ts, cnt in self.error_counts[service] if ts > cutoff]
    
    def detect_spike(self, service: str) -> Optional[Dict]:
        if service not in self.error_counts:
            return None
        
        now = datetime.utcnow()
        recent_cutoff = now - timedelta(minutes=self.window_minutes)
        baseline_cutoff = now - timedelta(minutes=self.window_minutes * 2)
        
        recent_errors = sum(cnt for ts, cnt in self.error_counts[service] if ts > recent_cutoff)
        baseline_errors = sum(cnt for ts, cnt in self.error_counts[service] if baseline_cutoff < ts <= recent_cutoff)
        
        if baseline_errors == 0:
            return None
        
        error_rate_increase = (recent_errors - baseline_errors) / baseline_errors
        
        if error_rate_increase > self.spike_threshold:
            return {
                "service": service,
                "recent_errors": recent_errors,
                "baseline_errors": baseline_errors,
                "increase_rate": error_rate_increase,
                "severity": "critical" if error_rate_increase > 0.5 else "warning"
            }
        
        return None
