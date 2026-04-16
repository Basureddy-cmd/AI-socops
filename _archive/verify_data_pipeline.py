#!/usr/bin/env python3
"""
SOC Data Pipeline Verification Script
Ensures data integrity from Wazuh → Backend → Frontend

This script validates the complete data flow and identifies any inconsistencies
or missing data that could affect SOC operations.
"""
import sys
import os
import json
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import sqlite3

# Add backend to path
sys.path.append('backend')

class SOCDataPipelineValidator:
    """Validates the complete SOC data pipeline"""
    
    def __init__(self):
        self.backend_url = "http://localhost:5000"
        self.validation_results = {
            'pipeline_health': {},
            'data_consistency': {},
            'api_endpoints': {},
            'frontend_data': {},
            'issues_found': [],
            'recommendations': []
        }
    
    def validate_complete_pipeline(self) -> Dict[str, Any]:
        """Run complete pipeline validation"""
        print("🔍 SOC Data Pipeline Validation")
        print("=" * 60)
        
        # Step 1: Validate backend services
        self._validate_backend_services()
        
        # Step 2: Validate database integrity
        self._validate_database_integrity()
        
        # Step 3: Validate API endpoints
        self._validate_api_endpoints()
        
        # Step 4: Validate data consistency
        self._validate_data_consistency()
        
        # Step 5: Validate processing engines
        self._validate_processing_engines()
        
        # Step 6: Generate recommendations
        self._generate_recommendations()
        
        return self.validation_results
    
    def _validate_backend_services(self):
        """Validate backend services are running and accessible"""
        print("\n🔧 Validating Backend Services...")
        
        try:
            response = requests.get(f"{self.backend_url}/api/health", timeout=5)
            if response.status_code == 200:
                print("✅ Backend API accessible")
                self.validation_results['pipeline_health']['backend_api'] = True
            else:
                print(f"⚠️  Backend API returned status {response.status_code}")
                self.validation_results['pipeline_health']['backend_api'] = False
                self.validation_results['issues_found'].append("Backend API not responding correctly")
        except requests.exceptions.ConnectionError:
            print("❌ Backend API not accessible - is the server running?")
            self.validation_results['pipeline_health']['backend_api'] = False
            self.validation_results['issues_found'].append("Backend API connection failed")
        except Exception as e:
            print(f"❌ Backend API error: {e}")
            self.validation_results['pipeline_health']['backend_api'] = False
            self.validation_results['issues_found'].append(f"Backend API error: {e}")
    
    def _validate_database_integrity(self):
        """Validate database structure and data integrity"""
        print("\n🗄️  Validating Database Integrity...")
        
        try:
            # Check if database exists and has expected tables
            from database.db_config import get_db_session
            
            db = get_db_session()
            
            # Check for key tables - using raw SQL since we're dealing with SQLite for incidents
            # but also checking PostgreSQL tables
            try:
                # Try SQLite first (for incidents)
                import sqlite3
                sqlite_conn = sqlite3.connect('backend/soc_intelligence.db')
                cursor = sqlite_conn.cursor()
                
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                sqlite_tables = [row[0] for row in cursor.fetchall()]
                
                expected_sqlite_tables = [
                    'incidents', 'incident_alerts', 'incident_timeline',
                    'time_window_configs', 'false_positive_patterns'
                ]
                
                missing_sqlite_tables = set(expected_sqlite_tables) - set(sqlite_tables)
                if missing_sqlite_tables:
                    print(f"⚠️  Missing SQLite tables: {missing_sqlite_tables}")
                    self.validation_results['issues_found'].append(f"Missing SQLite tables: {missing_sqlite_tables}")
                else:
                    print("✅ All expected SQLite tables present")
                
                # Check data integrity in SQLite
                self._check_sqlite_data_integrity(cursor)
                
                sqlite_conn.close()
                
                # Also check PostgreSQL connection
                try:
                    # Test PostgreSQL connection
                    result = db.execute("SELECT 1").fetchone()
                    print("✅ PostgreSQL connection working")
                except Exception as e:
                    print(f"⚠️  PostgreSQL connection issue: {e}")
                    self.validation_results['issues_found'].append(f"PostgreSQL connection: {e}")
                
                db.close()
                self.validation_results['pipeline_health']['database'] = len(missing_sqlite_tables) == 0
                
            except Exception as e:
                print(f"⚠️  Database table check error: {e}")
                self.validation_results['issues_found'].append(f"Database table check: {e}")
                self.validation_results['pipeline_health']['database'] = False
            
        except Exception as e:
            print(f"❌ Database validation error: {e}")
            self.validation_results['pipeline_health']['database'] = False
            self.validation_results['issues_found'].append(f"Database error: {e}")
    
    def _check_sqlite_data_integrity(self, cursor):
        """Check data integrity within SQLite database"""
        print("  Checking SQLite data integrity...")
        
        # Check for orphaned records
        try:
            cursor.execute("""
                SELECT COUNT(*) FROM incident_alerts ia 
                LEFT JOIN incidents i ON ia.incident_id = i.incident_id 
                WHERE i.incident_id IS NULL
            """)
            orphaned_alerts = cursor.fetchone()[0]
            
            if orphaned_alerts > 0:
                print(f"⚠️  Found {orphaned_alerts} orphaned alert records")
                self.validation_results['issues_found'].append(f"{orphaned_alerts} orphaned alert records")
            else:
                print("✅ No orphaned alert records found")
        except Exception as e:
            print(f"⚠️  Could not check orphaned records: {e}")
        
        # Check for incidents without alerts
        try:
            cursor.execute("""
                SELECT COUNT(*) FROM incidents i 
                LEFT JOIN incident_alerts ia ON i.incident_id = ia.incident_id 
                WHERE ia.incident_id IS NULL
            """)
            empty_incidents = cursor.fetchone()[0]
            
            if empty_incidents > 0:
                print(f"⚠️  Found {empty_incidents} incidents without alerts")
                self.validation_results['issues_found'].append(f"{empty_incidents} incidents without alerts")
            else:
                print("✅ All incidents have associated alerts")
        except Exception as e:
            print(f"⚠️  Could not check empty incidents: {e}")
    
    def _check_data_integrity(self, cursor):
        """Check data integrity within database"""
        print("  Checking data integrity...")
        
        # Check for orphaned records
        try:
            cursor.execute("""
                SELECT COUNT(*) FROM incident_alerts ia 
                LEFT JOIN incidents i ON ia.incident_id = i.incident_id 
                WHERE i.incident_id IS NULL
            """)
            orphaned_alerts = cursor.fetchone()[0]
            
            if orphaned_alerts > 0:
                print(f"⚠️  Found {orphaned_alerts} orphaned alert records")
                self.validation_results['issues_found'].append(f"{orphaned_alerts} orphaned alert records")
            else:
                print("✅ No orphaned alert records found")
        except Exception as e:
            print(f"⚠️  Could not check orphaned records: {e}")
        
        # Check for incidents without alerts
        try:
            cursor.execute("""
                SELECT COUNT(*) FROM incidents i 
                LEFT JOIN incident_alerts ia ON i.incident_id = ia.incident_id 
                WHERE ia.incident_id IS NULL
            """)
            empty_incidents = cursor.fetchone()[0]
            
            if empty_incidents > 0:
                print(f"⚠️  Found {empty_incidents} incidents without alerts")
                self.validation_results['issues_found'].append(f"{empty_incidents} incidents without alerts")
            else:
                print("✅ All incidents have associated alerts")
        except Exception as e:
            print(f"⚠️  Could not check empty incidents: {e}")
    
    def _validate_api_endpoints(self):
        """Validate all critical API endpoints"""
        print("\n🌐 Validating API Endpoints...")
        
        critical_endpoints = [
            '/api/dashboard/overview',
            '/api/incidents/active',
            '/api/alerts/recent',
            '/api/mitre/techniques',
            '/api/assets/summary',
            '/api/vulnerabilities/summary'
        ]
        
        endpoint_results = {}
        
        for endpoint in critical_endpoints:
            try:
                response = requests.get(f"{self.backend_url}{endpoint}", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    endpoint_results[endpoint] = {
                        'status': 'success',
                        'response_size': len(str(data)),
                        'has_data': len(data) > 0 if isinstance(data, (list, dict)) else True
                    }
                    print(f"✅ {endpoint} - OK ({len(str(data))} bytes)")
                else:
                    endpoint_results[endpoint] = {
                        'status': 'error',
                        'status_code': response.status_code
                    }
                    print(f"❌ {endpoint} - Status {response.status_code}")
                    self.validation_results['issues_found'].append(f"API endpoint {endpoint} returned {response.status_code}")
            except Exception as e:
                endpoint_results[endpoint] = {
                    'status': 'error',
                    'error': str(e)
                }
                print(f"❌ {endpoint} - Error: {e}")
                self.validation_results['issues_found'].append(f"API endpoint {endpoint} failed: {e}")
        
        self.validation_results['api_endpoints'] = endpoint_results
        
        # Calculate API health percentage
        successful_endpoints = sum(1 for result in endpoint_results.values() if result['status'] == 'success')
        api_health_percentage = (successful_endpoints / len(critical_endpoints)) * 100
        self.validation_results['pipeline_health']['api_endpoints'] = api_health_percentage
        
        print(f"📊 API Health: {api_health_percentage:.1f}% ({successful_endpoints}/{len(critical_endpoints)} endpoints working)")
    
    def _validate_data_consistency(self):
        """Validate data consistency across different components"""
        print("\n🔗 Validating Data Consistency...")
        
        try:
            # Get data from different endpoints and check consistency
            dashboard_data = self._get_api_data('/api/dashboard/overview')
            incidents_data = self._get_api_data('/api/incidents/active')
            
            if dashboard_data and incidents_data:
                # Check if dashboard incident count matches actual incidents
                dashboard_incident_count = dashboard_data.get('total_incidents', 0)
                actual_incident_count = len(incidents_data.get('incidents', []))
                
                if dashboard_incident_count == actual_incident_count:
                    print(f"✅ Incident count consistent: {dashboard_incident_count}")
                else:
                    print(f"⚠️  Incident count mismatch: Dashboard={dashboard_incident_count}, Actual={actual_incident_count}")
                    self.validation_results['issues_found'].append(f"Incident count mismatch: Dashboard={dashboard_incident_count}, Actual={actual_incident_count}")
                
                self.validation_results['data_consistency']['incident_count'] = {
                    'dashboard': dashboard_incident_count,
                    'actual': actual_incident_count,
                    'consistent': dashboard_incident_count == actual_incident_count
                }
            
            # Validate MITRE data consistency
            self._validate_mitre_consistency()
            
        except Exception as e:
            print(f"❌ Data consistency validation error: {e}")
            self.validation_results['issues_found'].append(f"Data consistency error: {e}")
    
    def _validate_mitre_consistency(self):
        """Validate MITRE ATT&CK data consistency"""
        print("  Checking MITRE ATT&CK data consistency...")
        
        try:
            mitre_data = self._get_api_data('/api/mitre/techniques')
            
            if mitre_data:
                techniques = mitre_data.get('techniques', [])
                
                # Check for valid MITRE technique IDs
                valid_technique_pattern = r'^T\d{4}(\.\d{3})?$'
                import re
                
                invalid_techniques = []
                for technique in techniques:
                    technique_id = technique.get('technique_id', '')
                    if not re.match(valid_technique_pattern, technique_id):
                        invalid_techniques.append(technique_id)
                
                if invalid_techniques:
                    print(f"⚠️  Found {len(invalid_techniques)} invalid MITRE technique IDs")
                    self.validation_results['issues_found'].append(f"Invalid MITRE technique IDs: {invalid_techniques[:5]}")
                else:
                    print(f"✅ All {len(techniques)} MITRE techniques have valid IDs")
                
                self.validation_results['data_consistency']['mitre_techniques'] = {
                    'total': len(techniques),
                    'invalid': len(invalid_techniques),
                    'valid_percentage': ((len(techniques) - len(invalid_techniques)) / len(techniques) * 100) if techniques else 0
                }
        
        except Exception as e:
            print(f"⚠️  MITRE consistency check failed: {e}")
    
    def _validate_processing_engines(self):
        """Validate processing engines are working correctly"""
        print("\n⚙️  Validating Processing Engines...")
        
        try:
            # Test alert enrichment
            from processors.alert_enrichment import AlertEnrichment
            from config.threat_intelligence_config import get_threat_intelligence_config
            
            config = get_threat_intelligence_config()
            enrichment = AlertEnrichment(config)
            
            # Test with sample alert
            sample_alert = {
                'id': 'validation-test',
                'timestamp': datetime.utcnow().isoformat(),
                'rule': {'id': '5710', 'level': 10, 'description': 'Test alert'},
                'agent': {'name': 'test-host'},
                'data': {'srcip': '8.8.8.8'}
            }
            
            enriched = enrichment.enrich_alert(sample_alert)
            
            # Check if enrichment worked
            required_fields = ['attack_type', 'risk_score', 'enhanced_risk_score', 'enrichment_metadata']
            missing_fields = [field for field in required_fields if field not in enriched]
            
            if missing_fields:
                print(f"⚠️  Alert enrichment missing fields: {missing_fields}")
                self.validation_results['issues_found'].append(f"Alert enrichment missing: {missing_fields}")
            else:
                print("✅ Alert enrichment engine working correctly")
            
            self.validation_results['pipeline_health']['alert_enrichment'] = len(missing_fields) == 0
            
            # Test threat intelligence integration
            if 'threat_intelligence' in enriched:
                ti_data = enriched['threat_intelligence']
                if ti_data:
                    print(f"✅ Threat intelligence integration working ({len(ti_data)} indicators processed)")
                else:
                    print("ℹ️  Threat intelligence integration available but no data returned")
            
        except Exception as e:
            print(f"❌ Processing engine validation error: {e}")
            self.validation_results['pipeline_health']['alert_enrichment'] = False
            self.validation_results['issues_found'].append(f"Processing engine error: {e}")
    
    def _get_api_data(self, endpoint: str) -> Optional[Dict]:
        """Get data from API endpoint"""
        try:
            response = requests.get(f"{self.backend_url}{endpoint}", timeout=10)
            if response.status_code == 200:
                return response.json()
        except Exception:
            pass
        return None
    
    def _generate_recommendations(self):
        """Generate recommendations based on validation results"""
        print("\n📋 Generating Recommendations...")
        
        recommendations = []
        
        # Backend API recommendations
        if not self.validation_results['pipeline_health'].get('backend_api', False):
            recommendations.append({
                'priority': 'HIGH',
                'category': 'Backend',
                'issue': 'Backend API not accessible',
                'recommendation': 'Start the backend server: python backend/app.py',
                'impact': 'Frontend cannot display any data'
            })
        
        # Database recommendations
        if not self.validation_results['pipeline_health'].get('database', False):
            recommendations.append({
                'priority': 'HIGH',
                'category': 'Database',
                'issue': 'Database integrity issues',
                'recommendation': 'Run database migration: python backend/database/migrate.py',
                'impact': 'Data inconsistency and potential data loss'
            })
        
        # API endpoint recommendations
        api_health = self.validation_results['pipeline_health'].get('api_endpoints', 0)
        if api_health < 100:
            recommendations.append({
                'priority': 'MEDIUM',
                'category': 'API',
                'issue': f'API endpoints {api_health:.1f}% healthy',
                'recommendation': 'Check backend logs for API endpoint errors',
                'impact': 'Some frontend features may not work correctly'
            })
        
        # Data consistency recommendations
        consistency_issues = len([issue for issue in self.validation_results['issues_found'] 
                                if 'mismatch' in issue or 'consistency' in issue])
        if consistency_issues > 0:
            recommendations.append({
                'priority': 'MEDIUM',
                'category': 'Data Consistency',
                'issue': f'{consistency_issues} data consistency issues found',
                'recommendation': 'Review data processing pipeline and fix inconsistencies',
                'impact': 'Dashboard may show incorrect or outdated information'
            })
        
        # Processing engine recommendations
        if not self.validation_results['pipeline_health'].get('alert_enrichment', False):
            recommendations.append({
                'priority': 'MEDIUM',
                'category': 'Processing',
                'issue': 'Alert enrichment engine issues',
                'recommendation': 'Check threat intelligence configuration and API keys',
                'impact': 'Alerts may lack context and accurate risk scoring'
            })
        
        self.validation_results['recommendations'] = recommendations
        
        # Print recommendations
        for rec in recommendations:
            priority_icon = {'HIGH': '🔴', 'MEDIUM': '🟡', 'LOW': '🟢'}.get(rec['priority'], '⚪')
            print(f"  {priority_icon} {rec['priority']} - {rec['category']}: {rec['issue']}")
            print(f"     💡 {rec['recommendation']}")
            print(f"     📊 Impact: {rec['impact']}")
            print()
    
    def generate_report(self) -> str:
        """Generate comprehensive validation report"""
        results = self.validation_results
        
        report = f"""
# SOC Data Pipeline Validation Report
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Pipeline Health Summary
- Backend API: {'✅ Healthy' if results['pipeline_health'].get('backend_api') else '❌ Issues'}
- Database: {'✅ Healthy' if results['pipeline_health'].get('database') else '❌ Issues'}
- API Endpoints: {results['pipeline_health'].get('api_endpoints', 0):.1f}% Healthy
- Alert Enrichment: {'✅ Working' if results['pipeline_health'].get('alert_enrichment') else '❌ Issues'}

## Issues Found ({len(results['issues_found'])})
"""
        
        for i, issue in enumerate(results['issues_found'], 1):
            report += f"{i}. {issue}\n"
        
        report += f"""
## Data Consistency Status
"""
        
        if 'data_consistency' in results:
            for check, data in results['data_consistency'].items():
                if isinstance(data, dict) and 'consistent' in data:
                    status = '✅ Consistent' if data['consistent'] else '❌ Inconsistent'
                    report += f"- {check.replace('_', ' ').title()}: {status}\n"
        
        report += f"""
## Recommendations ({len(results['recommendations'])})
"""
        
        for i, rec in enumerate(results['recommendations'], 1):
            report += f"""
### {i}. {rec['category']} - {rec['priority']} Priority
**Issue:** {rec['issue']}
**Recommendation:** {rec['recommendation']}
**Impact:** {rec['impact']}
"""
        
        return report

def main():
    """Run SOC data pipeline validation"""
    print("🚀 Starting SOC Data Pipeline Validation\n")
    
    validator = SOCDataPipelineValidator()
    results = validator.validate_complete_pipeline()
    
    print("\n" + "="*60)
    print("📊 VALIDATION SUMMARY")
    print("="*60)
    
    # Overall health score
    health_checks = [
        results['pipeline_health'].get('backend_api', False),
        results['pipeline_health'].get('database', False),
        results['pipeline_health'].get('api_endpoints', 0) > 80,
        results['pipeline_health'].get('alert_enrichment', False)
    ]
    
    health_score = (sum(health_checks) / len(health_checks)) * 100
    
    if health_score >= 90:
        status_icon = "🟢"
        status_text = "EXCELLENT"
    elif health_score >= 70:
        status_icon = "🟡"
        status_text = "GOOD"
    elif health_score >= 50:
        status_icon = "🟠"
        status_text = "NEEDS ATTENTION"
    else:
        status_icon = "🔴"
        status_text = "CRITICAL ISSUES"
    
    print(f"{status_icon} Overall Pipeline Health: {health_score:.1f}% - {status_text}")
    print(f"📋 Issues Found: {len(results['issues_found'])}")
    print(f"💡 Recommendations: {len(results['recommendations'])}")
    
    # Generate and save report
    report = validator.generate_report()
    
    try:
        with open('SOC_PIPELINE_VALIDATION_REPORT.md', 'w') as f:
            f.write(report)
        print(f"\n📄 Detailed report saved: SOC_PIPELINE_VALIDATION_REPORT.md")
    except Exception as e:
        print(f"\n⚠️  Could not save report: {e}")
    
    print(f"\n🎯 Next Steps:")
    if health_score >= 90:
        print("   ✅ Your SOC pipeline is healthy and ready for production")
        print("   📊 Monitor the dashboard for real-time data consistency")
        print("   🔄 Run this validation regularly to maintain health")
    else:
        print("   🔧 Address the high-priority recommendations above")
        print("   🔄 Re-run validation after fixes: python verify_data_pipeline.py")
        print("   📞 Check backend logs for detailed error information")
    
    return 0 if health_score >= 70 else 1

if __name__ == '__main__':
    exit(main())