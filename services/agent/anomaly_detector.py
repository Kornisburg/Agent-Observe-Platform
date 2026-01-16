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


class CascadeFailureDetector:
    def __init__(self, time_window_seconds: int = 60):
        self.time_window = time_window_seconds
        self.service_failures: Dict[str, List[datetime]] = defaultdict(list)
    
    def record_failure(self, service: str, timestamp: datetime):
        self.service_failures[service].append(timestamp)
        cutoff = datetime.utcnow() - timedelta(seconds=self.time_window * 2)
        self.service_failures[service] = [ts for ts in self.service_failures[service] if ts > cutoff]
    
    def detect_cascade(self) -> Optional[Dict]:
        """Detect if multiple services are failing in quick succession"""
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=self.time_window)
        
        recent_failing_services = []
        for service, failures in self.service_failures.items():
            recent_failures = [ts for ts in failures if ts > cutoff]
            if len(recent_failures) >= 2:
                recent_failing_services.append(service)
        
        if len(recent_failing_services) >= 3:
            return {
                "pattern": "cascade_failure",
                "affected_services": recent_failing_services,
                "service_count": len(recent_failing_services),
                "time_window": self.time_window,
                "severity": "critical"
            }
        
        return None


class PatternMatcher:
    def __init__(self, memory_system):
        self.memory = memory_system
        self.known_patterns = {
            "high_cpu_oom": {
                "signature": ["cpu_usage > 90", "memory_usage > 85"],
                "action": "scale_horizontal"
            },
            "connection_pool_exhausted": {
                "signature": ["connection_errors", "response_time > 5s"],
                "action": "restart_container"
            },
            "cache_miss_storm": {
                "signature": ["cache_miss_rate > 80", "db_load > 2x"],
                "action": "clear_cache"
            }
        }
    
    def match_known_pattern(self, symptoms: Dict) -> Optional[Dict]:
        """Match symptoms against known issue signatures"""
        for pattern_name, pattern_data in self.known_patterns.items():
            if self._symptoms_match_signature(symptoms, pattern_data["signature"]):
                return {
                    "pattern_name": pattern_name,
                    "recommended_action": pattern_data["action"],
                    "confidence": 85,
                    "source": "known_pattern"
                }
        
        similar_incidents = self.memory.find_similar_incidents(symptoms, limit=3)
        if similar_incidents:
            successful_outcomes = [inc for inc in similar_incidents if inc.get('outcome') == 'success']
            if successful_outcomes:
                return {
                    "pattern_name": "historical_match",
                    "similar_incidents": len(similar_incidents),
                    "confidence": 70,
                    "source": "memory"
                }
        
        return None
    
    def _symptoms_match_signature(self, symptoms: Dict, signature: List[str]) -> bool:
        """Simple pattern matching logic"""
        symptom_str = json.dumps(symptoms).lower()
        matches = sum(1 for sig in signature if any(term in symptom_str for term in sig.lower().split()))
        return matches >= len(signature) * 0.6
