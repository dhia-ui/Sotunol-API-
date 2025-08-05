import logging
from pathlib import Path
import sys

# Add project root to Python path
root = str(Path(__file__).parent.parent)
sys.path.append(root)

from db.session import create_tables, engine
from models.pos import POS
from models.cheque import Cheque
from models.kimbiale import Kimbiale

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def init_database():
    try:
        logger.info("Starting database initialization...")
        create_tables()
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

if __name__ == "__main__":
    init_database()