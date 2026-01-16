from datetime import datetime, timedelta
from typing import Dict, List
from collections import defaultdict
from database import IncidentMemory


class LongTermLearning:
    def __init__(self, db_session):
        self.db = db_session
    
    def analyze_action_effectiveness(self, lookback_days: int = 30) -> Dict:
        """Analyze effectiveness of actions over time"""
        
        cutoff = datetime.utcnow() - timedelta(days=lookback_days)
        incidents = self.db.query(IncidentMemory).filter(
            IncidentMemory.timestamp > cutoff,
            IncidentMemory.remediation_action.isnot(None)
        ).all()
        
        action_stats = defaultdict(lambda: {"total": 0, "success": 0, "failure": 0})
        
        for incident in incidents:
            action = incident.remediation_action
            action_stats[action]["total"] += 1
            if incident.outcome == "success":
                action_stats[action]["success"] += 1
            else:
                action_stats[action]["failure"] += 1
        
        # Calculate success rates
        effectiveness = {}
        for action, stats in action_stats.items():
            success_rate = stats["success"] / stats["total"] if stats["total"] > 0 else 0
            effectiveness[action] = {
                "success_rate": success_rate,
                "total_executions": stats["total"],
                "confidence_adjustment": self._calculate_confidence_adjustment(success_rate)
            }
        
        return effectiveness
    
    def _calculate_confidence_adjustment(self, success_rate: float) -> float:
        """Calculate confidence adjustment based on success rate"""
        if success_rate >= 0.9:
            return 5.0  # Boost confidence by 5%
        elif success_rate >= 0.7:
            return 0.0  # No adjustment
        elif success_rate >= 0.5:
            return -5.0  # Reduce confidence by 5%
        else:
            return -10.0  # Reduce confidence by 10%
    
    def identify_recurring_patterns(self, lookback_days: int = 30) -> List[Dict]:
        """Identify recurring incident patterns"""
        
        cutoff = datetime.utcnow() - timedelta(days=lookback_days)
        incidents = self.db.query(IncidentMemory).filter(
            IncidentMemory.timestamp > cutoff
        ).all()
        
        # Group by pattern signature
        pattern_groups = defaultdict(list)
        for incident in incidents:
            if incident.pattern_signature:
                pattern_groups[incident.pattern_signature].append(incident)
        
        # Find patterns that occur frequently
        recurring_patterns = []
        for signature, incidents_list in pattern_groups.items():
            if len(incidents_list) >= 3:  # Occurred at least 3 times
                successful_actions = [
                    i.remediation_action for i in incidents_list 
                    if i.outcome == "success" and i.remediation_action
                ]
                
                # Find most successful action
                if successful_actions:
                    most_common_action = max(set(successful_actions), key=successful_actions.count)
                    success_count = successful_actions.count(most_common_action)
                    
                    recurring_patterns.append({
                        "pattern_signature": signature,
                        "occurrences": len(incidents_list),
                        "recommended_action": most_common_action,
                        "success_rate": success_count / len(incidents_list),
                        "symptoms": incidents_list[0].symptoms
                    })
        
        return sorted(recurring_patterns, key=lambda x: x["occurrences"], reverse=True)
    
    def update_pattern_catalog(self) -> Dict:
        """Update known pattern catalog based on learning"""
        
        effectiveness = self.analyze_action_effectiveness()
        recurring = self.identify_recurring_patterns()
        
        catalog_updates = {
            "action_effectiveness": effectiveness,
            "new_patterns": recurring,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        print(f"📚 Learning Update:")
        print(f"   Analyzed {sum(e['total_executions'] for e in effectiveness.values())} incidents")
        print(f"   Found {len(recurring)} recurring patterns")
        
        for action, stats in effectiveness.items():
            print(f"   {action}: {stats['success_rate']*100:.1f}% success rate")
        
        return catalog_updates
    
    def get_confidence_boost(self, action: str, symptoms: Dict) -> float:
        """Get confidence boost based on historical success"""
        
        effectiveness = self.analyze_action_effectiveness(lookback_days=90)
        
        if action in effectiveness:
            return effectiveness[action]["confidence_adjustment"]
        
        return 0.0
    
    def generate_insights_report(self) -> Dict:
        """Generate insights report for human review"""
        
        effectiveness = self.analyze_action_effectiveness(lookback_days=30)
        recurring = self.identify_recurring_patterns(lookback_days=30)
        
        # Find underperforming actions
        underperforming = [
            action for action, stats in effectiveness.items()
            if stats["success_rate"] < 0.7 and stats["total_executions"] >= 5
        ]
        
        # Find high-confidence patterns
        high_confidence_patterns = [
            p for p in recurring
            if p["success_rate"] >= 0.8 and p["occurrences"] >= 5
        ]
        
        return {
            "summary": {
                "total_incidents": sum(e["total_executions"] for e in effectiveness.values()),
                "unique_actions": len(effectiveness),
                "recurring_patterns": len(recurring),
                "high_confidence_patterns": len(high_confidence_patterns)
            },
            "action_effectiveness": effectiveness,
            "underperforming_actions": underperforming,
            "recommended_patterns": high_confidence_patterns[:10],
            "generated_at": datetime.utcnow().isoformat()
        }
