-- Migration 001: Create Incident Management Tables
-- SOC Intelligence Platform - Incident Management System
-- Created: 2026-01-XX
-- Description: Creates 10 tables for comprehensive incident tracking and management

-- ============================================================================
-- Table 1: incidents (Primary Table)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incidents (
    incident_id VARCHAR(20) PRIMARY KEY,  -- Format: INC-YYYY-NNNNNN
    
    -- Basic Information
    title VARCHAR(255) NOT NULL,
    description TEXT,
    attack_type VARCHAR(50) NOT NULL,
    attack_fingerprint VARCHAR(64) NOT NULL,  -- SHA256 hash for campaign tracking
    
    -- Severity and Priority
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('Critical', 'High', 'Medium', 'Low')),
    priority VARCHAR(20) NOT NULL CHECK (priority IN ('Critical', 'High', 'Medium', 'Low')),
    confidence_score INTEGER NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 100),
    risk_score INTEGER NOT NULL CHECK (risk_score >= 0 AND risk_score <= 100),
    
    -- Lifecycle
    status VARCHAR(20) NOT NULL CHECK (status IN ('New', 'Investigating', 'Resolved', 'FalsePositive', 'Closed')),
    assigned_to VARCHAR(100),
    
    -- MITRE ATT&CK
    mitre_techniques TEXT[],  -- Array of technique IDs
    mitre_tactics TEXT[],  -- Array of tactic names
    
    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    first_alert_at TIMESTAMP NOT NULL,
    last_alert_at TIMESTAMP NOT NULL,
    closed_at TIMESTAMP,
    
    -- Escalation
    escalation_count INTEGER DEFAULT 0,
    last_escalated_at TIMESTAMP,
    
    -- Metrics
    alert_count INTEGER DEFAULT 0
);

-- Critical indexes for performance at 1000+ alerts/minute
CREATE INDEX IF NOT EXISTS idx_incidents_attack_fingerprint ON incidents(attack_fingerprint);
CREATE INDEX IF NOT EXISTS idx_incidents_risk_score ON incidents(risk_score DESC);
CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status);
CREATE INDEX IF NOT EXISTS idx_incidents_created_at ON incidents(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_incidents_assigned_to ON incidents(assigned_to);
CREATE INDEX IF NOT EXISTS idx_incidents_priority ON incidents(priority);

-- Composite index for active incidents query optimization
CREATE INDEX IF NOT EXISTS idx_incidents_active ON incidents(status, priority, risk_score DESC) 
WHERE status IN ('New', 'Investigating');

COMMENT ON TABLE incidents IS 'Primary incidents table - Core incident data with lifecycle management';
COMMENT ON COLUMN incidents.attack_fingerprint IS 'SHA256 hash(source_ip + attack_type + target_host) for campaign tracking';
COMMENT ON COLUMN incidents.risk_score IS 'Unified risk score: 40% alert_risk + 25% asset_criticality + 20% threat_intel + 15% attack_pattern';
COMMENT ON COLUMN incidents.confidence_score IS 'Correlation confidence (0-100): Base 50 + entity/temporal/MITRE bonuses';


-- ============================================================================
-- Table 2: incident_alerts (Alert Linking)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incident_alerts (
    id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    alert_id VARCHAR(100) NOT NULL,  -- Reference to alert in main alerts table
    linked_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    UNIQUE(incident_id, alert_id)
);

CREATE INDEX IF NOT EXISTS idx_incident_alerts_incident_id ON incident_alerts(incident_id);
CREATE INDEX IF NOT EXISTS idx_incident_alerts_alert_id ON incident_alerts(alert_id);

COMMENT ON TABLE incident_alerts IS 'Links incidents to alerts - Many-to-many relationship';


-- ============================================================================
-- Table 3: incident_timeline (Activity Tracking)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incident_timeline (
    timeline_id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,  -- state_change, assignment, note, escalation, playbook_step
    description TEXT NOT NULL,
    details JSONB,  -- Additional structured data
    actor VARCHAR(100),  -- User or system that triggered event
    timestamp TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_incident_timeline_incident_id ON incident_timeline(incident_id);
CREATE INDEX IF NOT EXISTS idx_incident_timeline_timestamp ON incident_timeline(timestamp DESC);

COMMENT ON TABLE incident_timeline IS 'Audit trail for all incident activities';
COMMENT ON COLUMN incident_timeline.event_type IS 'Event types: state_change, assignment, note, escalation, playbook_step, tag_added';


-- ============================================================================
-- Table 4: incident_notes (Analyst Notes)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incident_notes (
    note_id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    analyst VARCHAR(100) NOT NULL,
    note TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_incident_notes_incident_id ON incident_notes(incident_id);
CREATE INDEX IF NOT EXISTS idx_incident_notes_timestamp ON incident_notes(timestamp DESC);

COMMENT ON TABLE incident_notes IS 'Analyst notes and comments for collaboration';


-- ============================================================================
-- Table 5: incident_tags (Categorization)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incident_tags (
    id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    tag VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    created_by VARCHAR(100),
    
    UNIQUE(incident_id, tag)
);

CREATE INDEX IF NOT EXISTS idx_incident_tags_incident_id ON incident_tags(incident_id);
CREATE INDEX IF NOT EXISTS idx_incident_tags_tag ON incident_tags(tag);

COMMENT ON TABLE incident_tags IS 'Incident tagging for categorization (e.g., APT, Insider Threat)';


-- ============================================================================
-- Table 6: incident_playbooks (Response Playbooks)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incident_playbooks (
    playbook_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    attack_type VARCHAR(50) NOT NULL,
    description TEXT,
    steps JSONB NOT NULL,  -- Array of playbook steps
    estimated_time_minutes INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_incident_playbooks_attack_type ON incident_playbooks(attack_type);

COMMENT ON TABLE incident_playbooks IS 'Response playbooks for common attack types';
COMMENT ON COLUMN incident_playbooks.steps IS 'JSON array of playbook steps with action_type, description, automation_function';


-- ============================================================================
-- Table 7: incident_escalations (Escalation History)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incident_escalations (
    escalation_id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    escalated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    escalation_reason TEXT NOT NULL,
    notified_users TEXT[],  -- Array of email addresses
    notification_channels JSONB  -- {email: true, slack: true, webhook: false}
);

CREATE INDEX IF NOT EXISTS idx_incident_escalations_incident_id ON incident_escalations(incident_id);
CREATE INDEX IF NOT EXISTS idx_incident_escalations_escalated_at ON incident_escalations(escalated_at DESC);

COMMENT ON TABLE incident_escalations IS 'Escalation tracking for critical incidents';


-- ============================================================================
-- Table 8: incident_threat_intel (Threat Intelligence)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incident_threat_intel (
    id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE UNIQUE,
    
    -- Threat Intelligence Fields
    ip_reputation INTEGER CHECK (ip_reputation >= 0 AND ip_reputation <= 100),
    malware_hash_score INTEGER CHECK (malware_hash_score >= 0 AND malware_hash_score <= 100),
    domain_reputation INTEGER CHECK (domain_reputation >= 0 AND domain_reputation <= 100),
    threat_actor VARCHAR(100),
    campaign_name VARCHAR(100),
    
    -- Source and Timestamp
    intel_source VARCHAR(50),  -- virustotal, abuseipdb, alienvault, misp
    enriched_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_incident_threat_intel_threat_actor ON incident_threat_intel(threat_actor);

COMMENT ON TABLE incident_threat_intel IS 'Threat intelligence enrichment for incidents';
COMMENT ON COLUMN incident_threat_intel.intel_source IS 'Threat intel sources: virustotal, abuseipdb, alienvault, misp';


-- ============================================================================
-- Table 9: incident_campaign_links (Campaign Tracking)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incident_campaign_links (
    link_id SERIAL PRIMARY KEY,
    attack_fingerprint VARCHAR(64) NOT NULL,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    linked_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_incident_campaign_links_fingerprint ON incident_campaign_links(attack_fingerprint);
CREATE INDEX IF NOT EXISTS idx_incident_campaign_links_incident_id ON incident_campaign_links(incident_id);
CREATE INDEX IF NOT EXISTS idx_incident_campaign_links_linked_at ON incident_campaign_links(linked_at DESC);

-- Composite index for campaign lookups (30-day correlation memory)
CREATE INDEX IF NOT EXISTS idx_campaign_recent ON incident_campaign_links(attack_fingerprint, linked_at DESC);

COMMENT ON TABLE incident_campaign_links IS 'Campaign tracking - Links incidents with same attack fingerprint across 30-day window';


-- ============================================================================
-- Table 10: incident_false_positives (False Positive Tracking)
-- ============================================================================
CREATE TABLE IF NOT EXISTS incident_false_positives (
    fp_id SERIAL PRIMARY KEY,
    incident_id VARCHAR(20) NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE UNIQUE,
    attack_type VARCHAR(50) NOT NULL,
    marked_at TIMESTAMP NOT NULL DEFAULT NOW(),
    marked_by VARCHAR(100) NOT NULL,
    reason TEXT,
    
    -- For ML Suppression Engine
    alert_patterns JSONB,  -- Patterns to learn from
    sent_to_ml BOOLEAN DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_incident_false_positives_incident_id ON incident_false_positives(incident_id);
CREATE INDEX IF NOT EXISTS idx_incident_false_positives_attack_type ON incident_false_positives(attack_type);
CREATE INDEX IF NOT EXISTS idx_incident_false_positives_marked_at ON incident_false_positives(marked_at DESC);

COMMENT ON TABLE incident_false_positives IS 'False positive tracking for ML learning';
COMMENT ON COLUMN incident_false_positives.alert_patterns IS 'JSON patterns for ML Suppression Engine to learn from';


-- ============================================================================
-- Triggers for automatic timestamp updates
-- ============================================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_incidents_updated_at
    BEFORE UPDATE ON incidents
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();


-- ============================================================================
-- Migration Complete
-- ============================================================================
-- Total Tables: 10
-- Total Indexes: 25+ (including composite indexes)
-- Performance Target: <5 second correlation latency at 1000+ alerts/minute
-- Storage Estimate: ~100MB per 10,000 incidents with full timeline/notes
