"""
Create PostgreSQL Database for SOC Intelligence Platform
Run this script to create the database before running migrations
"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import sys

# Database configuration
DB_HOST = 'localhost'
DB_PORT = 5432
DB_NAME = 'soc_intelligence'
DB_USER = 'soc_user'
DB_PASSWORD = 'soc_password'

# Admin credentials (default postgres user)
ADMIN_USER = 'postgres'
ADMIN_PASSWORD = 'postgres'  # Change this to your postgres password


def create_database():
    """Create database and user if they don't exist"""
    
    print("="*80)
    print("SOC Intelligence Platform - Database Setup")
    print("="*80)
    
    try:
        # Connect to PostgreSQL server as admin
        print(f"\n1. Connecting to PostgreSQL server at {DB_HOST}:{DB_PORT}...")
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=ADMIN_USER,
            password=ADMIN_PASSWORD,
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        print("   ✓ Connected successfully")
        
        # Check if user exists
        print(f"\n2. Checking if user '{DB_USER}' exists...")
        cursor.execute(
            "SELECT 1 FROM pg_roles WHERE rolname=%s",
            (DB_USER,)
        )
        user_exists = cursor.fetchone()
        
        if not user_exists:
            print(f"   Creating user '{DB_USER}'...")
            cursor.execute(
                f"CREATE USER {DB_USER} WITH PASSWORD '{DB_PASSWORD}'"
            )
            print(f"   ✓ User '{DB_USER}' created")
        else:
            print(f"   ✓ User '{DB_USER}' already exists")
        
        # Check if database exists
        print(f"\n3. Checking if database '{DB_NAME}' exists...")
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname=%s",
            (DB_NAME,)
        )
        db_exists = cursor.fetchone()
        
        if not db_exists:
            print(f"   Creating database '{DB_NAME}'...")
            cursor.execute(f"CREATE DATABASE {DB_NAME} OWNER {DB_USER}")
            print(f"   ✓ Database '{DB_NAME}' created")
        else:
            print(f"   ✓ Database '{DB_NAME}' already exists")
        
        # Grant privileges
        print(f"\n4. Granting privileges to '{DB_USER}'...")
        cursor.execute(f"GRANT ALL PRIVILEGES ON DATABASE {DB_NAME} TO {DB_USER}")
        print(f"   ✓ Privileges granted")
        
        cursor.close()
        conn.close()
        
        print("\n" + "="*80)
        print("✅ Database setup complete!")
        print("="*80)
        print(f"\nDatabase Details:")
        print(f"  Host: {DB_HOST}")
        print(f"  Port: {DB_PORT}")
        print(f"  Database: {DB_NAME}")
        print(f"  User: {DB_USER}")
        print(f"  Password: {DB_PASSWORD}")
        print(f"\nNext steps:")
        print(f"  1. Run migrations: python backend/database/migrate.py")
        print(f"  2. (Optional) Seed data: python backend/database/seed_data.py")
        print(f"  3. Start the application: python backend/app.py")
        print("="*80)
        
        return True
        
    except psycopg2.OperationalError as e:
        print(f"\n❌ Connection Error: {e}")
        print(f"\nTroubleshooting:")
        print(f"  1. Make sure PostgreSQL is running")
        print(f"  2. Check if the admin password is correct (default: 'postgres')")
        print(f"  3. Update ADMIN_PASSWORD in this script if needed")
        print(f"  4. Verify PostgreSQL is listening on {DB_HOST}:{DB_PORT}")
        return False
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    print("\nNote: This script will create:")
    print(f"  - Database: {DB_NAME}")
    print(f"  - User: {DB_USER}")
    print(f"  - Password: {DB_PASSWORD}")
    print(f"\nUsing admin credentials:")
    print(f"  - Admin User: {ADMIN_USER}")
    print(f"  - Admin Password: {ADMIN_PASSWORD}")
    
    response = input("\nProceed? (yes/no): ").strip().lower()
    
    if response in ['yes', 'y']:
        success = create_database()
        sys.exit(0 if success else 1)
    else:
        print("Cancelled.")
        sys.exit(0)
