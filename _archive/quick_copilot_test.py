"""
Quick test to verify copilot endpoint is working
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def test_copilot():
    """Test a simple copilot question"""
    print("Testing SOC AI Copilot...")
    
    try:
        # Test health endpoint first
        health = requests.get(f"{BASE_URL}/health", timeout=5)
        if health.status_code == 200:
            print("✓ Server is running")
        else:
            print("✗ Server health check failed")
            return False
        
        # Test copilot endpoint
        response = requests.post(
            f"{BASE_URL}/api/copilot/ask",
            json={"question": "What is our security posture?"},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✓ Copilot endpoint is working")
            print(f"\nQuestion: What is our security posture?")
            print(f"\nAnswer:\n{data['answer']}")
            
            if data.get('recommendations'):
                print(f"\nRecommendations:")
                for rec in data['recommendations']:
                    print(f"  • [{rec['priority']}] {rec['action']}")
            
            return True
        else:
            print(f"✗ Copilot returned error: {response.status_code}")
            print(response.text)
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to server. Is Flask running on port 5000?")
        print("\nStart the server with: python backend/app.py")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


if __name__ == "__main__":
    success = test_copilot()
    if success:
        print("\n✓ All tests passed! Copilot is ready.")
        print("\nTry the full interactive test: python test_copilot.py")
    else:
        print("\n✗ Tests failed. Check the error messages above.")
