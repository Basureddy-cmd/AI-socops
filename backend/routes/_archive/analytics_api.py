"""
Analytics API Routes
Provides analytics endpoints for triage metrics and analyst workload
"""
from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

analytics_bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')

@analytics_bp.route('/triage-metrics', methods=['GET'])
def get_triage_metrics():
    """Get triage performance metrics"""
    try:
        time_range = request.args.get('timeRange', '24h')
        
        # Generate mock metrics based on time range
        metrics = generate_triage_metrics(time_range)
        
        return jsonify({
            'success': True,
            'metrics': metrics,
            'time_range': time_range,
            'generated_at': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching triage metrics: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@analytics_bp.route('/analyst-workload', methods=['GET'])
def get_analyst_workload():
    """Get analyst workload metrics"""
    try:
        time_range = request.args.get('timeRange', '24h')
        
        # Generate mock workload data
        workload = generate_analyst_workload(time_range)
        
        return jsonify({
            'success': True,
            'workload': workload,
            'time_range': time_range,
            'generated_at': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching analyst workload: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def generate_triage_metrics(time_range):
    """Generate mock triage metrics"""
    base_metrics = {
        'mttr': {
            'current': 12.3,
            'previous': 15.7,
            'trend': 'down',
            'unit': ' min'
        },
        'falsePositiveRate': {
            'current': 4.2,
            'previous': 6.1,
            'trend': 'down',
            'unit': '%'
        },
        'escalationRate': {
            'current': 8.5,
            'previous': 7.2,
            'trend': 'up',
            'unit': '%'
        },
        'slaCompliance': {
            'current': 94.2,
            'previous': 91.8,
            'trend': 'up',
            'unit': '%'
        },
        'alertVolume': {
            'total': 1247,
            'processed': 1089,
            'pending': 158,
            'trend': 'up'
        },
        'analystPerformance': {
            'totalAnalysts': 8,
            'activeAnalysts': 6,
            'avgAlertsPerAnalyst': 15.6,
            'topPerformer': 'Sarah Chen'
        },
        'severityDistribution': {
            'critical': 23,
            'high': 156,
            'medium': 487,
            'low': 581
        },
        'responseTimeDistribution': {
            'under5min': 45,
            'under15min': 32,
            'under30min': 18,
            'over30min': 5
        }
    }
    
    # Adjust metrics based on time range
    if time_range == '1h':
        base_metrics['alertVolume']['total'] = 52
        base_metrics['alertVolume']['processed'] = 45
        base_metrics['alertVolume']['pending'] = 7
    elif time_range == '7d':
        base_metrics['alertVolume']['total'] = 8734
        base_metrics['alertVolume']['processed'] = 7623
        base_metrics['alertVolume']['pending'] = 1111
    elif time_range == '30d':
        base_metrics['alertVolume']['total'] = 37456
        base_metrics['alertVolume']['processed'] = 32789
        base_metrics['alertVolume']['pending'] = 4667
    
    return base_metrics

def generate_analyst_workload(time_range):
    """Generate mock analyst workload data"""
    analysts = [
        {
            'name': 'Sarah Chen',
            'id': 'analyst1',
            'alerts_assigned': 23,
            'alerts_resolved': 19,
            'avg_response_time': 8.5,
            'status': 'active',
            'shift': 'day',
            'specialization': 'malware'
        },
        {
            'name': 'Mike Rodriguez',
            'id': 'analyst2', 
            'alerts_assigned': 18,
            'alerts_resolved': 16,
            'avg_response_time': 12.3,
            'status': 'active',
            'shift': 'day',
            'specialization': 'network'
        },
        {
            'name': 'Emily Johnson',
            'id': 'analyst3',
            'alerts_assigned': 21,
            'alerts_resolved': 18,
            'avg_response_time': 9.7,
            'status': 'active',
            'shift': 'evening',
            'specialization': 'endpoint'
        },
        {
            'name': 'David Kim',
            'id': 'analyst4',
            'alerts_assigned': 15,
            'alerts_resolved': 13,
            'avg_response_time': 14.2,
            'status': 'break',
            'shift': 'night',
            'specialization': 'forensics'
        },
        {
            'name': 'Lisa Wang',
            'id': 'analyst5',
            'alerts_assigned': 19,
            'alerts_resolved': 17,
            'avg_response_time': 10.8,
            'status': 'active',
            'shift': 'day',
            'specialization': 'threat_intel'
        },
        {
            'name': 'James Wilson',
            'id': 'analyst6',
            'alerts_assigned': 12,
            'alerts_resolved': 11,
            'avg_response_time': 16.5,
            'status': 'offline',
            'shift': 'night',
            'specialization': 'compliance'
        }
    ]
    
    # Adjust workload based on time range
    if time_range == '1h':
        for analyst in analysts:
            analyst['alerts_assigned'] = max(1, analyst['alerts_assigned'] // 24)
            analyst['alerts_resolved'] = max(0, analyst['alerts_resolved'] // 24)
    elif time_range == '7d':
        for analyst in analysts:
            analyst['alerts_assigned'] *= 7
            analyst['alerts_resolved'] *= 7
    elif time_range == '30d':
        for analyst in analysts:
            analyst['alerts_assigned'] *= 30
            analyst['alerts_resolved'] *= 30
    
    return {
        'analysts': analysts,
        'summary': {
            'total_analysts': len(analysts),
            'active_analysts': len([a for a in analysts if a['status'] == 'active']),
            'total_alerts_assigned': sum(a['alerts_assigned'] for a in analysts),
            'total_alerts_resolved': sum(a['alerts_resolved'] for a in analysts),
            'avg_response_time': sum(a['avg_response_time'] for a in analysts) / len(analysts),
            'efficiency_rate': (sum(a['alerts_resolved'] for a in analysts) / sum(a['alerts_assigned'] for a in analysts)) * 100
        }
    }