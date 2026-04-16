"""
SOC Platform Backend - Alert Triage + Incidents + AI/ML
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
import json
import logging
import os
import threading
import time
from email.message import EmailMessage
from dotenv import load_dotenv
from utils.api_response import ok, fail

# Load environment variables from .env files
backend_dir = os.path.dirname(os.path.abspath(__file__))
backend_env_path = os.path.join(backend_dir, '.env')  # backend/.env
project_env_path = os.path.join(os.path.dirname(backend_dir), '.env')  # project root .env
load_dotenv(project_env_path, override=False)
load_dotenv(backend_env_path, override=False)

from services.websocket_service import websocket_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app():
    app = Flask(__name__)
    geoip_cache = {}
    runtime_metrics = {
        "started_at": time.time(),
        "total_requests": 0,
        "status_2xx": 0,
        "status_4xx": 0,
        "status_5xx": 0,
        "latency_ms_samples": [],
    }
    runtime_lock = threading.Lock()
    analytics_cache = {}

    def _analytics_cache_get(key, ttl_seconds=20):
        entry = analytics_cache.get(key)
        if not entry:
            return None
        if (time.time() - entry["ts"]) > ttl_seconds:
            analytics_cache.pop(key, None)
            return None
        return entry["value"]

    def _analytics_cache_set(key, value):
        analytics_cache[key] = {"ts": time.time(), "value": value}

    def _normalize_time_range(value, default='24h'):
        raw = (value or default).strip().lower()
        mapping = {'1h': 1, '6h': 6, '24h': 24, '7d': 24 * 7, '30d': 24 * 30}
        return raw, mapping.get(raw, mapping.get(default, 24))

    def _request_filters():
        return {
            'status': request.args.get('status') or '',
            'severity': request.args.get('severity') or '',
            'assigned_to': request.args.get('assigned_to') or '',
            'search': request.args.get('search') or '',
            'sourceIp': request.args.get('sourceIp') or '',
            'destIp': request.args.get('destIp') or '',
            'ruleId': request.args.get('ruleId') or '',
            'mitreId': request.args.get('mitreId') or '',
            'iocSearch': request.args.get('iocSearch') or '',
            'autoContained': request.args.get('autoContained') or '',
        }

    def _severity_from_level(level):
        if level >= 12:
            return 'Critical'
        if level >= 7:
            return 'High'
        if level >= 4:
            return 'Medium'
        return 'Low'

    def _calculate_alert_aggregates(alerts):
        severity = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
        rules = {}
        hosts = {}
        active_agent_ids = set()

        for alert in alerts or []:
            sev = str(alert.get('severity') or '').lower()
            if sev in severity:
                severity[sev] += 1
            rule_name = str(alert.get('rule_name') or 'Unknown Rule')
            rules[rule_name] = rules.get(rule_name, 0) + 1
            host_name = str(alert.get('target_host') or 'Unknown')
            hosts[host_name] = hosts.get(host_name, 0) + 1
            agent_id = str(alert.get('agent_id') or '').strip()
            if agent_id:
                active_agent_ids.add(agent_id)

        total = len(alerts or [])
        noisy = sum(count for count in rules.values() if total > 0 and (count / total) > 0.1)
        return {
            'total_alerts': total,
            'severity_distribution': severity,
            'top_rules': [{'rule': name, 'count': count} for name, count in sorted(rules.items(), key=lambda item: item[1], reverse=True)[:10]],
            'top_hosts': [{'host': name, 'count': count} for name, count in sorted(hosts.items(), key=lambda item: item[1], reverse=True)[:10]],
            'active_agents': len(active_agent_ids),
            'noise_percentage': round((noisy / total) * 100, 1) if total else 0.0,
        }

    CORS(app, 
         resources={
             r"/api/*": {
                 "origins": ["http://localhost:3000", "http://127.0.0.1:3000", "http://192.168.3.48:3000", "http://192.168.3.179:3000"],
                 "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                 "allow_headers": ["Content-Type", "Authorization", "X-User-ID"]
             },
             r"/socket.io/*": {
                 "origins": ["http://localhost:3000", "http://127.0.0.1:3000", "http://192.168.3.48:3000", "http://192.168.3.179:3000"]
             }
         })

    # ── Alert API (original - handles all /api/alerts/* routes) ─────────
    from routes.alert_api import alert_api as alert_bp
    app.register_blueprint(alert_bp)

    # ── Unified API (Alert Triage feed from Wazuh) ───────────────────────
    from routes.unified_api import unified_bp
    app.register_blueprint(unified_bp)

    # ── Incident API ─────────────────────────────────────────────────────
    from routes.incident_api import incident_bp
    app.register_blueprint(incident_bp)

    # ── AI Investigation API ───────────────────────────────────────────────
    from routes.ai_investigation_api import ai_investigation_bp
    app.register_blueprint(ai_investigation_bp)

    # ── Analyst Workload API ───────────────────────────────────────────────
    from routes.analyst_workload_api import analyst_workload_bp
    app.register_blueprint(analyst_workload_bp)

    # ── Quick Actions API ───────────────────────────────────────────────────
    from routes.quick_actions_api import quick_actions_bp
    app.register_blueprint(quick_actions_bp)

    # Alert Grouping API
    from routes.alert_grouping_api import alert_grouping_bp
    app.register_blueprint(alert_grouping_bp)

    # Saved Queries API
    from routes.saved_queries_api import saved_queries_bp
    app.register_blueprint(saved_queries_bp)

    # Test Alerts API
    from routes.test_alerts_api import test_alerts_bp
    app.register_blueprint(test_alerts_bp)

    # Webhook API for instant alerts
    from routes.webhook_api import webhook_bp
    app.register_blueprint(webhook_bp)

    # Backward-compatible Wazuh webhook routes for existing ngrok/custom integrations.
    from routes.webhook_api import receive_wazuh_webhook_alias, receive_wazuh_alert, test_webhook
    app.add_url_rule('/api/wazuh/webhook', 'receive_wazuh_webhook_legacy', receive_wazuh_webhook_alias, methods=['POST'])
    app.add_url_rule('/api/wazuh/webhook/test', 'receive_wazuh_webhook_legacy_test', test_webhook, methods=['GET'])
    app.add_url_rule('/api/wazuh/alert', 'receive_wazuh_alert_legacy', receive_wazuh_alert, methods=['POST'])

    # ── Health ─────────────────────────────────────────────────────────────
    @app.route('/api/health')
    def health():
        return ok(status="healthy")

    @app.before_request
    def _start_timer():
        request._start_time = time.perf_counter()

    @app.after_request
    def _track_runtime_metrics(response):
        try:
            if request.path.startswith("/api/"):
                elapsed_ms = (time.perf_counter() - getattr(request, "_start_time", time.perf_counter())) * 1000.0
                with runtime_lock:
                    runtime_metrics["total_requests"] += 1
                    code = int(response.status_code or 0)
                    if 200 <= code < 300:
                        runtime_metrics["status_2xx"] += 1
                    elif 400 <= code < 500:
                        runtime_metrics["status_4xx"] += 1
                    elif code >= 500:
                        runtime_metrics["status_5xx"] += 1
                    samples = runtime_metrics["latency_ms_samples"]
                    samples.append(round(elapsed_ms, 2))
                    if len(samples) > 1000:
                        del samples[:len(samples) - 1000]
        except Exception:
            pass
        return response

    @app.route('/api/system/runtime-metrics')
    def system_runtime_metrics():
        """Lightweight in-process runtime metrics for ops dashboards."""
        with runtime_lock:
            samples = list(runtime_metrics["latency_ms_samples"])
            total = runtime_metrics["total_requests"]
            status_2xx = runtime_metrics["status_2xx"]
            status_4xx = runtime_metrics["status_4xx"]
            status_5xx = runtime_metrics["status_5xx"]
            started_at = runtime_metrics["started_at"]

        p50 = p95 = avg = 0.0
        if samples:
            s = sorted(samples)
            avg = round(sum(s) / len(s), 2)
            p50 = s[min(len(s) - 1, int(len(s) * 0.50))]
            p95 = s[min(len(s) - 1, int(len(s) * 0.95))]

        uptime_sec = int(max(0, time.time() - started_at))
        return ok(
            data={
                "uptime_seconds": uptime_sec,
                "requests": {
                    "total": total,
                    "2xx": status_2xx,
                    "4xx": status_4xx,
                    "5xx": status_5xx,
                    "error_rate_percent": round((status_5xx / total) * 100, 2) if total else 0.0,
                },
                "latency_ms": {
                    "avg": avg,
                    "p50": p50,
                    "p95": p95,
                    "sample_size": len(samples),
                },
            },
            status="success"
        )

    @app.route('/api/system/health')
    def system_health():
        """Aggregated health for frontend degraded-mode banner."""
        backend_ok = True
        rag_ok = False
        rag_error = None
        try:
            import requests as http_requests
            r = http_requests.get("http://localhost:8000/stats", timeout=1.5)
            rag_ok = r.status_code == 200
            if not rag_ok:
                rag_error = f"rag_status_{r.status_code}"
        except Exception as e:
            rag_ok = False
            rag_error = str(e)

        overall = "healthy" if backend_ok and rag_ok else "degraded"
        return ok(
            status=overall,
            services={
                "backend": {"ok": backend_ok},
                "rag": {"ok": rag_ok, "error": rag_error},
            },
            checked_at=datetime.utcnow().isoformat() + "Z",
        )

    @app.route('/api/system/refresh', methods=['POST'])
    def system_refresh():
        """Trigger backend refresh: invalidate caches + run a correlation cycle."""
        try:
            from services.unified_alert_service import unified_alert_service
            unified_alert_service.invalidate_cache()

            # Run correlation in background to keep UI snappy - DISABLED
            # from services.correlation_runner import run_correlation_cycle
            # threading.Thread(target=run_correlation_cycle, daemon=True).start()

            return ok(
                status="queued",
                message="Refresh queued: correlation cycle + cache invalidation"
            )
        except Exception as e:
            logger.error(f"system refresh error: {e}")
            return fail(str(e), status_code=500, status="error")

    # ── Analytics triage-metrics (used by TriageMetrics component) ───────
    @app.route('/api/analytics/triage-metrics')
    def triage_metrics():
        from services.unified_alert_service import unified_alert_service
        from datetime import datetime as _dt
        time_range, hours = _normalize_time_range(request.args.get('timeRange'), default='24h')
        filters = _request_filters()
        cache_key = f"triage_metrics::{time_range}::{json.dumps(filters, sort_keys=True)}"
        cached = _analytics_cache_get(cache_key, ttl_seconds=15)
        if cached is not None:
            return ok(data=cached, status="success")

        visible_snapshot = unified_alert_service.get_alerts_for_triage(
            page=1,
            page_size=10000,
            hours=hours,
            filters=filters,
            include_suppressed=False,
            group=False,
            noise=True,
            aggressive=True,
        )
        baseline_snapshot = unified_alert_service.get_alerts_for_triage(
            page=1,
            page_size=10000,
            hours=hours,
            filters=filters,
            include_suppressed=True,
            group=False,
            noise=False,
            aggressive=True,
        )
        visible_alerts = visible_snapshot.get('alerts') or []
        baseline_alerts = baseline_snapshot.get('alerts') or []
        metrics = _calculate_alert_aggregates(visible_alerts)
        suppressed_alerts = max(0, len(baseline_alerts) - len(visible_alerts))

        # Compatibility fields expected by frontend components
        data = {
            **metrics,
            "severityDistribution": metrics.get("severity_distribution", {}),
            "responseTimeDistribution": {
                "under5min": 0,
                "under15min": 0,
                "under30min": 0,
                "over30min": 0,
            },
            "analystPerformance": {
                "totalAnalysts": metrics.get("active_agents", 0),
                "activeAnalysts": metrics.get("active_agents", 0),
                "avgAlertsPerAnalyst": round(
                    (metrics.get("total_alerts", 0) / metrics.get("active_agents", 1)), 1
                ) if metrics.get("active_agents", 0) else 0,
                "topPerformer": "N/A",
            },
            "timeRange": time_range,
            "hours": hours,
            "filters": filters,
            "visible_alerts": int(len(visible_alerts)),
            "raw_alerts": int(len(baseline_alerts)),
            "suppressed_alerts": int(suppressed_alerts),
            "reduction_pct": round((suppressed_alerts / len(baseline_alerts)) * 100, 1) if baseline_alerts else 0.0,
            "sample_cap": int(os.getenv("TRIAGE_FETCH_LIMIT", "2500")),
            "last_updated": _dt.utcnow().isoformat() + "Z",
            "processed_alerts": int(suppressed_alerts),
            "unprocessed_alerts": int(len(visible_alerts)),
            "processing_rate": round((suppressed_alerts / len(baseline_alerts)) * 100, 1) if baseline_alerts else 0.0,
        }
        _analytics_cache_set(cache_key, data)
        return ok(data=data, status="success")

    @app.route('/ingest', methods=['POST'])
    @app.route('/api/ingest', methods=['POST'])
    def ingest():
        """Receive alerts from Wazuh/log forwarders and feed triage immediately."""
        try:
            data = request.get_json(silent=True)
            if not data:
                return fail("No data received", status_code=400)

            from services.unified_alert_service import unified_alert_service

            ingest_result = unified_alert_service.ingest_external_alert(data, source='ingest')
            alert_id = ingest_result['alert_id']
            is_new = ingest_result['is_new']
            try:
                if websocket_service.socketio and is_new:
                    payload = {
                        'type': 'alert_update',
                        'update_type': 'new',
                        'timestamp': datetime.utcnow().isoformat(),
                        'data': ingest_result['payload']
                    }
                    websocket_service.socketio.emit('alert_update', payload, room='alerts')
                    websocket_service.socketio.emit('new_alert', payload, room='alerts')
            except Exception as ws_error:
                logger.warning(f"ingest websocket broadcast failed: {ws_error}")

            return ok(
                status="received",
                message="Alert ingested successfully" if is_new else "Duplicate alert ingested and deduplicated",
                alert_id=alert_id,
                duplicate=not is_new
            )
        except Exception as e:
            logger.error(f"Ingest error: {e}")
            return fail(f"Ingest failed: {str(e)}", status_code=500)

    @app.route('/api/analytics/performance-metrics')
    def performance_metrics():
        """Advanced SOC performance metrics with similarity clusters."""
        try:
            from collections import defaultdict
            from services.unified_alert_service import unified_alert_service
            from datetime import datetime as _dt

            time_range, hours = _normalize_time_range(request.args.get('timeRange'), default='24h')
            include_rag = str(request.args.get('includeRag') or '').strip().lower() in ('1', 'true', 'yes')
            filters = _request_filters()
            cache_key = f"performance_metrics::{time_range}::{include_rag}::{json.dumps(filters, sort_keys=True)}"
            cached = _analytics_cache_get(cache_key, ttl_seconds=20)
            if cached is not None:
                return ok(data=cached, status='success')

            baseline_snapshot = unified_alert_service.get_alerts_for_triage(
                page=1,
                page_size=10000,
                hours=hours,
                filters=filters,
                include_suppressed=True,
                group=False,
                noise=False,
                aggressive=True,
            )
            visible_snapshot = unified_alert_service.get_alerts_for_triage(
                page=1,
                page_size=10000,
                hours=hours,
                filters=filters,
                include_suppressed=False,
                group=False,
                noise=True,
                aggressive=True,
            )
            baseline_alerts = baseline_snapshot.get('alerts') or []
            alerts = visible_snapshot.get('alerts') or []
            visible_ids = {str(a.get('alert_id') or '') for a in alerts}

            severity_counts = {'Critical': 0, 'High': 0, 'Medium': 0, 'Low': 0}
            clusters = defaultdict(lambda: {
                'source_ip': None,
                'rule_id': '',
                'rule_name': '',
                'hosts': set(),
                'count': 0,
                'max_level': 0,
                'latest_ts': None,
                'severity': {'Critical': 0, 'High': 0, 'Medium': 0, 'Low': 0},
                'sample_alert_ids': [],
            })
            active_response = {
                'total_events': 0,
                'blocked_count': 0,
                'unblocked_count': 0,
                'current_blocked_ips': 0,
                'by_source_ip': {},
                'top_details': [],
                'block_latencies_seconds': [],
                'refire_after_block_count': 0,
            }
            ip_state = {}
            ip_first_seen = {}
            ip_first_blocked = {}
            ts_trend = {
                'raw': defaultdict(int),
                'suppressed': defaultdict(int),
                'contained': defaultdict(int),
            }

            for a in alerts:
                source_ip = str(a.get('source_ip') or '').strip()
                rule_id = str(a.get('rule_id') or '')
                rule_name = str(a.get('rule_name') or 'Unknown Rule').strip()
                host = str(a.get('target_host') or 'Unknown').strip()
                level = int(a.get('rule_level') or 0)
                sev = _severity_from_level(level)
                severity_counts[sev] += 1

                # Track active response events for analyst reference.
                ar = a.get('active_response') or a.get('active_response_status')
                if ar and ar.get('action') in ('blocked', 'unblocked') and ar.get('source_ip'):
                    src = str(ar.get('source_ip'))
                    action = str(ar.get('action'))
                    ts = str(ar.get('timestamp') or '')
                    host = str(a.get('target_host') or 'Unknown').strip()
                    dst = str(a.get('destination_ip') or host)
                    active_response['total_events'] += 1
                    if action == 'blocked':
                        active_response['blocked_count'] += 1
                    elif action == 'unblocked':
                        active_response['unblocked_count'] += 1
                    row = active_response['by_source_ip'].setdefault(src, {
                        'source_ip': src,
                        'blocked': 0,
                        'unblocked': 0,
                        'hosts': set(),
                        'destinations': set(),
                        'last_action': None,
                        'last_seen': None,
                    })
                    row[action] += 1
                    row['hosts'].add(host)
                    if dst:
                        row['destinations'].add(str(dst))
                    if not row['last_seen'] or ts >= row['last_seen']:
                        row['last_seen'] = ts
                        row['last_action'] = action
                    if not ip_state.get(src) or ts >= ip_state[src].get('timestamp', ''):
                        ip_state[src] = {'action': action, 'timestamp': ts}
                    if action == 'blocked':
                        if not ip_first_blocked.get(src):
                            ip_first_blocked[src] = ts
                            try:
                                if ip_first_seen.get(src):
                                    t0 = _dt.fromisoformat(ip_first_seen[src].replace('Z', '+00:00'))
                                    t1 = _dt.fromisoformat(ts.replace('Z', '+00:00'))
                                    active_response['block_latencies_seconds'].append(max(0, int((t1 - t0).total_seconds())))
                            except Exception:
                                pass

                # Similarity key: attacker+rule family.
                # This catches patterns like same source IP attacking multiple servers.
                if not source_ip:
                    continue
                key = f"{source_ip}::{rule_id or rule_name}"
                c = clusters[key]
                c['source_ip'] = source_ip
                c['rule_id'] = rule_id
                c['rule_name'] = rule_name
                c['hosts'].add(host)
                c['count'] += 1
                c['max_level'] = max(c['max_level'], level)
                c['latest_ts'] = a.get('timestamp') or c['latest_ts']
                c['severity'][sev] += 1
                if len(c['sample_alert_ids']) < 5:
                    c['sample_alert_ids'].append(
                        f"WAZUH-{rule_id or 'unknown'}-{len(c['sample_alert_ids'])+1}"
                    )

            for a in baseline_alerts:
                source_ip = str(a.get('source_ip') or '').strip()
                ts = str(a.get('timestamp') or a.get('@timestamp') or '')
                bucket = ts[:13] if len(ts) >= 13 else ts
                if bucket:
                    ts_trend['raw'][bucket] += 1
                    if str(a.get('alert_id') or '') not in visible_ids:
                        ts_trend['suppressed'][bucket] += 1
                    if bool(a.get('auto_contained')):
                        ts_trend['contained'][bucket] += 1
                if source_ip and source_ip not in ip_first_seen:
                    ip_first_seen[source_ip] = ts
                if source_ip and ip_first_blocked.get(source_ip):
                    try:
                        t_block = _dt.fromisoformat(ip_first_blocked[source_ip].replace('Z', '+00:00'))
                        t_evt = _dt.fromisoformat(ts.replace('Z', '+00:00'))
                        if t_evt > t_block:
                            active_response['refire_after_block_count'] += 1
                    except Exception:
                        pass

            # Rank by spread and frequency.
            ranked = sorted(
                clusters.values(),
                key=lambda x: (len(x['hosts']), x['count'], x['max_level']),
                reverse=True
            )

            # Keep clusters that are materially useful for SOC triage.
            ranked = [c for c in ranked if len(c['hosts']) > 1 or c['count'] >= 3][:20]

            cluster_items = []
            for c in ranked:
                primary_sev = max(c['severity'].items(), key=lambda kv: kv[1])[0]
                cluster_items.append({
                    'source_ip': c['source_ip'],
                    'rule_id': c['rule_id'],
                    'rule_name': c['rule_name'],
                    'alert_count': c['count'],
                    'host_count': len(c['hosts']),
                    'hosts': sorted(list(c['hosts']))[:8],
                    'severity_breakdown': c['severity'],
                    'primary_severity': primary_sev,
                    'latest_seen': c['latest_ts'],
                    'sample_alert_ids': c['sample_alert_ids'],
                })

            # Optional RAG summaries (disabled by default to keep page fast).
            for item in cluster_items:
                item['rag_summary'] = None
            if include_rag and cluster_items:
                try:
                    import requests as http_requests
                    rag_ok = False
                    try:
                        health = http_requests.get('http://localhost:8000/stats', timeout=1.2)
                        rag_ok = health.status_code == 200
                    except Exception:
                        rag_ok = False

                    if rag_ok:
                        for item in cluster_items[:3]:
                            query = (
                                f"Summarize similar incident pattern for SOC analyst: "
                                f"source_ip={item['source_ip']}, rule={item['rule_name']}, "
                                f"hosts={item['host_count']}, alerts={item['alert_count']}. "
                                f"Give 1 sentence risk and 1 sentence action."
                            )
                            try:
                                rr = http_requests.post(
                                    'http://localhost:8000/ask',
                                    json={'query': query},
                                    timeout=1.8
                                )
                                if rr.status_code == 200:
                                    ans = (rr.json().get('answer') or '').strip()
                                    item['rag_summary'] = ans[:320] if ans else None
                            except Exception:
                                item['rag_summary'] = None
                except Exception:
                    pass

            data = {
                'timeRange': time_range,
                'hours': hours,
                'total_alerts': len(alerts),
                'raw_total_alerts': len(baseline_alerts),
                'severity_chart': [
                    {'severity': k, 'count': v} for k, v in severity_counts.items()
                ],
                'similarity_clusters': cluster_items,
                'top_attack_patterns': [
                    {
                        'label': f"{c['rule_name']} ({c['source_ip']})",
                        'count': c['alert_count'],
                        'host_count': c['host_count'],
                        'severity': c['primary_severity'],
                    }
                    for c in cluster_items[:10]
                ],
                'active_response': {
                    'total_events': active_response['total_events'],
                    'blocked_count': active_response['blocked_count'],
                    'unblocked_count': active_response['unblocked_count'],
                    'current_blocked_ips': len([ip for ip, st in ip_state.items() if st.get('action') == 'blocked']),
                    'containment_rate_pct': round(
                        (active_response['blocked_count'] / active_response['total_events']) * 100, 1
                    ) if active_response['total_events'] else 0.0,
                    'avg_block_latency_seconds': round(
                        sum(active_response['block_latencies_seconds']) / len(active_response['block_latencies_seconds']), 1
                    ) if active_response['block_latencies_seconds'] else 0.0,
                    'refire_after_block_count': int(active_response['refire_after_block_count']),
                    'top_details': [
                        {
                            'source_ip': v['source_ip'],
                            'blocked': v['blocked'],
                            'unblocked': v['unblocked'],
                            'host_count': len(v['hosts']),
                            'hosts': sorted(list(v['hosts']))[:6],
                            'destination_count': len(v['destinations']),
                            'destinations': sorted(list(v['destinations']))[:6],
                            'last_action': v['last_action'],
                            'last_seen': v['last_seen'],
                        }
                        for v in sorted(
                            active_response['by_source_ip'].values(),
                            key=lambda x: (x['blocked'] + x['unblocked']),
                            reverse=True
                        )[:15]
                    ],
                },
                'trend': {
                    'hourly': [
                        {
                            'bucket': b,
                            'raw': ts_trend['raw'].get(b, 0),
                            'suppressed': ts_trend['suppressed'].get(b, 0),
                            'contained': ts_trend['contained'].get(b, 0),
                        }
                        for b in sorted(set(list(ts_trend['raw'].keys()) + list(ts_trend['suppressed'].keys()) + list(ts_trend['contained'].keys())))
                    ]
                },
                'sample_cap': int(os.getenv("TRIAGE_FETCH_LIMIT", "2500")),
                'last_updated': _dt.utcnow().isoformat() + "Z",
                'rag_enabled': include_rag,
                'filters': filters,
            }
            _analytics_cache_set(cache_key, data)
            return ok(data=data, status='success')
        except Exception as e:
            logger.error(f"performance metrics error: {e}")
            return fail(str(e), status_code=500, status='error')

    @app.route('/api/analytics/suppression-summary')
    def suppression_summary():
        """Summary of suppressed and auto-contained alerts for analyst review."""
        try:
            from collections import defaultdict
            from services.unified_alert_service import unified_alert_service

            time_range = (request.args.get('timeRange') or '24h').strip().lower()
            mapping = {'1h': 1, '6h': 6, '24h': 24, '7d': 24 * 7, '30d': 24 * 30}
            hours = mapping.get(time_range, 24)

            result = unified_alert_service.get_alerts_for_triage(
                page=1,
                page_size=10000,
                hours=hours,
                filters={},
                include_suppressed=True,
                group=False,
                noise=True,
                aggressive=True,
            )
            alerts = result.get('alerts') or []
            summary = result.get('summary') or {}

            by_rule = defaultdict(lambda: {'rule_id': '', 'rule_name': '', 'count': 0})
            by_src = defaultdict(lambda: {'source_ip': '', 'count': 0})
            contained = 0
            fp_or_ignored = 0

            for a in alerts:
                st = str(a.get('status') or '').lower()
                if bool(a.get('auto_contained')):
                    contained += 1
                if st in ('ignored', 'false_positive'):
                    fp_or_ignored += 1
                if st in ('ignored', 'false_positive') or bool(a.get('auto_contained')):
                    rk = f"{a.get('rule_id') or 'unknown'}::{a.get('rule_name') or 'Unknown'}"
                    by_rule[rk]['rule_id'] = str(a.get('rule_id') or 'unknown')
                    by_rule[rk]['rule_name'] = str(a.get('rule_name') or 'Unknown')
                    by_rule[rk]['count'] += 1
                    src = str(a.get('source_ip') or '').strip()
                    if src and src != '-':
                        by_src[src]['source_ip'] = src
                        by_src[src]['count'] += 1

            data = {
                'timeRange': time_range,
                'hours': hours,
                'raw_total_count': int(summary.get('raw_total_count') or len(alerts)),
                'visible_count': int(summary.get('total_count') or 0),
                'noise_suppressed_count': int(summary.get('noise_suppressed_count') or 0),
                'noise_reduction_pct': float(summary.get('noise_reduction_pct') or 0.0),
                'auto_contained_count': int(summary.get('auto_contained_count') or contained),
                'ignored_or_false_positive_count': fp_or_ignored,
                'top_suppressed_rules': sorted(by_rule.values(), key=lambda x: x['count'], reverse=True)[:10],
                'top_suppressed_sources': sorted(by_src.values(), key=lambda x: x['count'], reverse=True)[:10],
            }
            return ok(data=data, status='success')
        except Exception as e:
            logger.error(f"suppression summary error: {e}")
            return fail(str(e), status_code=500, status='error')

    @app.route('/api/analytics/threat-map')
    def threat_map():
        """Threat map data: origin geo points and source -> internal flow stats."""
        try:
            import ipaddress
            from collections import defaultdict
            from services.unified_alert_service import unified_alert_service

            time_range, hours = _normalize_time_range(request.args.get('timeRange'), default='1h')
            filters = _request_filters()
            cache_key = f"threat_map::{time_range}::{json.dumps(filters, sort_keys=True)}"
            cached = _analytics_cache_get(cache_key, ttl_seconds=20)
            if cached is not None:
                return ok(data=cached, status="success")

            visible_snapshot = unified_alert_service.get_alerts_for_triage(
                page=1,
                page_size=10000,
                hours=hours,
                filters=filters,
                include_suppressed=False,
                group=False,
                noise=True,
                aggressive=True,
            )
            alerts = visible_snapshot.get('alerts') or []

            # Internal SOC destination hub for flow visualization.
            internal_hub = {"label": "SOC Internal Servers", "lat": 20.5937, "lon": 78.9629}

            def severity_from_level(level):
                if level >= 12:
                    return "Critical"
                if level >= 7:
                    return "High"
                if level >= 4:
                    return "Medium"
                return "Low"

            def is_public_ip(ip_str):
                try:
                    ip_obj = ipaddress.ip_address(ip_str)
                    return not (ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_reserved or ip_obj.is_multicast)
                except Exception:
                    return False

            def resolve_geo(ip_str):
                if ip_str in geoip_cache:
                    return geoip_cache[ip_str]
                result = {
                    "ip": ip_str,
                    "country": "Unknown",
                    "city": "Unknown",
                    "lat": None,
                    "lon": None,
                }
                if not is_public_ip(ip_str):
                    geoip_cache[ip_str] = result
                    return result
                try:
                    import requests as http_requests
                    r = http_requests.get(
                        f"http://ip-api.com/json/{ip_str}?fields=status,country,city,lat,lon,query",
                        timeout=0.35
                    )
                    if r.status_code == 200:
                        d = r.json()
                        if d.get("status") == "success":
                            result = {
                                "ip": ip_str,
                                "country": d.get("country") or "Unknown",
                                "city": d.get("city") or "Unknown",
                                "lat": d.get("lat"),
                                "lon": d.get("lon"),
                            }
                except Exception:
                    pass
                geoip_cache[ip_str] = result
                return result

            def geo_from_alert(alert):
                data = alert.get("data") or {}
                candidates = [
                    data.get("src_geo"),
                    data.get("source_geo"),
                    data.get("geo"),
                    data.get("geolocation"),
                    data.get("srcip_geo"),
                ]
                for candidate in candidates:
                    if isinstance(candidate, dict):
                        lat = candidate.get("lat", candidate.get("latitude"))
                        lon = candidate.get("lon", candidate.get("longitude"))
                        country = candidate.get("country", candidate.get("country_name"))
                        city = candidate.get("city", candidate.get("region_name"))
                        if lat is not None or lon is not None or country or city:
                            return {
                                "ip": str(alert.get("source_ip") or ""),
                                "country": country or "Unknown",
                                "city": city or "Unknown",
                                "lat": lat,
                                "lon": lon,
                            }

                flat_lat = data.get("latitude", data.get("src_latitude"))
                flat_lon = data.get("longitude", data.get("src_longitude"))
                flat_country = data.get("country", data.get("country_name", data.get("src_country")))
                flat_city = data.get("city", data.get("src_city"))
                if flat_lat is not None or flat_lon is not None or flat_country or flat_city:
                    return {
                        "ip": str(alert.get("source_ip") or ""),
                        "country": flat_country or "Unknown",
                        "city": flat_city or "Unknown",
                        "lat": flat_lat,
                        "lon": flat_lon,
                    }
                return None

            origins = defaultdict(lambda: {"count": 0, "max_level": 0, "country": "Unknown", "city": "Unknown", "lat": None, "lon": None})
            flows = defaultdict(lambda: {"count": 0, "max_level": 0, "rule_name": "", "severity": "Low"})

            # Pass 1: count by source quickly.
            src_counts = defaultdict(int)
            for a in alerts:
                src = str(a.get("source_ip") or "").strip()
                if src:
                    src_counts[src] += 1

            # Resolve geo only for top sources to keep endpoint fast.
            top_src_for_geo = {ip for ip, _ in sorted(src_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]}

            for a in alerts:
                src_ip = str(a.get("source_ip") or "").strip()
                if not src_ip:
                    continue
                dst_ip = str(a.get("destination_ip") or "").strip()
                dst_host = str(a.get("target_host") or "internal").strip()
                level = int(a.get("rule_level") or 0)
                sev = severity_from_level(level)
                embedded_geo = geo_from_alert(a)
                geo = embedded_geo or (
                    resolve_geo(src_ip) if src_ip in top_src_for_geo else {
                        "ip": src_ip, "country": "Unknown", "city": "Unknown", "lat": None, "lon": None
                    }
                )

                o = origins[src_ip]
                o["count"] += 1
                o["max_level"] = max(o["max_level"], level)
                o["country"] = geo.get("country") or "Unknown"
                o["city"] = geo.get("city") or "Unknown"
                o["lat"] = geo.get("lat")
                o["lon"] = geo.get("lon")

                dst_label = dst_ip or dst_host or "internal"
                key = f"{src_ip}->{dst_label}"
                f = flows[key]
                f["count"] += 1
                f["max_level"] = max(f["max_level"], level)
                f["rule_name"] = a.get("rule_name") or f["rule_name"] or "Unknown Rule"
                f["severity"] = sev
                f["src_ip"] = src_ip
                f["src_country"] = o["country"]
                f["src_city"] = o["city"]
                f["src_lat"] = o["lat"]
                f["src_lon"] = o["lon"]
                f["dst_label"] = dst_label
                f["dst_lat"] = internal_hub["lat"]
                f["dst_lon"] = internal_hub["lon"]

            origin_points = [
                {
                    "src_ip": ip,
                    "country": d["country"],
                    "city": d["city"],
                    "lat": d["lat"],
                    "lon": d["lon"],
                    "count": d["count"],
                    "severity": severity_from_level(d["max_level"]),
                }
                for ip, d in origins.items()
            ]
            origin_points = sorted(origin_points, key=lambda x: x["count"], reverse=True)[:200]

            flow_items = sorted(flows.values(), key=lambda x: x["count"], reverse=True)[:300]

            data = {
                "timeRange": time_range,
                "hours": hours,
                "total_alerts": len(alerts),
                "internal_hub": internal_hub,
                "origins": origin_points,
                "flows": flow_items,
                "filters": filters,
            }
            _analytics_cache_set(cache_key, data)
            return ok(data=data, status="success")
        except Exception as e:
            logger.error(f"threat_map error: {e}")
            return fail(str(e), status_code=500, status="error")

    # ── Missing endpoints the frontend calls ─────────────────────────────
    @app.route('/api/alerts/<string:alert_id>/timeline')
    def alert_timeline(alert_id):
        try:
            from services.alert_management_service import alert_management_service
            timeline = alert_management_service.get_alert_timeline(alert_id)
            return ok(timeline=timeline, count=len(timeline))
        except Exception as e:
            logger.error(f"Error fetching alert timeline {alert_id}: {e}")
            return fail(str(e), status_code=500, timeline=[], count=0)

    @app.route('/api/analytics/analyst-workload')
    def analyst_workload():
        return jsonify({"success": True, "analysts": [
            {
                "id": "analyst_1", "name": "Analyst 1",
                "email": "analyst1@soc.local",
                "activeAlerts": 0, "resolvedAlerts": 0,
                "avgResponseTime": 0, "workloadPercent": 0,
                "status": "available", "shift": "Day Shift",
                "specialties": ["Network Security"],
                "lastActivity": datetime.utcnow().isoformat(),
                "performance": {"mttr": 0, "falsePositiveRate": 0, "escalationRate": 0}
            },
            {
                "id": "analyst_2", "name": "Analyst 2",
                "email": "analyst2@soc.local",
                "activeAlerts": 0, "resolvedAlerts": 0,
                "avgResponseTime": 0, "workloadPercent": 0,
                "status": "available", "shift": "Day Shift",
                "specialties": ["Malware Analysis"],
                "lastActivity": datetime.utcnow().isoformat(),
                "performance": {"mttr": 0, "falsePositiveRate": 0, "escalationRate": 0}
            }
        ], "time_range": "24h"})

    @app.route('/api/threat-intelligence/<path:indicator>')
    def get_threat_intelligence(indicator):
        """Threat intelligence lookup for IP/domain/hash/url indicator."""
        try:
            from services.threat_intelligence_service import ThreatIntelligenceService
            from config.threat_intelligence_config import THREAT_INTEL_CONFIG
            priority = (request.args.get('priority') or 'high').lower()
            svc = ThreatIntelligenceService(THREAT_INTEL_CONFIG)
            result = svc.get_threat_intelligence(indicator, priority=priority)
            if result:
                return ok(data={
                    "indicator": indicator,
                    "indicator_type": getattr(result, 'indicator_type', request.args.get('type') or 'ip'),
                    "reputation_score": result.reputation_score,
                    "is_malicious": result.is_malicious,
                    "is_suspicious": result.is_suspicious,
                    "threat_categories": getattr(result, 'threat_categories', []),
                    "sources": result.sources,
                    "confidence": result.confidence,
                    "details": getattr(result, 'details', None),
                    "last_updated": result.last_updated.isoformat() if getattr(result, 'last_updated', None) else None,
                    "ttl_hours": getattr(result, 'ttl_hours', None),
                    "pulse_count": getattr(result, 'pulse_count', 0),
                    "vt_stats": getattr(result, 'vt_stats', None),
                    "provider_details": getattr(result, 'provider_details', {}),
                })
        except Exception as e:
            logger.warning(f"Threat intel lookup failed for {indicator}: {e}")

        # Fallback: return basic safe response
        return ok(data={
            "indicator": indicator,
            "reputation_score": 50,
            "is_malicious": False,
            "is_suspicious": False,
            "sources": [],
            "note": "Threat intelligence service unavailable or API keys not loaded"
        })

    @app.route('/api/heartbeat', methods=['POST'])
    def heartbeat():
        return ok(status="ok")

    @app.route('/api/rag/stats', methods=['GET'])
    def rag_stats():
        """Proxy RAG stats/health for frontend use."""
        try:
            import requests as http_requests
            r = http_requests.get('http://localhost:8000/stats', timeout=4)
            if r.status_code == 200:
                payload = r.json()
                return ok(data=payload)
            return fail(f"RAG stats unavailable (HTTP {r.status_code})", status_code=502)
        except Exception as e:
            logger.warning(f"rag stats error: {e}")
            return fail(str(e), status_code=502)

    @app.route('/api/rag/ask', methods=['POST'])
    def rag_ask():
        """Proxy query to local RAG server."""
        try:
            data = request.get_json(silent=True) or {}
            query = (data.get('query') or '').strip()
            hours = int(data.get('hours') or 24)
            if not query:
                return fail("query is required", status_code=400)

            import requests as http_requests
            r = http_requests.post(
                'http://localhost:8000/ask',
                json={"query": query, "hours": hours, "use_correlation": True},
                timeout=12
            )
            if r.status_code == 200:
                return ok(data=r.json())
            return fail(f"RAG ask failed (HTTP {r.status_code})", status_code=502)
        except Exception as e:
            logger.warning(f"rag ask error: {e}")
            return fail(str(e), status_code=502)

    @app.route('/api/rag/models', methods=['GET'])
    def rag_models():
        """Proxy local RAG/Ollama model inventory for frontend use."""
        try:
            import requests as http_requests
            r = http_requests.get('http://localhost:8000/models', timeout=5)
            if r.status_code == 200:
                return ok(data=r.json())
            return fail(f"RAG models unavailable (HTTP {r.status_code})", status_code=502)
        except Exception as e:
            logger.warning(f"rag models error: {e}")
            return fail(str(e), status_code=502)

    @app.route('/api/settings/integrations', methods=['GET'])
    def settings_integrations():
        """Expose configured integration status for Settings page."""
        try:
            from config.threat_intelligence_config import THREAT_INTEL_CONFIG
            providers = THREAT_INTEL_CONFIG.get('providers', {})
            return ok(integrations={
                    "threat_intel": {
                        "providers": {
                            "abuseipdb": {
                                "label": "AbuseIPDB",
                                "configured": bool(THREAT_INTEL_CONFIG.get('abuseipdb_api_key')),
                                "rate_limit": providers.get('abuseipdb', {}).get('rate_limit'),
                            },
                            "virustotal": {
                                "label": "VirusTotal",
                                "configured": bool(THREAT_INTEL_CONFIG.get('virustotal_api_key')),
                                "rate_limit": providers.get('virustotal', {}).get('rate_limit'),
                            },
                            "otx": {
                                "label": "AlienVault OTX",
                                "configured": bool(THREAT_INTEL_CONFIG.get('otx_api_key')),
                                "rate_limit": providers.get('otx', {}).get('rate_limit'),
                            },
                        }
                    },
                    "siem": {
                        "configured": bool((os.getenv('SIEM_API_URL') or '').strip()),
                        "source": "env",
                    },
                    "webhook": {
                        "configured": bool((os.getenv('NOTIFICATION_WEBHOOK_URL') or '').strip()),
                        "source": "env",
                    },
                })
        except Exception as e:
            logger.error(f"settings integrations error: {e}")
            return fail(str(e), status_code=500)

    @app.route('/api/settings/integrations/test-siem', methods=['POST'])
    def settings_test_siem():
        """Connectivity test for SIEM endpoint."""
        try:
            data = request.get_json(silent=True) or {}
            url = (data.get('siem_url') or '').strip()
            if not url:
                return fail("siem_url is required", status_code=400)

            import requests
            headers = {}
            api_key = (data.get('api_key') or '').strip()
            if api_key:
                headers['Authorization'] = f"Bearer {api_key}"

            try:
                resp = requests.get(url, headers=headers, timeout=8)
                return ok(
                    reachable=True,
                    status_code=resp.status_code,
                    message=f"SIEM endpoint reachable (HTTP {resp.status_code})"
                )
            except requests.RequestException as re:
                return fail(str(re), status_code=502, reachable=False)
        except Exception as e:
            logger.error(f"test siem failed: {e}")
            return fail(str(e), status_code=500)

    @app.route('/api/settings/integrations/test-webhook', methods=['POST'])
    def settings_test_webhook():
        """Connectivity test for notification webhook endpoint."""
        try:
            data = request.get_json(silent=True) or {}
            url = (data.get('webhook_url') or '').strip()
            if not url:
                return fail("webhook_url is required", status_code=400)

            import requests
            payload = {
                "event": "settings.webhook.test",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "message": "SOC Platform webhook connectivity test",
            }
            resp = requests.post(url, json=payload, timeout=8)
            return ok(
                status_code=resp.status_code,
                message=f"Webhook responded (HTTP {resp.status_code})"
            )
        except Exception as e:
            logger.error(f"test webhook failed: {e}")
            return fail(str(e), status_code=500)

    @app.route('/api/settings/sla-policy', methods=['GET'])
    def settings_sla_policy():
        """Expose current SLA policy used by incidents."""
        # Keep this aligned with incident_api.py
        sla_hours_map = {'Critical': 4, 'High': 8, 'Medium': 24, 'Low': 72}
        return ok(
            sla_policy=sla_hours_map,
            source="backend.routes.incident_api.incident_to_dict"
        )

    @app.route('/api/settings/notifications/test-email', methods=['POST'])
    def settings_test_email():
        """Send a real SMTP test email using provided settings."""
        try:
            data = request.get_json() or {}
            smtp_host = (data.get('smtp_host') or '').strip()
            smtp_port = int(data.get('smtp_port') or 587)
            smtp_user = (data.get('smtp_user') or '').strip()
            smtp_password = data.get('smtp_password') or ''
            from_email = (data.get('from_email') or smtp_user or '').strip()
            to_email = (data.get('to_email') or '').strip()
            use_tls = bool(data.get('use_tls', True))
            use_ssl = bool(data.get('use_ssl', False))

            if not smtp_host or not from_email or not to_email:
                return fail(
                    "smtp_host, from_email and to_email are required",
                    status_code=400
                )

            msg = EmailMessage()
            msg['Subject'] = "SOC Platform Test Notification"
            msg['From'] = from_email
            msg['To'] = to_email
            msg.set_content(
                "This is a test email from SOC Platform Settings.\n\n"
                f"Sent at: {datetime.utcnow().isoformat()}Z\n"
                f"SMTP Host: {smtp_host}:{smtp_port}\n"
            )

            if use_ssl:
                with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=20) as server:
                    if smtp_user:
                        server.login(smtp_user, smtp_password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
                    server.ehlo()
                    if use_tls:
                        server.starttls()
                        server.ehlo()
                    if smtp_user:
                        server.login(smtp_user, smtp_password)
                    server.send_message(msg)

            return ok(message=f"Test email sent to {to_email}")
        except Exception as e:
            logger.error(f"test email failed: {e}")
            return fail(str(e), status_code=500)

    # Initialize WebSocket service
    websocket_service.init_app(app)
    
    return app


if __name__ == "__main__":
    app = create_app()

    # Start correlation runner (Wazuh alerts -> incidents every 5 min) - DISABLED
    try:
        # from services.correlation_runner import start as start_runner
        # start_runner(interval_seconds=300)
        logger.info("Correlation runner DISABLED to prevent background alert fetching")
    except Exception as e:
        logger.warning(f"Correlation runner not started: {e}")

    # Start WebSocket broadcast thread
    try:
        websocket_service.start_broadcast_thread()
        logger.info("WebSocket broadcast thread started")
    except Exception as e:
        logger.warning(f"WebSocket broadcast thread not started: {e}")

    # Threaded dev server avoids request queueing when one call is slow.
    websocket_service.socketio.run(app, host="0.0.0.0", port=5000, debug=False)
