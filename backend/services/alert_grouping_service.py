"""
Alert Grouping Service
Groups related alerts based on patterns, sources, and attack campaigns
"""
import logging
import hashlib
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import json

logger = logging.getLogger(__name__)

class AlertGroupingService:
    """Service for grouping related alerts and identifying attack patterns"""
    
    def __init__(self):
        self.grouping_rules = {
            'same_source_same_target': {
                'weight': 0.8,
                'description': 'Same source IP attacking same target'
            },
            'same_rule_same_target': {
                'weight': 0.7,
                'description': 'Same rule triggered on same target'
            },
            'same_source_multiple_targets': {
                'weight': 0.6,
                'description': 'Same source attacking multiple targets'
            },
            'time_correlation': {
                'weight': 0.5,
                'description': 'Alerts within short time window'
            },
            'same_mitre_technique': {
                'weight': 0.7,
                'description': 'Same MITRE ATT&CK technique'
            },
            'same_agent': {
                'weight': 0.4,
                'description': 'Alerts from same agent/host'
            }
        }
        
        self.time_window_minutes = 15  # Group alerts within 15 minutes
        self.similarity_threshold = 0.6  # Minimum similarity to group
    
    def calculate_alert_similarity(self, alert1: Dict[str, Any], alert2: Dict[str, Any]) -> Tuple[float, List[str]]:
        """Calculate similarity score between two alerts"""
        similarities = []
        total_score = 0.0
        
        # Extract key fields
        source1 = alert1.get('source_ip', '')
        source2 = alert2.get('source_ip', '')
        target1 = alert1.get('target_host', '')
        target2 = alert2.get('target_host', '')
        rule1 = alert1.get('rule_id', '')
        rule2 = alert2.get('rule_id', '')
        agent1 = alert1.get('agent_id', '')
        agent2 = alert2.get('agent_id', '')
        
        # Parse timestamps
        try:
            ts1 = datetime.fromisoformat(alert1.get('timestamp', '').replace('Z', '+00:00'))
            ts2 = datetime.fromisoformat(alert2.get('timestamp', '').replace('Z', '+00:00'))
            time_diff = abs((ts1 - ts2).total_seconds())
        except:
            time_diff = float('inf')
        
        # Check same source attacking same target
        if source1 and source2 and target1 and target2:
            if source1 == source2 and target1 == target2:
                similarities.append('same_source_same_target')
                total_score += self.grouping_rules['same_source_same_target']['weight']
        
        # Check same rule on same target
        if rule1 == rule2 and target1 == target2 and rule1:
            similarities.append('same_rule_same_target')
            total_score += self.grouping_rules['same_rule_same_target']['weight']
        
        # Check same source attacking multiple targets
        if source1 == source2 and source1 and target1 != target2 and target1 and target2:
            similarities.append('same_source_multiple_targets')
            total_score += self.grouping_rules['same_source_multiple_targets']['weight']
        
        # Check time correlation
        if time_diff <= (self.time_window_minutes * 60):
            similarities.append('time_correlation')
            total_score += self.grouping_rules['time_correlation']['weight']
        
        # Check same MITRE technique
        mitre1 = alert1.get('mitre_id', '')
        mitre2 = alert2.get('mitre_id', '')
        if mitre1 and mitre1 == mitre2:
            similarities.append('same_mitre_technique')
            total_score += self.grouping_rules['same_mitre_technique']['weight']
        
        # Check same agent
        if agent1 == agent2 and agent1:
            similarities.append('same_agent')
            total_score += self.grouping_rules['same_agent']['weight']
        
        return total_score, similarities
    
    def generate_group_id(self, alerts: List[Dict[str, Any]]) -> str:
        """Generate a unique group ID based on alert patterns"""
        # Sort alerts to ensure consistent grouping
        sorted_alerts = sorted(alerts, key=lambda x: x.get('timestamp', ''))
        
        # Create a fingerprint from key fields
        fingerprint_data = []
        for alert in sorted_alerts:
            key_fields = [
                alert.get('source_ip', ''),
                alert.get('target_host', ''),
                alert.get('rule_id', ''),
                alert.get('mitre_id', ''),
                alert.get('agent_id', '')
            ]
            fingerprint_data.append('|'.join(key_fields))
        
        fingerprint = '||'.join(fingerprint_data)
        return hashlib.md5(fingerprint.encode()).hexdigest()[:12]
    
    def group_alerts(self, alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Group alerts based on similarity patterns"""
        if not alerts:
            return {'groups': [], 'ungrouped': alerts, 'stats': {}}
        
        groups = []
        ungrouped = alerts.copy()
        processed_indices = set()
        
        # Build similarity matrix
        similarity_matrix = {}
        for i, alert1 in enumerate(alerts):
            for j, alert2 in enumerate(alerts[i+1:], i+1):
                score, similarities = self.calculate_alert_similarity(alert1, alert2)
                if score >= self.similarity_threshold:
                    similarity_matrix[(i, j)] = {
                        'score': score,
                        'similarities': similarities
                    }
        
        # Find groups using clustering approach
        for i, alert1 in enumerate(alerts):
            if i in processed_indices:
                continue
                
            # Find all similar alerts
            group_alerts = [alert1]
            group_similarities = []
            processed_indices.add(i)
            
            # Find connected alerts
            to_check = [j for j in range(len(alerts)) if j != i and j not in processed_indices]
            
            for j in to_check:
                if (i, j) in similarity_matrix or (j, i) in similarity_matrix:
                    sim_data = similarity_matrix.get((i, j)) or similarity_matrix.get((j, i))
                    group_alerts.append(alerts[j])
                    group_similarities.extend(sim_data['similarities'])
                    processed_indices.add(j)
            
            # Create group if more than 1 alert
            if len(group_alerts) > 1:
                group_id = self.generate_group_id(group_alerts)
                
                # Determine group characteristics
                sources = list(set([a.get('source_ip', '') for a in group_alerts if a.get('source_ip')]))
                targets = list(set([a.get('target_host', '') for a in group_alerts if a.get('target_host')]))
                rules = list(set([a.get('rule_id', '') for a in group_alerts if a.get('rule_id')]))
                severities = [a.get('severity', 'Unknown') for a in group_alerts]
                
                # Get time range
                timestamps = [a.get('timestamp', '') for a in group_alerts]
                timestamps.sort()
                
                # Determine primary attack pattern
                similarity_counts = defaultdict(int)
                for sim in group_similarities:
                    similarity_counts[sim] += 1
                
                primary_pattern = max(similarity_counts.items(), key=lambda x: x[1])[0] if similarity_counts else 'unknown'
                
                group = {
                    'group_id': f"GRP-{group_id.upper()}",
                    'alert_count': len(group_alerts),
                    'alerts': group_alerts,
                    'primary_pattern': primary_pattern,
                    'pattern_description': self.grouping_rules.get(primary_pattern, {}).get('description', 'Unknown pattern'),
                    'similarity_score': sum(similarity_matrix.get((i, j), {'score': 0})['score'] 
                                          for i in range(len(group_alerts)) 
                                          for j in range(i+1, len(group_alerts)) 
                                          if (i, j) in similarity_matrix) / max(1, len(similarity_matrix)),
                    'sources': sources,
                    'targets': targets,
                    'rules': rules,
                    'severities': severities,
                    'highest_severity': self._get_highest_severity(severities),
                    'time_range': {
                        'start': timestamps[0] if timestamps else None,
                        'end': timestamps[-1] if timestamps else None
                    },
                    'created_at': datetime.utcnow().isoformat(),
                    'mitre_techniques': list(set([a.get('mitre_id', '') for a in group_alerts if a.get('mitre_id')]))
                }
                
                groups.append(group)
                
                # Remove grouped alerts from ungrouped
                for alert in group_alerts:
                    if alert in ungrouped:
                        ungrouped.remove(alert)
        
        # Calculate statistics
        total_alerts = len(alerts)
        grouped_alerts = sum(g['alert_count'] for g in groups)
        
        stats = {
            'total_alerts': total_alerts,
            'groups_found': len(groups),
            'grouped_alerts': grouped_alerts,
            'ungrouped_alerts': len(ungrouped),
            'grouping_efficiency': (grouped_alerts / total_alerts * 100) if total_alerts > 0 else 0,
            'patterns_found': defaultdict(int)
        }
        
        # Count patterns
        for group in groups:
            stats['patterns_found'][group['primary_pattern']] += 1
        
        return {
            'groups': groups,
            'ungrouped': ungrouped,
            'stats': stats
        }
    
    def _get_highest_severity(self, severities: List[str]) -> str:
        """Get the highest severity from a list"""
        severity_order = ['Critical', 'High', 'Medium', 'Low']
        for severity in severity_order:
            if severity in severities:
                return severity
        return 'Unknown'
    
    def get_campaign_indicators(self, groups: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify potential attack campaigns from grouped alerts"""
        campaigns = []
        
        for group in groups:
            # Campaign indicators
            indicators = {
                'multiple_sources': len(group['sources']) > 1,
                'multiple_targets': len(group['targets']) > 1,
                'multiple_rules': len(group['rules']) > 1,
                'high_severity': group['highest_severity'] in ['Critical', 'High'],
                'time_compact': False,
                'mitre_related': bool(group['mitre_techniques'])
            }
            
            # Check if alerts are within a compact time window
            if group['time_range']['start'] and group['time_range']['end']:
                try:
                    start = datetime.fromisoformat(group['time_range']['start'].replace('Z', '+00:00'))
                    end = datetime.fromisoformat(group['time_range']['end'].replace('Z', '+00:00'))
                    time_diff = (end - start).total_seconds()
                    indicators['time_compact'] = time_diff <= (5 * 60)  # 5 minutes
                except:
                    pass
            
            # Calculate campaign likelihood
            campaign_score = sum(indicators.values()) / len(indicators)
            
            if campaign_score >= 0.6:  # 60% likelihood
                campaigns.append({
                    'group_id': group['group_id'],
                    'campaign_likelihood': campaign_score,
                    'indicators': indicators,
                    'recommended_actions': self._get_campaign_actions(indicators)
                })
        
        return campaigns
    
    def _get_campaign_actions(self, indicators: Dict[str, bool]) -> List[str]:
        """Get recommended actions for potential campaigns"""
        actions = []
        
        if indicators['multiple_sources']:
            actions.append('Investigate coordinated attack from multiple sources')
        
        if indicators['multiple_targets']:
            actions.append('Check for lateral movement or network-wide compromise')
        
        if indicators['high_severity']:
            actions.append('Prioritize immediate containment and investigation')
        
        if indicators['time_compact']:
            actions.append('Review for automated or scripted attacks')
        
        if indicators['mitre_related']:
            actions.append('Analyze attack technique and apply specific mitigations')
        
        if not actions:
            actions.append('Monitor for additional related activity')
        
        return actions

# Global instance
alert_grouping_service = AlertGroupingService()
