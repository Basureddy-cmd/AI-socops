#!/usr/bin/env python3
"""
Test the Wazuh-integrated RAG server
"""
import requests
import json

def test_wazuh_rag_server():
    """Test RAG server with Wazuh integration"""
    base_url = "http://localhost:8003"
    
    print("🚀 Testing Wazuh-Integrated RAG Server...")
    
    # Test 1: Health check
    try:
        response = requests.get(f"{base_url}/")
        print(f"✅ Health Check: {response.status_code}")
        if response.status_code == 200:
            print(f"📄 Response: {response.json()}")
    except Exception as e:
        print(f"❌ Health Check Error: {e}")
    
    # Test 2: Ingest Wazuh data
    try:
        response = requests.post(
            f"{base_url}/ingest",
            json={"hours": 24},
            headers={"Content-Type": "application/json"}
        )
        print(f"✅ Ingest: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"📊 Alerts Processed: {data.get('alerts_processed', 0)}")
            print(f"🚨 Incidents Created: {data.get('incidents_created', 0)}")
            print(f"📚 Documents Added: {data.get('documents_added', 0)}")
            print(f"🔗 Correlation Stats: {data.get('correlation_stats', {})}")
        else:
            print(f"❌ Ingest Error: {response.text}")
    except Exception as e:
        print(f"❌ Ingest Error: {e}")
    
    # Test 3: Ask AI question about Wazuh alerts
    try:
        response = requests.post(
            f"{base_url}/ask",
            json={
                "query": "What SSH attacks have been detected recently?",
                "use_correlation": True
            },
            headers={"Content-Type": "application/json"}
        )
        print(f"✅ AI Query: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"🤖 AI Answer: {data.get('answer', 'No answer')[:300]}...")
            print(f"📚 Sources: {len(data.get('sources', []))}")
            print(f"🔗 Correlation Context: {data.get('correlation_context', 'None')}")
        else:
            print(f"❌ AI Query Error: {response.text}")
    except Exception as e:
        print(f"❌ AI Query Error: {e}")
    
    # Test 4: Get stats
    try:
        response = requests.get(f"{base_url}/stats")
        print(f"✅ Stats: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"📊 Total Documents: {data.get('vector_database', {}).get('total_documents', 0)}")
            print(f"🔗 Wazuh Authenticated: {data.get('wazuh_integration', {}).get('authenticated', False)}")
        else:
            print(f"❌ Stats Error: {response.text}")
    except Exception as e:
        print(f"❌ Stats Error: {e}")

if __name__ == "__main__":
    test_wazuh_rag_server()
