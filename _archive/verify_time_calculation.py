#!/usr/bin/env python3
"""
Verify the Time Saved calculation shown in the Noise Analysis page
"""
import requests
import math

def verify_time_saved_calculation():
    """Verify the exact calculation for Time Saved"""
    base_url = "http://localhost:5000"
    
    print("🔍 Verifying Time Saved Calculation...")
    print("=" * 50)
    
    try:
        response = requests.get(f"{base_url}/api/noise/analysis?hours=24", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            noise_data = data.get('data', {})
            stats = noise_data.get('noise_statistics', {})
            
            # Get the exact values from API
            total_alerts = stats.get('total_alerts', 0)
            noise_percentage = stats.get('estimated_noise_percentage', 0)
            
            print(f"📊 Current API Data:")
            print(f"   • Total Alerts: {total_alerts:,}")
            print(f"   • Noise Percentage: {noise_percentage:.2f}%")
            
            # Calculate using the exact frontend formula
            # alertReduction: Math.floor(noise_statistics.total_alerts * (noise_statistics.estimated_noise_percentage / 100))
            alert_reduction = math.floor(total_alerts * (noise_percentage / 100))
            
            # timesSaved: Math.floor((noise_statistics.total_alerts * (noise_statistics.estimated_noise_percentage / 100)) * 2 / 60)
            time_saved = math.floor((total_alerts * (noise_percentage / 100)) * 2 / 60)
            
            print(f"\n🧮 Frontend Calculation:")
            print(f"   • Alert Reduction Formula: Math.floor({total_alerts} × ({noise_percentage}/100))")
            print(f"   • Alert Reduction Result: {alert_reduction:,}")
            print(f"   • Time Saved Formula: Math.floor(({total_alerts} × ({noise_percentage}/100)) × 2 ÷ 60)")
            print(f"   • Time Saved Result: {time_saved} hours")
            
            # Show step-by-step calculation
            print(f"\n📓 Step-by-Step Calculation:")
            print(f"   1. Noise alerts = {total_alerts} × {noise_percentage/100:.4f} = {total_alerts * (noise_percentage/100):.1f}")
            print(f"   2. Floor to integer = {alert_reduction:,} alerts")
            print(f"   3. Time per alert = 2 minutes")
            print(f"   4. Total minutes = {alert_reduction:,} × 2 = {alert_reduction * 2:,} minutes")
            print(f"   5. Convert to hours = {alert_reduction * 2:,} ÷ 60 = {(alert_reduction * 2) / 60:.1f} hours")
            print(f"   6. Floor to integer = {time_saved} hours")
            
            # Verify against the image values
            print(f"\n🖼️  Image Values Comparison:")
            print(f"   • Image shows Alert Reduction: 4,961")
            print(f"   • Calculated Alert Reduction: {alert_reduction:,}")
            print(f"   • Image shows Time Saved: 165h/day")
            print(f"   • Calculated Time Saved: {time_saved}h/day")
            
            # Check if they match
            if alert_reduction == 4961 and time_saved == 165:
                print(f"\n✅ PERFECT MATCH!")
                print(f"   • Alert Reduction: {alert_reduction:,} (matches image)")
                print(f"   • Time Saved: {time_saved}h/day (matches image)")
            elif alert_reduction == 4961:
                print(f"\n⚠️  Alert Reduction matches, but Time Saved differs:")
                print(f"   • Expected: 165h/day")
                print(f"   • Calculated: {time_saved}h/day")
            elif time_saved == 165:
                print(f"\n⚠️  Time Saved matches, but Alert Reduction differs:")
                print(f"   • Expected: 4,961 alerts")
                print(f"   • Calculated: {alert_reduction:,} alerts")
            else:
                print(f"\n❌ Neither value matches the image:")
                print(f"   • Image: 4,961 alerts, 165h/day")
                print(f"   • Calculated: {alert_reduction:,} alerts, {time_saved}h/day")
            
            # Additional verification
            print(f"\n🔍 Additional Analysis:")
            
            # What would make 165 hours?
            required_alerts_for_165h = 165 * 60 / 2  # Reverse calculation
            print(f"   • Alerts needed for 165h: {required_alerts_for_165h:.0f} alerts")
            
            # What noise percentage would give 4961 alerts?
            required_noise_for_4961 = (4961 / total_alerts) * 100
            print(f"   • Noise % for 4,961 alerts: {required_noise_for_4961:.2f}%")
            
            # Check if the image values are consistent with each other
            image_time_calc = math.floor(4961 * 2 / 60)
            print(f"   • 4,961 alerts × 2min ÷ 60 = {image_time_calc}h (floor)")
            
            if image_time_calc == 165:
                print(f"   ✅ Image values are consistent with each other")
            else:
                print(f"   ⚠️  Image values have inconsistency: {image_time_calc}h vs 165h")
            
            return alert_reduction == 4961 and time_saved == 165
            
    except Exception as e:
        print(f"❌ Error verifying calculation: {e}")
        return False

if __name__ == "__main__":
    success = verify_time_saved_calculation()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ Time Saved calculation is CORRECT!")
        print("📱 The frontend display matches the calculation perfectly")
    else:
        print("⚠️  Time Saved calculation differs from image")
        print("🔍 This could be due to:")
        print("   • Slightly different API data when image was captured")
        print("   • Rounding differences in the calculation")
        print("   • Real-time data updates")
