"""
Soak test runner for critical APIs.

Usage:
  python backend/scripts/soak_test.py --hours 24 --interval-sec 15
"""
import argparse
import json
import time
from datetime import datetime

import requests


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:5000")
    parser.add_argument("--hours", type=float, default=24.0)
    parser.add_argument("--interval-sec", type=float, default=15.0)
    parser.add_argument("--out", default="soak_results.jsonl")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    deadline = time.time() + (args.hours * 3600.0)
    endpoints = [
        "/api/system/health",
        "/api/system/runtime-metrics",
        "/api/unified/alerts/triage?page=1&page_size=5&timeRange=1h",
        "/api/analytics/triage-metrics?timeRange=1h",
        "/api/analytics/threat-map?timeRange=1h",
        "/api/incidents/active?page=1&page_size=5",
    ]

    print(f"Starting soak test for {args.hours}h, writing to {args.out}")
    with open(args.out, "a", encoding="utf-8") as f:
        while time.time() < deadline:
            for ep in endpoints:
                ts = datetime.utcnow().isoformat() + "Z"
                start = time.perf_counter()
                status = None
                ok = False
                err = None
                try:
                    resp = requests.get(base + ep, timeout=15)
                    status = resp.status_code
                    ok = status < 500
                except Exception as exc:
                    err = str(exc)
                elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
                rec = {
                    "timestamp": ts,
                    "endpoint": ep,
                    "ok": ok,
                    "status": status,
                    "latency_ms": elapsed_ms,
                    "error": err,
                }
                f.write(json.dumps(rec) + "\n")
                f.flush()
            time.sleep(max(1.0, args.interval_sec))

    print("Soak test completed.")


if __name__ == "__main__":
    main()
