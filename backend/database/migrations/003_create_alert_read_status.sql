-- Migration: Create alert_read_status table for optimized alert filtering
-- Purpose: Track which alerts have been read/processed for fast pagination

CREATE TABLE IF NOT EXISTS alert_read_status (
    id SERIAL PRIMARY KEY,
    alert_id VARCHAR(100) NOT NULL UNIQUE,
    read_by VARCHAR(100) NOT NULL,
    read_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    action VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for fast lookups
CREATE INDEX IF NOT EXISTS idx_alert_read_status_alert_id ON alert_read_status(alert_id);
CREATE INDEX IF NOT EXISTS idx_alert_read_status_read_at ON alert_read_status(read_at);
CREATE INDEX IF NOT EXISTS idx_alert_read_status_action ON alert_read_status(action);
