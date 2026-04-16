#!/usr/bin/env python3
"""Find first page with alerts"""
import requests

BASE_URL = "http://192.168.3.48:5000"

print("🔍 Finding first page with alerts...")

for page in range(1, 120):
    response = requests.get(f"{BASE_URL}/api/alerts?page={page}&page_size=50", timeout=10)
    if response.status_code == 200:
        data = response.json()
        if data.get('success'):
            alerts = data.get('alerts', [])
            if len(alerts) > 0:
                print(f"\n✅ First page with alerts: Page {page}")
                print(f"   Alerts on this page: {len(alerts)}")
                print(f"   First alert: {alerts[0].get('rule_name', 'Unknown')[:60]}")
                print(f"\n📊 This means:")
                print(f"   - Pages 1-{page-1}: Empty (marked as false positive)")
                print(f"   - Page {page}: First active alerts")
                break
else:
    print("❌ No alerts found in any page")