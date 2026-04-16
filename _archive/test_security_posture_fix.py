#!/usr/bin/env python3
"""
Test script to verify Security Posture API is working correctly
"""
import requests
import json

def test_security_posture_api():
    """Test the security posture API endpoint"""
    try:
        # Test the API endpoint
        response = requests.get('http://localhost:5000/api/security/posture?hours=24', timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            print("✅ Security Posture API Test Results:")
            print(f"   Status Code: {response.status_code}")
            print(f"   Response Status: {data.get('status')}")
            
            if data.get('status') == 'success':
                api_data = data.get('data', {})
                security_score = api_data.get('security_score')
                summary = api_data.get('summary', {})
                
                print(f"   Security Score: {security_score}")
                print(f"   Total Alerts: {summary.get('total_alerts')}")
                print(f"   Critical Alerts: {summary.get('critical_alerts')}")
                print(f"   High Alerts: {summary.get('high_alerts')}")
                print(f"   Active Agents: {summary.get('active_agents')}")
                
                # Calculate expected risk level
                if security_score >= 80:
                    expected_risk = 'Low'
                elif security_score >= 60:
                    expected_risk = 'Medium'
                elif security_score >= 40:
                    expected_risk = 'High'
                else:
                    expected_risk = 'Critical'
                
                print(f"   Expected Risk Level: {expected_risk}")
                print("\n🎉 API is working correctly!")
                print("📱 The Security Posture page should now display properly.")
                return True
            else:
                print(f"❌ API returned error: {data.get('message')}")
                return False
                
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Connection Error: {e}")
        print("   Make sure the backend server is running on http://localhost:5000")
        return False
    except json.JSONDecodeError as e:
        print(f"❌ JSON Decode Error: {e}")
        print("   API returned invalid JSON")
        return False
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Testing Security Posture API...")
    print("=" * 50)
    
    success = test_security_posture_api()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ All tests passed! The Security Posture page should work now.")
        print("🌐 Visit http://localhost:3000 and navigate to Security Posture")
    else:
        print("❌ Tests failed. Check the backend server and API endpoint.")
