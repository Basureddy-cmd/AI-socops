"""
Correlation Runner
Background service: Wazuh alerts → Correlation Engine → Incidents (PostgreSQL)
Runs every 5 minutes automatically.

Uses direct SQLAlchemy writes to bypass the legacy IncidentManager interface.
"""
import threading
import time
import logging
import hashlib
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)

_running = False
_thread = None


def _save_incident_direct(incident_dict: dict) -> bool:
    """
    Save a correlated incident directly via SQLAlchemy.
    Bypasses the legacy IncidentManager which has interface mismatches.
    Returns True if saved (new), False if duplicate/error.
    """
    try:
        from database.db_config import SessionLocal
        from database.models import Incident, IncidentTimeline
        from sqlalchemy.exc import IntegrityError

        db = SessionLocal()
        try:
            # Check for existing incident with same fingerprint (deduplication)
            fingerprint = incident_dict.get('attack_fingerprint', '')
            existing = db.query(Incident).filter(
                Incident.attack_fingerprint == fingerprint,
                Incident.status.notin_(['Closed', 'FalsePositive'])
            ).first()

            if existing:
                # Update alert count and last_alert_at
                existing.alert_count = (existing.alert_count or 0) + incident_dict.get('alert_count', 0)
                existing.last_alert_at = datetime.utcnow()
                existing.updated_at = datetime.utcnow()
                db.commit()
                logger.info(f"[CorrelationRunner] Updated existing incident {existing.incident_id}")
                return False  # Not new

            # Generate unique incident ID
            year = datetime.utcnow().year
            last = db.query(Incident).filter(
                Incident.incident_id.like(f'INC-{year}-%')
            ).order_by(Incident.incident_id.desc()).first()
            next_num = int(last.incident_id.split('-')[-1]) + 1 if last else 1
            incident_id = f"INC-{year}-{next_num:06d}"

            attack_type = str(incident_dict.get('attack_type', 'unknown'))[:50]
            title = str(incident_dict.get('title', f'Security Incident: {attack_type}'))[:255]

            new_incident = Incident(
                incident_id=incident_id,
                title=title,
                description=incident_dict.get('description', ''),
                attack_type=attack_type,
                attack_fingerprint=fingerprint,
                severity=incident_dict.get('severity', 'Medium'),
                priority=incident_dict.get('severity', 'Medium'),
                confidence_score=int(incident_dict.get('confidence_score', 70)),
                risk_score=int(incident_dict.get('risk_score', 50)),
                status='New',
                assigned_to=None,
                mitre_techniques=incident_dict.get('mitre_techniques', []),
                mitre_tactics=incident_dict.get('mitre_tactics', []),
                first_alert_at=incident_dict.get('first_alert_at') or datetime.utcnow(),
                last_alert_at=incident_dict.get('last_alert_at') or datetime.utcnow(),
                alert_count=incident_dict.get('alert_count', 1)
            )
            db.add(new_incident)
            db.flush()

            db.add(IncidentTimeline(
                incident_id=incident_id,
                event_type='incident_created',
                description=f'Auto-created by correlation engine: {attack_type}',
                actor='correlation_engine'
            ))
            db.commit()
            logger.info(f"[CorrelationRunner] Created incident {incident_id}: {title}")
            return True

        except IntegrityError:
            db.rollback()
            logger.debug(f"[CorrelationRunner] Duplicate incident skipped (fingerprint={fingerprint[:16]})")
            return False
        except Exception as e:
            db.rollback()
            logger.error(f"[CorrelationRunner] DB save error: {e}")
            return False
        finally:
            db.close()

    except Exception as e:
        logger.error(f"[CorrelationRunner] _save_incident_direct error: {e}")
        return False


def run_correlation_cycle():
    """
    One full cycle:
    1. Fetch recent alerts from Wazuh
    2. Normalize + enrich them (assigns attack_type)
    3. Group by attack_type + entity + time window
    4. Save new incidents directly to PostgreSQL
    5. Feed RAG vector DB
    """
    try:
        logger.info("[CorrelationRunner] Starting correlation cycle...")

        from services.ingestion_service import IngestionService
        raw_alerts = IngestionService().fetch_alerts_optimized(hours=1, limit=500)

        if not raw_alerts:
            logger.info("[CorrelationRunner] No alerts from Wazuh.")
            return

        logger.info(f"[CorrelationRunner] Fetched {len(raw_alerts)} alerts")

        # Normalize
        from processors.log_normalizer import LogNormalizer
        normalizer = LogNormalizer()
        normalized = [normalizer.normalize_alert(a) for a in raw_alerts if a]
        normalized = [n for n in normalized if n]

        if not normalized:
            logger.info("[CorrelationRunner] No alerts after normalization.")
            return

        # Enrich — assigns attack_type, risk_score
        try:
            from processors.alert_enrichment import AlertEnrichment
            enriched = AlertEnrichment().enrich_alerts_batch(normalized)
        except Exception as e:
            logger.warning(f"[CorrelationRunner] Enrichment skipped: {e}")
            enriched = normalized

        # Count attack types for logging
        from collections import Counter
        attack_counts = Counter(a.get('attack_type') for a in enriched if a.get('attack_type'))
        logger.info(f"[CorrelationRunner] Attack types: {dict(attack_counts.most_common(5))}")

        # Run correlation engine (groups alerts into incidents)
        # Use direct save to bypass legacy IncidentManager
        incidents_created = 0
        try:
            from processors.correlation_engine import CorrelationEngine
            engine = CorrelationEngine()

            # Monkey-patch the incident_manager.create_incident to use our direct save
            class _DirectSaveManager:
                def find_incident_by_fingerprint(self, fingerprint, time_window_hours=24, exclude_statuses=None):
                    try:
                        from database.db_config import SessionLocal
                        from database.models import Incident
                        db = SessionLocal()
                        q = db.query(Incident).filter(Incident.attack_fingerprint == fingerprint)
                        if exclude_statuses:
                            q = q.filter(Incident.status.notin_(exclude_statuses))
                        result = q.first()
                        db.close()
                        return result
                    except Exception:
                        return None

                def create_incident(self, incident_data, alert_ids):
                    saved = _save_incident_direct(incident_data)
                    if saved:
                        # Return a minimal object the engine expects
                        class _FakeIncident:
                            incident_id = incident_data.get('title', 'unknown')[:20]
                            confidence_score = incident_data.get('confidence_score', 70)
                            risk_score = incident_data.get('risk_score', 50)
                            severity = incident_data.get('severity', 'Medium')
                        return _FakeIncident()
                    return None

                def update_incident_with_new_alerts(self, incident_id, new_alerts, alert_ids):
                    return None  # Handled in _save_incident_direct

            engine.incident_manager = _DirectSaveManager()
            correlated = engine.correlate_alerts(enriched)
            incidents_created = len([i for i in correlated if i])

        except Exception as e:
            logger.error(f"[CorrelationRunner] Correlation engine error: {e}", exc_info=True)

        logger.info(f"[CorrelationRunner] Done. {incidents_created} incidents created/updated.")

        # Feed RAG vector DB
        try:
            import requests as req
            resp = req.post("http://localhost:8000/ingest",
                            json={"hours": 1}, timeout=30)
            if resp.status_code == 200:
                result = resp.json()
                logger.info(f"[CorrelationRunner] RAG ingested: {result.get('documents_added', 0)} docs")
        except Exception as rag_err:
            logger.debug(f"[CorrelationRunner] RAG ingest skipped: {rag_err}")

    except Exception as e:
        logger.error(f"[CorrelationRunner] Cycle error: {e}", exc_info=True)


def _loop(interval_seconds=300):
    global _running
    logger.info(f"[CorrelationRunner] Started. Interval: {interval_seconds}s")
    while _running:
        run_correlation_cycle()
        for _ in range(interval_seconds):
            if not _running:
                break
            time.sleep(1)
    logger.info("[CorrelationRunner] Stopped.")


def start(interval_seconds=300):
    global _running, _thread
    if _running:
        return
    _running = True
    _thread = threading.Thread(target=_loop, args=(interval_seconds,), daemon=True)
    _thread.start()
    logger.info("[CorrelationRunner] Background thread started.")


def stop():
    global _running
    _running = False
