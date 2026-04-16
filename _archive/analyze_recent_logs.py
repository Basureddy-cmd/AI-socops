"""
Analyze recent Wazuh logs (last 7 days) to identify new log types and improvement opportunities
"""
import sys
sys.path.append('backend')

from core.wazuh_client import WazuhClient
from datetime import datetime, timedelta
from collections import Counter
import json

def analyze_logs():
    client = WazuhClient()
    
    # Calculate time range (last 7 days)
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(days=7)
    
    # Query for all alerts in last 7 days
    query = {
        "size": 1000,  # Fetch up to 1000 alerts
        "query": {
            "bool": {
                "must": [
                    {
                        "range": {
                            "timestamp": {
                                "gte": start_time.strftime("%Y-%m-%dT%H:%M:%S"),
                                "lte": end_time.strftime("%Y-%m-%dT%H:%M:%S")
                            }
                        }
                    }
                ]
            }
        },
        "sort": [{"timestamp": {"order": "desc"}}]
    }
    
    print(f"\n{'='*80}")
    print(f"WAZUH LOG ANALYSIS - Last 7 Days")
    print(f"Time Range: {start_time.strftime('%Y-%m-%d %H:%M')} to {end_time.strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*80}\n")
    
    alerts = client.search_alerts(query)
    
    if not alerts:
        print("❌ No alerts found or connection failed")
        return
    
    print(f"✅ Fetched {len(alerts)} alerts\n")
    
    # Analysis containers
    rule_ids = []
    rule_descriptions = []
    rule_levels = []
    rule_groups = []
    agents = []
    data_sources = []
    mitre_techniques = []
    mitre_tactics = []
    log_decoders = []
    compliance_standards = []
    
    # Sample logs for each unique type
    log_samples = {}
    
    for alert in alerts:
        source = alert.get('_source', {})
        rule = source.get('rule', {})
        agent_info = source.get('agent', {})
        data = source.get('data', {})
        
        # Basic rule info
        rule_id = rule.get('id', 'unknown')
        rule_ids.append(rule_id)
        rule_descriptions.append(rule.get('description', 'No description'))
        rule_levels.append(rule.get('level', 0))
        
        # Rule groups
        groups = rule.get('groups', [])
        rule_groups.extend(groups)
        
        # Agent info
        agent_name = agent_info.get('name', 'unknown')
        agents.append(agent_name)
        
        # Decoder info
        decoder = source.get('decoder', {}).get('name', 'unknown')
        log_decoders.append(decoder)
        
        # MITRE ATT&CK
        mitre = rule.get('mitre', {})
        if mitre:
            techniques = mitre.get('technique', [])
            tactics = mitre.get('tactic', [])
            mitre_techniques.extend(techniques if isinstance(techniques, list) else [techniques])
            mitre_tactics.extend(tactics if isinstance(tactics, list) else [tactics])
        
        # Compliance
        compliance = rule.get('compliance', {})
        if compliance:
            for standard, values in compliance.items():
                compliance_standards.append(standard)
        
        # Data source identification
        if 'win' in groups or 'windows' in groups:
            data_sources.append('Windows')
        elif 'linux' in groups or 'syslog' in groups:
            data_sources.append('Linux')
        elif 'web' in groups or 'apache' in groups or 'nginx' in groups:
            data_sources.append('Web Server')
        elif 'firewall' in groups:
            data_sources.append('Firewall')
        elif 'ids' in groups or 'intrusion' in groups:
            data_sources.append('IDS/IPS')
        else:
            data_sources.append('Other')
        
        # Store sample for unique rule types
        if rule_id not in log_samples:
            log_samples[rule_id] = {
                'description': rule.get('description'),
                'level': rule.get('level'),
                'groups': groups,
                'sample': source
            }
    
    # Print Analysis
    print(f"\n{'='*80}")
    print("📊 LOG TYPE DISTRIBUTION")
    print(f"{'='*80}\n")
    
    print("Top 15 Rule IDs:")
    for rule_id, count in Counter(rule_ids).most_common(15):
        desc = log_samples.get(rule_id, {}).get('description', 'Unknown')
        level = log_samples.get(rule_id, {}).get('level', 0)
        print(f"  • Rule {rule_id} (Level {level}): {count} occurrences")
        print(f"    └─ {desc[:80]}")
    
    print(f"\n{'='*80}")
    print("🔍 DATA SOURCES")
    print(f"{'='*80}\n")
    for source, count in Counter(data_sources).most_common():
        print(f"  • {source}: {count} alerts")
    
    print(f"\n{'='*80}")
    print("📋 LOG DECODERS")
    print(f"{'='*80}\n")
    for decoder, count in Counter(log_decoders).most_common(10):
        print(f"  • {decoder}: {count} alerts")
    
    print(f"\n{'='*80}")
    print("🎯 MITRE ATT&CK COVERAGE")
    print(f"{'='*80}\n")
    if mitre_techniques:
        print(f"Techniques Detected: {len(set(mitre_techniques))}")
        for tech, count in Counter(mitre_techniques).most_common(10):
            print(f"  • {tech}: {count} occurrences")
    else:
        print("  No MITRE techniques mapped")
    
    if mitre_tactics:
        print(f"\nTactics Detected: {len(set(mitre_tactics))}")
        for tactic, count in Counter(mitre_tactics).most_common():
            print(f"  • {tactic}: {count} occurrences")
    
    print(f"\n{'='*80}")
    print("📜 COMPLIANCE STANDARDS")
    print(f"{'='*80}\n")
    if compliance_standards:
        for standard, count in Counter(compliance_standards).most_common():
            print(f"  • {standard}: {count} alerts")
    else:
        print("  No compliance mappings found")
    
    print(f"\n{'='*80}")
    print("🖥️  MONITORED AGENTS")
    print(f"{'='*80}\n")
    for agent, count in Counter(agents).most_common():
        print(f"  • {agent}: {count} alerts")
    
    print(f"\n{'='*80}")
    print("⚠️  SEVERITY DISTRIBUTION")
    print(f"{'='*80}\n")
    level_counts = Counter(rule_levels)
    for level in sorted(level_counts.keys(), reverse=True):
        severity = "CRITICAL" if level >= 12 else "HIGH" if level >= 10 else "MEDIUM" if level >= 7 else "LOW"
        print(f"  • Level {level} ({severity}): {level_counts[level]} alerts")
    
    print(f"\n{'='*80}")
    print("🔧 IMPROVEMENT OPPORTUNITIES")
    print(f"{'='*80}\n")
    
    improvements = []
    
    # Check for new log types
    unique_decoders = set(log_decoders)
    if 'windows' in unique_decoders or 'eventchannel' in unique_decoders:
        improvements.append("✓ Windows Event Logs detected - Consider adding Windows-specific dashboards")
    
    if 'syslog' in unique_decoders or 'sshd' in unique_decoders:
        improvements.append("✓ Linux/SSH logs detected - Add SSH brute force detection dashboard")
    
    if 'web' in unique_decoders or 'apache' in unique_decoders or 'nginx' in unique_decoders:
        improvements.append("✓ Web server logs detected - Add web attack visualization (SQL injection, XSS)")
    
    if 'firewall' in unique_decoders:
        improvements.append("✓ Firewall logs detected - Add network traffic analysis dashboard")
    
    # Check for authentication logs
    auth_related = [g for g in rule_groups if 'authentication' in g.lower() or 'login' in g.lower()]
    if auth_related:
        improvements.append("✓ Authentication logs detected - Add user behavior analytics (UBA)")
    
    # Check for file integrity
    fim_related = [g for g in rule_groups if 'syscheck' in g.lower() or 'fim' in g.lower()]
    if fim_related:
        improvements.append("✓ File Integrity Monitoring logs detected - Add FIM dashboard")
    
    # Check for vulnerability detection
    vuln_related = [g for g in rule_groups if 'vulnerability' in g.lower() or 'cve' in g.lower()]
    if vuln_related:
        improvements.append("✓ Vulnerability logs detected - Already have vulnerability dashboard ✅")
    
    # Check for compliance
    if compliance_standards:
        unique_standards = set(compliance_standards)
        improvements.append(f"✓ Compliance standards detected: {', '.join(unique_standards)}")
        improvements.append("  → Consider adding compliance timeline and audit reports")
    
    # Check for MITRE coverage
    if mitre_techniques:
        coverage = len(set(mitre_techniques))
        improvements.append(f"✓ MITRE ATT&CK coverage: {coverage} unique techniques")
        if coverage < 20:
            improvements.append("  → Low MITRE coverage - Consider tuning detection rules")
    
    # Check for high-frequency rules (potential noise)
    top_rule_count = Counter(rule_ids).most_common(1)[0][1] if rule_ids else 0
    if top_rule_count > 100:
        improvements.append(f"⚠️  High-frequency rule detected ({top_rule_count} occurrences)")
        improvements.append("  → Review for false positives and consider ML-based suppression")
    
    # Check severity distribution
    critical_count = sum(1 for level in rule_levels if level >= 12)
    high_count = sum(1 for level in rule_levels if level >= 10)
    if critical_count > 50:
        improvements.append(f"⚠️  {critical_count} critical alerts - Consider alert fatigue mitigation")
    
    for improvement in improvements:
        print(f"  {improvement}")
    
    print(f"\n{'='*80}")
    print("💡 RECOMMENDED NEW FEATURES")
    print(f"{'='*80}\n")
    
    features = []
    
    # Based on log types
    if 'windows' in unique_decoders or 'eventchannel' in unique_decoders:
        features.append("1. Windows Security Dashboard")
        features.append("   - Failed login attempts by user/host")
        features.append("   - PowerShell execution monitoring")
        features.append("   - Privilege escalation detection")
    
    if auth_related:
        features.append("2. User Behavior Analytics (UBA)")
        features.append("   - Login patterns and anomalies")
        features.append("   - Impossible travel detection")
        features.append("   - Account compromise indicators")
    
    if fim_related:
        features.append("3. File Integrity Monitoring Dashboard")
        features.append("   - Critical file changes timeline")
        features.append("   - Unauthorized modification alerts")
        features.append("   - Configuration drift detection")
    
    if 'web' in unique_decoders or 'apache' in unique_decoders:
        features.append("4. Web Application Security Dashboard")
        features.append("   - OWASP Top 10 attack detection")
        features.append("   - API abuse monitoring")
        features.append("   - Bot detection and blocking")
    
    features.append("5. Alert Correlation Engine Enhancement")
    features.append("   - Multi-stage attack detection")
    features.append("   - Kill chain visualization")
    features.append("   - Automated incident creation")
    
    features.append("6. Threat Intelligence Integration")
    features.append("   - IOC matching (IPs, domains, hashes)")
    features.append("   - Threat actor attribution")
    features.append("   - Automated enrichment")
    
    for feature in features:
        print(f"  {feature}")
    
    print(f"\n{'='*80}\n")

if __name__ == "__main__":
    analyze_logs()
