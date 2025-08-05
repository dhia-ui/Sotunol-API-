from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import Optional, Dict, Any



class ChequeBase(BaseModel):
    numero_cheque: str = Field(..., min_length=1, max_length=50)
    valeur_maximale: float = Field(..., gt=0)
    terms: Optional[str] = None
    nom_partenaire: str
    titulaire_compte: str
    date_debut: date
    date_fin: date
    signature: str
    qr_code: str
    nom_compte: str
    nom_banque: str
    adresse: Optional[str] = None
    pos_id: Optional[int] = None

class ChequeCreate(ChequeBase):
    pass

class ChequeUpdate(BaseModel):
    valeur_maximale: Optional[float] = Field(None, gt=0)
    terms: Optional[str] = None
    date_fin: Optional[date] = None
    signature: Optional[str] = None
    qr_code: Optional[str] = None
    adresse: Optional[str] = None

class Cheque(ChequeBase):
    id: int
    deleted: bool = False

    class Config:
        orm_mode = True

class PaginatedChequeResponse(BaseModel):
    status_code: int
    message: str
    data: Dict[str, Any]