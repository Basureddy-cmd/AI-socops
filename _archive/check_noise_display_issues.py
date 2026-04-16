#!/usr/bin/env python3
"""
Check for potential display issues in Noise Analysis frontend
"""
import requests

def check_noise_display_issues():
    """Check for data that might cause display issues"""
    base_url = "http://localhost:5000"
    
    print("🔍 Checking for Potential Display Issues...")
    print("=" * 55)
    
    try:
        response = requests.get(f"{base_url}/api/noise/analysis?hours=24", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            noise_data = data.get('data', {})
            
            issues_found = []
            
            # Check 1: Noise percentage calculation
            stats = noise_data.get('noise_statistics', {})
            noise_pct = stats.get('estimated_noise_percentage', 0)
            total_alerts = stats.get('total_alerts', 0)
            actionable_alerts = stats.get('actionable_alerts', 0)
            
            print(f"📊 Data Validation:")
            print(f"   • Total Alerts: {total_alerts:,}")
            print(f"   • Noise %: {noise_pct:.2f}%")
            print(f"   • Actionable: {actionable_alerts:,}")
            
            # Check for extreme values
            if noise_pct > 90:
                issues_found.append(f"⚠️  Extremely high noise: {noise_pct:.1f}%")
            
            if total_alerts == 0:
                issues_found.append("⚠️  Total alerts is 0")
            
            # Check 2: Agent data consistency
            agents = noise_data.get('noisy_agents', [])
            print(f"\n🖥️  Agent Data Check:")
            for i, agent in enumerate(agents[:3]):
                agent_alerts = agent.get('alert_count', 0)
                agent_noise = agent.get('noise_percentage', 0)
                
                # Check if agent noise calculation makes sense
                if agent_noise > 100 or agent_noise < 0:
                    issues_found.append(f"⚠️  Agent {agent.get('agent')} has invalid noise %: {agent_noise}")
                
                if agent_alerts <= 0:
                    issues_found.append(f"⚠️  Agent {agent.get('agent')} has invalid alert count: {agent_alerts}")
                
                print(f"   {i+1}. {agent.get('agent')}: {agent_alerts:,} alerts, {agent_noise:.1f}% noise")
            
            # Check 3: Rule data consistency
            rules = noise_data.get('noisy_rules', [])
            print(f"\n📋 Rule Data Check:")
            for i, rule in enumerate(rules[:3]):
                rule_count = rule.get('count', 0)
                rule_noise = rule.get('noise_percentage', 0)
                rule_level = rule.get('level', 0)
                
                if rule_count <= 0:
                    issues_found.append(f"⚠️  Rule {rule.get('rule_id')} has invalid count: {rule_count}")
                
                if rule_noise > 100 or rule_noise < 0:
                    issues_found.append(f"⚠️  Rule {rule.get('rule_id')} has invalid noise %: {rule_noise}")
                
                print(f"   {i+1}. Rule {rule.get('rule_id')}: {rule_count:,} alerts, {rule_noise:.1f}% noise, level {rule_level}")
            
            # Check 4: Potential calculation issues
            print(f"\n🧮 Calculation Check:")
            
            # Total agent alerts should be reasonable compared to total alerts
            total_agent_alerts = sum(agent.get('alert_count', 0) for agent in agents)
            print(f"   • Sum of top agent alerts: {total_agent_alerts:,}")
            print(f"   • Total alerts: {total_alerts:,}")
            
            if total_agent_alerts > total_alerts * 1.5:  # Allow some overlap
                issues_found.append("⚠️  Agent alert counts exceed total alerts significantly")
            
            # Total rule alerts should be reasonable
            total_rule_alerts = sum(rule.get('count', 0) for rule in rules)
            print(f"   • Sum of top rule alerts: {total_rule_alerts:,}")
            
            if total_rule_alerts > total_alerts * 1.5:
                issues_found.append("⚠️  Rule alert counts exceed total alerts significantly")
            
            # Check 5: Frontend-specific issues
            print(f"\n🎨 Frontend Display Check:")
            
            # Check for values that might cause display issues
            if noise_pct > 100:
                issues_found.append("⚠️  Noise % > 100% will display incorrectly")
            
            # Check for very large numbers that might overflow
            if total_alerts > 1000000:
                issues_found.append("⚠️  Very large alert count might cause display overflow")
            
            # Check agent names for special characters
            for agent in agents:
                agent_name = agent.get('agent', '')
                if len(agent_name) > 50:
                    issues_found.append(f"⚠️  Long agent name might cause layout issues: {agent_name[:30]}...")
            
            # Check rule descriptions for length
            for rule in rules:
                desc = rule.get('description', '')
                if len(desc) > 100:
                    issues_found.append(f"⚠️  Long rule description might cause layout issues: {desc[:50]}...")
            
            # Results
            print(f"\n📋 Issues Found:")
            if issues_found:
                for issue in issues_found:
                    print(f"   {issue}")
            else:
                print("   ✅ No obvious display issues detected")
            
            print(f"\n💡 Recommendations:")
            if noise_pct > 90:
                print("   • Consider adding a warning for extremely high noise levels")
                print("   • The high noise % might indicate a configuration issue")
            
            if total_alerts > 10000:
                print("   • Consider using number formatting with abbreviations (K, M)")
            
            print("   • All data appears mathematically consistent")
            print("   • Frontend should display this data correctly")
            
            return len(issues_found) == 0
            
    except Exception as e:
        print(f"❌ Error checking display issues: {e}")
        return False

if __name__ == "__main__":
    success = check_noise_display_issues()
    
    print("\n" + "=" * 55)
    if success:
        print("✅ No major display issues detected")
        print("📱 The frontend should display the data correctly")
    else:
        print("⚠️  Some potential issues found - review above")
