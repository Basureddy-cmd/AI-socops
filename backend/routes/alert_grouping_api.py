"""
Alert Grouping API
Provides endpoints for grouping and analyzing related alerts
"""
from flask import Blueprint, jsonify, request
from services.alert_grouping_service import alert_grouping_service
from services.unified_alert_service import unified_alert_service
import logging
from utils.api_response import ok, fail

logger = logging.getLogger(__name__)

alert_grouping_bp = Blueprint('alert_grouping', __name__, url_prefix='/api/alert-grouping')

@alert_grouping_bp.route('/group', methods=['POST'])
def group_alerts():
    """Group alerts based on similarity patterns"""
    try:
        data = request.get_json()
        time_range = data.get('timeRange', '24h')
        filters = data.get('filters', {})
        include_ungrouped = data.get('includeUngrouped', True)
        
        # Convert time range to hours
        from services.unified_alert_service import TIME_RANGE_HOURS
        hours = TIME_RANGE_HOURS.get(time_range, 24)
        
        # Fetch alerts
        alerts_result = unified_alert_service.get_alerts_for_triage(
            page=1,
            page_size=1000,  # Get more alerts for better grouping
            hours=hours,
            filters=filters,
            include_suppressed=False,
            group=False,
            noise=True,
            aggressive=True
        )
        
        alerts = alerts_result.get('alerts', [])
        
        if not alerts:
            return ok(
                data={
                    'groups': [],
                    'ungrouped': [],
                    'stats': {
                        'total_alerts': 0,
                        'groups_found': 0,
                        'grouped_alerts': 0,
                        'ungrouped_alerts': 0,
                        'grouping_efficiency': 0
                    }
                },
                message='No alerts found for grouping'
            )
        
        # Group alerts
        grouping_result = alert_grouping_service.group_alerts(alerts)
        
        # Identify campaigns
        campaigns = alert_grouping_service.get_campaign_indicators(grouping_result['groups'])
        
        # Add campaign information to groups
        for group in grouping_result['groups']:
            campaign = next((c for c in campaigns if c['group_id'] == group['group_id']), None)
            group['campaign'] = campaign
        
        # Prepare response
        ungrouped_alerts = grouping_result['ungrouped'] if include_ungrouped else []
        if len(ungrouped_alerts) > 100:
            ungrouped_alerts = ungrouped_alerts[:100]

        response_data = {
            'groups': grouping_result['groups'],
            'ungrouped': ungrouped_alerts,
            'stats': grouping_result['stats'],
            'campaigns': campaigns,
            'time_range': time_range,
            'filters': filters,
            'generated_at': alerts_result.get('generated_at')
        }
        
        return ok(
            data=response_data,
            message=f"Grouped {grouping_result['stats']['total_alerts']} alerts into {grouping_result['stats']['groups_found']} groups"
        )
        
    except Exception as e:
        logger.error(f"Error grouping alerts: {e}")
        return fail(str(e), status_code=500)

@alert_grouping_bp.route('/patterns', methods=['GET'])
def get_grouping_patterns():
    """Get available grouping patterns and their descriptions"""
    try:
        patterns = {}
        for pattern, config in alert_grouping_service.grouping_rules.items():
            patterns[pattern] = {
                'weight': config['weight'],
                'description': config['description']
            }
        
        return ok(
            data={
                'patterns': patterns,
                'similarity_threshold': alert_grouping_service.similarity_threshold,
                'time_window_minutes': alert_grouping_service.time_window_minutes
            },
            message='Grouping patterns retrieved successfully'
        )
        
    except Exception as e:
        logger.error(f"Error getting grouping patterns: {e}")
        return fail(str(e), status_code=500)

@alert_grouping_bp.route('/campaigns', methods=['POST'])
def identify_campaigns():
    """Identify potential attack campaigns from alert groups"""
    try:
        data = request.get_json()
        time_range = data.get('timeRange', '24h')
        filters = data.get('filters', {})
        min_likelihood = data.get('minLikelihood', 0.6)
        
        # Get grouped alerts
        grouping_result = group_alerts().get_json()
        if not grouping_result.get('success'):
            return grouping_result
        
        groups = grouping_result.get('data', {}).get('groups', [])
        
        # Identify campaigns
        campaigns = alert_grouping_service.get_campaign_indicators(groups)
        
        # Filter by likelihood
        filtered_campaigns = [
            campaign for campaign in campaigns 
            if campaign['campaign_likelihood'] >= min_likelihood
        ]
        
        # Sort by likelihood
        filtered_campaigns.sort(key=lambda x: x['campaign_likelihood'], reverse=True)
        
        return ok(
            data={
                'campaigns': filtered_campaigns,
                'total_campaigns': len(filtered_campaigns),
                'min_likelihood': min_likelihood,
                'time_range': time_range
            },
            message=f"Identified {len(filtered_campaigns)} potential campaigns"
        )
        
    except Exception as e:
        logger.error(f"Error identifying campaigns: {e}")
        return fail(str(e), status_code=500)

@alert_grouping_bp.route('/group/<group_id>', methods=['GET'])
def get_group_details(group_id: str):
    """Get detailed information about a specific alert group"""
    try:
        # First, get grouped alerts to find the specific group
        grouping_result = group_alerts().get_json()
        if not grouping_result.get('success'):
            return grouping_result
        
        groups = grouping_result.get('data', {}).get('groups', [])
        target_group = next((g for g in groups if g['group_id'] == group_id), None)
        
        if not target_group:
            return fail(f"Group {group_id} not found", status_code=404)
        
        # Add additional analysis
        target_group['analysis'] = {
            'attack_timeline': _create_attack_timeline(target_group['alerts']),
            'severity_distribution': _get_severity_distribution(target_group['alerts']),
            'temporal_pattern': _analyze_temporal_pattern(target_group['alerts']),
            'recommended_actions': _get_group_recommendations(target_group)
        }
        
        return ok(
            data=target_group,
            message=f"Group {group_id} details retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error getting group details: {e}")
        return fail(str(e), status_code=500)

def _create_attack_timeline(alerts):
    """Create a timeline of attack events"""
    timeline = []
    for alert in sorted(alerts, key=lambda x: x.get('timestamp', '')):
        timeline.append({
            'timestamp': alert.get('timestamp'),
            'event': f"{alert.get('rule_name', 'Unknown')} on {alert.get('target_host', 'Unknown')}",
            'severity': alert.get('severity', 'Unknown'),
            'source': alert.get('source_ip', 'Unknown')
        })
    return timeline

def _get_severity_distribution(alerts):
    """Get distribution of severities in the group"""
    distribution = {}
    for alert in alerts:
        severity = alert.get('severity', 'Unknown')
        distribution[severity] = distribution.get(severity, 0) + 1
    return distribution

def _analyze_temporal_pattern(alerts):
    """Analyze temporal patterns in the group"""
    if len(alerts) < 2:
        return {'pattern': 'insufficient_data', 'description': 'Not enough alerts for analysis'}
    
    try:
        timestamps = []
        for alert in alerts:
            ts = alert.get('timestamp')
            if ts:
                timestamps.append(datetime.fromisoformat(ts.replace('Z', '+00:00')))
        
        if len(timestamps) < 2:
            return {'pattern': 'insufficient_data', 'description': 'Not enough valid timestamps'}
        
        timestamps.sort()
        intervals = []
        for i in range(1, len(timestamps)):
            interval = (timestamps[i] - timestamps[i-1]).total_seconds()
            intervals.append(interval)
        
        avg_interval = sum(intervals) / len(intervals)
        
        if avg_interval < 60:
            return {'pattern': 'burst', 'description': 'Rapid burst of alerts'}
        elif avg_interval < 300:
            return {'pattern': 'steady', 'description': 'Steady pace of alerts'}
        else:
            return {'pattern': 'spaced', 'description': 'Spaced out alerts'}
            
    except Exception as e:
        logger.error(f"Error analyzing temporal pattern: {e}")
        return {'pattern': 'error', 'description': 'Analysis failed'}

def _get_group_recommendations(group):
    """Get recommendations for handling the alert group"""
    recommendations = []
    
    if group['highest_severity'] in ['Critical', 'High']:
        recommendations.append('Prioritize immediate investigation and containment')
    
    if len(group['sources']) > 1:
        recommendations.append('Investigate potential coordinated attack from multiple sources')
    
    if len(group['targets']) > 1:
        recommendations.append('Check for lateral movement across multiple targets')
    
    if group['campaign'] and group['campaign']['campaign_likelihood'] > 0.8:
        recommendations.extend(group['campaign']['recommended_actions'])
    
    if group['mitre_techniques']:
        recommendations.append(f'Review MITRE ATT&CK technique: {group["mitre_techniques"][0]}')
    
    if not recommendations:
        recommendations.append('Monitor for additional related activity')
    
    return recommendations
