#!/usr/bin/env python3
"""
Database performance testing to identify bottlenecks
"""
import time
import psycopg2
from psycopg2.extras import RealDictCursor
import subprocess
import json

def test_database_connection():
    """Test database connection and basic performance"""
    try:
        # Database connection parameters (from .env or defaults)
        conn_params = {
            'host': 'localhost',
            'port': 5432,
            'database': 'soc_ops_db',
            'user': 'postgres',
            'password': 'admin'
        }
        
        print('🔍 Database Performance Analysis')
        print('=' * 60)
        
        # Test connection time
        start_time = time.time()
        conn = psycopg2.connect(**conn_params)
        conn_time = (time.time() - start_time) * 1000
        
        print(f'✅ Database Connection: {conn_time:.1f}ms')
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Test basic query performance
        queries = [
            ("SELECT COUNT(*) FROM alerts", "Alert Count"),
            ("SELECT COUNT(*) FROM incidents", "Incident Count"),
            ("SELECT COUNT(*) FROM agents", "Agent Count"),
            ("SELECT severity, COUNT(*) FROM alerts GROUP BY severity", "Alert Severity Distribution"),
            ("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'", "Table List"),
        ]
        
        print(f'\n📊 Query Performance:')
        print('-' * 60)
        
        for query, description in queries:
            try:
                start_time = time.time()
                cursor.execute(query)
                result = cursor.fetchall()
                query_time = (time.time() - start_time) * 1000
                
                print(f'✅ {description:<30} {query_time:>8.1f}ms')
                
                if 'COUNT(*)' in query:
                    print(f'   Result: {result[0]["count"] if result else "N/A"}')
                elif 'table_name' in query:
                    print(f'   Result: {len(result)} tables')
                    
            except Exception as e:
                print(f'❌ {description:<30} ERROR - {str(e)[:30]}')
        
        # Test slow queries (if pg_stat_statements is available)
        try:
            cursor.execute("""
                SELECT query, calls, total_time, mean_time, rows
                FROM pg_stat_statements 
                ORDER BY mean_time DESC 
                LIMIT 10
            """)
            slow_queries = cursor.fetchall()
            
            if slow_queries:
                print(f'\n⚠️  Slow Queries (Top 10):')
                print('-' * 60)
                for q in slow_queries:
                    query_str = q['query'][:50] + '...' if len(q['query']) > 50 else q['query']
                    print(f'   • {query_str:<50} {q["mean_time"]*1000:.1f}ms avg')
        except Exception:
            print(f'\n📝 pg_stat_statements not available - install extension for detailed query analysis')
        
        # Check table sizes
        try:
            cursor.execute("""
                SELECT 
                    schemaname,
                    tablename,
                    attname,
                    n_distinct,
                    correlation
                FROM pg_stats 
                WHERE schemaname = 'public'
                ORDER BY tablename, attname
            """)
            table_stats = cursor.fetchall()
            
            print(f'\n📋 Database Statistics:')
            print('-' * 60)
            table_counts = {}
            for stat in table_stats:
                table_name = stat['tablename']
                if table_name not in table_counts:
                    table_counts[table_name] = 0
                table_counts[table_name] += 1
            
            for table, count in sorted(table_counts.items()):
                print(f'   • {table:<20} {count} columns indexed')
                
        except Exception as e:
            print(f'❌ Error getting table stats: {e}')
        
        # Test Wazuh connection (external service)
        print(f'\n🌐 External Service Performance:')
        print('-' * 60)
        
        try:
            start_time = time.time()
            result = subprocess.run([
                'curl', '-s', '-w', '%{time_total}', 
                'https://103.139.59.211:55000/health', 
                '-m', '10'
            ], capture_output=True, text=True, timeout=15)
            
            if result.returncode == 0:
                wazuh_time = float(result.stdout.strip()) * 1000
                print(f'✅ Wazuh API Health: {wazuh_time:.1f}ms')
            else:
                print(f'❌ Wazuh API Health: Failed')
        except Exception as e:
            print(f'❌ Wazuh API Health: {str(e)[:30]}')
        
        try:
            start_time = time.time()
            result = subprocess.run([
                'curl', '-s', '-w', '%{time_total}', 
                'https://103.139.59.211:9200/_cluster/health', 
                '-m', '10'
            ], capture_output=True, text=True, timeout=15)
            
            if result.returncode == 0:
                wazuh_indexer_time = float(result.stdout.strip()) * 1000
                print(f'✅ Wazuh Indexer: {wazuh_indexer_time:.1f}ms')
            else:
                print(f'❌ Wazuh Indexer: Failed')
        except Exception as e:
            print(f'❌ Wazuh Indexer: {str(e)[:30]}')
        
        conn.close()
        
        # Summary and recommendations
        print(f'\n💡 Database Performance Summary:')
        print('-' * 60)
        
        if conn_time < 100:
            print(f'✅ Database connection is fast')
        else:
            print(f'⚠️  Database connection is slow - check network/config')
        
        return True
        
    except Exception as e:
        print(f'❌ Database connection failed: {e}')
        return False

def check_system_resources():
    """Check system resource usage"""
    print(f'\n🖥️  System Resource Check:')
    print('-' * 60)
    
    try:
        # Check CPU usage
        cpu_result = subprocess.run(['wmic', 'cpu', 'get', 'loadpercentage'], 
                                   capture_output=True, text=True, timeout=10)
        if cpu_result.returncode == 0:
            cpu_lines = cpu_result.stdout.strip().split('\n')
            if len(cpu_lines) > 1:
                cpu_usage = cpu_lines[1].strip()
                print(f'📊 CPU Usage: {cpu_usage}%')
        
        # Check Memory usage
        mem_result = subprocess.run(['wmic', 'OS', 'get', 'TotalVisibleMemorySize,FreePhysicalMemory'], 
                                   capture_output=True, text=True, timeout=10)
        if mem_result.returncode == 0:
            mem_lines = mem_result.stdout.strip().split('\n')
            if len(mem_lines) > 1:
                mem_values = mem_lines[1].strip().split()
                if len(mem_values) >= 2:
                    total_mem = int(mem_values[0])
                    free_mem = int(mem_values[1])
                    used_mem = total_mem - free_mem
                    mem_usage = (used_mem / total_mem) * 100
                    print(f'💾 Memory Usage: {mem_usage:.1f}% ({used_mem//1024}GB used / {total_mem//1024}GB total)')
        
        # Check Disk usage
        disk_result = subprocess.run(['wmic', 'logicaldisk', 'get', 'size,freespace,caption'], 
                                     capture_output=True, text=True, timeout=10)
        if disk_result.returncode == 0:
            disk_lines = disk_result.stdout.strip().split('\n')
            for line in disk_lines[1:]:
                if line.strip():
                    parts = line.strip().split()
                    if len(parts) >= 3:
                        caption = parts[0]
                        free_space = int(parts[1])
                        total_size = int(parts[2])
                        used_space = total_size - free_space
                        disk_usage = (used_space / total_size) * 100
                        print(f'💿 Disk {caption}: {disk_usage:.1f}% ({used_space//(1024*1024*1024)}GB used / {total_size//(1024*1024*1024)}GB total)')
        
    except Exception as e:
        print(f'❌ Error checking system resources: {e}')

if __name__ == "__main__":
    # Test database performance
    db_ok = test_database_connection()
    
    # Check system resources
    check_system_resources()
    
    print(f'\n🎯 Bottleneck Analysis Summary:')
    print('=' * 60)
    
    if not db_ok:
        print(f'🚨 Critical: Database connection issues detected')
        print(f'   • Check PostgreSQL service status')
        print(f'   • Verify connection parameters')
        print(f'   • Check network connectivity')
    else:
        print(f'✅ Database: Connection established')
    
    print(f'\n📋 Next Steps:')
    print(f'   1. Fix failing API endpoints')
    print(f'   2. Optimize slow database queries')
    print(f'   3. Add caching for frequently accessed data')
    print(f'   4. Monitor system resource usage')
