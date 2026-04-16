"""
Database Migration Runner
Executes SQL migration files and manages schema versions
"""
import os
import sys
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class MigrationRunner:
    """Manages database migrations"""
    
    def __init__(self, database_url=None):
        """Initialize migration runner with database URL"""
        self.database_url = database_url or os.getenv(
            'DATABASE_URL',
            'postgresql://soc_user:soc_password@localhost:5432/soc_intelligence'
        )
        self.migrations_dir = os.path.join(os.path.dirname(__file__), 'migrations')
    
    def get_connection(self):
        """Get database connection"""
        try:
            conn = psycopg2.connect(self.database_url)
            return conn
        except psycopg2.OperationalError as e:
            logger.error(f"Failed to connect to database: {e}")
            logger.error("Please ensure PostgreSQL is running and credentials are correct")
            sys.exit(1)
    
    def create_migrations_table(self):
        """Create migrations tracking table if it doesn't exist"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS schema_migrations (
                        id SERIAL PRIMARY KEY,
                        migration_name VARCHAR(255) NOT NULL UNIQUE,
                        applied_at TIMESTAMP NOT NULL DEFAULT NOW(),
                        success BOOLEAN NOT NULL DEFAULT TRUE
                    )
                """)
                conn.commit()
                logger.info("Migrations tracking table ready")
        except Exception as e:
            logger.error(f"Failed to create migrations table: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def get_applied_migrations(self):
        """Get list of already applied migrations"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT migration_name FROM schema_migrations WHERE success = TRUE")
                return [row[0] for row in cur.fetchall()]
        finally:
            conn.close()
    
    def get_pending_migrations(self):
        """Get list of migrations that need to be applied"""
        applied = set(self.get_applied_migrations())
        all_migrations = sorted([
            f for f in os.listdir(self.migrations_dir)
            if f.endswith('.sql')
        ])
        return [m for m in all_migrations if m not in applied]
    
    def apply_migration(self, migration_file):
        """Apply a single migration file"""
        migration_path = os.path.join(self.migrations_dir, migration_file)
        
        logger.info(f"Applying migration: {migration_file}")
        
        # Read migration SQL
        with open(migration_path, 'r') as f:
            migration_sql = f.read()
        
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                # Execute migration
                cur.execute(migration_sql)
                
                # Record migration
                cur.execute(
                    "INSERT INTO schema_migrations (migration_name, applied_at, success) VALUES (%s, %s, %s)",
                    (migration_file, datetime.now(), True)
                )
                
                conn.commit()
                logger.info(f"✓ Successfully applied: {migration_file}")
                return True
        except Exception as e:
            logger.error(f"✗ Failed to apply {migration_file}: {e}")
            conn.rollback()
            
            # Record failed migration
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO schema_migrations (migration_name, applied_at, success) VALUES (%s, %s, %s)",
                        (migration_file, datetime.now(), False)
                    )
                    conn.commit()
            except:
                pass
            
            return False
        finally:
            conn.close()
    
    def migrate(self):
        """Run all pending migrations"""
        logger.info("Starting database migration...")
        
        # Create migrations table
        self.create_migrations_table()
        
        # Get pending migrations
        pending = self.get_pending_migrations()
        
        if not pending:
            logger.info("No pending migrations. Database is up to date.")
            return True
        
        logger.info(f"Found {len(pending)} pending migration(s)")
        
        # Apply each migration
        success_count = 0
        for migration in pending:
            if self.apply_migration(migration):
                success_count += 1
            else:
                logger.error("Migration failed. Stopping.")
                return False
        
        logger.info(f"✓ Migration complete! Applied {success_count} migration(s)")
        return True
    
    def rollback(self, migration_name=None):
        """Rollback migrations (not implemented - manual rollback required)"""
        logger.warning("Automatic rollback not implemented. Please rollback manually if needed.")
        logger.info("To rollback, drop tables and re-run migrations:")
        logger.info("  DROP TABLE incidents CASCADE;")
        logger.info("  python -m database.migrate")
    
    def status(self):
        """Show migration status"""
        logger.info("Migration Status:")
        logger.info("-" * 60)
        
        applied = self.get_applied_migrations()
        pending = self.get_pending_migrations()
        
        logger.info(f"Applied migrations: {len(applied)}")
        for m in applied:
            logger.info(f"  ✓ {m}")
        
        if pending:
            logger.info(f"\nPending migrations: {len(pending)}")
            for m in pending:
                logger.info(f"  ○ {m}")
        else:
            logger.info("\n✓ Database is up to date")


def main():
    """Main entry point for migration runner"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Database Migration Runner')
    parser.add_argument('command', choices=['migrate', 'status', 'rollback'], 
                       help='Migration command to execute')
    parser.add_argument('--database-url', help='Database URL (overrides environment)')
    
    args = parser.parse_args()
    
    runner = MigrationRunner(database_url=args.database_url)
    
    if args.command == 'migrate':
        success = runner.migrate()
        sys.exit(0 if success else 1)
    elif args.command == 'status':
        runner.status()
    elif args.command == 'rollback':
        runner.rollback()


if __name__ == '__main__':
    main()
