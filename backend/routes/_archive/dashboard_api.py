"""
Module 12: Dashboard API
Main dashboard endpoints - Updated to use UnifiedAlertService for consistent data
"""
from flask import Blueprint, jsonify, request
from services.unified_alert_service import unified_alert_service
from services.ingestion_service import IngestionService
from processors.log_normalizer import LogNormalizer
from processors.correlation_engine import CorrelationEngine
from processors.detection_engine import DetectionEngine
from processors.alert_enrichment import AlertEnrichment
from services.asset_service import AssetService
from collections import Counter
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')

# Initialize services once
ingestion = IngestionService()
normalizer = LogNormalizer()
detector = DetectionEngine()
correlator = CorrelationEngine()
asset_service = AssetService()
enrichment = AlertEnrichment()


@dashboard_bp.route('/overview', methods=['GET'])
def get_dashboard_overview():
    """Get enhanced SOC dashboard overview with direct Wazuh data"""
    # Skip caching for now to fix the import issue
    # TODO: Re-enable caching once import issues are resolved
    
    try:
        from core.wazuh_client import WazuhClient
        from database.models import AlertReadStatus
        
        client = WazuhClient()
        
        # Validate hours parameter
        try:
            hours = int(request.args.get('hours', 24))
            if hours < 1 or hours > 168:
                return jsonify({
                    "status": "error",
                    "message": "Hours must be between 1 and 168"
                }), 400
        except ValueError:
            return jsonify({
                "status": "error",
                "message": "Invalid hours parameter"
            }), 400
        
        # Build time range
        time_range = f"now-{hours}h"
        
        # Query 1: Get total alerts
        total_query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": time_range}}},
                        {"range": {"rule.level": {"gte": 7}}}
                    ]
                }
            },
            "size": 0,
            "track_total_hits": True
        }
        
        total_result = client.indexer_query("wazuh-alerts-*", total_query)
        total_alerts = total_result.get('hits', {}).get('total', {}).get('value', 0) if total_result else 0
        
        # Query 2: Get critical alerts (rule level >= 12)
        critical_query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": time_range}}},
                        {"range": {"rule.level": {"gte": 12}}}
                    ]
                }
            },
            "size": 0,
            "track_total_hits": True
        }
        
        critical_result = client.indexer_query("wazuh-alerts-*", critical_query)
        critical_alerts = critical_result.get('hits', {}).get('total', {}).get('value', 0) if critical_result else 0
        
        # Query 3: Get severity distribution
        severity_query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": time_range}}},
                        {"range": {"rule.level": {"gte": 7}}}
                    ]
                }
            },
            "size": 0,
            "aggs": {
                "severity_dist": {
                    "range": {
                        "field": "rule.level",
                        "ranges": [
                            {"from": 12, "to": 16, "key": "Critical"},
                            {"from": 7, "to": 12, "key": "High"},
                            {"from": 4, "to": 7, "key": "Medium"},
                            {"from": 0, "to": 4, "key": "Low"}
                        ]
                    }
                }
            }
        }
        
        severity_result = client.indexer_query("wazuh-alerts-*", severity_query)
        severity_distribution = {}
        if severity_result and 'aggregations' in severity_result:
            for bucket in severity_result['aggregations'].get('severity_dist', {}).get('buckets', []):
                severity_distribution[bucket['key']] = bucket['doc_count']
        
        # Query 4: Get top rules
        rules_query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": time_range}}},
                        {"range": {"rule.level": {"gte": 7}}}
                    ]
                }
            },
            "size": 0,
            "aggs": {
                "top_rules": {
                    "terms": {
                        "field": "rule.description.keyword",
                        "size": 10
                    }
                }
            }
        }
        
        rules_result = client.indexer_query("wazuh-alerts-*", rules_query)
        top_rules = []
        if rules_result and 'aggregations' in rules_result:
            for bucket in rules_result['aggregations'].get('top_rules', {}).get('buckets', []):
                top_rules.append({
                    "name": bucket['key'],
                    "count": bucket['doc_count']
                })
        
        # Query 5: Get top hosts
        hosts_query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": time_range}}},
                        {"range": {"rule.level": {"gte": 7}}}
                    ]
                }
            },
            "size": 0,
            "aggs": {
                "top_hosts": {
                    "terms": {
                        "field": "agent.name.keyword",
                        "size": 10
                    }
                }
            }
        }
        
        hosts_result = client.indexer_query("wazuh-alerts-*", hosts_query)
        top_hosts = []
        if hosts_result and 'aggregations' in hosts_result:
            for bucket in hosts_result['aggregations'].get('top_hosts', {}).get('buckets', []):
                top_hosts.append({
                    "name": bucket['key'],
                    "count": bucket['doc_count']
                })
        
        # Get active incidents from database
        try:
            from services.incident_manager import incident_manager
            active_incidents = incident_manager.get_active_incidents_count()
        except:
            active_incidents = 0
        
        # Get assigned alerts count
        try:
            assigned_count = AlertReadStatus.query.count()
        except:
            assigned_count = 0
        
        result = jsonify({
            "status": "success",
            "data": {
                "total_alerts": total_alerts,
                "critical_alerts": critical_alerts,
                "active_incidents": active_incidents,
                "assigned_alerts": assigned_count,
                "severity_distribution": severity_distribution,
                "top_alert_rules": top_rules,
                "top_affected_hosts": top_hosts,
                "timeframe_hours": hours,
                "last_updated": datetime.utcnow().isoformat()
            }
        }), 200
        
        # Cache the result (disabled for now)
        # CacheService.set(cache_key, result, timeout=180)
        
        return result
        
    except Exception as e:
        logger.error(f"Dashboard overview error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({
            "status": "error",
            "message": "Internal server error",
            "error": str(e)
        }), 500


@dashboard_bp.route('/threat-detection', methods=['GET'])
def get_threat_detection():
    """Get enhanced threat detection analysis using unified alert data"""
    try:
        # Validate hours parameter
        try:
            hours = int(request.args.get('hours', 24))
            if hours < 1 or hours > 168:
                return jsonify({
                    "status": "error",
                    "message": "Hours must be between 1 and 168"
                }), 400
        except ValueError:
            return jsonify({
                "status": "error",
                "message": "Invalid hours parameter"
            }), 400
        
        # Get alerts from unified service
        alerts = unified_alert_service.get_alerts_for_analytics(hours, limit=10000)
        
        # Enrich with intelligence
        enriched_alerts = enrichment.enrich_alerts_batch(alerts)
        
        # Detect attack campaigns
        attack_campaigns = _detect_attack_campaigns(enriched_alerts)
        
        # Traditional detections
        detections = detector.detect_threats(enriched_alerts)
        incidents = correlator.correlate_alerts(enriched_alerts)
        
        # Get attack sources
        attack_sources = _get_attack_sources(enriched_alerts)
        
        # Get targeted hosts
        targeted_hosts = _get_targeted_hosts(enriched_alerts)
        
        # Get Wazuh integration stats
        wazuh_stats = unified_alert_service.get_wazuh_integration_stats()
        
        return jsonify({
            "status": "success",
            "data": {
                "attack_campaigns": attack_campaigns,
                "detections": detections,
                "incidents": incidents,
                "attack_sources": attack_sources,
                "targeted_hosts": targeted_hosts,
                "detection_count": len(detections),
                "incident_count": len(incidents),
                "campaign_count": len(attack_campaigns),
                "wazuh_integration_status": wazuh_stats.get('integration_active', False)
            },
            "metadata": {
                "timeframe_hours": hours,
                "alerts_analyzed": len(enriched_alerts),
                "enrichment_enabled": True,
                "data_sources": ["webhook_processed", "direct_wazuh", "enrichment"]
            }
        }), 200
        
    except Exception:
        logger.exception("Threat detection error")
        return jsonify({
            "status": "error",
            "message": "Internal server error"
        }), 500


@dashboard_bp.route('/invalidate-cache', methods=['POST'])
def invalidate_dashboard_cache():
    """Invalidate dashboard cache when new alerts arrive via webhook"""
    try:
        # Get pattern from request (optional)
        pattern = request.json.get('pattern') if request.json else None
        
        # Invalidate unified alert service cache
        unified_alert_service.invalidate_cache(pattern)
        
        # Invalidate dashboard-specific cache
        from app import invalidate_cache_pattern
        if pattern:
            invalidate_cache_pattern(f"dashboard_{pattern}")
        else:
            invalidate_cache_pattern("dashboard_")
        
        return jsonify({
            "status": "success",
            "message": "Dashboard cache invalidated",
            "pattern": pattern or "all"
        }), 200
        
    except Exception:
        logger.exception("Cache invalidation error")
        return jsonify({
            "status": "error",
            "message": "Failed to invalidate cache"
        }), 500


def _calculate_severity_distribution(alerts):
    """Calculate severity distribution"""
    dist = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    for alert in alerts:
        severity = alert.get("severity", "low")
        dist[severity] = dist.get(severity, 0) + 1
    return dist


def _detect_attack_campaigns(enriched_alerts):
    """Detect and group attack campaigns from enriched alerts"""
    campaigns = {}
    
    for alert in enriched_alerts:
        attack_type = alert.get('attack_type')
        if not attack_type:
            continue
        
        if attack_type not in campaigns:
            campaigns[attack_type] = {
                'campaign_name': attack_type.replace('_', ' ').title(),
                'attack_type': attack_type,
                'alert_count': 0,
                'unique_sources': set(),
                'unique_targets': set(),
                'risk_scores': [],
                'first_seen': None,
                'last_seen': None,
                'mitre_techniques': set(),
                'mitre_tactics': set(),
                'recommended_actions': []
            }
        
        campaign = campaigns[attack_type]
        campaign['alert_count'] += 1
        
        # Track sources
        src_ip = alert.get('data', {}).get('srcip')
        if src_ip:
            campaign['unique_sources'].add(src_ip)
        
        # Track targets
        agent_name = alert.get('agent', {}).get('name')
        if agent_name:
            campaign['unique_targets'].add(agent_name)
        
        # Track risk
        risk_score = alert.get('risk_score', 0)
        campaign['risk_scores'].append(risk_score)
        
        # Track timestamps
        timestamp = alert.get('timestamp')
        if timestamp:
            if not campaign['first_seen'] or timestamp < campaign['first_seen']:
                campaign['first_seen'] = timestamp
            if not campaign['last_seen'] or timestamp > campaign['last_seen']:
                campaign['last_seen'] = timestamp
        
        # Track MITRE
        mitre = alert.get('rule', {}).get('mitre', {})
        if mitre:
            techniques = mitre.get('technique', [])
            tactics = mitre.get('tactic', [])
            if isinstance(techniques, list):
                campaign['mitre_techniques'].update(techniques)
            elif techniques:
                campaign['mitre_techniques'].add(techniques)
            if isinstance(tactics, list):
                campaign['mitre_tactics'].update(tactics)
            elif tactics:
                campaign['mitre_tactics'].add(tactics)
        
        # Collect recommended actions
        actions = alert.get('recommended_actions', [])
        campaign['recommended_actions'].extend(actions)
    
    # Convert to list and calculate metrics
    campaign_list = []
    for attack_type, data in campaigns.items():
        avg_risk = sum(data['risk_scores']) / len(data['risk_scores']) if data['risk_scores'] else 0
        
        # Determine severity
        if avg_risk >= 80 or data['alert_count'] > 100:
            severity = 'critical'
        elif avg_risk >= 60 or data['alert_count'] > 50:
            severity = 'high'
        elif avg_risk >= 40 or data['alert_count'] > 20:
            severity = 'medium'
        else:
            severity = 'low'
        
        # Get unique recommended actions
        unique_actions = list(set(data['recommended_actions']))[:5]
        
        campaign_list.append({
            'campaign_name': data['campaign_name'],
            'attack_type': attack_type,
            'severity': severity,
            'alert_count': data['alert_count'],
            'unique_sources': len(data['unique_sources']),
            'unique_targets': len(data['unique_targets']),
            'source_ips': list(data['unique_sources'])[:10],
            'target_hosts': list(data['unique_targets'])[:10],
            'avg_risk_score': int(avg_risk),
            'first_seen': data['first_seen'],
            'last_seen': data['last_seen'],
            'mitre_techniques': list(data['mitre_techniques']),
            'mitre_tactics': list(data['mitre_tactics']),
            'recommended_actions': unique_actions,
            'description': _generate_campaign_description(attack_type, data)
        })
    
    # Sort by risk score
    campaign_list.sort(key=lambda x: x['avg_risk_score'], reverse=True)
    return campaign_list


def _generate_campaign_description(attack_type, data):
    """Generate human-readable campaign description"""
    count = data['alert_count']
    sources = len(data['unique_sources'])
    targets = len(data['unique_targets'])
    
    descriptions = {
        'ssh_brute_force': f"SSH brute force campaign with {count} attempts from {sources} source(s) targeting {targets} host(s)",
        'web_attack': f"Web application attack with {count} malicious requests from {sources} source(s) targeting {targets} server(s)",
        'windows_auth_failure': f"Windows authentication failures: {count} failed login attempts on {targets} system(s)",
        'privilege_escalation': f"Privilege escalation attempts detected: {count} events on {targets} host(s)",
        'malware_detection': f"Malware activity detected: {count} alerts across {targets} system(s)",
        'file_integrity': f"File integrity violations: {count} unauthorized changes on {targets} host(s)",
        'vulnerability_exploit': f"Vulnerability exploitation attempts: {count} CVE-related alerts on {targets} system(s)"
    }
    
    return descriptions.get(attack_type, f"{count} security events detected")


def _get_attack_sources(enriched_alerts):
    """Get top attacking source IPs with intelligence"""
    sources = {}
    
    for alert in enriched_alerts:
        src_ip = alert.get('data', {}).get('srcip')
        if not src_ip:
            continue
        
        if src_ip not in sources:
            sources[src_ip] = {
                'ip': src_ip,
                'alert_count': 0,
                'attack_types': set(),
                'risk_scores': [],
                'is_known_scanner': alert.get('threat_intel', {}).get('is_known_scanner', False),
                'reputation_score': alert.get('threat_intel', {}).get('reputation_score', 50),
                'targeted_hosts': set()
            }
        
        source = sources[src_ip]
        source['alert_count'] += 1
        
        attack_type = alert.get('attack_type')
        if attack_type:
            source['attack_types'].add(attack_type)
        
        risk_score = alert.get('risk_score', 0)
        source['risk_scores'].append(risk_score)
        
        agent_name = alert.get('agent', {}).get('name')
        if agent_name:
            source['targeted_hosts'].add(agent_name)
    
    # Convert to list
    source_list = []
    for ip, data in sources.items():
        avg_risk = sum(data['risk_scores']) / len(data['risk_scores']) if data['risk_scores'] else 0
        
        source_list.append({
            'ip': ip,
            'alert_count': data['alert_count'],
            'attack_types': list(data['attack_types']),
            'avg_risk_score': int(avg_risk),
            'is_known_scanner': data['is_known_scanner'],
            'reputation_score': data['reputation_score'],
            'targeted_hosts': list(data['targeted_hosts'])[:5],
            'threat_level': 'high' if avg_risk >= 70 else 'medium' if avg_risk >= 40 else 'low'
        })
    
    # Sort by alert count
    source_list.sort(key=lambda x: x['alert_count'], reverse=True)
    return source_list[:20]


def _get_targeted_hosts(enriched_alerts):
    """Get most targeted hosts with risk assessment"""
    hosts = {}
    
    for alert in enriched_alerts:
        agent_name = alert.get('agent', {}).get('name')
        if not agent_name:
            continue
        
        if agent_name not in hosts:
            hosts[agent_name] = {
                'host': agent_name,
                'alert_count': 0,
                'attack_types': set(),
                'risk_scores': [],
                'criticality': alert.get('asset_criticality', 'medium'),
                'attacking_ips': set()
            }
        
        host = hosts[agent_name]
        host['alert_count'] += 1
        
        attack_type = alert.get('attack_type')
        if attack_type:
            host['attack_types'].add(attack_type)
        
        risk_score = alert.get('risk_score', 0)
        host['risk_scores'].append(risk_score)
        
        src_ip = alert.get('data', {}).get('srcip')
        if src_ip:
            host['attacking_ips'].add(src_ip)
    
    # Convert to list
    host_list = []
    for hostname, data in hosts.items():
        avg_risk = sum(data['risk_scores']) / len(data['risk_scores']) if data['risk_scores'] else 0
        
        host_list.append({
            'host': hostname,
            'alert_count': data['alert_count'],
            'attack_types': list(data['attack_types']),
            'avg_risk_score': int(avg_risk),
            'criticality': data['criticality'],
            'unique_attackers': len(data['attacking_ips']),
            'threat_level': 'critical' if avg_risk >= 80 else 'high' if avg_risk >= 60 else 'medium'
        })
    
    # Sort by risk score
    host_list.sort(key=lambda x: x['avg_risk_score'], reverse=True)
    return host_list[:20]
