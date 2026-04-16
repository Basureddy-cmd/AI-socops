"""
Database Setup Script
One-command database initialization for Incident Management System
"""
import os
import sys
import subprocess
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DatabaseSetup:
    """Handles complete database setup"""
    
    def __init__(self):
        # Use the same database configuration as .env
        self.database_url = os.getenv(
            'DATABASE_URL',
            'postgresql://soc_analyst:soc_secure_2026@localhost:5432/soc_platform_enhanced'
        )
        # Extract database details for manual setup
        import re
        match = re.match(r'postgresql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)', self.database_url)
        if match:
            self.db_user, self.db_password, self.db_host, self.db_port, self.db_name = match.groups()
        else:
            # Fallback values
            self.db_user = 'soc_analyst'
            self.db_password = 'soc_secure_2026'
            self.db_host = 'localhost'
            self.db_port = '5432'
            self.db_name = 'soc_platform_enhanced'
    
    def check_postgresql_installed(self):
        """Check if PostgreSQL is installed"""
        try:
            result = subprocess.run(
                ['psql', '--version'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                logger.info(f"✓ PostgreSQL installed: {result.stdout.strip()}")
                return True
            else:
                logger.error("✗ PostgreSQL not found")
                return False
        except FileNotFoundError:
            logger.error("✗ PostgreSQL not found")
            return False
    
    def check_database_exists(self):
        """Check if database exists"""
        try:
            import psycopg2
            conn = psycopg2.connect(self.database_url)
            conn.close()
            logger.info("✓ Database connection successful")
            return True
        except psycopg2.OperationalError as e:
            logger.warning(f"Database connection failed: {e}")
            return False
    
    def check_dependencies(self):
        """Check if Python dependencies are installed"""
        try:
            import sqlalchemy
            import psycopg2
            logger.info("✓ Python dependencies installed")
            return True
        except ImportError as e:
            logger.error(f"✗ Missing Python dependencies: {e}")
            logger.info("Install with: pip install sqlalchemy psycopg2-binary")
            return False
    
    def run_migrations(self):
        """Run database migrations"""
        logger.info("Running database migrations...")
        try:
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from migrate import MigrationRunner
            runner = MigrationRunner(self.database_url)
            success = runner.migrate()
            if success:
                logger.info("✓ Migrations completed successfully")
            return success
        except Exception as e:
            logger.error(f"✗ Migration failed: {e}")
            return False
    
    def seed_data(self):
        """Seed initial data"""
        logger.info("Seeding initial data...")
        try:
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from seed_data import seed_playbooks
            seed_playbooks()
            logger.info("✓ Data seeding completed successfully")
            return True
        except Exception as e:
            logger.error(f"✗ Data seeding failed: {e}")
            return False
    
    def verify_setup(self):
        """Verify database setup"""
        logger.info("Verifying database setup...")
        try:
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from db_config import get_db_session
            from models import Incident, IncidentPlaybook
            
            db = get_db_session()
            
            # Check if tables exist
            incident_count = db.query(Incident).count()
            playbook_count = db.query(IncidentPlaybook).count()
            
            logger.info(f"✓ Database verified:")
            logger.info(f"  - Incidents: {incident_count}")
            logger.info(f"  - Playbooks: {playbook_count}")
            
            db.close()
            return True
        except Exception as e:
            logger.error(f"✗ Verification failed: {e}")
            return False
    
    def print_instructions(self):
        """Print manual setup instructions"""
        logger.info("\n" + "="*60)
        logger.info("MANUAL DATABASE SETUP INSTRUCTIONS")
        logger.info("="*60)
        logger.info("\n1. Install PostgreSQL:")
        logger.info("   Ubuntu/Debian: sudo apt-get install postgresql postgresql-contrib")
        logger.info("   macOS: brew install postgresql")
        logger.info("   Windows: Download from https://www.postgresql.org/download/")
        
        logger.info("\n2. Create database and user:")
        logger.info("   sudo -u postgres psql")
        logger.info("   CREATE DATABASE soc_intelligence;")
        logger.info("   CREATE USER soc_user WITH PASSWORD 'soc_password';")
        logger.info("   GRANT ALL PRIVILEGES ON DATABASE soc_intelligence TO soc_user;")
        logger.info("   \\q")
        
        logger.info("\n3. Install Python dependencies:")
        logger.info("   pip install sqlalchemy psycopg2-binary")
        
        logger.info("\n4. Set environment variable (optional):")
        logger.info("   export DATABASE_URL='postgresql://soc_user:soc_password@localhost:5432/soc_intelligence'")
        
        logger.info("\n5. Run this script again:")
        logger.info("   python -m database.setup_database")
        logger.info("\n" + "="*60 + "\n")
    
    def setup(self):
        """Run complete database setup"""
        logger.info("="*60)
        logger.info("SOC Intelligence Platform - Database Setup")
        logger.info("="*60)
        logger.info("")
        
        # Check PostgreSQL
        if not self.check_postgresql_installed():
            self.print_instructions()
            return False
        
        # Check dependencies
        if not self.check_dependencies():
            logger.info("\nInstall dependencies with:")
            logger.info("  pip install sqlalchemy psycopg2-binary")
            return False
        
        # Check database connection
        if not self.check_database_exists():
            logger.warning("\nDatabase does not exist or connection failed")
            logger.info("\nCreate database with:")
            logger.info(f"  sudo -u postgres psql")
            logger.info(f"  CREATE DATABASE {self.db_name};")
            logger.info(f"  CREATE USER {self.db_user} WITH PASSWORD '{self.db_password}';")
            logger.info(f"  GRANT ALL PRIVILEGES ON DATABASE {self.db_name} TO {self.db_user};")
            logger.info("  \\q")
            return False
        
        # Run migrations
        if not self.run_migrations():
            return False
        
        # Seed data
        if not self.seed_data():
            logger.warning("Data seeding failed, but migrations succeeded")
            logger.info("You can manually seed data later with:")
            logger.info("  python -m database.seed_data")
        
        # Verify setup
        if not self.verify_setup():
            logger.warning("Verification failed, but setup may have succeeded")
        
        logger.info("\n" + "="*60)
        logger.info("✓ DATABASE SETUP COMPLETE")
        logger.info("="*60)
        logger.info("\nYou can now:")
        logger.info("  1. Start the backend: python app.py")
        logger.info("  2. Check migration status: python -m database.migrate status")
        logger.info("  3. Connect to database: psql -U soc_user -d soc_intelligence")
        logger.info("\nDatabase URL: " + self.database_url)
        logger.info("")
        
        return True


def main():
    """Main entry point"""
    setup = DatabaseSetup()
    success = setup.setup()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
