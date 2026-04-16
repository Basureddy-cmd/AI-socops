"""
Alert Enrichment Engine
Enriches raw alerts with risk scores, MITRE mapping, threat intelligence, and context
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging
import ipaddress
import re
from services.threat_intelligence_service import ThreatIntelligenceService, ThreatIntelData

logger = logging.getLogger(__name__)


class AlertEnrichment:
    """Enriches alerts with additional context and intelligence"""
    
    # Risk scoring weights
    SEVERITY_WEIGHTS = {
        15: 100,  # Critical
        14: 95,
        13: 90,
        12: 85,
        11: 75,
        10: 70,
        9: 60,
        8: 50,
        7: 40,
        6: 30,
        5: 20,
        4: 15,
        3: 10,
        2: 5,
        1: 2
    }
    
    # Enhanced 5-factor risk scoring weights
    RISK_FACTORS = {
        'base_severity': 0.40,      # Wazuh rule severity
        'asset_criticality': 0.25,  # Business impact
        'threat_intel': 0.20,       # External reputation
        'geolocation': 0.10,        # Geographic risk
        'time_context': 0.05        # Time-based factors
    }
    
    ATTACK_PATTERNS = {
        'ssh_brute_force': {
            'rule_ids': ['5710', '5503', '5760', '5703', '5712', '5716'],
            'keywords': ['ssh', 'authentication failed', 'non-existent user', 'failed login', 'failed password', 'pam', 'multiple failed'],
            'mitre_technique': 'T1110',
            'mitre_tactic': 'Credential Access',
            'risk_multiplier': 1.5
        },
        'web_attack': {
            'rule_ids': ['31101', '31151', '30306'],
            'keywords': ['web server', '400 error', 'forbidden', 'sql injection', 'xss', 'web attack', 'http'],
            'mitre_technique': 'T1190',
            'mitre_tactic': 'Initial Access',
            'risk_multiplier': 1.8
        },
        'windows_auth_failure': {
            'rule_ids': ['60104', '60106', '60122'],
            'keywords': ['windows audit failure', 'logon failure', 'windows', 'audit failure', 'logon'],
            'mitre_technique': 'T1110',
            'mitre_tactic': 'Credential Access',
            'risk_multiplier': 1.4
        },
        'privilege_escalation': {
            'rule_ids': ['510', '511'],
            'keywords': ['privilege', 'sudo', 'administrator', 'root', 'escalation'],
            'mitre_technique': 'T1068',
            'mitre_tactic': 'Privilege Escalation',
            'risk_multiplier': 2.0
        },
        'malware_detection': {
            'keywords': ['malware', 'virus', 'trojan', 'ransomware', 'rootkit'],
            'mitre_technique': 'T1204',
            'mitre_tactic': 'Execution',
            'risk_multiplier': 2.5
        },
        'file_integrity': {
            'rule_ids': ['550', '553', '554'],
            'keywords': ['syscheck', 'file modified', 'file added', 'integrity', 'fim'],
            'mitre_technique': 'T1565',
            'mitre_tactic': 'Impact',
            'risk_multiplier': 1.3
        },
        'vulnerability_exploit': {
            'rule_ids': ['23505', '23504'],
            'keywords': ['cve-', 'vulnerability', 'exploit'],
            'mitre_technique': 'T1203',
            'mitre_tactic': 'Execution',
            'risk_multiplier': 2.2
        },
        'firewall_block': {
            'keywords': ['firewall', 'blocked', 'active response', 'firewall-drop', 'host blocked'],
            'mitre_technique': 'T1562',
            'mitre_tactic': 'Defense Evasion',
            'risk_multiplier': 1.2
        },
        'network_scan': {
            'keywords': ['scan', 'port scan', 'nmap', 'reconnaissance', 'probe'],
            'mitre_technique': 'T1046',
            'mitre_tactic': 'Discovery',
            'risk_multiplier': 1.3
        }
    }
    
    # Geographic risk scoring
    HIGH_RISK_COUNTRIES = ['CN', 'RU', 'KP', 'IR', 'SY']  # ISO country codes
    MEDIUM_RISK_COUNTRIES = ['PK', 'BD', 'VN', 'IN', 'BR']
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize with threat intelligence service"""
        self.config = config or {}
        
        # Initialize threat intelligence service
        try:
            self.threat_intel = ThreatIntelligenceService(self.config)
            logger.info("Threat Intelligence Service initialized")
        except Exception as e:
            logger.warning(f"Threat Intelligence Service unavailable: {e}")
            self.threat_intel = None
        
        # Initialize GeoIP service (placeholder for MaxMind integration)
        self.geoip_service = None  # Will be implemented in next iteration
    
    def enrich_alert(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhanced alert enrichment with threat intelligence and improved risk scoring
        """
        try:
            enriched = alert.copy()
            
            # Extract basic fields
            rule = alert.get('rule', {})
            rule_id = str(rule.get('id', ''))
            rule_level = rule.get('level', 0)
            rule_description = rule.get('description', '')
            rule_groups = rule.get('groups', [])
            
            # Step 1: Extract indicators for threat intelligence lookup
            indicators = self._extract_indicators(alert)
            
            # Step 2: Determine enrichment priority based on alert severity
            priority = self._determine_enrichment_priority(rule_level)
            
            # Step 3: Get threat intelligence data
            threat_intel_data = {}
            if self.threat_intel and indicators:
                threat_intel_data = self.threat_intel.enrich_indicators(indicators, priority)
            
            # Step 4: Get geolocation data
            geo_data = self._get_geolocation_data(alert)
            
            # Step 5: Get asset context
            asset_context = self._get_asset_context(alert)
            
            # Step 6: Classify attack type (keep existing logic)
            attack_type = self._classify_attack(rule_id, rule_description, rule_groups)
            enriched['attack_type'] = attack_type
            
            # Step 7: Calculate enhanced 5-factor risk score
            enhanced_risk = self._calculate_enhanced_risk_score(
                alert, threat_intel_data, geo_data, asset_context, attack_type
            )
            enriched['enhanced_risk_score'] = enhanced_risk['score']
            enriched['risk_breakdown'] = enhanced_risk['breakdown']
            
            # Step 8: Keep original risk score for backward compatibility
            base_risk = self.SEVERITY_WEIGHTS.get(rule_level, 10)
            if attack_type and attack_type in self.ATTACK_PATTERNS:
                pattern = self.ATTACK_PATTERNS[attack_type]
                risk_multiplier = pattern.get('risk_multiplier', 1.0)
                enriched['risk_score'] = min(int(base_risk * risk_multiplier), 100)
                
                # Add MITRE mapping if not present
                if 'mitre' not in rule or not rule.get('mitre'):
                    enriched['rule']['mitre'] = {
                        'technique': [pattern.get('mitre_technique')],
                        'tactic': [pattern.get('mitre_tactic')]
                    }
            else:
                enriched['risk_score'] = base_risk
            
            # Step 9: Add enrichment data
            enriched['threat_intelligence'] = threat_intel_data
            enriched['geolocation'] = geo_data
            enriched['asset_context'] = asset_context
            
            # Step 10: Add recommended actions (enhanced)
            enriched['recommended_actions'] = self._get_enhanced_recommended_actions(
                attack_type, rule_level, threat_intel_data, asset_context
            )
            
            # Step 11: Add enrichment metadata
            enriched['enrichment_metadata'] = {
                'enriched_at': datetime.utcnow().isoformat(),
                'enrichment_version': '2.0',
                'indicators_checked': len(indicators),
                'threat_intel_sources': self._get_ti_sources_used(threat_intel_data),
                'confidence_score': self._calculate_enrichment_confidence(threat_intel_data, asset_context),
                'processing_time_ms': 0  # Will be calculated by caller
            }
            
            return enriched
            
        except Exception as e:
            logger.error(f"Alert enrichment failed: {e}")
            # Return original alert with error metadata
            alert['enrichment_error'] = str(e)
            alert['enrichment_metadata'] = {
                'enriched_at': datetime.utcnow().isoformat(),
                'enrichment_version': '2.0',
                'error': True
            }
            return alert
    
    def enrich_alerts_batch(self, alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Enrich multiple alerts in batch
        """
        enriched_alerts = []
        for alert in alerts:
            enriched = self.enrich_alert(alert)
            enriched_alerts.append(enriched)
        return enriched_alerts
    
    def _classify_attack(self, rule_id: str, description: str, groups: List[str]) -> Optional[str]:
        """
        Classify the type of attack based on rule characteristics
        """
        description_lower = description.lower()
        
        for attack_type, pattern in self.ATTACK_PATTERNS.items():
            # Check rule IDs
            if 'rule_ids' in pattern and rule_id in pattern['rule_ids']:
                return attack_type
            
            # Check keywords
            if 'keywords' in pattern:
                for keyword in pattern['keywords']:
                    if keyword.lower() in description_lower:
                        return attack_type
        
        return None
    
    def _extract_indicators(self, alert: Dict[str, Any]) -> List[str]:
        """
        Extract indicators (IPs, domains, hashes) from alert for TI lookup
        """
        indicators = []
        
        # Extract from data field
        data = alert.get('data', {})
        
        # Source IP
        src_ip = data.get('srcip') or data.get('src_ip') or alert.get('srcip')
        if src_ip:
            indicators.append(src_ip)
        
        # Destination IP
        dst_ip = data.get('dstip') or data.get('dst_ip')
        if dst_ip:
            indicators.append(dst_ip)
        
        # Extract domains and URLs from rule description and full log
        text_fields = [
            alert.get('rule', {}).get('description', ''),
            data.get('url', ''),
            data.get('hostname', ''),
            str(data.get('full_log', ''))
        ]
        
        for text in text_fields:
            if text:
                # Extract domains
                domain_pattern = r'\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}\b'
                domains = re.findall(domain_pattern, text)
                indicators.extend(domains)
                
                # Extract IP addresses
                ip_pattern = r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
                ips = re.findall(ip_pattern, text)
                indicators.extend(ips)
                
                # Extract file hashes (MD5, SHA1, SHA256)
                hash_patterns = [
                    r'\b[a-fA-F0-9]{32}\b',  # MD5
                    r'\b[a-fA-F0-9]{40}\b',  # SHA1
                    r'\b[a-fA-F0-9]{64}\b'   # SHA256
                ]
                for pattern in hash_patterns:
                    hashes = re.findall(pattern, text)
                    indicators.extend(hashes)
        
        # Remove duplicates and return
        return list(set(indicators))
    
    def _determine_enrichment_priority(self, rule_level: int) -> str:
        """
        Determine TI enrichment priority based on alert severity
        """
        if rule_level >= 12:
            return 'critical'
        elif rule_level >= 10:
            return 'high'
        elif rule_level >= 7:
            return 'medium'
        else:
            return 'low'
    
    def _get_geolocation_data(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get geolocation data for source IP (placeholder for MaxMind integration)
        """
        geo_data = {
            'country_code': None,
            'country_name': None,
            'city': None,
            'latitude': None,
            'longitude': None,
            'asn': None,
            'isp': None,
            'risk_score': 50  # Neutral
        }
        
        # Extract source IP
        data = alert.get('data', {})
        src_ip = data.get('srcip') or data.get('src_ip') or alert.get('srcip')
        
        if src_ip:
            # TODO: Integrate with MaxMind GeoIP2 database
            # For now, implement basic country risk scoring
            geo_data['risk_score'] = self._calculate_geo_risk_score(src_ip)
        
        return geo_data
    
    def _calculate_geo_risk_score(self, ip: str) -> int:
        """
        Calculate geographic risk score based on IP
        (Placeholder implementation - will be enhanced with real GeoIP data)
        """
        try:
            # Check if private IP
            ip_obj = ipaddress.IPv4Address(ip)
            if ip_obj.is_private:
                return 10  # Low risk for internal IPs
        except ipaddress.AddressValueError:
            return 50  # Neutral for invalid IPs
        
        # Basic risk scoring based on IP ranges (placeholder)
        # In real implementation, this would use MaxMind GeoIP2 database
        high_risk_ranges = ['45.', '185.', '194.', '91.']
        for risk_range in high_risk_ranges:
            if ip.startswith(risk_range):
                return 80  # High risk
        
        return 50  # Neutral
    
    def _get_asset_context(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get asset context from existing Asset Service
        """
        asset_context = {
            'criticality': 'medium',
            'owner': None,
            'location': None,
            'services': [],
            'risk_score': 50
        }
        
        # Get target host
        agent = alert.get('agent', {})
        host = agent.get('name', '')
        
        if host:
            # TODO: Integrate with existing Asset Service
            # For now, implement basic asset criticality assessment
            asset_context['criticality'] = self._assess_asset_criticality(alert)
            asset_context['risk_score'] = self._calculate_asset_risk_score(asset_context['criticality'])
        
        return asset_context
    
    def _calculate_asset_risk_score(self, criticality: str) -> int:
        """Calculate asset risk score based on criticality"""
        criticality_scores = {
            'critical': 100,
            'high': 75,
            'medium': 50,
            'low': 25
        }
        return criticality_scores.get(criticality, 50)
    
    def _calculate_enhanced_risk_score(self, alert: Dict[str, Any], 
                                     threat_intel_data: Dict[str, ThreatIntelData],
                                     geo_data: Dict[str, Any],
                                     asset_context: Dict[str, Any],
                                     attack_type: Optional[str]) -> Dict[str, Any]:
        """
        Calculate enhanced 5-factor risk score
        """
        # Factor 1: Base severity (40%)
        rule_level = alert.get('rule', {}).get('level', 0)
        base_score = self.SEVERITY_WEIGHTS.get(rule_level, 10)
        
        # Factor 2: Asset criticality (25%)
        asset_score = asset_context.get('risk_score', 50)
        
        # Factor 3: Threat intelligence (20%)
        ti_score = self._calculate_ti_risk_score(threat_intel_data)
        
        # Factor 4: Geolocation (10%)
        geo_score = geo_data.get('risk_score', 50)
        
        # Factor 5: Time context (5%)
        time_score = self._calculate_time_context_score(alert.get('timestamp'))
        
        # Calculate weighted total
        total_score = (
            base_score * self.RISK_FACTORS['base_severity'] +
            asset_score * self.RISK_FACTORS['asset_criticality'] +
            ti_score * self.RISK_FACTORS['threat_intel'] +
            geo_score * self.RISK_FACTORS['geolocation'] +
            time_score * self.RISK_FACTORS['time_context']
        )
        
        return {
            'score': int(total_score),
            'breakdown': {
                'base_severity': {'score': base_score, 'weight': 40, 'contribution': base_score * 0.40},
                'asset_criticality': {'score': asset_score, 'weight': 25, 'contribution': asset_score * 0.25},
                'threat_intelligence': {'score': ti_score, 'weight': 20, 'contribution': ti_score * 0.20},
                'geolocation': {'score': geo_score, 'weight': 10, 'contribution': geo_score * 0.10},
                'time_context': {'score': time_score, 'weight': 5, 'contribution': time_score * 0.05}
            },
            'confidence': self._calculate_risk_confidence(threat_intel_data, asset_context)
        }
    
    def _calculate_ti_risk_score(self, threat_intel_data: Dict[str, ThreatIntelData]) -> int:
        """Calculate risk score based on threat intelligence data"""
        if not threat_intel_data:
            return 50  # Neutral if no TI data
        
        # Find the highest risk indicator
        max_risk = 50
        for indicator, ti_data in threat_intel_data.items():
            if ti_data.is_malicious:
                max_risk = max(max_risk, 90)
            elif ti_data.is_suspicious:
                max_risk = max(max_risk, 70)
            else:
                # Use reputation score
                risk_score = 100 - ti_data.reputation_score
                max_risk = max(max_risk, risk_score)
        
        return max_risk
    
    def _calculate_time_context_score(self, timestamp: str) -> int:
        """Calculate time context risk score"""
        if not timestamp:
            return 50
        
        try:
            alert_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            hour = alert_time.hour
            weekday = alert_time.weekday()
            
            # Higher risk outside business hours
            if hour < 8 or hour > 18:  # Outside 8 AM - 6 PM
                time_risk = 70
            else:
                time_risk = 30
            
            # Higher risk on weekends
            if weekday >= 5:  # Saturday = 5, Sunday = 6
                time_risk += 20
            
            return min(time_risk, 100)
            
        except Exception:
            return 50  # Neutral if timestamp parsing fails
    
    def _calculate_risk_confidence(self, threat_intel_data: Dict[str, ThreatIntelData],
                                 asset_context: Dict[str, Any]) -> float:
        """Calculate confidence in risk score calculation"""
        confidence_factors = []
        
        # TI data confidence
        if threat_intel_data:
            ti_confidences = [ti_data.confidence for ti_data in threat_intel_data.values()]
            if ti_confidences:
                confidence_factors.append(sum(ti_confidences) / len(ti_confidences))
        
        # Asset context confidence (assume high if we have asset data)
        if asset_context.get('criticality'):
            confidence_factors.append(0.8)
        
        if confidence_factors:
            return sum(confidence_factors) / len(confidence_factors)
        else:
            return 0.5  # Medium confidence if no additional data
    
    def _get_enhanced_recommended_actions(self, attack_type: Optional[str], 
                                        severity: int,
                                        threat_intel_data: Dict[str, ThreatIntelData],
                                        asset_context: Dict[str, Any]) -> List[str]:
        """
        Generate enhanced recommended actions based on enrichment data
        """
        actions = []
        
        # Base actions from existing logic
        base_actions = self._get_recommended_actions(attack_type, severity)
        actions.extend(base_actions)
        
        # TI-based actions
        for indicator, ti_data in threat_intel_data.items():
            if ti_data.is_malicious:
                actions.append(f"Block malicious indicator: {indicator}")
                actions.append("Investigate for additional IOCs")
            elif ti_data.is_suspicious:
                actions.append(f"Monitor suspicious indicator: {indicator}")
        
        # Asset-based actions
        if asset_context.get('criticality') == 'critical':
            actions.append("Escalate immediately - critical asset affected")
            actions.append("Consider isolating critical asset")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_actions = []
        for action in actions:
            if action not in seen:
                seen.add(action)
                unique_actions.append(action)
        
        return unique_actions[:10]  # Limit to top 10 actions
    
    def _get_ti_sources_used(self, threat_intel_data: Dict[str, ThreatIntelData]) -> List[str]:
        """Get list of threat intelligence sources used"""
        sources = set()
        for ti_data in threat_intel_data.values():
            sources.update(ti_data.sources)
        return list(sources)
    
    def _calculate_enrichment_confidence(self, threat_intel_data: Dict[str, ThreatIntelData],
                                       asset_context: Dict[str, Any]) -> float:
        """Calculate overall enrichment confidence score"""
        confidence_factors = []
        
        # TI confidence
        if threat_intel_data:
            ti_confidences = [ti_data.confidence for ti_data in threat_intel_data.values()]
            if ti_confidences:
                confidence_factors.append(sum(ti_confidences) / len(ti_confidences))
        
        # Asset context confidence
        if asset_context.get('criticality'):
            confidence_factors.append(0.8)
        
        # Base confidence for having enrichment data
        confidence_factors.append(0.6)
        
        return sum(confidence_factors) / len(confidence_factors)
    
    def _assess_asset_criticality(self, alert: Dict[str, Any]) -> str:
        """
        Assess the criticality of the affected asset
        """
        agent = alert.get('agent', {})
        agent_name = agent.get('name', '').lower()
        
        # Critical asset patterns
        if any(keyword in agent_name for keyword in ['web', 'db', 'database', 'prod', 'production']):
            return 'critical'
        elif any(keyword in agent_name for keyword in ['admin', 'server', 'app']):
            return 'high'
        elif any(keyword in agent_name for keyword in ['test', 'dev', 'staging']):
            return 'low'
        else:
            return 'medium'
    
    def _get_recommended_actions(self, attack_type: Optional[str], severity: int) -> List[str]:
        """
        Generate recommended actions based on attack type and severity
        """
        actions = []
        
        if severity >= 12:
            actions.append("Immediate investigation required")
            actions.append("Consider isolating affected host")
        
        if attack_type == 'ssh_brute_force':
            actions.extend([
                "Block source IP via firewall",
                "Review SSH access policies",
                "Enable MFA for SSH access"
            ])
        elif attack_type == 'web_attack':
            actions.extend([
                "Review web application firewall rules",
                "Check for SQL injection vulnerabilities",
                "Update web application security patches"
            ])
        elif attack_type == 'windows_auth_failure':
            actions.extend([
                "Review account lockout policies",
                "Check for compromised credentials",
                "Enable Windows Defender ATP"
            ])
        elif attack_type == 'privilege_escalation':
            actions.extend([
                "Immediate investigation required",
                "Review sudo/admin access logs",
                "Check for unauthorized privilege changes"
            ])
        elif attack_type == 'malware_detection':
            actions.extend([
                "Isolate affected system immediately",
                "Run full antivirus scan",
                "Check for lateral movement"
            ])
        elif attack_type == 'vulnerability_exploit':
            actions.extend([
                "Apply security patches immediately",
                "Review vulnerability scan results",
                "Check for indicators of compromise"
            ])
        
        if not actions:
            actions.append("Monitor for related activity")
            actions.append("Review alert details")
        
        return actions
    
    def calculate_overall_risk_score(self, enriched_alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate overall security posture risk score
        """
        if not enriched_alerts:
            return {
                'overall_risk_score': 0,
                'risk_level': 'Low',
                'contributing_factors': []
            }
        
        # Calculate weighted average
        total_risk = sum(alert.get('risk_score', 0) for alert in enriched_alerts)
        avg_risk = total_risk / len(enriched_alerts)
        
        # Count critical alerts
        critical_count = sum(1 for alert in enriched_alerts 
                           if alert.get('rule', {}).get('level', 0) >= 12)
        high_count = sum(1 for alert in enriched_alerts 
                        if alert.get('rule', {}).get('level', 0) >= 10)
        
        # Adjust for volume
        if critical_count > 10:
            avg_risk = min(avg_risk * 1.5, 100)
        elif critical_count > 5:
            avg_risk = min(avg_risk * 1.3, 100)
        
        # Determine risk level
        if avg_risk >= 80 or critical_count > 10:
            risk_level = 'Critical'
        elif avg_risk >= 60 or critical_count > 5:
            risk_level = 'High'
        elif avg_risk >= 40:
            risk_level = 'Medium'
        else:
            risk_level = 'Low'
        
        # Identify contributing factors
        factors = []
        if critical_count > 0:
            factors.append(f"{critical_count} critical severity alerts")
        if high_count > 0:
            factors.append(f"{high_count} high severity alerts")
        
        attack_types = [alert.get('attack_type') for alert in enriched_alerts if alert.get('attack_type')]
        if attack_types:
            from collections import Counter
            top_attacks = Counter(attack_types).most_common(3)
            for attack, count in top_attacks:
                factors.append(f"{count} {attack.replace('_', ' ')} attempts")
        
        return {
            'overall_risk_score': int(avg_risk),
            'risk_level': risk_level,
            'contributing_factors': factors,
            'total_alerts': len(enriched_alerts),
            'critical_alerts': critical_count,
            'high_alerts': high_count
        }
