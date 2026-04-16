#!/usr/bin/env python3
"""
Debug script to understand why correlation engine isn't creating incidents
"""
import sys
import os
from datetime import datetime, timedelta

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from processors.correlation_engine import CorrelationEngine

def debug_correlation():
    """Debug correlation engine"""
    
    print("=" * 80)
    print("DEBUG: Correlation Engine Alert Processing")
    print("=" * 80)
    
    correlation_engine = CorrelationEngine()
    
    # Create sample alerts
    sample_alerts = [
        {
            'id': f'alert-{i}',
            'timestamp': (datetime.utcnow() - timedelta(minutes=5-i)).isoformat(),
            'rule': {
                'id': '5710',
                'description': 'SSH non-existent user',
                'mitre': {
                    'technique': ['T1110.001'],
                    'tactic': ['Credential Access']
                }
            },
            'data': {
                'srcip': '192.168.1.100',
                'dstip': '10.0.0.50',
                'dstport': '22'
            },
            'agent': {
                'name': 'web-server-01'
            },
            'risk_score': 75
        }
        for i in range(15)
    ]
    
    print(f"\n1. Created {len(sample_alerts)} sample alerts")
    print(f"   Sample alert structure:")
    print(f"   {sample_alerts[0]}")
    
    # Check attack type grouping
    print(f"\n2. Checking attack type grouping...")
    attack_groups = correlation_engine._group_by_attack_type(sample_alerts)
    print(f"   Attack groups found: {list(attack_groups.keys())}")
    for attack_type, alerts in attack_groups.items():
        print(f"   - {attack_type}: {len(alerts)} alerts")
    
    # Check time window
    print(f"\n3. Checking time window configuration...")
    time_window = correlation_engine._get_time_window('ssh_brute_force')
    print(f"   SSH brute force time window: {time_window} seconds")
    
    # Check minimum threshold
    print(f"\n4. Checking minimum threshold...")
    min_threshold = correlation_engine._get_min_threshold('ssh_brute_force')
    print(f"   SSH brute force minimum threshold: {min_threshold} alerts")
    
    # Run correlation
    print(f"\n5. Running correlation engine...")
    incidents = correlation_engine.correlate_alerts(sample_alerts)
    print(f"   Incidents returned: {len(incidents)}")
    
    if incidents:
        for inc in incidents:
            print(f"   - {inc.get('incident_id')}: {inc.get('title')}")
    else:
        print(f"   No incidents created - checking why...")
        
        # Manual check
        if 'ssh_brute_force' in attack_groups:
            ssh_alerts = attack_groups['ssh_brute_force']
            print(f"\n   SSH alerts found: {len(ssh_alerts)}")
            print(f"   Minimum threshold: {min_threshold}")
            print(f"   Meets threshold: {len(ssh_alerts) >= min_threshold}")

if __name__ == '__main__':
    try:
        debug_correlation()
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
