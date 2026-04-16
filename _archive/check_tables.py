#!/usr/bin/env python3
"""
Check existing database tables and create proper optimization
"""
import psycopg2
from dotenv import load_dotenv

load_dotenv()

# Connect to database
conn = psycopg2.connect('postgresql://soc_analyst:soc_secure_2026@localhost:5432/soc_platform_enhanced')
cursor = conn.cursor()

# Get all tables
cursor.execute("""
    SELECT table_name 
    FROM information_schema.tables 
    WHERE table_schema = 'public'
    ORDER BY table_name;
""")
tables = cursor.fetchall()

print('📋 Existing Database Tables:')
print('=' * 40)
for table in tables:
    print(f'• {table[0]}')

# Create optimization script for existing tables
optimization_sql = f"""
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
"""

# Write optimization script
with open('e:/soc-AI-ops/backend/database/optimize_existing_tables.sql', 'w') as f:
    f.write(optimization_sql)

print('\n✅ Created optimization script for existing tables')

# Show table structure for key tables
print('\n🔍 Table Structure Analysis:')
print('=' * 40)

for table in ['incident_timeline_pg', 'incident_alerts_pg', 'alert_timeline']:
    if any(table[0] == table for table in tables):
        cursor.execute(f"""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = '{table}'
            ORDER BY ordinal_position;
        """)
        columns = cursor.fetchall()
        print(f'\n📊 {table}:')
        for col in columns:
            nullable = 'NULL' if col[2] == 'YES' else 'NOT NULL'
            print(f'   • {col[0]}: {col[1]} ({nullable})')

conn.close()

print('\n🚀 Next Steps:')
print('1. Run optimization: psql -U soc_analyst -d soc_platform_enhanced -f backend/database/optimize_existing_tables.sql')
print('2. Restart backend with caching: python app.py')
print('3. Test performance improvements')
