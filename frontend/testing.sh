#!/bin/bash
# Run this on your Wazuh server to check if the other app is really working

echo "Checking if other Wazuh integrations are actually working"
echo "========================================================"

echo "1. All integrations in ossec.conf:"
echo "--------------------------------"
grep -A 5 -B 1 "<name>" /var/ossec/etc/ossec.conf | grep -A 5 -B 1 "integration"

echo ""
echo "2. Integration logs (last 50 lines):"
echo "-----------------------------------"
if [ -f "/var/ossec/logs/integrations.log" ]; then
    tail -n 50 /var/ossec/logs/integrations.log
else
    echo "No integration log file found"
fi

echo ""
echo "3. Recent Wazuh alerts (to see if any integrations are working):"
echo "---------------------------------------------------------------"
if [ -f "/var/ossec/logs/alerts/alerts.log" ]; then
    echo "Recent alerts count: $(tail -n 100 /var/ossec/logs/alerts/alerts.log | grep -c 'Rule:')"
    echo "Sample recent alerts:"
    tail -n 20 /var/ossec/logs/alerts/alerts.log | grep -A 2 -B 2 "Rule:"
else
    echo "No alerts log file found"
fi

echo ""
echo "4. Check if any integration processes are running:"
echo "------------------------------------------------"
ps aux | grep -i integration | grep -v grep

echo ""
echo "5. Check network connections from this server:"
echo "--------------------------------------------"
netstat -an | grep :5000 || echo "No connections to port 5000"
netstat -an | grep :8080 || echo "No connections to port 8080"