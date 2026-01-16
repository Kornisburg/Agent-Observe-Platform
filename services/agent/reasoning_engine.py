import os
import json
from typing import Dict, List, Optional
from anthropic import Anthropic


class ReasoningEngine:
    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        self.client = Anthropic(api_key=api_key) if api_key else None
        self.use_llm = bool(api_key)
    
    def analyze_anomaly(self, anomaly: Dict, historical_context: List[Dict]) -> Dict:
        """Analyze anomaly and generate decision with confidence score"""
        
        if not self.use_llm:
            return self._fallback_analysis(anomaly)
        
        try:
            prompt = self._build_analysis_prompt(anomaly, historical_context)
            
            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = message.content[0].text
            return self._parse_llm_response(response_text)
        
        except Exception as e:
            print(f"LLM analysis failed: {e}")
            return self._fallback_analysis(anomaly)
    
    def _build_analysis_prompt(self, anomaly: Dict, historical_context: List[Dict]) -> str:
        context_str = "\n".join([
            f"- {ctx.get('timestamp')}: {ctx.get('symptoms')} -> {ctx.get('outcome')}"
            for ctx in historical_context[:5]
        ]) if historical_context else "No historical context available"
        
        return f"""You are an observability agent analyzing system anomalies. Analyze this anomaly and recommend an action.

Anomaly Details:
- Service: {anomaly.get('service')}
- Metric: {anomaly.get('metric_name')}
- Current Value: {anomaly.get('value')}
- Baseline: {anomaly.get('baseline_mean')} ± {anomaly.get('baseline_std')}
- Deviation: {anomaly.get('deviation')}σ
- Severity: {anomaly.get('severity')}

Historical Similar Incidents:
{context_str}

Provide your analysis in JSON format:
{{
  "confidence": <0-100>,
  "recommended_action": "<action_name>",
  "reasoning": "<brief explanation>",
  "risk_level": "<low|medium|high>"
}}

Available actions: restart_container, scale_horizontal, clear_cache, circuit_break, drain_traffic, alert_human"""
    
    def _parse_llm_response(self, response: str) -> Dict:
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            json_str = response[start:end]
            result = json.loads(json_str)
            
            return {
                "confidence": min(100, max(0, result.get("confidence", 0))),
                "recommended_action": result.get("recommended_action", "alert_human"),
                "reasoning": result.get("reasoning", ""),
                "risk_level": result.get("risk_level", "medium")
            }
        except:
            return self._fallback_analysis({})
    
    def _fallback_analysis(self, anomaly: Dict) -> Dict:
        """Rule-based fallback when LLM unavailable"""
        deviation = anomaly.get('deviation', 0)
        severity = anomaly.get('severity', 'warning')
        
        if deviation > 3 or severity == 'critical':
            return {
                "confidence": 75,
                "recommended_action": "restart_container",
                "reasoning": "High deviation detected, restart recommended",
                "risk_level": "medium"
            }
        else:
            return {
                "confidence": 50,
                "recommended_action": "alert_human",
                "reasoning": "Moderate anomaly, human review needed",
                "risk_level": "low"
            }
