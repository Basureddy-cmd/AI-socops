"""
Production smoke checks for critical SOC APIs.

Usage:
  python backend/tests/smoke_api.py

Environment:
  SMOKE_BASE_URL (optional): defaults to http://localhost:5000
"""
import os
import sys
import requests


BASE_URL = os.getenv("SMOKE_BASE_URL", "http://localhost:5000").rstrip("/")
TIMEOUT = float(os.getenv("SMOKE_TIMEOUT_SEC", "15"))


def check(name, path, allowed=(200,)):
    try:
        resp = requests.get(f"{BASE_URL}{path}", timeout=TIMEOUT)
        ok = resp.status_code in allowed
        print(("PASS" if ok else "FAIL"), name, f"status={resp.status_code}")
        return ok
    except Exception as exc:
        print("FAIL", name, f"error={exc}")
        return False


def main():
    checks = [
        ("health", "/api/system/health", (200,)),
        ("alerts triage", "/api/unified/alerts/triage?page=1&page_size=5&timeRange=1h", (200,)),
        ("triage metrics", "/api/analytics/triage-metrics?timeRange=1h", (200,)),
        ("threat map", "/api/analytics/threat-map?timeRange=1h", (200,)),
        ("active incidents", "/api/incidents/active?page=1&page_size=5", (200,)),
        ("analyst roster", "/api/analyst-workload/analysts", (200,)),
        ("runtime metrics", "/api/system/runtime-metrics", (200,)),
        ("rag stats", "/api/rag/stats", (200, 503)),
    ]

    failures = 0
    for name, path, allowed in checks:
        if not check(name, path, allowed):
            failures += 1

    print(f"\nSMOKE RESULT: total={len(checks)} failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
