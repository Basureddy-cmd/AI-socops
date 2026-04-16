"""
Unified API - Alert Triage endpoints only
"""
from flask import Blueprint, jsonify, request
from services.unified_alert_service import unified_alert_service
import logging
from utils.api_response import ok, fail

logger = logging.getLogger(__name__)

unified_bp = Blueprint('unified', __name__, url_prefix='/api/unified')


@unified_bp.route('/alerts/triage', methods=['GET'])
def get_triage_alerts():
    """Fetch alerts from Wazuh for analyst triage."""
    try:
        page = max(1, int(request.args.get('page', 1)))
        page_size = min(200, max(1, int(request.args.get('page_size', 50))))

        # Support timeRange string (e.g. "24h", "7d") or hours int
        time_range = request.args.get('timeRange', '24h')
        from services.unified_alert_service import TIME_RANGE_HOURS
        hours = TIME_RANGE_HOURS.get(time_range, int(request.args.get('hours', 24)))

        include_suppressed = str(request.args.get('include_suppressed', '') or '').strip().lower() in ('1', 'true', 'yes')
        group = str(request.args.get('group', '') or '').strip().lower() in ('1', 'true', 'yes', 'signature')
        noise = str(request.args.get('noise', '') or '').strip().lower() not in ('0', 'false', 'no', 'off')
        aggressive = str(request.args.get('aggressive', '') or '').strip().lower() not in ('0', 'false', 'no', 'off')

        filters = {
            'status': (request.args.get('status') or '').strip(),
            'severity': (request.args.get('severity') or '').strip(),
            'assigned_to': (request.args.get('assigned_to') or '').strip(),
            'search': (request.args.get('search') or '').strip(),
            'iocSearch': (request.args.get('iocSearch') or '').strip(),
            'sourceIp': (request.args.get('sourceIp') or '').strip(),
            'destIp': (request.args.get('destIp') or '').strip(),
            'ruleId': (request.args.get('ruleId') or '').strip(),
            'mitreId': (request.args.get('mitreId') or '').strip(),
            'autoContained': (request.args.get('autoContained') or '').strip(),
        }

        result = unified_alert_service.get_alerts_for_triage(
            page,
            page_size,
            hours,
            filters=filters,
            include_suppressed=include_suppressed,
            group=group,
            noise=noise,
            aggressive=aggressive,
        )
        return ok(data=result, status='success')

    except Exception as e:
        logger.error(f"Triage alerts error: {e}")
        return fail(str(e), status='error', status_code=500)


@unified_bp.route('/metrics', methods=['GET'])
def get_metrics():
    """
    Alert metrics: severity distribution, top rules, noise %, etc.
    Query params: hours (default 24)
    """
    try:
        hours = min(168, max(1, int(request.args.get('hours', 24))))
        metrics = unified_alert_service.get_alert_metrics(hours)
        return ok(data=metrics, status='success')

    except Exception as e:
        logger.error(f"Metrics error: {e}")
        return fail(str(e), status='error', status_code=500)


@unified_bp.route('/cache/invalidate', methods=['POST'])
def invalidate_cache():
    pattern = request.json.get('pattern') if request.json else None
    unified_alert_service.invalidate_cache(pattern)
    return ok(status='success')
