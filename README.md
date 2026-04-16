# SOC Intelligence Platform

A comprehensive Security Operations Center (SOC) platform built around Wazuh, featuring 12 core modules for advanced threat detection, analysis, and compliance monitoring.

## Architecture Overview

```
Data Sources → Ingestion → Normalization → Correlation → Detection
                                ↓
                    Noise Reduction + ML Suppression
                                ↓
                    Forensic Scoring + MITRE Mapping
                                ↓
                    Gap Analysis + Compliance
                                ↓
                    Asset Visibility + Reporting
```

## 12 Core Modules + AI Copilot

1. **Data Ingestion Layer** - Collects logs from Wazuh agents, OS logs, FIM events, vulnerability scans
2. **Normalization Engine** - Converts all logs into common format
3. **Correlation Engine** - Combines multiple alerts into security incidents
4. **Detection Engine** - Rule-based threat detection (brute force, privilege escalation, etc.)
5. **Noise Reduction Engine** - Identifies and filters noisy alerts (70-90% reduction)
6. **ML Suppression Engine** - Machine learning for intelligent alert suppression
7. **Forensic Scoring Engine** - Risk scoring for assets based on multiple factors
8. **MITRE ATT&CK Mapping** - Maps alerts to MITRE framework techniques
9. **Gap Analysis Engine** - Identifies detection coverage gaps
10. **Compliance Engine** - Tracks PCI DSS, NIST CSF, ISO 27001 compliance
11. **Asset Visibility Engine** - Complete asset inventory and monitoring
12. **Reporting & Dashboard** - SOC overview and executive reports
13. **🤖 SOC AI Copilot** - Natural language interface to all analytics (NEW!)

## Backend Structure

```
backend/
├── core/
│   └── wazuh_client.py          # Wazuh API client
├── services/
│   ├── ingestion_service.py     # Module 1: Data ingestion
│   ├── mitre_service.py         # Module 8: MITRE mapping
│   └── asset_service.py         # Module 11: Asset visibility
├── processors/
│   ├── log_normalizer.py        # Module 2: Normalization
│   ├── correlation_engine.py    # Module 3: Correlation
│   ├── detection_engine.py      # Module 4: Detection
│   ├── noise_analyzer.py        # Module 5: Noise reduction
│   ├── ml_suppression_engine.py # Module 6: ML suppression
│   ├── forensic_score_engine.py # Module 7: Forensic scoring
│   ├── gap_analyzer.py          # Module 9: Gap analysis
│   └── compliance_mapper.py     # Module 10: Compliance
└── routes/
    ├── dashboard_api.py         # Module 12: Dashboard
    ├── noise_api.py
    ├── ml_api.py
    ├── forensic_api.py
    ├── mitre_api.py
    ├── gap_api.py
    ├── compliance_api.py
    └── asset_api.py
```

## API Endpoints

### Dashboard
- `GET /api/dashboard/overview` - SOC overview with key metrics
- `GET /api/dashboard/threat-detection` - Threat detection analysis

### Noise Analysis
- `GET /api/noise/analysis` - Comprehensive noise analysis

### ML Suppression
- `GET /api/ml/suppression` - ML-based suppression recommendations

### Forensic Scoring
- `GET /api/forensic/scores` - Asset risk scores

### MITRE ATT&CK
- `GET /api/mitre/analysis` - MITRE framework coverage

### Gap Analysis
- `GET /api/gap/analysis` - Detection gap analysis

### Compliance
- `GET /api/compliance/analysis` - Compliance framework analysis

### Assets
- `GET /api/assets/inventory` - Complete asset inventory
- `GET /api/assets/<agent_id>` - Detailed asset information

### 🤖 SOC AI Copilot
- `POST /api/copilot/ask` - Ask questions in natural language
  - Request: `{"question": "What is our alert noise level?"}`
  - Returns: Answer, data, and actionable recommendations
  - See `COPILOT_GUIDE.md` for examples

### Security Posture
- `GET /api/security/posture` - Unified security status (all metrics in one call)

## Installation

### Backend Setup

1. Install dependencies:
```bash
cd backend
pip install -r requirements.txt
```

2. Configure Wazuh connection in `backend/core/wazuh_client.py` (already configured with your credentials)

3. Run the application:
```bash
python app.py
```

The API will be available at `http://localhost:5000`

### Frontend Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Start development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

See `FRONTEND_SETUP.md` for detailed instructions.

## Key Features

### Incident Correlation
Automatically correlates alerts into incidents:
- Account Compromise (failed logins + privilege escalation + user creation)
- Ransomware Activity (file encryption + mass deletion + suspicious processes)
- Lateral Movement (SMB/RDP connections + credential access)
- Data Exfiltration (large uploads + unusual network + file access)

### Detection Rules
Built-in detection for:
- Brute force attacks (>10 failed logins in 5 minutes)
- Privilege escalation attempts
- Suspicious command execution
- File tampering
- Malware detection

### Forensic Risk Scoring
Risk score formula:
```
Risk Score = (vulnerabilities × 0.4) + (alerts × 0.3) + 
             (MITRE techniques × 0.2) + (FIM changes × 0.1)
```

### Compliance Frameworks
- PCI DSS v4.0 (logging, monitoring, IDS requirements)
- NIST Cybersecurity Framework (detection, response)
- ISO 27001:2013 (event logging, security events)

## Usage Examples

### Get Dashboard Overview
```bash
curl http://localhost:5000/api/dashboard/overview?hours=24
```

### Get Noise Analysis
```bash
curl http://localhost:5000/api/noise/analysis?hours=24
```

### 🤖 Ask the SOC AI Copilot
```bash
curl -X POST http://localhost:5000/api/copilot/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is our alert noise level?"}'
```

**Example Questions:**
- "What is our alert noise level?"
- "Which hosts are most risky?"
- "What is our MITRE coverage?"
- "Are we compliant with ISO 27001?"
- "Which alerts should we suppress?"
- "What attacks are happening now?"

See `COPILOT_GUIDE.md` for full documentation.

### Get Forensic Scores
```bash
curl http://localhost:5000/api/forensic/scores?hours=24
```

### Get MITRE Coverage
```bash
curl http://localhost:5000/api/mitre/analysis?hours=24
```

## Next Steps

1. **Frontend Development** - Build React/Vue dashboard with sidebar navigation
2. **Threat Correlation Enhancement** - Add more incident patterns
3. **ML Model Training** - Train custom models on your data
4. **Automated Response** - Add playbooks for automated incident response
5. **Report Generation** - PDF/Excel report exports
6. **Real-time Alerts** - WebSocket integration for live updates

## Wazuh Connection Details

- Manager API: https://103.139.59.211:55000
- Indexer: https://103.139.59.211:9200
- Credentials configured in `core/wazuh_client.py`

## License

MIT License
