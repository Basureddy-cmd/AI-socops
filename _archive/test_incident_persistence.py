#!/usr/bin/env python3
"""
Test script to verify incidents are being persisted to database
"""
import sys
import os
from datetime import datetime, timedelta

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from processors.correlation_engine import CorrelationEngine
from processors.alert_enrichment import AlertEnrichment
from services.incident_manager import IncidentManager
from database.db_config import get_db_session
from database.models import Incident

def test_incident_persistence():
    """Test that correlation engine persists incidents to database"""
    
    print("=" * 80)
    print("TEST: Incident Persistence in Correlation Engine")
    print("=" * 80)
    
    # Initialize services
    correlation_engine = CorrelationEngine()
    enrichment = AlertEnrichment()
    incident_manager = IncidentManager()
    
    # Create sample alerts (SSH brute force pattern)
    sample_alerts = [
        {
            'id': f'alert-{i}',
            'timestamp': (datetime.utcnow() - timedelta(minutes=5-i)).isoformat(),
            'rule': {
                'id': '5710',
                'description': 'SSH non-existent user',
                'level': 5,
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
            }
        }
        for i in range(15)  # 15 alerts to exceed threshold
    ]
    
    print(f"\n1. Created {len(sample_alerts)} sample SSH brute force alerts")
    
    # Enrich alerts (this adds attack_type)
    print(f"2. Enriching alerts...")
    enriched_alerts = enrichment.enrich_alerts_batch(sample_alerts)
    print(f"   Enriched {len(enriched_alerts)} alerts")
    
    # Verify attack_type was added
    attack_types = set(a.get('attack_type') for a in enriched_alerts if a.get('attack_type'))
    print(f"   Attack types found: {attack_types}")
    
    # Get incident count before correlation
    with get_db_session() as session:
        incidents_before = session.query(Incident).count()
        print(f"3. Incidents in database BEFORE correlation: {incidents_before}")
    
    # Run correlation engine
    print(f"\n4. Running correlation engine...")
    incidents = correlation_engine.correlate_alerts(enriched_alerts)
    print(f"   Correlation returned {len(incidents)} incident(s)")
    
    if incidents:
        for inc in incidents:
            print(f"   - Incident ID: {inc.get('incident_id', 'N/A')}")
            print(f"     Title: {inc.get('title')}")
            print(f"     Severity: {inc.get('severity')}")
            print(f"     Risk Score: {inc.get('risk_score')}")
            print(f"     Alert Count: {inc.get('alert_count')}")
    
    # Get incident count after correlation
    with get_db_session() as session:
        incidents_after = session.query(Incident).count()
        print(f"\n5. Incidents in database AFTER correlation: {incidents_after}")
        
        # Verify incidents were persisted
        if incidents_after > incidents_before:
            new_incidents = incidents_after - incidents_before
            print(f"   ✓ SUCCESS: {new_incidents} incident(s) persisted to database!")
            
            # Get the new incidents
            db_incidents = session.query(Incident).order_by(Incident.created_at.desc()).limit(new_incidents).all()
            print(f"\n6. Persisted incident details:")
            for db_inc in db_incidents:
                print(f"   - ID: {db_inc.incident_id}")
                print(f"     Status: {db_inc.status}")
                print(f"     Severity: {db_inc.severity}")
                print(f"     Risk Score: {db_inc.risk_score}")
                print(f"     Alert Count: {db_inc.alert_count}")
                print(f"     Created: {db_inc.created_at}")
        else:
            print(f"   ✗ FAILURE: No incidents persisted to database!")
            print(f"   Expected at least 1 new incident, but database count unchanged")
            return False
    
    print("\n" + "=" * 80)
    print("TEST PASSED: Incidents are being persisted correctly!")
    print("=" * 80)
    return True

if __name__ == '__main__':
    try:
        success = test_incident_persistence()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ TEST FAILED WITH ERROR:")
        print(f"  {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
