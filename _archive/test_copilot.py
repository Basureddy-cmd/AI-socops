"""
Test SOC AI Copilot
"""
import requests
import json

BASE_URL = "http://localhost:5000"

def ask_copilot(question):
    """Ask the SOC AI Copilot a question"""
    print(f"\n{'='*60}")
    print(f"Q: {question}")
    print(f"{'='*60}")
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/copilot/ask",
            json={"question": question},
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"\nA: {data['answer']}")
            
            if data.get('recommendations'):
                print(f"\n📋 Recommendations:")
                for rec in data['recommendations']:
                    print(f"  [{rec['priority'].upper()}] {rec['action']}")
                    print(f"    Impact: {rec['impact']}")
            
            return True
        else:
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"Exception: {e}")
        return False


def main():
    """Test various copilot questions"""
    print("\n" + "#"*60)
    print("SOC AI Copilot - Interactive Test")
    print("#"*60)
    
    questions = [
        "What is our alert noise level?",
        "Which hosts are most risky?",
        "What is our MITRE ATT&CK coverage?",
        "Are we compliant with ISO 27001?",
        "Which alerts should we suppress?",
        "What attacks are happening now?",
        "What is our security posture?",
        "Why is Fidelis-web-admin risky?",
    ]
    
    for question in questions:
        ask_copilot(question)
        input("\nPress Enter for next question...")
    
    print(f"\n{'='*60}")
    print("Copilot test complete!")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
