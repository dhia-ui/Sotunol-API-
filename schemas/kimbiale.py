from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, Dict, Any

class KembieleCreate(BaseModel):
    numero_du_kembiele: str
    date_de_debut: date
    date_de_fin: date
    montant: float
    banque: str
    terms: Optional[str] = None
    nom_de_partenaire: str
    adresse: Optional[str] = None
    signature: Optional[str] = None
    rib: Optional[str] = None
    lieu_de_creation: Optional[str] = None
    pos_id: int
    image_path: Optional[str] = None
    is_active: bool = True

class KembieleUpdate(BaseModel):
    numero_du_kembiele: Optional[str] = None
    date_de_debut: Optional[date] = None
    date_de_fin: Optional[date] = None
    montant: Optional[float] = None
    banque: Optional[str] = None
    terms: Optional[str] = None
    nom_de_partenaire: Optional[str] = None
    adresse: Optional[str] = None
    signature: Optional[str] = None
    rib: Optional[str] = None
    lieu_de_creation: Optional[str] = None
    pos_id: int
    image_path: Optional[str] = None
    is_active: Optional[bool] = None

class KembieleResponse(BaseModel):
    id: int
    numero_du_kembiele: str
    date_de_debut: date
    date_de_fin: date
    montant: float
    banque: str
    terms: Optional[str]
    nom_de_partenaire: str
    adresse: Optional[str]
    signature: Optional[str]
    rib: Optional[str]
    lieu_de_creation: Optional[str]
    pos_id: int
    image_path: Optional[str]
    is_active: bool
    is_deleted: bool
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    deleted_at: Optional[datetime]

    class Config:
        from_attributes = True

class PaginatedKembieleResponse(BaseModel):
    status_code: int
    message: str
    data: Dict[str, Any]