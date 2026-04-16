#!/usr/bin/env python3
"""
Test database connection with .env credentials
"""
import os
import psycopg2
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Get database URL from .env
database_url = os.getenv('DATABASE_URL', 'postgresql://soc_analyst:soc_secure_2026@localhost:5432/soc_platform_enhanced')

print('🔍 Testing Database Connection')
print('=' * 50)
print(f'Database URL: {database_url}')

try:
    # Test connection
    conn = psycopg2.connect(database_url)
    cursor = conn.cursor()
    
    # Test basic query
    cursor.execute('SELECT version();')
    version = cursor.fetchone()[0]
    print(f'✅ Connected to PostgreSQL')
    print(f'📊 Version: {version[:50]}...')
    
    # Check current database and user
    cursor.execute('SELECT current_database(), current_user;')
    db_name, user_name = cursor.fetchone()
    print(f'🗄️  Database: {db_name}')
    print(f'👤 User: {user_name}')
    
    # Check if tables exist
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = cursor.fetchall()
    
    if tables:
        print(f'📋 Tables found: {len(tables)}')
        for table in tables:
            print(f'   • {table[0]}')
    else:
        print('📋 No tables found - need to run migrations')
    
    # Test table creation
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS test_table (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    # Insert test data
    cursor.execute("INSERT INTO test_table (id) VALUES (1) ON CONFLICT DO NOTHING;")
    cursor.execute("SELECT COUNT(*) FROM test_table;")
    count = cursor.fetchone()[0]
    print(f'✅ Database operations working: {count} test records')
    
    # Clean up
    cursor.execute("DROP TABLE IF EXISTS test_table;")
    conn.commit()
    cursor.close()
    conn.close()
    
    print('✅ Database connection and operations successful!')
    
except psycopg2.OperationalError as e:
    print(f'❌ Database connection failed: {e}')
    print('\n💡 Possible solutions:')
    print('   1. Check PostgreSQL service is running')
    print('   2. Verify database name exists')
    print('   3. Check user credentials')
    print('   4. Verify network connectivity')
    
except Exception as e:
    print(f'❌ Error: {e}')
