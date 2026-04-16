"""
Security Posture API - Fetch and show Wazuh security posture data
"""
from flask import Blueprint, jsonify, request
from core.wazuh_client import WazuhClient
from services.asset_service import AssetService
import logging

logger = logging.getLogger(__name__)

security_bp = Blueprint('security', __name__, url_prefix='/api/security')


@security_bp.route('/posture', methods=['GET'])
def get_security_posture():
    """
    Get security posture from Wazuh
    Just fetch and show Wazuh's native security posture data
    """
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
        
        client = WazuhClient()
        asset_service = AssetService()
        
        # Build time range
        time_range = f"now-{hours}h"
        
        # Query 1: Get total alerts
        total_query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": time_range}}}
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
        
        # Query 3: Get high alerts (rule level 7-12)
        high_query = {
            "query": {
                "bool": {
                    "must": [
                        {"range": {"timestamp": {"gte": time_range}}},
                        {"range": {"rule.level": {"gte": 7, "lt": 12}}}
                    ]
                }
            },
            "size": 0,
            "track_total_hits": True
        }
        
        high_result = client.indexer_query("wazuh-alerts-*", high_query)
        high_alerts = high_result.get('hits', {}).get('total', {}).get('value', 0) if high_result else 0
        
        # Get asset info
        asset_inventory = asset_service.get_asset_inventory()
        
        # Calculate simple security score based on Wazuh data
        # Score = 100 - (critical_alerts * 10 + high_alerts * 2) / total_agents
        active_agents = asset_inventory.get("agent_status", {}).get("active", 1)
        alert_impact = (critical_alerts * 10 + high_alerts * 2) / max(active_agents, 1)
        security_score = max(0, 100 - int(alert_impact))
        
        return jsonify({
            "status": "success",
            "data": {
                "security_score": security_score,
                "summary": {
                    "total_alerts": total_alerts,
                    "critical_alerts": critical_alerts,
                    "high_alerts": high_alerts,
                    "active_agents": active_agents,
                    "total_agents": asset_inventory.get("agent_status", {}).get("total", 0)
                },
                "timeframe_hours": hours
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Security posture error: {str(e)}")
        return jsonify({
            "status": "error",
            "message": "Internal server error"
        }), 500

