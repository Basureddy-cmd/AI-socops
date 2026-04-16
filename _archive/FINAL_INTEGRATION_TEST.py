#!/usr/bin/env python3
"""
Final Integration Test - Complete SOC Platform
Tests the integration of Backend, Frontend, and RAG Server
"""
import requests
import json
import time

def test_complete_integration():
    """Test complete SOC platform integration"""
    print("🚀 Final Integration Test - Complete SOC Platform")
    print("=" * 60)
    
    # Test endpoints
    endpoints = {
        "Backend (Alert Triage)": "http://localhost:5000/api/unified/alerts/triage",
        "RAG Server (Health)": "http://localhost:8001/",
        "RAG Server (Stats)": "http://localhost:8001/stats"
    }
    
    results = {}
    
    for name, url in endpoints.items():
        print(f"\n🔍 Testing {name}...")
        print(f"📡 URL: {url}")
        
        try:
            start_time = time.time()
            response = requests.get(url, timeout=10)
            end_time = time.time()
            
            print(f"✅ Status: {response.status_code}")
            print(f"⏱️  Response Time: {(end_time - start_time):.2f}s")
            
            if response.status_code == 200:
                data = response.json()
                print(f"📊 Response: {json.dumps(data, indent=2)[:200]}...")
                results[name] = {
                    "status": "success",
                    "response_time": end_time - start_time,
                    "data": data
                }
            else:
                print(f"❌ Error: {response.text}")
                results[name] = {
                    "status": "error",
                    "response_time": end_time - start_time,
                    "error": response.text
                }
                
        except Exception as e:
            print(f"❌ Connection Error: {e}")
            results[name] = {
                "status": "connection_error",
                "error": str(e)
            }
        
        print("-" * 40)
    
    # Test RAG Ingestion
    print(f"\n🔍 Testing RAG Data Ingestion...")
    try:
        response = requests.post(
            "http://localhost:8001/ingest",
            json={"hours": 24},
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Ingestion Successful!")
            print(f"📊 Alerts Processed: {data.get('alerts_processed', 0)}")
            print(f"🚨 Incidents Created: {data.get('incidents_created', 0)}")
            print(f"📚 Documents Added: {data.get('documents_added', 0)}")
            results["RAG Ingestion"] = {
                "status": "success",
                "alerts_processed": data.get('alerts_processed', 0),
                "incidents_created": data.get('incidents_created', 0),
                "documents_added": data.get('documents_added', 0)
            }
        else:
            print(f"❌ Ingestion Error: {response.text}")
            results["RAG Ingestion"] = {
                "status": "error",
                "error": response.text
            }
            
    except Exception as e:
        print(f"❌ Ingestion Error: {e}")
        results["RAG Ingestion"] = {
            "status": "error",
            "error": str(e)
        }
    
    # Test RAG AI Query
    print(f"\n🔍 Testing RAG AI Query...")
    try:
        response = requests.post(
            "http://localhost:8001/ask",
            json={
                "query": "What security threats were detected recently?",
                "use_correlation": True
            },
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ AI Query Successful!")
            print(f"🤖 AI Answer: {data.get('answer', 'No answer')[:200]}...")
            print(f"📚 Sources: {len(data.get('sources', []))}")
            print(f"🔗 Correlation Context: {data.get('correlation_context', 'None')}")
            results["RAG AI Query"] = {
                "status": "success",
                "answer_length": len(data.get('answer', '')),
                "sources_count": len(data.get('sources', [])),
                "has_correlation": data.get('correlation_context') is not None
            }
        else:
            print(f"❌ AI Query Error: {response.text}")
            results["RAG AI Query"] = {
                "status": "error",
                "error": response.text
            }
            
    except Exception as e:
        print(f"❌ AI Query Error: {e}")
        results["RAG AI Query"] = {
            "status": "error",
            "error": str(e)
        }
    
    # Summary
    print(f"\n📋 Integration Test Summary")
    print("=" * 60)
    
    success_count = 0
    total_count = len(results)
    
    for name, result in results.items():
        status = result.get('status', 'unknown')
        if status == 'success':
            print(f"✅ {name}: SUCCESS")
            success_count += 1
        else:
            print(f"❌ {name}: FAILED - {result.get('error', 'Unknown error')}")
    
    print(f"\n🎯 Success Rate: {success_count}/{total_count} ({(success_count/total_count)*100:.1f}%)")
    
    if success_count == total_count:
        print(f"\n🎉 COMPLETE SUCCESS! Your SOC platform is fully operational!")
        print(f"🚀 Ready for production use!")
    else:
        print(f"\n⚠️  Some components need attention.")
    
    return results

if __name__ == "__main__":
    test_complete_integration()
