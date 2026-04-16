# Production Readiness Checklist

This document tracks the 6 pre-production items and the implementation artifacts added in this repo.

## 1) Full UAT cycle (browser-level)

Status: **Manual execution required**

- Use analyst account and admin account.
- Validate end-to-end:
  - Alert triage filters and actions (`Assign to me`, `Raise Incident`, `False Positive`, `Ignore`)
  - Incident assignment and strict status flow
  - Incident detail tabs and timeline updates
  - Settings integration tests and RAG test panel
- Record pass/fail with screenshots and timestamps.

## 2) Smoke tests + CI

Status: **Implemented**

- Smoke test script: `backend/tests/smoke_api.py`
- CI workflow: `.github/workflows/backend-smoke.yml`
- CI steps:
  - install backend deps
  - compile backend
  - start backend
  - run smoke checks

Run locally:

```bash
python backend/tests/smoke_api.py
```

## 3) Secrets env-only + rotation

Status: **Partially implemented (code hardening done, rotation is ops task)**

- Hardcoded credentials removed from:
  - `backend/core/wazuh_client.py`
  - `backend/services/alert_management_service.py`
  - `backend/processors/correlation_engine.py`
- Required env vars:
  - `WAZUH_MANAGER_URL`
  - `WAZUH_INDEXER_URL`
  - `WAZUH_API_USER`
  - `WAZUH_API_PASSWORD`
  - `WAZUH_INDEXER_USER`
  - `WAZUH_INDEXER_PASSWORD`
  - `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
  - `DATABASE_URL`
  - Threat intel keys (`VIRUSTOTAL_API_KEY`, `ABUSEIPDB_API_KEY`, `OTX_API_KEY`)

Rotation steps:

1. Rotate keys/passwords in upstream systems (Wazuh, DB, TI providers, SMTP).
2. Update secret store / `.env` on deployment target.
3. Restart backend.
4. Run `python backend/tests/smoke_api.py`.

## 4) DB backup + rollback

Status: **Implemented**

- Backup script: `backend/scripts/db_backup.py`
- Restore script: `backend/scripts/db_restore.py`

Backup:

```bash
python backend/scripts/db_backup.py
```

Restore:

```bash
python backend/scripts/db_restore.py --file backups/soc_backup_YYYYMMDD_HHMMSSZ.dump
```

Recommended deploy flow:

1. Take pre-deploy backup.
2. Apply migrations.
3. Run smoke tests.
4. If failed, restore backup and redeploy previous app artifact.

## 5) Runtime monitoring

Status: **Implemented (baseline)**

- New endpoint: `GET /api/system/runtime-metrics`
- Metrics exposed:
  - request totals
  - 2xx/4xx/5xx counts
  - 5xx rate
  - avg/p50/p95 latency (rolling samples)
  - uptime

Hook this endpoint into your monitoring stack (Prometheus/Grafana/ELK/custom agent).

## 6) 24-hour soak test

Status: **Implemented (runner), execution pending**

- Runner: `backend/scripts/soak_test.py`

Run:

```bash
python backend/scripts/soak_test.py --hours 24 --interval-sec 15 --out soak_results.jsonl
```

Suggested acceptance criteria:

- 5xx error rate < 1%
- p95 latency < agreed SLO
- no crash/restart loops
- stable RAG and threat-map endpoint health
