# Implementation Plan: Incident Management System

## Overview

This implementation plan transforms the SOC Intelligence Platform into an incident-driven security operations center. The system will automatically correlate hundreds of individual alerts into actionable incidents using multi-dimensional correlation, unified risk scoring, and campaign tracking. Implementation follows an 8-week roadmap building from core correlation through API layer to frontend integration.

## Tasks

- [ ] 1. Phase 1: Core Correlation Engine Enhancement (Week 1-2)
  - [x] 1.1 Enhance correlation_engine.py with multi-dimensional correlation
    - Implement attack pattern recognition for 7 attack types (SSH, Web, Windows Auth, Privilege Escalation, Malware, File Integrity, Vulnerability Exploit)
    - Implement entity correlation (Source IP, Target Host, User)
    - Implement temporal correlation with configurable time windows per attack type
    - Implement MITRE technique correlation
    - Add correlation rule configuration storage in database
    - _Requirements: 1.1-1.14, 2.1-2.9, 7.1-7.11_
  
  - [x] 1.2 Implement confidence scoring algorithm
    - Base score of 50 with bonuses for entity matching (+10 IP, +10 host, +15 user)
    - Temporal proximity bonus (+10 if within 10% of time window)
    - MITRE technique matching bonus (+15)
    - Cap confidence at 100
    - _Requirements: 2.6-2.9, 15.1-15.9_
  
  - [x] 1.3 Implement attack fingerprint generation
    - Generate SHA256 hash from source_ip + attack_type + target_host
    - Store fingerprints for deduplication and campaign tracking
    - Implement fingerprint-based incident lookup
    - _Requirements: 8.9-8.13, 24.1-24.2_
  
  - [x] 1.4 Implement time window management
    - Configure default time windows per attack type (SSH: 10min, Web: 5min, Windows: 10min, Priv Esc: 15min, Malware: 60min, File Integrity: 30min, Vuln: 20min)
    - Store time window configurations in database
    - Allow runtime configuration updates
    - _Requirements: 1.3, 1.6-1.14_
  
  - [x] 1.5 Implement basic deduplication logic
    - Check for existing incidents with same fingerprint within 24-hour window
    - Update existing incidents instead of creating duplicates
    - Append new alerts to existing incidents
    - Recalculate confidence scores on update
    - _Requirements: 8.1-8.13_
  
  - [ ]* 1.6 Write property tests for correlation engine
    - **Property 1: Alert grouping by attack type** - For any set of enriched alerts with the same attack_type, all alerts SHALL be evaluated for correlation together
    - **Property 2: Time window enforcement** - For any set of alerts, only alerts within the configured time window SHALL be correlated into the same incident
    - **Property 3: Confidence score bounds** - For any incident, confidence_score SHALL be between 0 and 100 inclusive
    - **Property 4: Minimum threshold enforcement** - For any attack type, incidents SHALL only be created when alert count >= configured minimum threshold
    - **Validates: Requirements 1.1-1.14, 2.1-2.9, 15.1-15.9**

- [ ] 2. Phase 2: Incident Manager Service & Database Schema (Week 2-3)
  - [x] 2.1 Create database schema and migrations
    - Create incidents table (incident_id, title, attack_type, severity, priority, confidence_score, risk_score, attack_fingerprint, status, created_at, updated_at, assigned_to, closed_at, last_alert_at, last_escalated_at, escalation_count)
    - Create incident_alerts table (incident_id, alert_id, linked_at)
    - Create incident_timeline table (timeline_id, incident_id, event_type, description, timestamp, analyst)
    - Create incident_notes table (note_id, incident_id, analyst, note, timestamp)
    - Create incident_tags table (incident_id, tag, created_at)
    - Create incident_playbooks table (playbook_id, name, attack_type, description, steps, estimated_time_minutes)
    - Create incident_escalations table (escalation_id, incident_id, escalated_at, escalation_reason, notified_users)
    - Create incident_threat_intel table (incident_id, ip_reputation, malware_hash_score, domain_reputation, threat_actor, campaign_name)
    - Create incident_campaign_links table (link_id, attack_fingerprint, incident_id, linked_at)
    - Create incident_false_positives table (fp_id, incident_id, attack_type, marked_at, marked_by, reason)
    - Add indexes on attack_fingerprint, risk_score, status, created_at, assigned_to
    - _Requirements: 22.1-22.15_
  
  - [x] 2.2 Create incident_manager.py service with core data models
    - Define Incident dataclass with all fields
    - Define TimelineEntry, IncidentNote, ThreatIntelligence, PlaybookExecution dataclasses
    - Implement database connection and session management
    - Implement basic CRUD operations (create, read, update)
    - _Requirements: 22.1-22.15_
  
  - [x] 2.3 Implement incident lifecycle state machine
    - Define valid state transitions (New → Investigating → Resolved/FalsePositive → Closed)
    - Implement transition_state() with validation
    - Record state transitions in timeline
    - Prevent invalid transitions
    - Handle special cases (False Positive → ML Suppression, Closed → terminal state)
    - _Requirements: 5.1-5.18_
  
  - [x] 2.4 Implement unified risk score calculation
    - Calculate weighted risk score: 40% alert_risk + 25% asset_criticality + 20% threat_intel + 15% attack_pattern
    - Query Asset Service for asset criticality (Critical=100, High=75, Medium=50, Low=25)
    - Use default threat_intel=50 when unavailable
    - Map attack patterns to scores (malware=100, priv_esc=90, vuln=85, ssh=70, web=60, windows=65, file=55)
    - Auto-escalate to Critical priority when risk_score >= 85
    - Store risk_score breakdown for transparency
    - _Requirements: 25.1-25.24_
  
  - [x] 2.5 Implement incident creation and update logic
    - Generate globally unique incident IDs (INC-YYYY-NNNNNN format)
    - Create incidents from correlated alerts
    - Update existing incidents with new alerts
    - Recalculate severity, priority, confidence, and risk scores on update
    - Update last_alert_at timestamp
    - Add timeline entries for all changes
    - _Requirements: 16.1-16.9, 8.3-8.6_
  
  - [ ]* 2.6 Write property tests for incident manager
    - **Property 5: State transition validity** - For any incident, state transitions SHALL only occur through valid paths defined in state machine
    - **Property 6: Risk score calculation** - For any incident, risk_score SHALL equal (0.40 × alert_risk + 0.25 × asset_criticality + 0.20 × threat_intel + 0.15 × attack_pattern) rounded to integer
    - **Property 7: Incident ID uniqueness** - For any two incidents created at any time, incident_id SHALL be unique
    - **Property 8: Incident ID format** - For any incident, incident_id SHALL match pattern INC-YYYY-NNNNNN where YYYY is creation year
    - **Validates: Requirements 5.1-5.18, 25.1-25.24, 16.1-16.9**

- [ ] 3. Checkpoint - Core functionality validation
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 4. Phase 3: Campaign Tracking & Enhanced Deduplication (Week 3-4)
  - [x] 4.1 Implement 30-day correlation memory
    - Query for incidents with matching fingerprint within 30-day window
    - Link related incidents in incident_campaign_links table
    - Calculate campaign metrics (duration, frequency, persistence level)
    - Add timeline entries noting campaign relationships
    - _Requirements: 24.3-24.20_
  
  - [ ] 4.2 Implement campaign tracking system
    - Implement track_campaign() function
    - Implement calculate_campaign_metrics() function
    - Track first_seen, last_seen, duration, frequency, persistence
    - Aggregate source IPs, target hosts, and total alerts across campaign
    - _Requirements: 24.1-24.20_
  
  - [ ] 4.3 Enhance deduplication with fingerprints
    - Check for existing incidents with same fingerprint beyond 24-hour window
    - Link incidents as campaign activity instead of merging
    - Maintain separate incidents but show campaign relationship
    - _Requirements: 8.9-8.13, 24.16_
  
  - [ ] 4.4 Implement campaign metrics calculation
    - Calculate total incidents per campaign
    - Calculate campaign duration in hours
    - Calculate incident frequency per day
    - Determine persistence level (High: >7 days, Medium: >2 days, Low: <=2 days)
    - _Requirements: 24.12-24.14, 24.20_
  
  - [ ]* 4.5 Write property tests for campaign tracking
    - **Property 9: Campaign fingerprint consistency** - For any incident, attack_fingerprint SHALL equal SHA256(source_ip + attack_type + target_host)
    - **Property 10: Campaign linking** - For any two incidents with same attack_fingerprint within 30 days, they SHALL be linked in incident_campaign_links
    - **Property 11: Campaign metrics accuracy** - For any campaign, duration SHALL equal (last_incident.created_at - first_incident.created_at) in hours
    - **Validates: Requirements 24.1-24.20**

- [ ] 5. Phase 4: REST API Layer (Week 4-5)
  - [ ] 5.1 Create incident_api.py with core endpoints
    - Implement GET /api/incidents/active (return New and Investigating incidents)
    - Implement GET /api/incidents/{incident_id} (return full incident details with timeline)
    - Implement GET /api/incidents/search (support filtering by severity, status, attack_type, assigned_to, date_range, source_ip, target_host, tags, risk_score_range)
    - Implement pagination with configurable page size
    - Add input validation and error handling
    - Return appropriate HTTP status codes (200, 400, 404, 500)
    - _Requirements: 9.1-9.31, 12.1-12.11_
  
  - [ ] 5.2 Implement incident modification endpoints
    - Implement POST /api/incidents/{incident_id}/assign (assign analyst)
    - Implement PUT /api/incidents/{incident_id}/status (update status with validation)
    - Implement PUT /api/incidents/{incident_id}/priority (update priority)
    - Implement POST /api/incidents/{incident_id}/notes (add note to timeline)
    - Implement POST /api/incidents/{incident_id}/tags (add tag)
    - Implement DELETE /api/incidents/{incident_id}/tags/{tag} (remove tag)
    - Add timeline entries for all modifications
    - _Requirements: 9.5-9.22, 21.1-21.12_
  
  - [ ] 5.3 Implement campaign and false positive endpoints
    - Implement GET /api/incidents/{incident_id}/campaign (return related incidents)
    - Implement GET /api/campaigns/{fingerprint} (return all incidents with fingerprint)
    - Implement PUT /api/incidents/{incident_id}/mark-false-positive (transition to False Positive state, send to ML Suppression Engine)
    - Add "False Positive" tag automatically
    - Record in incident_false_positives table
    - _Requirements: 9.21-9.26, 5.15-5.18, 24.7-24.11_
  
  - [ ] 5.4 Implement metrics and reporting endpoints
    - Implement GET /api/incidents/metrics (MTTD, MTTR, volume trends, severity distribution, analyst workload, false positive rate, campaign statistics)
    - Implement GET /api/incidents/risk-distribution (risk score distribution across active incidents)
    - Support time range filtering for metrics
    - Calculate mean time to detect, respond, and resolve
    - _Requirements: 13.1-13.18, 9.27-9.28, 25.17, 25.24_
  
  - [ ] 5.5 Implement dashboard integration endpoints
    - Implement GET /api/dashboard/incidents/overview (incident count, critical count, high severity count, average response time, top 5 active incidents)
    - Support time window filtering
    - Optimize for dashboard performance
    - _Requirements: 10.1-10.7_
  
  - [ ] 5.6 Implement alert-to-incident linking endpoints
    - Implement GET /api/alerts/{alert_id}/incident (return associated incident)
    - Return 404 if alert not part of any incident
    - Maintain bidirectional links
    - Limit alert IDs in incident response to 100 for performance
    - _Requirements: 14.1-14.7_
  
  - [ ]* 5.7 Write integration tests for API endpoints
    - Test incident creation and retrieval
    - Test state transitions via API
    - Test false positive marking and ML integration
    - Test campaign endpoint responses
    - Test search and filtering
    - Test pagination
    - Test error handling (400, 404, 500)
    - _Requirements: 9.1-9.31_

- [x] 6. Phase 5: Escalation Engine & Playbooks (Week 5-6)
  - [x] 6.1 Implement escalation engine
    - Implement check_escalations() background task (runs every 5 minutes)
    - Escalate Critical priority unassigned for 15 minutes
    - Escalate Critical severity in New state for 30 minutes
    - Escalate High priority unassigned for 60 minutes
    - Prevent duplicate escalations within 30 minutes
    - Track escalation count per incident
    - _Requirements: 18.1-18.13_
  
  - [x] 6.2 Implement multi-channel notifications
    - Implement send_email_notification() function
    - Implement send_slack_notification() function (webhook)
    - Implement send_webhook_notification() function (generic)
    - Allow configuration of notification channels per escalation rule
    - Record escalations in incident_escalations table
    - Add timeline entries for escalations
    - _Requirements: 18.6-18.10_
  
  - [x] 6.3 Implement manual escalation endpoint
    - Implement POST /api/incidents/{incident_id}/escalate
    - Allow manual escalation with custom reason
    - Send notifications via configured channels
    - Update escalation count and last_escalated_at
    - _Requirements: 9.11-9.12, 18.13_
  
  - [x] 6.4 Create built-in playbooks
    - Create SSH Brute Force playbook (5 steps: Verify pattern → Check successful login → Block IP → Notify admin → Review SSH config)
    - Create Web Attack playbook (5 steps: Analyze vectors → Check exploitation → Block IP → Update WAF → Schedule vuln scan)
    - Create Malware Detection playbook (6 steps: Isolate host → Collect forensics → Run scan → Identify malware → Remediate → Restore)
    - Store playbooks in incident_playbooks table
    - Define PlaybookStep structure (step_number, title, description, action_type, automation_function, expected_outcome)
    - _Requirements: 19.1-19.9_
  
  - [x] 6.5 Implement playbook execution engine
    - Implement execute_playbook() function
    - Track playbook execution progress in incident timeline
    - Record execution in PlaybookExecution dataclass
    - Support manual and automated steps
    - Implement GET /api/incidents/{incident_id}/playbooks (return recommended playbooks)
    - Implement POST /api/incidents/{incident_id}/playbooks/execute (execute playbook)
    - _Requirements: 19.10-19.15, 9.15-9.18_
  
  - [x] 6.6 Implement custom playbook support
    - Allow creation of custom playbooks via API
    - Validate playbook structure
    - Support automation function references
    - Store custom playbooks in database
    - _Requirements: 19.10-19.11_
  
  - [ ]* 6.7 Write property tests for escalation and playbooks
    - **Property 12: Escalation timing** - For any Critical priority incident unassigned for 15+ minutes, escalation SHALL be triggered
    - **Property 13: Escalation deduplication** - For any incident, escalations SHALL not occur more than once per 30-minute window
    - **Property 14: Playbook step ordering** - For any playbook, steps SHALL be ordered sequentially by step_number
    - **Validates: Requirements 18.1-18.13, 19.1-19.15**

- [ ] 7. Checkpoint - Integration validation
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Phase 6: Service Integration & Background Tasks (Week 6-7)
  - [x] 8.1 Integrate with Asset Service
    - Query Asset Service for asset criticality in risk score calculation
    - Handle Asset Service unavailability gracefully (use default Medium=50)
    - Cache asset criticality data for performance
    - Log warnings when Asset Service unavailable
    - _Requirements: 23.1-23.2, 25.4_
  
  - [ ] 8.2 Integrate with MITRE Service
    - Query MITRE Service for technique and tactic mappings
    - Aggregate unique MITRE techniques across incident alerts
    - Aggregate unique MITRE tactics across incident alerts
    - Handle MITRE Service unavailability gracefully
    - Implement retry logic with exponential backoff
    - _Requirements: 3.1-3.8, 23.5-23.6_
  
  - [ ] 8.3 Integrate with ML Suppression Engine
    - Send false positive data to ML Suppression Engine when incident marked as False Positive
    - Include incident details (attack_type, alerts, patterns, reason)
    - Handle ML Suppression Engine unavailability gracefully
    - Track false positive rate per attack type
    - _Requirements: 5.16, 23.7-23.8_
  
  - [x] 8.4 Implement auto-closure background task
    - Implement check_auto_closure() function (runs hourly)
    - Auto-resolve incidents with no new alerts for 24 hours (exclude manually assigned and Critical priority)
    - Auto-close incidents in Resolved state for 7 days
    - Add timeline entries with auto-closure reasons
    - Allow configuration of thresholds
    - _Requirements: 17.1-17.10_
  
  - [x] 8.5 Implement escalation background task
    - Schedule check_escalations() to run every 5 minutes
    - Implement background task scheduler (APScheduler or similar)
    - Handle task failures gracefully
    - Log escalation actions
    - _Requirements: 18.1-18.13_
  
  - [x] 8.6 Implement recommended actions aggregation
    - Aggregate recommended actions from all incident alerts
    - Deduplicate actions
    - Prioritize by relevance
    - Limit to top 5 actions
    - Add attack-type-specific recommendations
    - _Requirements: 11.1-11.8_
  
  - [ ] 8.7 Implement threat intelligence preparation
    - Add threat intelligence fields to incident model (ip_reputation, malware_hash_score, domain_reputation, threat_actor, campaign_name)
    - Initialize all fields to null
    - Return fields in API responses
    - Document integration points for VirusTotal, AbuseIPDB, AlienVault OTX, MISP
    - Use threat intel in risk score calculation when available
    - _Requirements: 20.1-20.12, 25.5-25.7_
  
  - [ ]* 8.8 Write integration tests for service interactions
    - Test Asset Service integration with mock responses
    - Test MITRE Service integration with retry logic
    - Test ML Suppression Engine integration
    - Test graceful degradation when services unavailable
    - Test auto-closure task execution
    - Test escalation task execution
    - _Requirements: 23.1-23.13_

- [ ] 9. Phase 7: Performance Optimization (Week 7)
  - [ ] 9.1 Implement caching layer
    - Cache active incidents (TTL: 60 seconds)
    - Cache incident details (TTL: 30 seconds)
    - Cache campaign lookups (TTL: 300 seconds)
    - Implement cache invalidation on updates
    - Use Redis or in-memory cache
    - _Requirements: Performance target <5 second correlation latency_
  
  - [ ] 9.2 Optimize database queries
    - Add database indexes on frequently queried fields
    - Implement cursor-based pagination for large result sets
    - Optimize JOIN queries for incident retrieval
    - Use database connection pooling
    - _Requirements: 22.11-22.13, Performance target 1000+ alerts/minute_
  
  - [ ] 9.3 Implement batch processing for correlation
    - Process alerts in batches for efficiency
    - Implement transaction safety for incident creation
    - Handle concurrent incident creation without ID collisions
    - Optimize fingerprint lookups with database indexes
    - _Requirements: 16.7, Performance target 1000+ alerts/minute_
  
  - [ ]* 9.4 Write performance tests
    - Test correlation latency with 1000+ alerts/minute
    - Test API response times under load
    - Test database query performance
    - Test cache effectiveness
    - **Validates: Performance targets from design document**

- [ ] 10. Phase 8: Frontend Integration (Week 8)
  - [ ] 10.1 Create Incident Management UI page
    - Create frontend/src/pages/Incidents.jsx
    - Implement incident list view with filtering (severity, status, attack_type, assigned_to, date_range, risk_score_range)
    - Implement incident detail view with timeline
    - Implement incident assignment UI
    - Implement status transition UI with validation
    - Implement note adding UI
    - Implement tag management UI
    - Implement manual escalation UI
    - Implement false positive marking UI
    - Display risk score with breakdown visualization
    - Display campaign relationships
    - _Requirements: 9.1-9.31, 12.1-12.11, 21.1-21.12_
  
  - [ ] 10.2 Implement incident metrics dashboard
    - Add incident metrics to main dashboard
    - Display incident count, critical count, high severity count
    - Display average response time
    - Display top 5 active incidents
    - Display risk score distribution chart
    - Display campaign tracking statistics
    - _Requirements: 10.1-10.7, 13.1-13.18_
  
  - [ ] 10.3 Implement playbook execution UI
    - Display recommended playbooks for incident
    - Show playbook steps with progress tracking
    - Allow playbook execution from UI
    - Display playbook execution history in timeline
    - _Requirements: 19.13-19.15_
  
  - [ ] 10.4 Implement campaign tracking visualization
    - Create campaign timeline view
    - Display related incidents in campaign
    - Show campaign metrics (duration, frequency, persistence)
    - Visualize attack progression over time
    - _Requirements: 24.7-24.20_
  
  - [ ] 10.5 Integrate with existing navigation
    - Add "Incidents" menu item to Header.jsx
    - Update routing in App.jsx
    - Ensure consistent styling with existing pages
    - Add incident count badge to navigation
    - _Requirements: Frontend integration_
  
  - [ ]* 10.6 Write frontend integration tests
    - Test incident list rendering
    - Test incident detail view
    - Test filtering and search
    - Test state transitions
    - Test playbook execution
    - Test campaign visualization
    - _Requirements: 9.1-9.31_

- [ ] 11. Final checkpoint - System validation
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 12. Documentation and Deployment
  - [ ] 12.1 Create API documentation
    - Document all 31 REST API endpoints
    - Include request/response examples
    - Document error codes and messages
    - Document authentication requirements
    - _Requirements: 9.1-9.31_
  
  - [ ] 12.2 Create user documentation
    - Document incident lifecycle workflow
    - Document escalation procedures
    - Document playbook usage
    - Document campaign tracking features
    - Document risk score interpretation
    - _Requirements: User documentation_
  
  - [ ] 12.3 Create deployment guide
    - Document database migration steps
    - Document configuration requirements
    - Document background task setup
    - Document notification channel configuration
    - Document integration with existing services
    - _Requirements: Deployment documentation_
  
  - [ ] 12.4 Update system architecture documentation
    - Update ARCHITECTURE.md with incident management components
    - Document data flow diagrams
    - Document integration points
    - Document performance characteristics
    - _Requirements: System documentation_

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at major milestones
- Property tests validate universal correctness properties from design document
- Integration tests validate API contracts and service interactions
- Performance tests validate scalability targets (1000+ alerts/minute, <5 second latency)
- Implementation uses Python as specified in design document
- All code integrates with existing backend structure (backend/processors/, backend/services/, backend/routes/)
- Database schema supports PostgreSQL with proper indexing for performance
- Background tasks use APScheduler or similar for auto-closure and escalation
- Frontend uses React with existing component patterns and styling
