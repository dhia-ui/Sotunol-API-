from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, Date
from sqlalchemy.orm import relationship
from db.session import Base

class Kimbiale(Base):
    __tablename__ = "kimbiales"
    id = Column(Integer, primary_key=True, index=True)
    numero_kimbiale = Column(String, nullable=False, unique=True, index=True)
    date_debut = Column(Date)
    date_fin = Column(Date)
    montant = Column(Float, nullable=False)
    banque = Column(String)
    terms = Column(String)
    nom_partenaire = Column(String, index=True)
    adresse = Column(String)
    signature = Column(String)
    rib = Column(String)
    lieu_creation = Column(String)
    pos_id = Column(Integer, ForeignKey("pos.id"))
    deleted = Column(Boolean, default=False)
    pos = relationship("POS", back_populates="kimbiales")

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from db.session import get_db

router = APIRouter()

@router.get("/debug/connection", include_in_schema=False)
async def check_db_connection(db: Session = Depends(get_db)):
    """Debug endpoint to check database connectivity"""
    try:
        # Try a simple query
        result = db.execute("SELECT 1").scalar()
        return {"status": "connected", "test_query": result}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database connection failed: {str(e)}"
        )