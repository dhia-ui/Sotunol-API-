import sys
from datetime import datetime
from sqlalchemy import create_engine, MetaData, Table, inspect
from db.session import Base, engine, SessionLocal
from models.cheque import Cheque
from models.kimbiale import Kimbiale
from models.pos import POS

def run_migrations():
    print("Starting database migration...")
    
    # Create a session
    db = SessionLocal()
    
    try:
        # Drop all tables
        print("Dropping existing tables...")
        Base.metadata.drop_all(bind=engine)
        
        # Create all tables
        print("Creating new tables...")
        Base.metadata.create_all(bind=engine)
        
        # Verify tables were created
        inspector = inspect(engine)
        table_names = inspector.get_table_names()
        print(f"Tables created: {', '.join(table_names)}")
        
        print("Migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"Migration failed: {str(e)}")
        db.rollback()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--force":
        run_migrations()
    else:
        print("WARNING: This will drop all existing tables and recreate them.")
        print("All existing data will be lost!")
        confirmation = input("Are you sure you want to continue? (yes/no): ")
        if confirmation.lower() == 'yes':
            run_migrations()
        else:
            print("Migration cancelled.")
