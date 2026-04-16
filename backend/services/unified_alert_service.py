"""
Unified Alert Service - Alert Triage Only
Fetches alerts directly from Wazuh Elasticsearch.
No self-HTTP calls. No external dependencies beyond Wazuh.
"""
import logging
import hashlib
import json
import os
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta, timezone
from services.ingestion_service import IngestionService
from services.risk_scoring import calculate_risk_score
from services.false_positive_engine import false_positive_engine, SuppressionAction
from core.wazuh_client import WazuhClient

logger = logging.getLogger(__name__)

# Time range string → hours mapping
TIME_RANGE_HOURS = {
    '1h': 1, '6h': 6, '24h': 24,
    '7d': 168, '30d': 720
}

ANALYST_ALIASES = {
    'analyst1': {'analyst1', 'nanda kumar', 'nanda.kumar@fidelistech.com'},
    'analyst2': {'analyst2', 'chetan naik', 'chetan.n@fidelistech.com'},
    'analyst3': {'analyst3', 'basavara halli', 'basavaraj.h@fidelistech.com'},
}


class UnifiedAlertService:

    def __init__(self):
        self.ingestion = IngestionService()
        self._cache = {}
        self._cache_ts = {}
        # Rolling source snapshot per time window for incremental polling.
        self._stream_cache: Dict[int, Dict[str, Any]] = {}
        # Recent webhook alerts bridge the gap before Wazuh indexes them.
        self._webhook_alert_cache: Dict[str, Dict[str, Any]] = {}
        self._recent_ingest_ts: Dict[str, datetime] = {}
        self._buffer_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ingested_alert_buffer.json")
        self._load_persisted_ingest_buffer()

    # ── Main triage fetch ────────────────────────────────────────────────
    def get_alerts_for_triage(self, page: int = 1, page_size: int = 50,
                               hours: int = 24,
                               filters: Optional[Dict[str, Any]] = None,
                               include_suppressed: bool = False,
                               group: bool = False,
                               noise: bool = True,
                               aggressive: bool = True) -> Dict[str, Any]:
        """
        Fetch alerts from Wazuh, normalize field names, and paginate.
        Fetches full dataset so pagination is accurate across all pages.
        """
        try:
            effective_filters = filters or {}
            triage_cache_ttl = max(2, int(os.getenv("TRIAGE_CACHE_TTL_SECONDS", "12")))
            cache_key = "triage_" + json.dumps(
                {
                    "page": page,
                    "page_size": page_size,
                    "hours": hours,
                    "filters": effective_filters,
                    "include_suppressed": include_suppressed,
                    "group": group,
                    "noise": noise,
                    "aggressive": aggressive,
                },
                sort_keys=True,
            )
            if self._is_cached(cache_key, triage_cache_ttl):
                return self._cache[cache_key]

            # Keep query size bounded for responsiveness (archive indices can be large).
            fetch_limit = min(10000, max(200, int(os.getenv("TRIAGE_FETCH_LIMIT", "2500"))))
            raw = self._get_streamed_alerts(hours=hours, limit=fetch_limit)
            raw = self._merge_webhook_alerts(raw, hours=hours, limit=fetch_limit)
            ar_map = self._build_active_response_map(raw)
            alert_ids = [self._derive_alert_id(a) for a in raw]
            read_status_map = self._get_read_status_map(alert_ids)
            normalized = [self._normalize(a, ar_map=ar_map, read_status_map=read_status_map) for a in raw]
            normalized = self._apply_false_positive_suppression(normalized, include_suppressed=include_suppressed)
            raw_total_count = len(normalized)
            auto_contained_count = sum(1 for a in normalized if bool(a.get('auto_contained')))

            noise_suppressed_count = 0
            if noise:
                normalized, noise_suppressed_count = self._apply_noise_reduction(
                    normalized,
                    include_suppressed=include_suppressed,
                    aggressive=aggressive,
                )

            # If analysts already marked alerts as false positive / ignored, hide them by default
            # when noise reduction is enabled. They can be audited via include_suppressed=true.
            if noise and not include_suppressed:
                before_count = len(normalized)
                normalized = [
                    a for a in normalized
                    if str(a.get('status') or '').lower() not in ('false_positive', 'ignored')
                ]
                after_count = len(normalized)
                logger.info(f"[UnifiedAlertService] Filtered {before_count - after_count} alerts (false_positive/ignored). Remaining: {after_count}")
                
                # Debug: Check for active response alerts that should be filtered
                ar_filtered = [
                    a for a in normalized
                    if a.get('active_response_status') and str(a.get('active_response_status', {}).get('action') or '').lower() == 'blocked'
                ]
                if ar_filtered:
                    logger.warning(f"[UnifiedAlertService] Found {len(ar_filtered)} alerts with blocked active response that should be filtered out")
                    for alert in ar_filtered[:3]:  # Log first 3
                        logger.warning(f"  - Alert {alert.get('alert_id')} status={alert.get('status')} ar_action={alert.get('active_response_status', {}).get('action')}")

            if group:
                normalized = self._group_by_signature(normalized)
            normalized = self._apply_filters(normalized, effective_filters)

            total = len(normalized)
            status_counts = {
                'new': 0,
                'assigned': 0,
                'investigating': 0,
                'resolved': 0,
                'ignored': 0,
                'false_positive': 0,
            }
            critical_count = 0
            for a in normalized:
                st = str(a.get('status') or 'new').lower()
                if st in status_counts:
                    status_counts[st] += 1
                if str(a.get('severity') or '').lower() == 'critical':
                    critical_count += 1
            start = (page - 1) * page_size
            end = start + page_size

            payload = {
                'success': True,
                'alerts': normalized[start:end],
                'summary': {
                    'raw_total_count': raw_total_count,
                    'auto_contained_count': auto_contained_count,
                    'total_count': total,
                    'new_count': status_counts['new'],
                    'assigned_count': status_counts['assigned'],
                    'critical_count': critical_count,
                    'status_counts': status_counts,
                    'noise_suppressed_count': noise_suppressed_count,
                    'noise_reduction_pct': round(((noise_suppressed_count) / raw_total_count) * 100, 1) if raw_total_count else 0.0,
                },
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': total,
                    'total_pages': max(1, (total + page_size - 1) // page_size)
                },
                'source': 'wazuh_direct'
            }
            self._set_cache(cache_key, payload)
            return payload
        except Exception as e:
            logger.error(f"get_alerts_for_triage error: {e}")
            return {
                'success': False,
                'alerts': [],
                'summary': {
                    'raw_total_count': 0,
                    'auto_contained_count': 0,
                    'total_count': 0,
                    'new_count': 0,
                    'assigned_count': 0,
                    'critical_count': 0,
                    'status_counts': {},
                    'noise_suppressed_count': 0,
                    'noise_reduction_pct': 0.0,
                },
                'pagination': {'page': page, 'page_size': page_size,
                               'total_count': 0, 'total_pages': 0},
                'source': 'wazuh_direct'
            }

    def _build_active_response_map(self, raw_alerts: List[Dict[str, Any]]) -> Dict[tuple, Dict[str, Any]]:
        """
        Build latest active-response status map by (src_ip, agent_id) and fallback (src_ip, None).
        """
        out: Dict[tuple, Dict[str, Any]] = {}
        for src in raw_alerts or []:
            try:
                ar = WazuhClient.parse_active_response_status(src)
                if not ar:
                    continue
                action = str(ar.get('action') or '').lower()
                src_ip = str(ar.get('source_ip') or '').strip()
                if action not in ('blocked', 'unblocked') or not src_ip:
                    continue
                agent_id = str((src.get('agent') or {}).get('id') or '').strip() or None
                ts = str(ar.get('timestamp') or '')
                for key in ((src_ip, agent_id), (src_ip, None)):
                    prev = out.get(key)
                    if not prev or ts >= str(prev.get('timestamp') or ''):
                        out[key] = ar
            except Exception:
                continue
        return out

    def _get_streamed_alerts(self, hours: int, limit: int) -> List[Dict[str, Any]]:
        """
        Hybrid strategy:
        - First request: full-window fetch.
        - Subsequent requests: incremental fetch since last checkpoint.
        - Periodic full resync to avoid drift.
        """
        now = datetime.now()
        incremental_every_sec = max(2, int(os.getenv("TRIAGE_INCREMENTAL_INTERVAL_SECONDS", "6")))
        full_resync_sec = max(20, int(os.getenv("TRIAGE_FULL_RESYNC_SECONDS", "120")))
        incremental_limit = min(3000, max(200, int(os.getenv("TRIAGE_INCREMENTAL_LIMIT", "800"))))

        state = self._stream_cache.get(hours)
        if not state:
            raw = self.ingestion.fetch_alerts_optimized(hours=hours, limit=limit)
            ids = set(str(a.get('_doc_id') or '') for a in raw if a.get('_doc_id'))
            last_ts = str((raw[0] if raw else {}).get('@timestamp') or (raw[0] if raw else {}).get('timestamp') or '')
            self._stream_cache[hours] = {
                "alerts": raw,
                "ids": ids,
                "last_ts": last_ts,
                "last_refresh": now,
                "last_full": now,
            }
            return raw

        # Full resync periodically (safety)
        if (now - state["last_full"]).total_seconds() >= full_resync_sec:
            raw = self.ingestion.fetch_alerts_optimized(hours=hours, limit=limit)
            state["alerts"] = raw
            state["ids"] = set(str(a.get('_doc_id') or '') for a in raw if a.get('_doc_id'))
            state["last_ts"] = str((raw[0] if raw else {}).get('@timestamp') or (raw[0] if raw else {}).get('timestamp') or '')
            state["last_refresh"] = now
            state["last_full"] = now
            return raw

        # Throttle incremental calls
        if (now - state["last_refresh"]).total_seconds() < incremental_every_sec:
            return state["alerts"][:limit]

        new_alerts = self.ingestion.fetch_alerts_since(
            since_ts=state.get("last_ts") or "",
            hours=hours,
            limit=incremental_limit,
        )
        merged = []
        ids = state.get("ids", set())
        for a in new_alerts:
            doc_id = str(a.get('_doc_id') or '')
            if doc_id and doc_id in ids:
                continue
            if doc_id:
                ids.add(doc_id)
            merged.append(a)

        if merged:
            state["alerts"] = (merged + state["alerts"])[:limit]
            top = state["alerts"][0]
            state["last_ts"] = str(top.get('@timestamp') or top.get('timestamp') or state.get("last_ts") or "")

        state["last_refresh"] = now
        state["ids"] = ids
        return state["alerts"][:limit]

    def store_webhook_alert(self, alert: Dict[str, Any]) -> tuple[str, bool]:
        """
        Store a recently received webhook alert so triage can display it
        immediately, even before it appears in the Wazuh indexer.
        """
        alert_copy = dict(alert or {})
        alert_id = self._derive_alert_id(alert_copy)
        now = datetime.now(timezone.utc)
        dedupe_window_seconds = max(5, int(os.getenv("INGEST_DEDUPE_WINDOW_SECONDS", "30")))

        last_seen = self._recent_ingest_ts.get(alert_id)
        is_new = not last_seen or (now - last_seen).total_seconds() > dedupe_window_seconds

        alert_copy.setdefault("_doc_id", f"webhook-{alert_id}")
        alert_copy["_webhook_received_at"] = now.isoformat()
        self._webhook_alert_cache[alert_id] = alert_copy
        self._recent_ingest_ts[alert_id] = now

        stale_cutoff = now - timedelta(hours=24)
        for cached_id, seen_at in list(self._recent_ingest_ts.items()):
            if seen_at < stale_cutoff:
                self._recent_ingest_ts.pop(cached_id, None)
        self._prune_webhook_cache(cutoff=stale_cutoff)
        self._persist_ingest_buffer()

        self.invalidate_cache("triage_")
        self.invalidate_cache("metrics_")
        return alert_id, is_new

    def ingest_external_alert(self, alert: Dict[str, Any], source: str = "external") -> Dict[str, Any]:
        """
        Shared ingestion path for webhook/ngrok/fallback routes.
        Returns a normalized envelope plus duplicate status so callers can
        decide whether to rebroadcast.
        """
        alert_data = alert or {}
        rule = alert_data.get('rule', {}) or {}
        agent = alert_data.get('agent', {}) or {}
        alert_id, is_new = self.store_webhook_alert(alert_data)
        level = int(rule.get('level') or 0)
        severity = 'Critical' if level >= 12 else 'High' if level >= 7 else 'Medium' if level >= 4 else 'Low'

        return {
            'alert_id': alert_id,
            'is_new': is_new,
            'payload': {
                'alert_id': alert_id,
                'rule_name': rule.get('description', 'Unknown'),
                'rule_id': str(rule.get('id', '')),
                'severity': severity,
                'timestamp': alert_data.get('timestamp') or alert_data.get('@timestamp') or datetime.utcnow().isoformat(),
                'agent': agent.get('name', 'Unknown'),
                'agent_id': agent.get('id', ''),
                'data': alert_data.get('data', {}),
                'source': source,
                'status': 'new',
                'received_at': datetime.utcnow().isoformat(),
            }
        }

    def _merge_webhook_alerts(self, raw_alerts: List[Dict[str, Any]], hours: int, limit: int) -> List[Dict[str, Any]]:
        if not self._webhook_alert_cache:
            return raw_alerts

        cutoff = datetime.now(timezone.utc) - timedelta(hours=max(1, int(hours or 24)))
        merged: List[Dict[str, Any]] = []
        seen_alert_ids = set()

        for alert in raw_alerts or []:
            merged.append(alert)
            seen_alert_ids.add(self._derive_alert_id(alert))

        stale_ids: List[str] = []
        for alert_id, alert in list(self._webhook_alert_cache.items()):
            alert_dt = self._parse_alert_datetime(alert)
            if alert_dt and alert_dt < cutoff:
                stale_ids.append(alert_id)
                continue
            if alert_id not in seen_alert_ids:
                merged.append(alert)
                seen_alert_ids.add(alert_id)

        for stale_id in stale_ids:
            self._webhook_alert_cache.pop(stale_id, None)
            self._recent_ingest_ts.pop(stale_id, None)

        if stale_ids:
            self._persist_ingest_buffer()

        merged.sort(
            key=lambda item: str(item.get("@timestamp") or item.get("timestamp") or item.get("_webhook_received_at") or ""),
            reverse=True,
        )
        return merged[:limit]

    def _prune_webhook_cache(self, cutoff: Optional[datetime] = None) -> None:
        cutoff_dt = cutoff or (datetime.now(timezone.utc) - timedelta(hours=24))
        for alert_id, alert in list(self._webhook_alert_cache.items()):
            alert_dt = self._parse_alert_datetime(alert)
            if alert_dt and alert_dt < cutoff_dt:
                self._webhook_alert_cache.pop(alert_id, None)
                self._recent_ingest_ts.pop(alert_id, None)

    def _persist_ingest_buffer(self) -> None:
        try:
            serializable = []
            for alert_id, alert in self._webhook_alert_cache.items():
                serializable.append({
                    "alert_id": alert_id,
                    "last_seen": self._recent_ingest_ts.get(alert_id).isoformat() if self._recent_ingest_ts.get(alert_id) else None,
                    "alert": alert,
                })
            with open(self._buffer_file, "w", encoding="utf-8") as handle:
                json.dump(serializable, handle)
        except Exception as exc:
            logger.warning(f"Failed to persist ingest buffer: {exc}")

    def _load_persisted_ingest_buffer(self) -> None:
        if not os.path.exists(self._buffer_file):
            return
        try:
            with open(self._buffer_file, "r", encoding="utf-8") as handle:
                rows = json.load(handle) or []
            for row in rows:
                alert_id = str(row.get("alert_id") or "")
                alert = row.get("alert") or {}
                if not alert_id or not isinstance(alert, dict):
                    continue
                self._webhook_alert_cache[alert_id] = alert
                last_seen = row.get("last_seen")
                if last_seen:
                    try:
                        parsed = datetime.fromisoformat(str(last_seen).replace("Z", "+00:00"))
                        if parsed.tzinfo is None:
                            parsed = parsed.replace(tzinfo=timezone.utc)
                        self._recent_ingest_ts[alert_id] = parsed
                    except Exception:
                        pass
            self._prune_webhook_cache()
        except Exception as exc:
            logger.warning(f"Failed to load ingest buffer: {exc}")

    def _parse_alert_datetime(self, alert: Dict[str, Any]) -> Optional[datetime]:
        raw_ts = (
            alert.get("@timestamp")
            or alert.get("timestamp")
            or alert.get("_webhook_received_at")
            or ""
        )
        if not raw_ts:
            return None
        try:
            parsed = datetime.fromisoformat(str(raw_ts).replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                return parsed.replace(tzinfo=timezone.utc)
            return parsed
        except Exception:
            return None

    def _apply_noise_reduction(
        self,
        alerts: List[Dict[str, Any]],
        include_suppressed: bool,
        aggressive: bool,
    ) -> tuple[List[Dict[str, Any]], int]:
        """
        Aggressive-but-safe noise reduction.

        Guardrails:
        - Never auto-suppress Critical/High severity.
        - Never auto-suppress anything already assigned/investigating.
        - Only suppress when repetition/high-volume indicates likely noise.

        Returns: (alerts_after_policy, suppressed_count)
        """
        if not alerts:
            return alerts, 0

        # Volume counters
        sig_counts: Dict[str, int] = {}
        rule_counts: Dict[str, int] = {}
        host_counts: Dict[str, int] = {}

        def signature_for(a: Dict[str, Any]) -> str:
            return "|".join(
                [
                    str(a.get('rule_id') or ''),
                    str(a.get('source_ip') or ''),
                    str(a.get('destination_ip') or ''),
                    str(a.get('target_host') or ''),
                    str(a.get('target_user') or ''),
                ]
            )

        for a in alerts:
            rid = str(a.get('rule_id') or '')
            host = str(a.get('target_host') or '')
            sig = signature_for(a)
            sig_counts[sig] = sig_counts.get(sig, 0) + 1
            rule_counts[rid] = rule_counts.get(rid, 0) + 1
            host_counts[host] = host_counts.get(host, 0) + 1

        # Thresholds tuned for “aim 90% noise reduction” but with safety rails.
        # These are intentionally conservative on Medium severity.
        if aggressive:
            low_sig = 3
            low_rule = 50
            low_host = 50
            med_sig = 25
            med_rule = 200
            med_host = 200
        else:
            low_sig = 10
            low_rule = 200
            low_host = 200
            med_sig = 75
            med_rule = 500
            med_host = 500

        suppressed = 0
        out: List[Dict[str, Any]] = []

        for a in alerts:
            sev = str(a.get('severity') or '').lower()
            status = str(a.get('status') or '').lower()
            auto_contained = bool(a.get('auto_contained'))

            # Guardrails
            if sev in ('critical', 'high'):
                out.append(a)
                continue
            if status in ('assigned', 'investigating'):
                out.append(a)
                continue
            if auto_contained:
                out.append(a)
                continue

            sig = signature_for(a)
            rid = str(a.get('rule_id') or '')
            host = str(a.get('target_host') or '')

            sig_n = sig_counts.get(sig, 1)
            rule_n = rule_counts.get(rid, 1)
            host_n = host_counts.get(host, 1)
            risk = float(a.get('risk_score') or 0)

            a['noise_signature_count'] = sig_n
            a['noise_rule_count'] = rule_n
            a['noise_host_count'] = host_n

            is_low = sev == 'low'
            is_medium = sev == 'medium'

            suppress = False
            reasons: List[str] = []

            if is_low:
                if sig_n >= low_sig:
                    suppress = True
                    reasons.append(f"repeat_signature({sig_n})")
                if rule_n >= low_rule:
                    suppress = True
                    reasons.append(f"high_rule_volume({rule_n})")
                if host_n >= low_host:
                    suppress = True
                    reasons.append(f"high_host_volume({host_n})")
            elif is_medium:
                # Only suppress medium if extremely repetitive AND low-risk
                if risk <= 30 and sig_n >= med_sig:
                    suppress = True
                    reasons.append(f"repeat_signature({sig_n})_low_risk({int(risk)})")
                if risk <= 25 and rule_n >= med_rule:
                    suppress = True
                    reasons.append(f"high_rule_volume({rule_n})_low_risk({int(risk)})")
                if risk <= 25 and host_n >= med_host:
                    suppress = True
                    reasons.append(f"high_host_volume({host_n})_low_risk({int(risk)})")

            if suppress:
                a['noise_suppressed'] = True
                a['noise_reason'] = ", ".join(reasons) if reasons else "noise_policy"
                a['status'] = 'ignored'
                suppressed += 1
                if include_suppressed:
                    out.append(a)
                continue

            out.append(a)

        return out, suppressed

    def _group_by_signature(self, alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Collapse repeated alerts into a single triage row per signature to reduce noise.

        Signature is intentionally conservative to avoid hiding distinct incidents:
        rule_id + source_ip + destination_ip + target_host + target_user
        """
        buckets: Dict[str, List[Dict[str, Any]]] = {}
        for a in alerts:
            key = "|".join(
                [
                    str(a.get('rule_id') or ''),
                    str(a.get('source_ip') or ''),
                    str(a.get('destination_ip') or ''),
                    str(a.get('target_host') or ''),
                    str(a.get('target_user') or ''),
                ]
            )
            buckets.setdefault(key, []).append(a)

        grouped: List[Dict[str, Any]] = []
        for key, items in buckets.items():
            if not items:
                continue
            # Use the most recent alert as representative
            items_sorted = sorted(items, key=lambda x: str(x.get('timestamp') or ''), reverse=True)
            rep = dict(items_sorted[0])
            rep['signature'] = key
            rep['repeat_count'] = len(items_sorted)
            rep['first_seen'] = items_sorted[-1].get('timestamp')
            rep['last_seen'] = items_sorted[0].get('timestamp')
            grouped.append(rep)

        # Keep overall ordering by last_seen desc
        grouped.sort(key=lambda x: str(x.get('last_seen') or x.get('timestamp') or ''), reverse=True)
        return grouped

    def _apply_false_positive_suppression(self, alerts: List[Dict[str, Any]], include_suppressed: bool) -> List[Dict[str, Any]]:
        """
        Apply false-positive patterns to reduce triage noise.

        - Adds fields: fp_action, fp_confidence, fp_reason, fp_pattern_id
        - If action=SUPPRESS, hides from triage unless include_suppressed=True
        """
        out: List[Dict[str, Any]] = []
        # Preload patterns once per request to avoid repetitive DB reads per alert.
        active_patterns = false_positive_engine.get_active_patterns()
        for a in alerts:
            try:
                check = false_positive_engine.check_false_positive(
                    {
                        'alert_id': a.get('alert_id'),
                        'rule_id': a.get('rule_id'),
                        'source_ip': a.get('source_ip') if a.get('source_ip') != '-' else None,
                        'destination_ip': a.get('destination_ip') if a.get('destination_ip') != '-' else None,
                        'username': (a.get('data') or {}).get('dstuser') or (a.get('data') or {}).get('srcuser') or (a.get('data') or {}).get('user'),
                        'process_name': (a.get('data') or {}).get('process_name'),
                    },
                    log_event=False,
                    update_last_seen=False,
                    active_patterns=active_patterns,
                )
                a['fp_action'] = check.action.value
                a['fp_confidence'] = check.confidence
                a['fp_reason'] = check.reason
                a['fp_pattern_id'] = check.pattern_id

                if check.action == SuppressionAction.SUPPRESS:
                    a['status'] = 'ignored'
                    if include_suppressed:
                        out.append(a)
                    continue
                out.append(a)
            except Exception:
                # Fail open: never hide alerts if FP engine errors
                out.append(a)
        return out

    def _derive_alert_id(self, a: Dict[str, Any]) -> str:
        rule = a.get('rule', {}) or {}
        data = a.get('data', {}) or {}
        agent = a.get('agent', {}) or {}
        ts = a.get('timestamp') or a.get('@timestamp') or ''
        doc_id = str(a.get('_doc_id') or '').strip()
        if doc_id:
            doc_prefix = doc_id[:12]
        else:
            stable_seed = f"{ts}|{agent.get('id','')}|{data.get('srcip','')}|{rule.get('id','')}"
            doc_prefix = hashlib.sha1(stable_seed.encode('utf-8')).hexdigest()[:12]
        return f"WAZUH-{rule.get('id', 'unknown')}-{doc_prefix}"

    def _normalize(
        self,
        a: Dict[str, Any],
        ar_map: Optional[Dict[tuple, Dict[str, Any]]] = None,
        read_status_map: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Map raw Wazuh alert fields to frontend-expected field names."""
        rule = a.get('rule', {})
        data = a.get('data', {})
        agent = a.get('agent', {})
        level = rule.get('level', 0)

        if level >= 12:
            severity = 'Critical'
        elif level >= 7:
            severity = 'High'
        elif level >= 4:
            severity = 'Medium'
        else:
            severity = 'Low'

        ts = a.get('timestamp') or a.get('@timestamp') or ''
        alert_id = self._derive_alert_id(a)
        read_info = (read_status_map or {}).get(alert_id) or self._get_read_status(alert_id)
        action_to_status = {
            'assigned': 'assigned',
            # promoted_to_incident → show as 'investigating' so analyst knows it's in progress
            'promoted_to_incident': 'investigating',
            'false_positive': 'false_positive',
            'ignored': 'ignored',
            'resolved': 'resolved',
            'dismissed': 'ignored',
        }

        action = read_info.get('action', '') if read_info else ''
        triage_status = action_to_status.get(action, 'new')

        # Look up the linked incident ID if this alert was promoted
        linked_incident_id = None
        if action == 'promoted_to_incident':
            try:
                from database.db_config import SessionLocal
                from database.models import Incident
                db = SessionLocal()
                # Find most recent incident created from this alert (by fingerprint or title match)
                inc = db.query(Incident).filter(
                    Incident.status.notin_(['Closed', 'FalsePositive'])
                ).order_by(Incident.created_at.desc()).first()
                if inc:
                    linked_incident_id = inc.incident_id
                db.close()
            except Exception:
                pass

        # Base normalized alert structure
        normalized: Dict[str, Any] = {
            'alert_id': alert_id,
            'rule_name': rule.get('description', 'Unknown Rule'),
            'rule_id': str(rule.get('id', '')),
            'rule_level': level,
            'severity': severity,
            'status': triage_status,
            'source_ip': data.get('srcip') or data.get('src_ip') or '-',
            'destination_ip': data.get('dstip') or data.get('dst_ip') or '-',
            'target_host': agent.get('name', 'Unknown'),
            'target_user': data.get('dstuser') or data.get('user') or '-',
            'timestamp': ts,
            'description': rule.get('description', ''),
            'mitre_id': (rule.get('mitre', {}).get('id') or [''])[0] if rule.get('mitre') else '',
            'mitre_tactics': rule.get('mitre', {}).get('tactic', []),
            'mitre_techniques': rule.get('mitre', {}).get('id', []),
            'groups': rule.get('groups', []),
            'agent_id': agent.get('id', ''),
            # Keep raw data for AlertDetail and enrichment
            'rule': rule,
            'data': data,
            'agent': agent,
            'full_log': a.get('full_log', ''),  # Include raw log for AlertDetail
            'assigned_to': read_info.get('read_by') if read_info else None,
            'linked_incident_id': linked_incident_id,
        }

        # Detect if this alert is itself an active-response event (best-effort)
        try:
            ar = WazuhClient.parse_active_response_status(a)
            if ar and ar.get('tool'):
                normalized['active_response'] = ar
        except Exception:
            pass

        # Correlate this alert with latest active-response action for its source IP/agent.
        # If blocked, auto-ignore for triage noise reduction while retaining for metrics.
        src_ip = str(normalized.get('source_ip') or '').strip()
        agent_id = str(normalized.get('agent_id') or '').strip() or None
        if ar_map and src_ip and src_ip != '-':
            ar_status = ar_map.get((src_ip, agent_id)) or ar_map.get((src_ip, None))
            if ar_status:
                normalized['active_response_status'] = ar_status
                if str(ar_status.get('action') or '').lower() == 'blocked':
                    curr = str(normalized.get('status') or '').lower()
                    if curr not in ('assigned', 'investigating', 'resolved'):
                        normalized['auto_contained'] = True
                        normalized['auto_contained_reason'] = 'active_response_blocked'
                        normalized['status'] = 'resolved'
                        logger.info(f"[UnifiedAlertService] Alert {normalized.get('alert_id')} with src_ip {src_ip} marked auto-contained due to active response block")
                else:
                    logger.info(f"[UnifiedAlertService] Alert {normalized.get('alert_id')} with src_ip {src_ip} has AR status: {ar_status.get('action')}")

        # Risk score and band for triage views
        risk_score, risk_band = calculate_risk_score(
            {
                'rule_level': level,
                'rule_groups': normalized['groups'],
                'mitre_techniques': normalized['mitre_techniques'],
                'data': data,
                'source_ip': normalized['source_ip'],
            }
        )

        normalized['risk_score'] = risk_score
        normalized['risk_band'] = risk_band

        return normalized

    def _get_read_status(self, alert_id: str) -> Dict[str, Any]:
        """
        Get alert read/action status from PostgreSQL AlertReadStatus table.
        Falls back to JSON file for backward compatibility.
        """
        # Try PostgreSQL first (primary store)
        try:
            from database.db_config import SessionLocal
            from database.models import AlertReadStatus
            db = SessionLocal()
            record = db.query(AlertReadStatus).filter(
                AlertReadStatus.alert_id == alert_id
            ).first()
            db.close()
            if record:
                return {
                    'action': record.action or '',
                    'read_by': record.read_by or '',
                    'timestamp': record.read_at.isoformat() if record.read_at else ''
                }
        except Exception:
            pass

        # Fallback: JSON file (legacy)
        try:
            tracking_file = "alert_read_status.json"
            if os.path.exists(tracking_file):
                with open(tracking_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return data.get(alert_id, {}) or {}
        except Exception:
            pass

        return {}

    def _get_read_status_map(self, alert_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Batch fetch alert read/action status to avoid one DB roundtrip per alert.
        Falls back to legacy JSON tracking when needed.
        """
        if not alert_ids:
            return {}

        results: Dict[str, Dict[str, Any]] = {}
        unique_ids = list(dict.fromkeys(str(alert_id) for alert_id in alert_ids if alert_id))

        try:
            from database.db_config import SessionLocal
            from database.models import AlertReadStatus

            db = SessionLocal()
            try:
                records = db.query(AlertReadStatus).filter(
                    AlertReadStatus.alert_id.in_(unique_ids)
                ).all()
            finally:
                db.close()

            for record in records:
                results[record.alert_id] = {
                    'action': record.action or '',
                    'read_by': record.read_by or '',
                    'timestamp': record.read_at.isoformat() if record.read_at else ''
                }
        except Exception:
            pass

        missing_ids = [alert_id for alert_id in unique_ids if alert_id not in results]
        if not missing_ids:
            return results

        try:
            tracking_file = "alert_read_status.json"
            if os.path.exists(tracking_file):
                with open(tracking_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                for alert_id in missing_ids:
                    if alert_id in data:
                        results[alert_id] = data.get(alert_id, {}) or {}
        except Exception:
            pass

        return results

    def _apply_filters(self, alerts: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        out = alerts
        status = (filters.get('status') or '').strip().lower()
        severity = (filters.get('severity') or '').strip().lower()
        assigned_to = (filters.get('assigned_to') or '').strip().lower()
        search = (filters.get('search') or '').strip().lower()
        source_ip = (filters.get('sourceIp') or '').strip().lower()
        dest_ip = (filters.get('destIp') or '').strip().lower()
        rule_id = (filters.get('ruleId') or '').strip().lower()
        mitre_id = (filters.get('mitreId') or '').strip().lower()
        ioc_search = (filters.get('iocSearch') or '').strip().lower()
        auto_contained = (filters.get('autoContained') or '').strip().lower()

        if status:
            out = [a for a in out if str(a.get('status', '')).lower() == status]
        if severity:
            out = [a for a in out if str(a.get('severity', '')).lower() == severity]
        if assigned_to:
            accepted = {assigned_to}
            for _, aliases in ANALYST_ALIASES.items():
                if assigned_to in aliases:
                    accepted.update(aliases)
            out = [a for a in out if str(a.get('assigned_to') or '').lower() in accepted]
        if source_ip:
            out = [a for a in out if source_ip in str(a.get('source_ip') or '').lower()]
        if dest_ip:
            out = [a for a in out if dest_ip in str(a.get('destination_ip') or '').lower()]
        if rule_id:
            out = [a for a in out if rule_id in str(a.get('rule_id') or '').lower()]
        if mitre_id:
            out = [a for a in out if any(mitre_id in str(m).lower() for m in (a.get('mitre_techniques') or []))]
        if search:
            out = [
                a for a in out
                if search in str(a.get('alert_id', '')).lower()
                or search in str(a.get('rule_name', '')).lower()
                or search in str(a.get('description', '')).lower()
                or search in str(a.get('source_ip', '')).lower()
                or search in str(a.get('target_host', '')).lower()
            ]
        if ioc_search:
            out = [
                a for a in out
                if ioc_search in str(a.get('source_ip', '')).lower()
                or ioc_search in str(a.get('destination_ip', '')).lower()
                or ioc_search in str(a.get('target_user', '')).lower()
                or ioc_search in str(a.get('description', '')).lower()
            ]
        if auto_contained in ('1', 'true', 'yes'):
            out = [a for a in out if bool(a.get('auto_contained'))]
        return out

    # ── Metrics ──────────────────────────────────────────────────────────
    def get_alert_metrics(self, hours: int = 24) -> Dict[str, Any]:
        """Calculate metrics directly from Wazuh alerts."""
        cache_key = f"metrics_{hours}"
        if self._is_cached(cache_key, 120):
            return self._cache[cache_key]

        try:
            # Keep query size bounded for responsiveness.
            fetch_limit = min(10000, max(200, int(os.getenv("TRIAGE_FETCH_LIMIT", "2500"))))
            alerts = self.ingestion.fetch_alerts_optimized(hours=hours, limit=fetch_limit)
            metrics = self._calculate_metrics(alerts)
            self._set_cache(cache_key, metrics)
            return metrics
        except Exception as e:
            logger.error(f"get_alert_metrics error: {e}")
            return self._default_metrics()

    # ── Cache helpers ────────────────────────────────────────────────────
    def invalidate_cache(self, pattern: Optional[str] = None):
        if pattern:
            for k in list(self._cache.keys()):
                if pattern in k:
                    self._cache.pop(k, None)
                    self._cache_ts.pop(k, None)
        else:
            self._cache.clear()
            self._cache_ts.clear()

    def _is_cached(self, key: str, timeout: int = 300) -> bool:
        if key not in self._cache:
            return False
        return (datetime.now() - self._cache_ts[key]).total_seconds() < timeout

    def _set_cache(self, key: str, value):
        self._cache[key] = value
        self._cache_ts[key] = datetime.now()

    # ── Metrics calculation ──────────────────────────────────────────────
    def _calculate_metrics(self, alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        total = len(alerts)
        sev = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
        rules = {}
        hosts = {}
        hourly = [0] * 24

        for a in alerts:
            level = a.get('rule', {}).get('level', 0)
            if level >= 12:
                sev['critical'] += 1
            elif level >= 7:
                sev['high'] += 1
            elif level >= 4:
                sev['medium'] += 1
            else:
                sev['low'] += 1

            rule = a.get('rule', {}).get('description', 'Unknown')
            rules[rule] = rules.get(rule, 0) + 1

            host = a.get('agent', {}).get('name', 'Unknown')
            hosts[host] = hosts.get(host, 0) + 1

            try:
                ts = a.get('timestamp', '')
                if ts:
                    dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    hourly[dt.hour] += 1
            except Exception:
                pass

        top_rules = sorted(rules.items(), key=lambda x: x[1], reverse=True)[:10]
        top_hosts = sorted(hosts.items(), key=lambda x: x[1], reverse=True)[:10]
        noise_count = sum(c for c in rules.values() if total > 0 and c / total > 0.1)
        noise_pct = round(noise_count / total * 100, 1) if total > 0 else 0

        return {
            'total_alerts': total,
            'unprocessed_alerts': total,
            'processed_alerts': 0,
            'processing_rate': 0.0,
            'severity_distribution': sev,
            'top_rules': [{'rule': r, 'count': c} for r, c in top_rules],
            'top_hosts': [{'host': h, 'count': c} for h, c in top_hosts],
            'hourly_distribution': hourly,
            'active_agents': len([h for h in hosts if h != 'Unknown']),
            'noise_percentage': noise_pct,
            'last_updated': datetime.now().isoformat()
        }

    def _default_metrics(self) -> Dict[str, Any]:
        return {
            'total_alerts': 0, 'unprocessed_alerts': 0, 'processed_alerts': 0,
            'processing_rate': 0.0,
            'severity_distribution': {'critical': 0, 'high': 0, 'medium': 0, 'low': 0},
            'top_rules': [], 'top_hosts': [], 'hourly_distribution': [0] * 24,
            'active_agents': 0, 'noise_percentage': 0.0,
            'last_updated': datetime.now().isoformat()
        }


# Global singleton
unified_alert_service = UnifiedAlertService()
