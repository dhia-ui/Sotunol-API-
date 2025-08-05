from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException, status, Depends
from pydantic import BaseModel
from models.kimbiale import Kimbiale
from db.session import get_db  # Updated to use the session dependency from db.session

# Placeholder for BaseRepository (assume it’s a generic class with model attribute)
class BaseRepository:
    def __init__(self, model):
        self.model = model

class KimbialeRepository(BaseRepository):
    def __init__(self):
        super().__init__(Kimbiale)

    def get_by_numero(self, db: Session, numero: str) -> Optional[Kimbiale]:
        try:
            return db.query(self.model).filter(self.model.numero_kimbiale == numero).first()
        except SQLAlchemyError as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Database error: {str(e)}")

    def search(self, db: Session, search_term: str) -> List[Kimbiale]:
        try:
            return db.query(self.model).filter(
                self.model.numero_kimbiale.ilike(f"%{search_term}%") |
                self.model.nom_partenaire.ilike(f"%{search_term}%")
            ).all()
        except SQLAlchemyError as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Search failed: {str(e)}")

# Pydantic models for Kimbiale
class KimbialeCreate(BaseModel):
    numero_kimbiale: str
    date_debut: Optional[str] = None  # ISO format string
    date_fin: Optional[str] = None
    montant: float
    banque: Optional[str] = None
    terms: Optional[str] = None
    nom_partenaire: Optional[str] = None
    adresse: Optional[str] = None
    signature: Optional[str] = None
    rib: Optional[str] = None
    lieu_creation: Optional[str] = None
    pos_id: Optional[int] = None

    class Config:
        schema_extra = {
            "example": {
                "numero_kimbiale": "KIM123",
                "montant": 200.50,
                "pos_id": 1
            }
        }

class KimbialeUpdate(BaseModel):
    numero_kimbiale: Optional[str] = None
    date_debut: Optional[str] = None
    date_fin: Optional[str] = None
    montant: Optional[float] = None
    banque: Optional[str] = None
    terms: Optional[str] = None
    nom_partenaire: Optional[str] = None
    adresse: Optional[str] = None
    signature: Optional[str] = None
    rib: Optional[str] = None
    lieu_creation: Optional[str] = None
    pos_id: Optional[int] = None

# Standalone CRUD functions using repository pattern and session dependency
def get_all(db: Session = Depends(get_db)) -> List[Kimbiale]:
    try:
        return db.query(Kimbiale).filter(Kimbiale.deleted == False).all()
    except SQLAlchemyError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to fetch kimbiales: {str(e)}")

def get_all_soft_deleted(db: Session = Depends(get_db)) -> List[Kimbiale]:
    try:
        return db.query(Kimbiale).filter(Kimbiale.deleted == True).all()
    except SQLAlchemyError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to fetch deleted kimbiales: {str(e)}")

def get_by_id(db: Session = Depends(get_db), kimbiale_id: int = None) -> Optional[Kimbiale]:
    if kimbiale_id is None or kimbiale_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kimbiale ID must be a positive integer")
    try:
        kimbiale = db.query(Kimbiale).filter(Kimbiale.id == kimbiale_id).first()
        if not kimbiale:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kimbiale not found")
        return kimbiale
    except SQLAlchemyError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Database error: {str(e)}")

def create(db: Session = Depends(get_db), kimbiale: KimbialeCreate = None) -> Kimbiale:
    if kimbiale is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kimbiale data is required")
    try:
        db_kimbiale = Kimbiale(**kimbiale.dict(exclude_unset=True))
        db.add(db_kimbiale)
        db.commit()
        db.refresh(db_kimbiale)
        return db_kimbiale
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid input: {str(e)}")
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create kimbiale: {str(e)}")

def update(db: Session = Depends(get_db), kimbiale_id: int = None, kimbiale: KimbialeUpdate = None) -> Kimbiale:
    if kimbiale_id is None or kimbiale_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kimbiale ID must be a positive integer")
    if kimbiale is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kimbiale update data is required")
    try:
        db_kimbiale = get_by_id(db, kimbiale_id)
        if not db_kimbiale:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kimbiale not found")
        for key, value in kimbiale.dict(exclude_unset=True).items():
            setattr(db_kimbiale, key, value)
        db.commit()
        db.refresh(db_kimbiale)
        return db_kimbiale
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to update kimbiale: {str(e)}")

def soft_delete(db: Session = Depends(get_db), kimbiale_id: int = None) -> Kimbiale:
    if kimbiale_id is None or kimbiale_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kimbiale ID must be a positive integer")
    try:
        db_kimbiale = get_by_id(db, kimbiale_id)
        if not db_kimbiale:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kimbiale not found")
        if db_kimbiale.deleted:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kimbiale already deleted")
        db_kimbiale.deleted = True
        db.commit()
        db.refresh(db_kimbiale)
        return db_kimbiale
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to soft delete kimbiale: {str(e)}")

def hard_delete(db: Session = Depends(get_db), kimbiale_id: int = None) -> None:
    if kimbiale_id is None or kimbiale_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kimbiale ID must be a positive integer")
    try:
        db_kimbiale = get_by_id(db, kimbiale_id)
        if not db_kimbiale:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kimbiale not found")
        db.delete(db_kimbiale)
        db.commit()
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to hard delete kimbiale: {str(e)}")

def restore(db: Session = Depends(get_db), kimbiale_id: int = None) -> Kimbiale:
    if kimbiale_id is None or kimbiale_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kimbiale ID must be a positive integer")
    try:
        db_kimbiale = get_by_id(db, kimbiale_id)
        if not db_kimbiale:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kimbiale not found")
        if not db_kimbiale.deleted:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kimbiale not deleted")
        db_kimbiale.deleted = False
        db.commit()
        db.refresh(db_kimbiale)
        return db_kimbiale
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to restore kimbiale: {str(e)}")