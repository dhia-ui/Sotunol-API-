import logging
import subprocess
import sys
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def find_postgres_path():
    """Find PostgreSQL installation path on Windows"""
    base_path = Path(r"C:\Program Files\PostgreSQL")
    if base_path.exists():
        # Get the latest version
        versions = [x for x in base_path.iterdir() if x.is_dir()]
        if versions:
            latest = max(versions)
            return str(latest / "bin")
    return None

def check_postgres_cli():
    """Check if PostgreSQL CLI is available and add to PATH if needed"""
    try:
        # First try with current PATH
        result = subprocess.run(['psql', '--version'], 
                              capture_output=True, 
                              text=True)
        if result.returncode == 0:
            logger.info(f"PostgreSQL CLI found: {result.stdout.strip()}")
            return True
    except FileNotFoundError:
        # Try to find PostgreSQL installation
        pg_path = find_postgres_path()
        if pg_path:
            logger.info(f"Found PostgreSQL at: {pg_path}")
            # Add to PATH
            os.environ["PATH"] = pg_path + os.pathsep + os.environ["PATH"]
            try:
                result = subprocess.run(['psql', '--version'], 
                                      capture_output=True, 
                                      text=True)
                if result.returncode == 0:
                    logger.info(f"PostgreSQL CLI found after PATH update: {result.stdout.strip()}")
                    return True
            except FileNotFoundError:
                pass
        
        logger.error("PostgreSQL CLI not found. Please ensure PostgreSQL is installed")
        return False

def test_database():
    """Test database connection with detailed error reporting"""
    load_dotenv()
    
    # Get database settings
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL not found in .env file")
        logger.info("Please create .env file with DATABASE_URL=postgresql://user:password@localhost:5432/sotunol")
        return False
    
    try:
        # Create engine with timeout
        engine = create_engine(
            db_url,
            connect_args={"connect_timeout": 5},
            pool_pre_ping=True
        )
        
        # Test connection
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.scalar()
            logger.info(f"Successfully connected to PostgreSQL: {version}")
            return True
            
    except SQLAlchemyError as e:
        logger.error(f"Database connection failed: {str(e)}")
        logger.info("Please verify:")
        logger.info("1. PostgreSQL service is running")
        logger.info("2. Database credentials are correct in .env file")
        logger.info("3. Database 'sotunol' exists")
        logger.info("4. PostgreSQL is accepting connections on port 5432")
        return False

if __name__ == "__main__":
    # Change directory to the project folder
    os.chdir(r"c:\Users\dhiaguetiti\Desktop\sotunol proj")
    
    sys.exit(0 if check_postgres_cli() and test_database() else 1)