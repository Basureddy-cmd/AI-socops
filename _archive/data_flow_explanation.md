# SOC Platform Data Flow Explanation

## How Different Pages Fetch Data

### 1. **Alert Triage Page** (`/api/unified/alerts/triage`)
- **Data Source**: Webhook-processed alerts + Direct Wazuh queries
- **Purpose**: Shows unprocessed alerts that need analyst attention
- **Pagination**: Yes (page, page_size)
- **Real-time**: Yes, fetches latest alerts
- **Filtering**: Status, severity, assigned_to, search, time range, IP addresses, rule IDs, MITRE IDs, IOCs

### 2. **Security Posture Page** (`/api/security/posture`)
- **Data Source**: Direct Wazuh API queries
- **Purpose**: Overall security health assessment
- **Metrics**: Security score, alert counts, agent status
- **Calculation**: Risk level based on alert patterns and severity
- **Time-based**: Uses configurable time window (hours parameter)

### 3. **Dashboard Overview** (`/api/dashboard/overview`)
- **Data Source**: Aggregated Wazuh data
- **Purpose**: Executive-level security metrics
- **Includes**: Alert trends, severity distribution, threat detection
- **Time-based**: Configurable time window

### 4. **Unified Metrics** (`/api/unified/metrics`)
- **Data Source**: Combined webhook + direct Wazuh
- **Purpose**: Comprehensive analytics across all data sources
- **Includes**: 
  - Total alerts: 5000
  - Unprocessed alerts: 192 (for triage)
  - Processed alerts: 4808
  - Processing rate: 96.2%
  - Severity distribution
  - Hourly distribution
  - Top hosts and rules

## Data Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Wazuh Manager │────│  Webhook System  │────│  Unified API    │
│   (Direct API)  │    │  (Processed)     │    │  (Aggregates)   │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   Frontend      │
                    │  (React App)    │
                    └─────────────────┘
```

## Alert Processing Flow

1. **Ingestion**: Wazuh agents send alerts to Wazuh Manager
2. **Webhook Processing**: Alerts are processed through webhook system for enrichment
3. **Storage**: Processed alerts stored in local database/cache
4. **Unified API**: Combines webhook data + direct Wazuh queries
5. **Frontend**: React components fetch from unified endpoints

## Current Data Status

- **Total Alerts**: 5,000 (last 24 hours)
- **Unprocessed**: 192 alerts needing triage
- **Processed**: 4,808 alerts already handled
- **Processing Rate**: 96.2% efficiency
- **Critical Alerts**: 0 (good security posture)
- **High Alerts**: 116 (need attention)

## Page-Specific Data Bases

### Alert Triage
- **Basis**: Unprocessed alerts from webhook
- **Shows**: Alerts needing analyst action
- **Updates**: Real-time as new alerts arrive
- **Actions**: Assign, resolve, mark false positive, create incidents

### Security Posture  
- **Basis**: Overall security metrics
- **Shows**: Risk scores, trends, agent health
- **Updates**: Hourly calculations
- **Purpose**: Strategic security overview

### Dashboard
- **Basis**: Executive metrics
- **Shows**: High-level trends and summaries
- **Updates**: Configurable time windows
- **Purpose**: Management reporting

## Runtime Error Explanation

The error "A listener indicated an asynchronous response by returning true, but the message channel closed before a response was received" is typically caused by:

1. **Browser Extensions**: Some extensions interfere with React DevTools
2. **Chrome DevTools**: Hot module replacement conflicts
3. **Network Issues**: Intermittent connection problems

**Solutions**:
- Disable browser extensions temporarily
- Clear browser cache and hard refresh (Ctrl+F5)
- Close and reopen DevTools
- Check browser console for specific errors

## API Endpoint Summary

| Endpoint | Purpose | Data Source | Real-time |
|----------|---------|-------------|-----------|
| `/api/unified/alerts/triage` | Alert triage queue | Webhook + Wazuh | ✅ |
| `/api/unified/metrics` | Analytics metrics | Combined sources | ✅ |
| `/api/security/posture` | Security assessment | Direct Wazuh | ✅ |
| `/api/dashboard/overview` | Executive dashboard | Aggregated | ✅ |
| `/api/unified/health` | Service health | System status | ✅ |
