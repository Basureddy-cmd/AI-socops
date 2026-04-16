import requests
r = requests.get('http://192.168.3.48:5000/api/wazuh/stats')
stats = r.json()['stats']
print('🎯 Wazuh Integration Status:')
print(f'   Total alerts: {stats["total_alerts"]}')
print(f'   Active: {stats["integration_active"]}')
print(f'   By severity: {stats["alerts_by_severity"]}')
if stats.get('last_alert'):
    last = stats['last_alert']
    print(f'   Last alert: {last["alert_id"]} ({last["severity"]})')

# Check current alerts
alerts_r = requests.get('http://192.168.3.48:5000/api/alerts?page=1&page_size=5')
if alerts_r.status_code == 200:
    alerts_data = alerts_r.json()
    alerts = alerts_data.get('alerts', [])
    print(f'\n📋 Current triage queue: {len(alerts)} alerts')
    for alert in alerts[:3]:
        print(f'   - {alert["alert_id"]} - {alert.get("rule_name", "N/A")} ({alert.get("severity", "N/A")})')
else:
    print(f'\n❌ Triage queue error: {alerts_r.status_code}')