
-- Database performance optimizations for existing tables
-- Generated based on actual table structure

-- Add indexes for common queries
CREATE INDEX IF NOT EXISTS idx_incident_timeline_pg_timestamp ON incident_timeline_pg(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_incident_alerts_pg_timestamp ON incident_alerts_pg(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_alert_timeline_timestamp ON alert_timeline(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_response_actions_timestamp ON response_actions(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_threat_intelligence_cache_timestamp ON threat_intelligence_cache(timestamp DESC);

-- Optimize table statistics
ANALYZE incident_timeline_pg;
ANALYZE incident_alerts_pg;
ANALYZE alert_timeline;
ANALYZE response_actions;
ANALYZE threat_intelligence_cache;
ANALYZE attack_campaigns;
ANALYZE asset_inventory;

-- Show table sizes
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size,
    pg_total_relation_size(schemaname||'.'||tablename) AS bytes
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Show index usage
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes 
WHERE schemaname = 'public'
ORDER BY idx_scan DESC;
