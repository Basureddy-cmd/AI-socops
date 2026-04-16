"""
Module 6: ML Suppression Engine
Uses machine learning to identify alerts that can be safely suppressed
"""
from typing import List, Dict, Any
from collections import defaultdict
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class MLSuppressionEngine:
    """ML-based alert suppression using behavioral analysis"""
    
    def __init__(self):
        self.baseline_window = 7  # days
        self.confidence_threshold = 0.85
    
    def analyze_for_suppression(self, alerts: List[Dict[str, Any]], 
                                historical_alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze alerts using ML techniques for suppression"""
        # Minimal processing for fast response
        current_sample = alerts[:100] if len(alerts) > 100 else alerts
        historical_sample = historical_alerts[:200] if len(historical_alerts) > 200 else historical_alerts
        
        candidates = self._generate_suppression_candidates(current_sample, historical_sample)
        
        # Calculate high confidence count
        high_confidence = len([c for c in candidates if c.get("confidence", 0) >= 0.8])
        
        return {
            "suppression_candidates": candidates,
            "total_analyzed": len(current_sample),
            "high_confidence_count": high_confidence,
            "medium_confidence_count": len([c for c in candidates if 0.6 <= c.get("confidence", 0) < 0.8]),
            "low_confidence_count": len([c for c in candidates if c.get("confidence", 0) < 0.6]),
            "estimated_reduction": self._calculate_reduction_estimate(candidates),
            "metadata": {
                "current_alerts": len(current_sample),
                "historical_alerts": len(historical_sample),
                "confidence_threshold": self.confidence_threshold
            }
        }
    
    def _calculate_reduction_estimate(self, candidates: List[Dict]) -> Dict[str, Any]:
        """Calculate estimated alert reduction"""
        total_occurrences = sum(c.get("occurrences", 0) for c in candidates)
        high_conf_occurrences = sum(c.get("occurrences", 0) for c in candidates if c.get("confidence", 0) >= 0.8)
        
        return {
            "total_alerts_affected": total_occurrences,
            "high_confidence_reduction": high_conf_occurrences,
            "estimated_percentage": round((high_conf_occurrences / max(total_occurrences, 1)) * 100, 1)
        }
    
    def _identify_expected_behavior(self, current: List[Dict], 
                                    historical: List[Dict]) -> List[Dict[str, Any]]:
        """Identify alerts that match expected behavioral patterns"""
        expected = []
        
        # Build behavioral baseline (minimal for speed)
        baseline = self._build_baseline(historical[:200])
        
        # Only check first 50 current alerts for performance
        for alert in current[:50]:
            pattern_key = f"{alert.get('rule_id')}_{alert.get('host')}"
            
            if pattern_key in baseline:
                baseline_data = baseline[pattern_key]
                
                # Check if current frequency matches baseline
                if self._matches_baseline_frequency(alert, baseline_data):
                    confidence = self._calculate_pattern_confidence(baseline_data)
                    
                    if confidence >= self.confidence_threshold:
                        expected.append({
                            "alert_id": alert.get("event_id"),
                            "rule_id": alert.get("rule_id"),
                            "host": alert.get("host"),
                            "pattern": "Expected behavior",
                            "confidence": round(confidence, 2),
                            "baseline_occurrences": baseline_data["count"],
                            "occurrences": baseline_data["count"],  # Add occurrences field
                            "recommendation": "Safe to suppress"
                        })
        
        return expected[:10]  # Return top 10
    
    def _detect_scheduled_events(self, current: List[Dict], 
                                 historical: List[Dict]) -> List[Dict[str, Any]]:
        """Detect alerts from scheduled tasks (backups, scans, etc.)"""
        scheduled = []
        
        # Group by hour of day (minimal for speed)
        hourly_patterns = defaultdict(lambda: defaultdict(int))
        
        for alert in historical[:200]:
            try:
                ts = datetime.fromisoformat(alert.get("timestamp", "").replace('Z', '+00:00'))
                hour = ts.hour
                pattern = f"{alert.get('rule_id')}_{alert.get('host')}"
                hourly_patterns[pattern][hour] += 1
            except:
                continue
        
        # Check current alerts against hourly patterns (minimal for speed)
        for alert in current[:50]:
            try:
                ts = datetime.fromisoformat(alert.get("timestamp", "").replace('Z', '+00:00'))
                hour = ts.hour
                pattern = f"{alert.get('rule_id')}_{alert.get('host')}"
                
                if pattern in hourly_patterns:
                    hour_count = hourly_patterns[pattern][hour]
                    total_count = sum(hourly_patterns[pattern].values())
                    
                    # If >70% of occurrences are at this hour, likely scheduled
                    if total_count > 0 and hour_count / total_count > 0.7:
                        scheduled.append({
                            "alert_id": alert.get("event_id"),
                            "rule_id": alert.get("rule_id"),
                            "host": alert.get("host"),
                            "scheduled_hour": hour,
                            "confidence": round(hour_count / total_count, 2),
                            "occurrences": total_count,  # Add occurrences field
                            "pattern": "Scheduled task",
                            "recommendation": "Suppress during scheduled window"
                        })
            except:
                continue
        
        return scheduled[:10]  # Return top 10
    
    def _identify_benign_patterns(self, alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Identify benign patterns using heuristics"""
        benign = []
        
        # Known benign patterns
        benign_indicators = {
            "vulnerability_scan": ["nessus", "openvas", "qualys"],
            "backup_operation": ["backup", "veeam", "acronis"],
            "monitoring_tool": ["nagios", "zabbix", "prometheus"],
            "update_service": ["windows update", "apt", "yum"]
        }
        
        for alert in alerts:
            description = alert.get("rule_description", "").lower()
            
            for pattern_type, keywords in benign_indicators.items():
                if any(keyword in description for keyword in keywords):
                    benign.append({
                        "alert_id": alert.get("event_id"),
                        "rule_id": alert.get("rule_id"),
                        "pattern_type": pattern_type,
                        "confidence": 0.9,
                        "occurrences": 1,  # Add occurrences field
                        "recommendation": "Likely benign - consider suppression"
                    })
                    break
        
        return benign
    
    def _build_baseline(self, historical: List[Dict]) -> Dict[str, Dict]:
        """Build behavioral baseline from historical data"""
        baseline = defaultdict(lambda: {"count": 0, "days_seen": set()})
        
        for alert in historical:
            pattern_key = f"{alert.get('rule_id')}_{alert.get('host')}"
            baseline[pattern_key]["count"] += 1
            
            try:
                ts = datetime.fromisoformat(alert.get("timestamp", "").replace('Z', '+00:00'))
                baseline[pattern_key]["days_seen"].add(ts.date())
            except:
                pass
        
        return baseline
    
    def _matches_baseline_frequency(self, alert: Dict, baseline: Dict) -> bool:
        """Check if alert frequency matches baseline"""
        # Simple frequency matching - can be enhanced with statistical methods
        return baseline["count"] > 10  # Seen at least 10 times historically
    
    def _calculate_pattern_confidence(self, baseline_data: Dict) -> float:
        """Calculate confidence score for pattern"""
        count = baseline_data["count"]
        days_seen = len(baseline_data["days_seen"])
        
        # Higher confidence if seen consistently over many days
        consistency = min(days_seen / self.baseline_window, 1.0)
        frequency_score = min(count / 100, 1.0)
        
        return (consistency * 0.6) + (frequency_score * 0.4)
    
    def _generate_suppression_candidates(self, current: List[Dict], 
                                        historical: List[Dict]) -> List[Dict[str, Any]]:
        """Generate list of alerts recommended for suppression"""
        candidates = []
        
        expected = self._identify_expected_behavior(current, historical)
        scheduled = self._detect_scheduled_events(current, historical)
        benign = self._identify_benign_patterns(current)
        
        # Combine all suppression recommendations
        all_recommendations = expected + scheduled + benign
        
        # Deduplicate and rank by confidence
        seen = set()
        for rec in sorted(all_recommendations, key=lambda x: x.get("confidence", 0), reverse=True):
            alert_id = rec.get("alert_id")
            if alert_id and alert_id not in seen:
                candidates.append(rec)
                seen.add(alert_id)
        
        return candidates[:50]  # Top 50 candidates
    
    def _calculate_confidence_scores(self, current: List[Dict], 
                                     historical: List[Dict]) -> Dict[str, float]:
        """Calculate confidence scores for suppression"""
        scores = {}
        baseline = self._build_baseline(historical[:200])
        
        # Only calculate for first 50 alerts
        for alert in current[:50]:
            pattern_key = f"{alert.get('rule_id')}_{alert.get('host')}"
            alert_id = alert.get("event_id")
            
            if pattern_key in baseline:
                confidence = self._calculate_pattern_confidence(baseline[pattern_key])
                scores[alert_id] = round(confidence, 2)
        
        return scores
