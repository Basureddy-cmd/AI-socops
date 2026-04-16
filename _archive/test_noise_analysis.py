#!/usr/bin/env python3
"""
Test script to verify Noise Analysis API and data correctness
"""
import requests
import json

def test_noise_analysis():
    """Test the noise analysis API endpoint"""
    base_url = "http://localhost:5000"
    
    print("🔍 Testing Noise Analysis API...")
    print("=" * 50)
    
    try:
        response = requests.get(f"{base_url}/api/noise/analysis?hours=24", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status Code: {response.status_code}")
            print(f"✅ Response Status: {data.get('status')}")
            
            if data.get('status') == 'success':
                noise_data = data.get('data', {})
                metadata = data.get('metadata', {})
                
                print(f"\n📊 Noise Statistics:")
                stats = noise_data.get('noise_statistics', {})
                print(f"   • Total Alerts: {stats.get('total_alerts', 0):,}")
                print(f"   • Actionable Alerts: {stats.get('actionable_alerts', 0):,}")
                print(f"   • Noise Percentage: {stats.get('estimated_noise_percentage', 0):.2f}%")
                print(f"   • Low Severity Count: {stats.get('low_severity_count', 0):,}")
                print(f"   • Repetition Rate: {stats.get('repetition_rate', 0):.2f}")
                print(f"   • Unique Signatures: {stats.get('unique_signatures', 0)}")
                
                print(f"\n🖥️  Top Noisy Agents:")
                agents = noise_data.get('noisy_agents', [])
                for i, agent in enumerate(agents[:3], 1):
                    print(f"   {i}. {agent.get('agent', 'Unknown')}")
                    print(f"      Alerts: {agent.get('alert_count', 0):,}")
                    print(f"      Noise %: {agent.get('noise_percentage', 0):.2f}%")
                    print(f"      Unique Rules: {agent.get('unique_rules', 0)}")
                
                print(f"\n📋 Noisy Rules:")
                rules = noise_data.get('noisy_rules', [])
                for i, rule in enumerate(rules[:3], 1):
                    print(f"   {i}. Rule {rule.get('rule_id', 'Unknown')}")
                    print(f"      Description: {rule.get('description', 'N/A')}")
                    print(f"      Count: {rule.get('count', 0):,}")
                    print(f"      Noise %: {rule.get('noise_percentage', 0):.2f}%")
                    print(f"      Level: {rule.get('level', 0)}")
                
                print(f"\n🔄 Redundant Alerts:")
                redundant = noise_data.get('redundant_alerts', [])
                print(f"   Total redundant patterns: {len(redundant)}")
                for i, alert in enumerate(redundant[:3], 1):
                    print(f"   {i}. {alert.get('description', 'N/A')}")
                    print(f"      Host: {alert.get('host', 'Unknown')}")
                    print(f"      Count: {alert.get('count', 0)}")
                
                print(f"\n💡 Suppression Recommendations:")
                recommendations = noise_data.get('suppression_recommendations', [])
                for i, rec in enumerate(recommendations[:3], 1):
                    print(f"   {i}. Rule {rec.get('rule_id', 'Unknown')}")
                    print(f"      Action: {rec.get('action', 'N/A')}")
                    print(f"      Impact: {rec.get('impact', 'N/A')}")
                    print(f"      Reason: {rec.get('reason', 'N/A')}")
                
                print(f"\n📈 Data Analysis:")
                noise_pct = stats.get('estimated_noise_percentage', 0)
                total_alerts = stats.get('total_alerts', 0)
                actionable_alerts = stats.get('actionable_alerts', 0)
                
                # Calculate expected actionable alerts
                expected_actionable = total_alerts * (100 - noise_pct) / 100
                actual_actionable = actionable_alerts
                
                print(f"   • Expected Actionable: {expected_actionable:.0f}")
                print(f"   • Actual Actionable: {actual_actionable}")
                
                if abs(expected_actionable - actual_actionable) > total_alerts * 0.1:  # 10% tolerance
                    print(f"   ⚠️  WARNING: Actionable alert calculation seems off!")
                else:
                    print(f"   ✅ Actionable alert calculation looks correct")
                
                # Check noise level assessment
                if noise_pct > 80:
                    print(f"   ⚠️  HIGH NOISE: {noise_pct:.1f}% - Immediate tuning needed")
                elif noise_pct > 60:
                    print(f"   ⚠️  MODERATE NOISE: {noise_pct:.1f}% - Tuning recommended")
                else:
                    print(f"   ✅ LOW NOISE: {noise_pct:.1f}% - Acceptable level")
                
                print(f"\n🎯 Key Insights:")
                print(f"   • Timeframe: {metadata.get('timeframe_hours', 24)} hours")
                print(f"   • Total Analyzed: {metadata.get('total_alerts_analyzed', 0):,} alerts")
                print(f"   • Noise Reduction Potential: {total_alerts * noise_pct / 100:.0f} alerts")
                print(f"   • Time Savings: {(total_alerts * noise_pct / 100) * 2 / 60:.1f} hours (2 min/alert)")
                
                return True
            else:
                print(f"❌ API returned error: {data}")
                return False
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        return False

if __name__ == "__main__":
    success = test_noise_analysis()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ Noise Analysis API is working correctly!")
        print("📱 Check the frontend display for any data mapping issues")
    else:
        print("❌ Noise Analysis API test failed")
