# User Behavior Analytics (UBA) & Incident Management Implementation Guide

## 📊 What is UBA (User Behavior Analytics)?

UBA is a cybersecurity process that tracks and analyzes user behavior patterns to detect anomalies that may indicate security threats.

### UBA Use Cases:
1. **Insider Threat Detection** - Unusual file access, data exfiltration
2. **Compromised Account Detection** - Login from unusual locations, unusual access times
3. **Privilege Abuse** - Unauthorized privilege escalation, admin abuse
4. **Lateral Movement** - Unusual network connections, suspicious process execution

---

## 🎯 Where UBA Fits in Your SOC Platform

### Current Platform Structure:
```
SOC Intelligence Platform
├── Dashboard
├── Security Posture
├── Threat Detection
├── Vulnerabilities
├── Assets
├── Forensic Scores
├── MITRE ATT&CK
├── Compliance
├── Gap Analysis
├── Noise Analysis
├── ML Suppression
└── AI Copilot
```

### Recommended Addition:
```
SOC Intelligence Platform
├── Dashboard
├── Incidents ⭐ NEW - CRITICAL
├── Security Posture
├── Threat Detection
├── User Behavior Analytics (UBA) ⭐ NEW
├── Vulnerabilities
├── Assets
├── Forensic Scores
├── MITRE ATT&CK
├── Compliance
├── Gap Analysis
├── Noise Analysis
├── ML Suppression
└── AI Copilot
```

---

## 🚨 Incident Management - The Missing Critical Piece

### Why Incident Management is Essential:

**Current State:**
- You have 1,000 individual alerts
- 175 SSH brute force alerts
- 100 web attack alerts
- 88 Windows auth failures

**Problem:**
- SOC analysts don't think in "alerts"
- They think in "incidents"
- 175 SSH alerts = 1 SSH Brute Force Incident

**Solution: Incident Management Module**

### What is an Incident?

An incident is a **group of related alerts** that represent a single security event or attack campaign.

**Example:**
```
Incident #INC-2026-001: SSH Brute Force Attack
├── Status: Active
├── Severity: High
├── Created: 2026-03-09 10:00:00
├── Last Updated: 2026-03-09 13:45:00
├── Assigned To: SOC Analyst 1
├── Related Alerts: 175 alerts
│   ├── Rule 5710: SSH non-existent user (92 alerts)
│   ├── Rule 5760: SSH auth failed (24 alerts)
│   ├── Rule 5703: SSH reverse lookup errors (12 alerts)
│   └── Rule 651: Firewall blocks (47 alerts)
├── Attack Details:
│   ├── Source IPs: 15 unique attackers
│   ├── Target Hosts: 8 systems
│   ├── MITRE: T1110 (Brute Force), TA0006 (Credential Access)
│   ├── Risk Score: 85/100
│   └── Duration: 3 hours 45 minutes
├── Actions Taken:
│   ├── [Auto] Blocked 15 IPs via firewall
│   ├── [Manual] Reviewed SSH logs
│   └── [Pending] Enable fail2ban
└── Resolution: In Progress
```

---

## 🏗️ How to Implement Incident Management

### Phase 1: Incident Correlation Engine (Backend)

**File:** `backend/processors/incident_manager.py`

```python
"""
Incident Management Engine
Groups related alerts into incidents for SOC analyst workflow
"""
from typing import List, Dict, Any
from datetime import datetime, timedelta
from collections import defaultdict
import uuid

class IncidentManager:
    """Manages incident lifecycle and alert correlation"""
    
    # Incident correlation rules
    CORRELATION_RULES = {
        'ssh_brute_force': {
            'time_window': 3600,  # 1 hour
            'min_alerts': 10,
            'rule_ids': ['5710', '5503', '5760', '5703', '651'],
            'severity': 'high',
            'title_template': 'SSH Brute Force Attack Campaign'
        },
        'web_attack': {
            'time_window': 1800,  # 30 minutes
            'min_alerts': 20,
            'rule_ids': ['31101', '31151', '30306'],
            'severity': 'high',
            'title_template': 'Web Application Attack Campaign'
        },
        'windows_auth_failure': {
            'time_window': 3600,
            'min_alerts': 15,
            'rule_ids': ['60104', '60106'],
            'severity': 'medium',
            'title_template': 'Windows Authentication Failure Pattern'
        },
        'malware_outbreak': {
            'time_window': 7200,  # 2 hours
            'min_alerts': 5,
            'keywords': ['malware', 'virus', 'trojan'],
            'severity': 'critical',
            'title_template': 'Malware Outbreak Detected'
        }
    }
    
    def __init__(self):
        self.incidents = {}  # In production, use database
    
    def correlate_to_incidents(self, enriched_alerts: List[Dict]) -> List[Dict]:
        """
        Correlate alerts into incidents
        """
        incidents = []
        
        # Group alerts by attack type and time window
        grouped_alerts = self._group_alerts_by_pattern(enriched_alerts)
        
        for pattern_name, alert_group in grouped_alerts.items():
            if pattern_name in self.CORRELATION_RULES:
                rule = self.CORRELATION_RULES[pattern_name]
                
                # Check if meets threshold
                if len(alert_group) >= rule['min_alerts']:
                    incident = self._create_incident(pattern_name, alert_group, rule)
                    incidents.append(incident)
        
        return incidents
    
    def _group_alerts_by_pattern(self, alerts: List[Dict]) -> Dict[str, List]:
        """Group alerts by attack pattern"""
        groups = defaultdict(list)
        
        for alert in alerts:
            attack_type = alert.get('attack_type')
            if attack_type:
                groups[attack_type].append(alert)
        
        return groups
    
    def _create_incident(self, pattern_name: str, alerts: List[Dict], rule: Dict) -> Dict:
        """Create incident from grouped alerts"""
        incident_id = f"INC-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8]}"
        
        # Extract details
        source_ips = set()
        target_hosts = set()
        mitre_techniques = set()
        mitre_tactics = set()
        
        for alert in alerts:
            src_ip = alert.get('data', {}).get('srcip')
            if src_ip:
                source_ips.add(src_ip)
            
            agent = alert.get('agent', {}).get('name')
            if agent:
                target_hosts.add(agent)
            
            mitre = alert.get('rule', {}).get('mitre', {})
            if mitre:
                techs = mitre.get('technique', [])
                tacts = mitre.get('tactic', [])
                if isinstance(techs, list):
                    mitre_techniques.update(techs)
                if isinstance(tacts, list):
                    mitre_tactics.update(tacts)
        
        # Calculate risk
        risk_scores = [a.get('risk_score', 0) for a in alerts]
        avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
        
        # Determine status
        status = 'active' if len(alerts) > rule['min_alerts'] * 2 else 'investigating'
        
        return {
            'incident_id': incident_id,
            'title': rule['title_template'],
            'description': self._generate_incident_description(pattern_name, alerts),
            'severity': rule['severity'],
            'status': status,
            'created_at': min(a.get('timestamp', '') for a in alerts),
            'updated_at': max(a.get('timestamp', '') for a in alerts),
            'alert_count': len(alerts),
            'related_alerts': [a.get('id') for a in alerts[:50]],  # Limit for performance
            'source_ips': list(source_ips),
            'target_hosts': list(target_hosts),
            'mitre_techniques': list(mitre_techniques),
            'mitre_tactics': list(mitre_tactics),
            'risk_score': int(avg_risk),
            'attack_type': pattern_name,
            'recommended_actions': alerts[0].get('recommended_actions', []) if alerts else [],
            'assigned_to': None,
            'resolution': None,
            'timeline': self._create_timeline(alerts)
        }
    
    def _generate_incident_description(self, pattern_name: str, alerts: List[Dict]) -> str:
        """Generate incident description"""
        count = len(alerts)
        sources = len(set(a.get('data', {}).get('srcip') for a in alerts if a.get('data', {}).get('srcip')))
        targets = len(set(a.get('agent', {}).get('name') for a in alerts if a.get('agent', {}).get('name')))
        
        descriptions = {
            'ssh_brute_force': f"SSH brute force attack campaign detected with {count} authentication attempts from {sources} source IP(s) targeting {targets} host(s)",
            'web_attack': f"Web application attack detected with {count} malicious requests from {sources} source(s) targeting {targets} web server(s)",
            'windows_auth_failure': f"Windows authentication failure pattern detected with {count} failed login attempts on {targets} system(s)",
            'malware_outbreak': f"Malware outbreak detected with {count} malware-related alerts across {targets} system(s)"
        }
        
        return descriptions.get(pattern_name, f"Security incident detected with {count} related alerts")
    
    def _create_timeline(self, alerts: List[Dict]) -> List[Dict]:
        """Create incident timeline"""
        timeline = []
        
        # Sort alerts by timestamp
        sorted_alerts = sorted(alerts, key=lambda x: x.get('timestamp', ''))
        
        # Add key events
        if sorted_alerts:
            timeline.append({
                'timestamp': sorted_alerts[0].get('timestamp'),
                'event': 'Incident Started',
                'description': 'First alert detected'
            })
            
            timeline.append({
                'timestamp': sorted_alerts[-1].get('timestamp'),
                'event': 'Latest Activity',
                'description': f'Most recent alert ({len(sorted_alerts)} total alerts)'
            })
        
        return timeline
```

### Phase 2: Incident API Endpoint

**File:** `backend/routes/incident_api.py`

```python
"""
Incident Management API
"""
from flask import Blueprint, jsonify, request
from services.ingestion_service import IngestionService
from processors.log_normalizer import LogNormalizer
from processors.alert_enrichment import AlertEnrichment
from processors.incident_manager import IncidentManager
import logging

logger = logging.getLogger(__name__)

incident_bp = Blueprint('incident', __name__, url_prefix='/api/incidents')

# Initialize services
ingestion = IngestionService()
normalizer = LogNormalizer()
enrichment = AlertEnrichment()
incident_manager = IncidentManager()


@incident_bp.route('/active', methods=['GET'])
def get_active_incidents():
    """Get all active incidents"""
    try:
        hours = int(request.args.get('hours', 24))
        
        # Fetch and enrich alerts
        raw_alerts = ingestion.fetch_alerts_optimized(hours, limit=10000)
        alerts = []
        for alert in raw_alerts:
            if alert:
                normalized = normalizer.normalize_alert(alert)
                if normalized:
                    alerts.append(normalized)
        
        enriched_alerts = enrichment.enrich_alerts_batch(alerts)
        
        # Correlate to incidents
        incidents = incident_manager.correlate_to_incidents(enriched_alerts)
        
        # Filter active only
        active_incidents = [i for i in incidents if i['status'] in ['active', 'investigating']]
        
        return jsonify({
            "status": "success",
            "data": {
                "incidents": active_incidents,
                "total_incidents": len(active_incidents),
                "critical_incidents": len([i for i in active_incidents if i['severity'] == 'critical']),
                "high_incidents": len([i for i in active_incidents if i['severity'] == 'high'])
            }
        }), 200
        
    except Exception as e:
        logger.exception("Get active incidents error")
        return jsonify({"status": "error", "message": str(e)}), 500


@incident_bp.route('/<incident_id>', methods=['GET'])
def get_incident_details(incident_id):
    """Get detailed incident information"""
    try:
        # In production, fetch from database
        # For now, regenerate from alerts
        
        return jsonify({
            "status": "success",
            "data": {
                "incident_id": incident_id,
                "message": "Incident details endpoint - implement with database"
            }
        }), 200
        
    except Exception as e:
        logger.exception("Get incident details error")
        return jsonify({"status": "error", "message": str(e)}), 500


@incident_bp.route('/<incident_id>/assign', methods=['POST'])
def assign_incident(incident_id):
    """Assign incident to analyst"""
    try:
        data = request.get_json()
        analyst = data.get('analyst')
        
        # Update incident assignment in database
        
        return jsonify({
            "status": "success",
            "message": f"Incident {incident_id} assigned to {analyst}"
        }), 200
        
    except Exception as e:
        logger.exception("Assign incident error")
        return jsonify({"status": "error", "message": str(e)}), 500


@incident_bp.route('/<incident_id>/status', methods=['PUT'])
def update_incident_status(incident_id):
    """Update incident status"""
    try:
        data = request.get_json()
        new_status = data.get('status')
        
        # Update incident status in database
        
        return jsonify({
            "status": "success",
            "message": f"Incident {incident_id} status updated to {new_status}"
        }), 200
        
    except Exception as e:
        logger.exception("Update incident status error")
        return jsonify({"status": "error", "message": str(e)}), 500
```

### Phase 3: Frontend Incidents Page

**File:** `frontend/src/pages/Incidents.jsx`

```jsx
import { useState, useEffect } from 'react'
import { getActiveIncidents } from '../services/api'
import MetricCard from '../components/MetricCard'
import Card from '../components/Card'
import LoadingSpinner from '../components/LoadingSpinner'
import Badge from '../components/Badge'
import TimeFilter from '../components/TimeFilter'
import { AlertTriangle, Activity, Clock, Users, Shield } from 'lucide-react'

export default function Incidents() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [timeFilter, setTimeFilter] = useState(24)

  useEffect(() => {
    fetchData()
  }, [timeFilter])

  const fetchData = async () => {
    try {
      setLoading(true)
      const response = await getActiveIncidents(timeFilter)
      setData(response.data.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <LoadingSpinner size="lg" />
  if (!data) return null

  const { incidents, total_incidents, critical_incidents, high_incidents } = data

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">Incident Management</h1>
          <p className="text-gray-400">Active security incidents requiring investigation</p>
        </div>
        <TimeFilter value={timeFilter} onChange={setTimeFilter} />
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <MetricCard
          title="Active Incidents"
          value={total_incidents}
          icon={Activity}
          color="blue"
        />
        <MetricCard
          title="Critical"
          value={critical_incidents}
          icon={AlertTriangle}
          color="red"
        />
        <MetricCard
          title="High Severity"
          value={high_incidents}
          icon={Shield}
          color="orange"
        />
        <MetricCard
          title="Avg Response Time"
          value="15m"
          icon={Clock}
          color="green"
        />
      </div>

      {/* Incidents List */}
      <Card title="Active Incidents">
        <div className="space-y-4">
          {incidents.map((incident, index) => (
            <div key={index} className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 hover:border-gray-600 transition-colors">
              <div className="flex items-start justify-between mb-3">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <span className="text-gray-400 font-mono text-sm">{incident.incident_id}</span>
                    <h4 className="text-lg font-semibold text-white">{incident.title}</h4>
                    <Badge variant={incident.severity}>{incident.severity.toUpperCase()}</Badge>
                    <Badge variant={incident.status === 'active' ? 'critical' : 'medium'}>
                      {incident.status.toUpperCase()}
                    </Badge>
                  </div>
                  <p className="text-gray-300 text-sm mb-3">{incident.description}</p>
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-3">
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Related Alerts</p>
                  <p className="text-white font-semibold text-lg">{incident.alert_count}</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Source IPs</p>
                  <p className="text-white font-semibold text-lg">{incident.source_ips.length}</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Affected Hosts</p>
                  <p className="text-white font-semibold text-lg">{incident.target_hosts.length}</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Risk Score</p>
                  <p className={`font-semibold text-lg ${
                    incident.risk_score >= 80 ? 'text-red-500' :
                    incident.risk_score >= 60 ? 'text-orange-500' : 'text-yellow-500'
                  }`}>{incident.risk_score}</p>
                </div>
                <div className="bg-gray-900/50 p-2 rounded">
                  <p className="text-gray-400 text-xs">Duration</p>
                  <p className="text-white font-semibold">
                    {Math.round((new Date(incident.updated_at) - new Date(incident.created_at)) / 60000)}m
                  </p>
                </div>
              </div>

              {/* MITRE Mapping */}
              {incident.mitre_techniques.length > 0 && (
                <div className="mb-3">
                  <p className="text-xs text-gray-400 mb-2">MITRE ATT&CK:</p>
                  <div className="flex flex-wrap gap-2">
                    {incident.mitre_techniques.map((tech, idx) => (
                      <span key={idx} className="px-2 py-1 bg-purple-500/20 border border-purple-500/30 rounded text-xs text-purple-300">
                        {tech}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Recommended Actions */}
              {incident.recommended_actions.length > 0 && (
                <div className="pt-3 border-t border-gray-700">
                  <p className="text-xs text-gray-400 mb-2">Recommended Actions:</p>
                  <ul className="list-disc list-inside space-y-1">
                    {incident.recommended_actions.slice(0, 3).map((action, idx) => (
                      <li key={idx} className="text-sm text-gray-300">{action}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Action Buttons */}
              <div className="flex gap-2 mt-4">
                <button className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm text-white transition-colors">
                  Investigate
                </button>
                <button className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm text-white transition-colors">
                  Assign
                </button>
                <button className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm text-white transition-colors">
                  Close
                </button>
              </div>
            </div>
          ))}

          {incidents.length === 0 && (
            <div className="text-center text-gray-400 py-12">
              <Activity size={48} className="mx-auto mb-4 opacity-50" />
              <p className="text-lg">No active incidents</p>
              <p className="text-sm mt-2">All security events are under control</p>
            </div>
          )}
        </div>
      </Card>
    </div>
  )
}
```

---

## 📊 UBA Implementation

### Where UBA Data Comes From:

1. **Authentication Logs** (Already have: Rule 5710, 5503, 5760)
   - Failed logins
   - Successful logins
   - Login times
   - Login locations (IP addresses)

2. **File Access Logs** (Already have: syscheck/FIM)
   - File modifications
   - File access patterns
   - Sensitive file access

3. **Network Activity** (From Wazuh)
   - Unusual connections
   - Data transfer volumes
   - Protocol usage

### UBA Features to Implement:

1. **Login Pattern Analysis**
   - Baseline: User X logs in Mon-Fri 9am-5pm from IP 192.168.1.x
   - Anomaly: User X logs in Sunday 3am from IP 45.x.x.x (Russia)
   - Alert: "Unusual login time and location for User X"

2. **Impossible Travel Detection**
   - User logs in from New York at 10am
   - Same user logs in from London at 10:05am
   - Alert: "Impossible travel detected - account may be compromised"

3. **Privilege Escalation Monitoring**
   - Baseline: User Y has standard user privileges
   - Anomaly: User Y suddenly has admin privileges
   - Alert: "Unauthorized privilege escalation detected"

4. **Data Exfiltration Detection**
   - Baseline: User Z accesses 10 files per day
   - Anomaly: User Z accessed 1,000 files in 1 hour
   - Alert: "Potential data exfiltration - unusual file access volume"

### UBA Implementation Steps:

1. **Create User Profile Baseline** (7-30 days of data)
2. **Define Normal Behavior Patterns**
3. **Detect Deviations from Baseline**
4. **Score Anomalies** (0-100 risk score)
5. **Generate UBA Alerts**

---

## 🎯 Summary: What to Implement Next

### Priority 1: Incident Management (CRITICAL)
**Why:** SOC analysts need to work with incidents, not individual alerts
**Impact:** Reduces 175 SSH alerts to 1 manageable incident
**Effort:** 2-3 days
**Files to Create:**
- `backend/processors/incident_manager.py`
- `backend/routes/incident_api.py`
- `frontend/src/pages/Incidents.jsx`

### Priority 2: User Behavior Analytics (HIGH)
**Why:** Detect insider threats and compromised accounts
**Impact:** Catches threats that signature-based detection misses
**Effort:** 3-5 days
**Files to Create:**
- `backend/processors/uba_engine.py`
- `backend/routes/uba_api.py`
- `frontend/src/pages/UserBehavior.jsx`

### Priority 3: Incident Response Automation (MEDIUM)
**Why:** Automate common response actions
**Impact:** Faster response times, reduced manual work
**Effort:** 2-3 days
**Features:**
- Auto-assign incidents based on rules
- Auto-block IPs after threshold
- Auto-create tickets in external systems

---

## 🚀 Quick Start: Add Incidents Module

1. **Create incident manager** (backend/processors/incident_manager.py)
2. **Create incident API** (backend/routes/incident_api.py)
3. **Register API in app.py**
4. **Create frontend page** (frontend/src/pages/Incidents.jsx)
5. **Add to sidebar** (frontend/src/components/Sidebar.jsx)
6. **Add route** (frontend/src/App.jsx)

This will give you the most critical missing piece: **Incident Management**.

Would you like me to implement the Incidents module now?
