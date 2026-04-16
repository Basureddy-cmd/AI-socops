-- Migration 002: Create Time Window Configuration Table
-- SOC Intelligence Platform - Incident Management System
-- Description: Stores configurable time windows per attack type for correlation engine

-- ============================================================================
-- Table: correlation_time_windows
-- ============================================================================
CREATE TABLE IF NOT EXISTS correlation_time_windows (
    id SERIAL PRIMARY KEY,
    attack_type VARCHAR(50) NOT NULL UNIQUE,
    time_window_seconds INTEGER NOT NULL CHECK (time_window_seconds > 0),
    description TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_correlation_time_windows_attack_type ON correlation_time_windows(attack_type);

COMMENT ON TABLE correlation_time_windows IS 'Configurable time windows per attack type for incident correlation';
COMMENT ON COLUMN correlation_time_windows.time_window_seconds IS 'Time window in seconds for correlating alerts of this attack type';
COMMENT ON COLUMN correlation_time_windows.is_default IS 'Whether this is a default configuration (cannot be deleted)';

-- ============================================================================
-- Insert Default Time Windows
-- ============================================================================
INSERT INTO correlation_time_windows (attack_type, time_window_seconds, description, is_default) VALUES
    ('ssh_brute_force', 600, 'SSH brute force attacks - 10 minutes', TRUE),
    ('web_attack', 300, 'Web application attacks - 5 minutes', TRUE),
    ('windows_auth_failure', 600, 'Windows authentication failures - 10 minutes', TRUE),
    ('privilege_escalation', 900, 'Privilege escalation attempts - 15 minutes', TRUE),
    ('malware_detection', 3600, 'Malware detection events - 60 minutes', TRUE),
    ('file_integrity', 1800, 'File integrity violations - 30 minutes', TRUE),
    ('vulnerability_exploit', 1200, 'Vulnerability exploitation attempts - 20 minutes', TRUE)
ON CONFLICT (attack_type) DO NOTHING;

-- ============================================================================
-- Trigger for automatic timestamp updates
-- ============================================================================
CREATE TRIGGER update_correlation_time_windows_updated_at
    BEFORE UPDATE ON correlation_time_windows
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- Migration Complete
-- ============================================================================
