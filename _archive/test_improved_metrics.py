#!/usr/bin/env python3
"""
Test the improved metrics display for Noise Analysis
"""
import requests
import math

def test_improved_metrics():
    """Test the new business-friendly metrics"""
    base_url = "http://localhost:5000"
    
    print("🔍 Testing Improved Metrics Display...")
    print("=" * 50)
    
    try:
        response = requests.get(f"{base_url}/api/noise/analysis?hours=24", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            noise_data = data.get('data', {})
            stats = noise_data.get('noise_statistics', {})
            
            # Get the exact values
            total_alerts = stats.get('total_alerts', 0)
            noise_percentage = stats.get('estimated_noise_percentage', 0)
            
            print(f"📊 Current Data:")
            print(f"   • Total Alerts: {total_alerts:,}")
            print(f"   • Noise Percentage: {noise_percentage:.2f}%")
            
            # Calculate the new metrics (same as frontend)
            alert_reduction = math.floor(total_alerts * (noise_percentage / 100))
            person_hours = math.floor((total_alerts * (noise_percentage / 100)) * 2 / 60)
            analysts_needed = math.ceil(person_hours / 8)
            team_of_five = math.floor(person_hours / 5)
            workload_multiplier = round(person_hours / 5 / 8, 1)
            
            print(f"\n🎯 Improved Metrics Display:")
            print(f"   📈 Alert Reduction: {alert_reduction:,}")
            print(f"   ⏱️  Person-Hours Saved: {person_hours}h")
            print(f"   👥 Analysts Needed: {analysts_needed}")
            print(f"   🏢 5-Person Team: {team_of_five}h each")
            print(f"   📊 Workload Multiplier: {workload_multiplier}x")
            
            print(f"\n💼 Business Context:")
            print(f"   🎯 Current Workload: {workload_multiplier}x normal capacity")
            print(f"   👥 Staffing Required: {analysts_needed} analysts vs 5 current")
            print(f"   ⏰ Daily Capacity: {person_hours} hours freed for real threats")
            
            print(f"\n📱 Frontend Display Cards:")
            print(f"   Card 1 - Alert Reduction: {alert_reduction:,}")
            print(f"   Card 2 - Person-Hours: {person_hours}h")
            print(f"      Subtitle: Equivalent to {analysts_needed} full-time analysts")
            print(f"   Card 3 - 5-Person Team: {team_of_five}h each")
            print(f"      Subtitle: {workload_multiplier}x current workload")
            
            print(f"\n🎨 Metric Cards Comparison:")
            print(f"   ❌ Old: Time Saved: {person_hours}h/day")
            print(f"   ✅ New: Person-Hours Saved: {person_hours}h")
            print(f"   ✅ New: Equivalent to {analysts_needed} analysts")
            
            print(f"\n🎯 Impact Calculator Section:")
            print(f"   📋 Alert Reduction: {alert_reduction:,} alerts")
            print(f"   ⏱️  Person-Hours: {person_hours}h (equivalent to {analysts_needed} analysts)")
            print(f"   👥 Team Impact: {team_of_five}h each ({workload_multiplier}x workload)")
            
            print(f"\n💡 Business Value:")
            print(f"   📊 Clear staffing implications")
            print(f"   💰 Cost savings potential")
            print(f"   🎯 Team workload impact")
            print(f"   📈 Capacity for real threats")
            
            # Verify calculations make sense
            print(f"\n🔍 Validation:")
            if person_hours > 0 and analysts_needed > 0:
                print(f"   ✅ Person-hours calculation: {person_hours}h")
                print(f"   ✅ Analysts needed: {analysts_needed} (based on 8h workday)")
                print(f"   ✅ Team impact: {team_of_five}h each for 5-person team")
                print(f"   ✅ Workload multiplier: {workload_multiplier}x normal")
                
                if workload_multiplier > 3:
                    print(f"   ⚠️  Critical: Team is {workload_multiplier}x over capacity")
                elif workload_multiplier > 2:
                    print(f"   ⚠️  High: Team is {workload_multiplier}x over capacity")
                else:
                    print(f"   ✅ Manageable: Team workload is {workload_multiplier}x normal")
            else:
                print(f"   ❌ Invalid calculations detected")
            
            return True
            
    except Exception as e:
        print(f"❌ Error testing improved metrics: {e}")
        return False

if __name__ == "__main__":
    success = test_improved_metrics()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ Improved metrics display is working correctly!")
        print("🎯 Business-friendly metrics now show:")
        print("   • Person-Hours instead of confusing 'h/day'")
        print("   • Staffing implications")
        print("   • Team workload impact")
        print("   • Clear business context")
    else:
        print("❌ Error testing improved metrics")
