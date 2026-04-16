#!/usr/bin/env python3
"""
Review all pages to check if they show real data or mock data
"""
import requests
import json

def test_page_data(page_name, endpoint, description):
    """Test a specific page endpoint for data type"""
    print(f"\n📄 {page_name}")
    print("-" * 40)
    
    try:
        response = requests.get(f'http://localhost:5000{endpoint}')
        print(f"   📥 Status: {response.status_code}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                
                # Analyze the data structure
                if isinstance(data, dict):
                    if 'success' in data and data.get('success'):
                        # Check for data indicators
                        data_keys = list(data.keys())
                        print(f"   📊 Response Keys: {data_keys}")
                        
                        # Look for data arrays or objects
                        data_found = False
                        for key, value in data.items():
                            if isinstance(value, list) and len(value) > 0:
                                print(f"   📋 {key}: {len(value)} items")
                                # Show sample item
                                if len(value) > 0:
                                    sample = value[0]
                                    if isinstance(sample, dict):
                                        sample_keys = list(sample.keys())[:5]  # First 5 keys
                                        print(f"      Sample keys: {sample_keys}")
                                data_found = True
                            elif isinstance(value, dict) and len(value) > 0:
                                print(f"   📊 {key}: {len(value)} fields")
                                data_found = True
                        
                        if not data_found:
                            print(f"   ℹ️  No data arrays found")
                        
                        # Determine if it's real or mock data
                        response_str = json.dumps(data)
                        
                        # Indicators of mock data
                        mock_indicators = [
                            'mock', 'test', 'sample', 'demo', 'placeholder',
                            'lorem', 'ipsum', 'example.com', 'test.com'
                        ]
                        
                        # Indicators of real data
                        real_indicators = [
                            'wazuh', 'WAZUH', 'agent', 'rule', 'alert',
                            'timestamp', 'severity', 'mitre'
                        ]
                        
                        mock_score = sum(1 for indicator in mock_indicators if indicator.lower() in response_str.lower())
                        real_score = sum(1 for indicator in real_indicators if indicator.lower() in response_str.lower())
                        
                        if real_score > mock_score:
                            print(f"   ✅ DATA TYPE: REAL (score: real={real_score}, mock={mock_score})")
                        elif mock_score > real_score:
                            print(f"   ❌ DATA TYPE: MOCK (score: real={real_score}, mock={mock_score})")
                        else:
                            print(f"   ❓ DATA TYPE: UNCLEAR (score: real={real_score}, mock={mock_score})")
                        
                    else:
                        print(f"   ❌ API Error: {data.get('error', 'Unknown error')}")
                else:
                    print(f"   📄 Non-JSON response: {str(data)[:100]}...")
                    
            except json.JSONDecodeError:
                print(f"   📄 Non-JSON response: {response.text[:100]}...")
                
        else:
            print(f"   ❌ HTTP Error: {response.status_code}")
            if response.text:
                print(f"   📄 Error: {response.text[:100]}...")
                
    except Exception as e:
        print(f"   ❌ Request Error: {e}")

def review_all_pages():
    """Review all the specified pages"""
    
    print("🔍 Reviewing Pages for Data Type (Real vs Mock)")
    print("=" * 60)
    
    pages_to_review = [
        ("Forensic Scores", "/api/forensic/scores", "Forensic analysis scores"),
        ("MITRE ATT&CK", "/api/mitre/techniques", "MITRE ATT&CK techniques and tactics"),
        ("Compliance", "/api/compliance/overview", "Compliance status and metrics"),
        ("Gap Analysis", "/api/gap-analysis/overview", "Security gap analysis"),
        ("Noise Analysis", "/api/noise/analysis", "Noise analysis and filtering"),
        ("ML Suppression", "/api/ml/suppression/stats", "ML-based alert suppression"),
        
        # Additional endpoints to check
        ("Dashboard", "/api/dashboard/overview", "Main dashboard data"),
        ("Alerts", "/api/alerts?page=1&page_size=5", "Alert triage data"),
        ("Incidents", "/api/incidents/active", "Incident management data"),
        ("Vulnerabilities", "/api/vulnerabilities", "Vulnerability data"),
        ("Assets", "/api/assets", "Asset inventory"),
        ("Threat Detection", "/api/threat-detection/overview", "Threat detection data"),
    ]
    
    for page_name, endpoint, description in pages_to_review:
        test_page_data(page_name, endpoint, description)
    
    print("\n" + "=" * 60)
    print("📊 Summary Guidelines:")
    print("   ✅ REAL DATA: Contains Wazuh data, timestamps, real IPs, rule IDs")
    print("   ❌ MOCK DATA: Contains test/sample/demo data, placeholder values")
    print("   ❓ UNCLEAR: Mixed or insufficient data to determine")
    print("\n🎯 Recommendation:")
    print("   • Pages showing MOCK data should be updated to use real Wazuh data")
    print("   • Pages showing REAL data are correctly implemented")
    print("   • Pages with errors need backend fixes")

def check_specific_endpoints():
    """Check specific endpoints that might have issues"""
    
    print(f"\n🔧 Checking Specific Problem Endpoints")
    print("=" * 50)
    
    # Check the dashboard incident endpoint that's causing 500 errors
    print(f"\n📊 Dashboard Incident Endpoint (causing 500 errors):")
    try:
        response = requests.get('http://localhost:5000/api/incidents/overview?time_range=24h')
        print(f"   📥 Status: {response.status_code}")
        if response.status_code != 200:
            print(f"   ❌ Error: {response.text}")
        else:
            data = response.json()
            print(f"   ✅ Success: {data}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

if __name__ == "__main__":
    review_all_pages()
    check_specific_endpoints()