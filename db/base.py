import os
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, Date, DECIMAL, Boolean, Text, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv
from typing import List, Optional
from pydantic import BaseModel

# Load environment variables
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/my_db")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is required")

# Set up logging
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create engine and session
try:
    engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True, pool_recycle=300)
    logger.info(f"Database engine created successfully with URL: {DATABASE_URL}")
except Exception as e:
    logger.error(f"Failed to create database engine: {e}")
    raise

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Define models
class POS(Base):
    __tablename__ = 'pos'
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    cheques = relationship("Cheque", back_populates="pos")
    kimbiales = relationship("Kimbiale", back_populates="pos")

class Cheque(Base):
    __tablename__ = 'cheques'
    id = Column(Integer, primary_key=True)
    numero_cheque = Column(String, nullable=False, unique=True)
    valeur_maximale = Column(DECIMAL(12, 2), nullable=False)
    terms = Column(Text)
    nom_partenaire = Column(String)
    titulaire_compte = Column(String)
    date_debut = Column(Date)
    date_fin = Column(Date)
    signature = Column(String)
    qr_code = Column(String)
    nom_compte = Column(String)
    nom_banque = Column(String)
    adresse = Column(String)
    pos_id = Column(Integer, ForeignKey('pos.id'))
    deleted = Column(Boolean, default=False)
    pos = relationship("POS", back_populates="cheques")

class Kimbiale(Base):
    __tablename__ = 'kimbiales'
    id = Column(Integer, primary_key=True)
    numero_kimbiale = Column(String, nullable=False, unique=True)
    date_debut = Column(Date)
    date_fin = Column(Date)
    montant = Column(DECIMAL(12, 2), nullable=False)
    banque = Column(String)
    terms = Column(Text)
    nom_partenaire = Column(String)
    adresse = Column(String)
    signature = Column(String)
    rib = Column(String)
    lieu_creation = Column(String)
    pos_id = Column(Integer, ForeignKey('pos.id'))
    deleted = Column(Boolean, default=False)
    pos = relationship("POS", back_populates="kimbiales")

# Pydantic models for API
class ChequeCreate(BaseModel):
    numero_cheque: str
    valeur_maximale: float
    terms: Optional[str] = None
    nom_partenaire: Optional[str] = None
    titulaire_compte: Optional[str] = None
    date_debut: Optional[str] = None  # Use ISO format string for Date
    date_fin: Optional[str] = None
    signature: Optional[str] = None
    qr_code: Optional[str] = None
    nom_compte: Optional[str] = None
    nom_banque: Optional[str] = None
    adresse: Optional[str] = None
    pos_id: Optional[int] = None

    class Config:
        schema_extra = {
            "example": {
                "numero_cheque": "CHK123",
                "valeur_maximale": 100.00,
                "pos_id": 1
            }
        }

class ChequeUpdate(BaseModel):
    numero_cheque: Optional[str] = None
    valeur_maximale: Optional[float] = None
    terms: Optional[str] = None
    nom_partenaire: Optional[str] = None
    titulaire_compte: Optional[str] = None
    date_debut: Optional[str] = None
    date_fin: Optional[str] = None
    signature: Optional[str] = None
    qr_code: Optional[str] = None
    nom_compte: Optional[str] = None
    nom_banque: Optional[str] = None
    adresse: Optional[str] = None
    pos_id: Optional[int] = None

class ChequeOut(BaseModel):
    id: int
    numero_cheque: str
    valeur_maximale: float
    deleted: bool

    class Config:
        orm_mode = True

# Repository functions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_all(db: Session) -> List[Cheque]:
    try:
        return db.query(Cheque).filter(Cheque.deleted == False).all()
    except SQLAlchemyError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to fetch cheques: {str(e)}")

def get_all_soft_deleted(db: Session) -> List[Cheque]:
    try:
        return db.query(Cheque).filter(Cheque.deleted == True).all()
    except SQLAlchemyError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to fetch deleted cheques: {str(e)}")

def get_by_id(db: Session, cheque_id: int) -> Optional[Cheque]:
    try:
        cheque = db.query(Cheque).filter(Cheque.id == cheque_id).first()
        if not cheque:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
        return cheque
    except SQLAlchemyError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Database error: {str(e)}")

def create(db: Session, cheque: ChequeCreate) -> Cheque:
    try:
        db_cheque = Cheque(**cheque.dict(exclude_unset=True))
        db.add(db_cheque)
        db.commit()
        db.refresh(db_cheque)
        return db_cheque
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid input: {str(e)}")
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create cheque: {str(e)}")

def update(db: Session, cheque_id: int, cheque: ChequeUpdate) -> Cheque:
    try:
        db_cheque = get_by_id(db, cheque_id)
        if not db_cheque:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
        for key, value in cheque.dict(exclude_unset=True).items():
            setattr(db_cheque, key, value)
        db.commit()
        db.refresh(db_cheque)
        return db_cheque
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to update cheque: {str(e)}")

def soft_delete(db: Session, cheque_id: int) -> Cheque:
    try:
        db_cheque = get_by_id(db, cheque_id)
        if not db_cheque:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
        if db_cheque.deleted:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cheque already deleted")
        db_cheque.deleted = True
        db.commit()
        db.refresh(db_cheque)
        return db_cheque
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to soft delete cheque: {str(e)}")

def hard_delete(db: Session, cheque_id: int) -> None:
    try:
        db_cheque = get_by_id(db, cheque_id)
        if not db_cheque:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
        db.delete(db_cheque)
        db.commit()
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to hard delete cheque: {str(e)}")

def restore(db: Session, cheque_id: int) -> Cheque:
    try:
        db_cheque = get_by_id(db, cheque_id)
        if not db_cheque:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
        if not db_cheque.deleted:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cheque not deleted")
        db_cheque.deleted = False
        db.commit()
        db.refresh(db_cheque)
        return db_cheque
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to restore cheque: {str(e)}")

# FastAPI app
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables on startup
@app.on_event("startup")
async def startup_event():
    Base.metadata.create_all(bind=engine)

# API Endpoints
@app.get("/cheques/", response_model=List[ChequeOut])
def get_all_active_cheques(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    try:
        return get_all(db, skip=skip, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to fetch cheques: {str(e)}")

@app.get("/cheques/deleted", response_model=List[ChequeOut])
def get_all_soft_deleted_cheques(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    try:
        return get_all_soft_deleted(db, skip=skip, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to fetch deleted cheques: {str(e)}")

@app.get("/cheques/{cheque_id}", response_model=ChequeOut)
def get_specific_cheque(cheque_id: int, db: Session = Depends(get_db)):
    if cheque_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID must be positive")
    cheque = get_by_id(db, cheque_id)
    if not cheque:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
    return cheque

@app.post("/cheques/", response_model=ChequeOut, status_code=status.HTTP_201_CREATED)
def create_new_cheque(cheque: ChequeCreate, db: Session = Depends(get_db)):
    try:
        return create(db, cheque)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create cheque: {str(e)}")

@app.put("/cheques/{cheque_id}", response_model=ChequeOut)
def update_cheque(cheque_id: int, cheque: ChequeUpdate, db: Session = Depends(get_db)):
    if cheque_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID must be positive")
    existing = get_by_id(db, cheque_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
    try:
        return update(db, cheque_id, cheque)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to update cheque: {str(e)}")

@app.delete("/cheques/{cheque_id}", response_model=ChequeOut)
def soft_delete_cheque(cheque_id: int, db: Session = Depends(get_db)):
    if cheque_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID must be positive")
    existing = get_by_id(db, cheque_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
    try:
        return soft_delete(db, cheque_id)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to soft delete cheque: {str(e)}")

@app.delete("/cheques/hard/{cheque_id}", response_model=dict)
def permanently_delete_cheque(cheque_id: int, db: Session = Depends(get_db)):
    if cheque_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID must be positive")
    existing = get_by_id(db, cheque_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
    try:
        hard_delete(db, cheque_id)
        return {"message": "Cheque deleted", "deleted_id": cheque_id, "success": True}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to hard delete cheque: {str(e)}")

@app.post("/cheques/restore/{cheque_id}", response_model=ChequeOut)
def restore_soft_deleted_cheque(cheque_id: int, db: Session = Depends(get_db)):
    if cheque_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID must be positive")
    try:
        cheque = restore(db, cheque_id)
        if not cheque:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cheque not found")
        return cheque
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to restore cheque: {str(e)}")