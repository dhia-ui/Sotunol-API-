from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import Dict, Any, List, Optional
import json
import logging
from datetime import datetime, date
from decimal import Decimal

from db.session import get_db
from models.kimbiale import Kimbiale
from exceptions.handlers import NoDataFound, UniqueViolation

# Custom JSON Encoder for datetime, date, and Decimal
class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        elif isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

# Pydantic Models
from pydantic import BaseModel, Field, validator

class KimbialeCreate(BaseModel):
    numero_kimbiale: str = Field(..., min_length=1, max_length=100)
    montant: float = Field(..., ge=0)
    terms: Optional[str] = Field(None, max_length=500)
    nom_partenaire: Optional[str] = Field(None, max_length=100)
    banque: Optional[str] = Field(None, max_length=100)
    date_debut: Optional[str] = None
    date_fin: Optional[str] = None
    signature: Optional[str] = Field(None, max_length=255)
    rib: Optional[str] = Field(None, max_length=50)
    adresse: Optional[str] = Field(None, max_length=255)
    lieu_creation: Optional[str] = Field(None, max_length=100)
    pos_id: Optional[int] = Field(None, gt=0)

    @validator('date_debut', 'date_fin', pre=True, allow_reuse=True)
    def validate_dates(cls, v):
        if v is None or v == "":
            return None
        if isinstance(v, str):
            try:
                datetime.fromisoformat(v.replace('Z', '+00:00'))
                return v
            except ValueError:
                raise ValueError('Invalid date format. Use ISO format (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)')
        return v

    class Config:
        from_attributes = True
        orm_mode = True

class KimbialeUpdate(BaseModel):
    numero_kimbiale: Optional[str] = Field(None, min_length=1, max_length=100)
    montant: Optional[float] = Field(None, ge=0)
    terms: Optional[str] = Field(None, max_length=500)
    nom_partenaire: Optional[str] = Field(None, max_length=100)
    banque: Optional[str] = Field(None, max_length=100)
    date_debut: Optional[str] = None
    date_fin: Optional[str] = None
    signature: Optional[str] = Field(None, max_length=255)
    rib: Optional[str] = Field(None, max_length=50)
    adresse: Optional[str] = Field(None, max_length=255)
    lieu_creation: Optional[str] = Field(None, max_length=100)
    pos_id: Optional[int] = Field(None, gt=0)

    @validator('date_debut', 'date_fin', pre=True, allow_reuse=True)
    def validate_dates(cls, v):
        if v is None or v == "":
            return None
        if isinstance(v, str):
            try:
                datetime.fromisoformat(v.replace('Z', '+00:00'))
                return v
            except ValueError:
                raise ValueError('Invalid date format. Use ISO format (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)')
        return v

    class Config:
        from_attributes = True
        orm_mode = True

class KimbialeResponse(BaseModel):
    id: int
    numero_kimbiale: str
    montant: float
    terms: Optional[str] = None
    nom_partenaire: Optional[str] = None
    banque: Optional[str] = None
    date_debut: Optional[str] = None
    date_fin: Optional[str] = None
    signature: Optional[str] = None
    rib: Optional[str] = None
    adresse: Optional[str] = None
    lieu_creation: Optional[str] = None
    pos_id: Optional[int] = None
    deleted: bool

    @classmethod
    def from_orm(cls, obj):
        return cls(
            id=obj.id,
            numero_kimbiale=obj.numero_kimbiale,
            montant=float(obj.montant) if obj.montant is not None else 0.0,
            terms=obj.terms,
            nom_partenaire=obj.nom_partenaire,
            banque=obj.banque,
            date_debut=obj.date_debut.isoformat() if obj.date_debut else None,
            date_fin=obj.date_fin.isoformat() if obj.date_fin else None,
            signature=obj.signature,
            rib=obj.rib,
            adresse=obj.adresse,
            lieu_creation=obj.lieu_creation,
            pos_id=obj.pos_id,
            deleted=bool(obj.deleted)
        )

    class Config:
        from_attributes = True
        orm_mode = True

class PaginatedKimbialeResponse(BaseModel):
    status_code: int
    message: str
    data: Dict[str, Any]

    class Config:
        from_attributes = True
        orm_mode = True

class BulkOperationRequest(BaseModel):
    kimbiale_ids: List[int] = Field(..., min_items=1, max_items=100)

    @validator('kimbiale_ids')
    def validate_ids(cls, v):
        if not all(id_val > 0 for id_val in v):
            raise ValueError('All IDs must be positive integers')
        return v

    class Config:
        from_attributes = True
        orm_mode = True

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Helper function to get dict from Pydantic model
def get_model_dict(model_instance, exclude_unset=False):
    try:
        if hasattr(model_instance, 'model_dump'):
            return model_instance.model_dump(exclude_unset=exclude_unset)
        elif hasattr(model_instance, 'dict'):
            return model_instance.dict(exclude_unset=exclude_unset)
        else:
            raise AttributeError("Neither model_dump nor dict method found")
    except Exception as e:
        logger.error(f"Error getting model dict: {str(e)}")
        raise

def refresh_database_session(db: Session):
    try:
        db.commit()
        db.expunge_all()
    except Exception as e:
        logger.error(f"Error refreshing database session: {str(e)}")
        db.rollback()

# Repository Class
class KimbialeRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, kimbiale_data: dict):
        try:
            if isinstance(kimbiale_data.get('date_debut'), str):
                try:
                    kimbiale_data['date_debut'] = datetime.strptime(kimbiale_data['date_debut'], '%Y-%m-%d').date()
                except ValueError:
                    raise ValueError("Invalid date_debut format. Use YYYY-MM-DD")
            
            if isinstance(kimbiale_data.get('date_fin'), str):
                try:
                    kimbiale_data['date_fin'] = datetime.strptime(kimbiale_data['date_fin'], '%Y-%m-%d').date()
                except ValueError:
                    raise ValueError("Invalid date_fin format. Use YYYY-MM-DD")
            
            db_kimbiale = Kimbiale(**kimbiale_data, deleted=False)
            self.db.add(db_kimbiale)
            self.db.flush()
            return db_kimbiale
        except Exception as e:
            logger.error(f"Error creating kimbiale: {str(e)}")
            raise

    def read_by_id(self, kimbiale_id: int):
        return self.db.query(Kimbiale).filter(
            Kimbiale.id == kimbiale_id,
            Kimbiale.deleted == False
        ).first()

    def read_including_deleted(self, numero_kimbiale: str):
        return self.db.query(Kimbiale).filter(
            Kimbiale.numero_kimbiale == numero_kimbiale
        ).first()

    def read_including_deleted_by_id(self, kimbiale_id: int):
        return self.db.query(Kimbiale).filter(Kimbiale.id == kimbiale_id).first()

    def read_paginated(self, skip: int = 0, limit: int = 100):
        return self.db.query(Kimbiale).filter(
            Kimbiale.deleted == False
        ).offset(skip).limit(limit).all()

    def get_all_soft_deleted(self):
        return self.db.query(Kimbiale).filter(Kimbiale.deleted == True).all()

    def get_all_soft_deleted_paginated(self, skip: int = 0, limit: int = 100):
        return self.db.query(Kimbiale).filter(
            Kimbiale.deleted == True
        ).offset(skip).limit(limit).all()

    def count_total_kimbiales(self):
        return self.db.query(Kimbiale).filter(Kimbiale.deleted == False).count()

    def count_soft_deleted_kimbiales(self):
        return self.db.query(Kimbiale).filter(Kimbiale.deleted == True).count()

    def update_by_id(self, kimbiale_id: int, update_data: dict):
        try:
            db_kimbiale = self.read_by_id(kimbiale_id)
            if not db_kimbiale:
                return None

            for date_field in ['date_debut', 'date_fin']:
                if date_field in update_data and isinstance(update_data[date_field], str):
                    try:
                        update_data[date_field] = datetime.strptime(update_data[date_field], '%Y-%m-%d').date()
                    except ValueError:
                        raise ValueError(f"Invalid {date_field} format. Use YYYY-MM-DD")

            for field, value in update_data.items():
                setattr(db_kimbiale, field, value)
            
            self.db.flush()
            return db_kimbiale
        except Exception as e:
            logger.error(f"Error updating kimbiale {kimbiale_id}: {str(e)}")
            raise

    def delete_by_id(self, kimbiale_id: int):
        try:
            db_kimbiale = self.read_by_id(kimbiale_id)
            if not db_kimbiale:
                return None
            
            db_kimbiale.deleted = True
            self.db.flush()
            return db_kimbiale
        except Exception as e:
            logger.error(f"Error soft deleting kimbiale {kimbiale_id}: {str(e)}")
            raise

    def hard_delete(self, kimbiale_id: int):
        try:
            db_kimbiale = self.read_including_deleted_by_id(kimbiale_id)
            if not db_kimbiale:
                return None
            
            self.db.delete(db_kimbiale)
            self.db.flush()
            return kimbiale_id
        except Exception as e:
            logger.error(f"Error hard deleting kimbiale {kimbiale_id}: {str(e)}")
            raise

    def restore(self, kimbiale_id: int):
        try:
            db_kimbiale = self.db.query(Kimbiale).filter(
                Kimbiale.id == kimbiale_id,
                Kimbiale.deleted == True
            ).first()
            
            if not db_kimbiale:
                return None
            
            db_kimbiale.deleted = False
            self.db.flush()
            return db_kimbiale
        except Exception as e:
            logger.error(f"Error restoring kimbiale {kimbiale_id}: {str(e)}")
            raise

# Router setup
router = APIRouter(prefix="/api/v1/kimbiales", tags=["Kimbiale Management"])

# API Endpoints
@router.post("/", response_model=PaginatedKimbialeResponse, status_code=status.HTTP_201_CREATED)
async def create_kimbiale(kimbiale_data: KimbialeCreate, db: Session = Depends(get_db)):
    try:
        kimbiale_repo = KimbialeRepository(db)
        
        existing_kimbiale = kimbiale_repo.read_including_deleted(kimbiale_data.numero_kimbiale)
        if existing_kimbiale:
            raise UniqueViolation("Kimbiale with this numero_kimbiale already exists")
        
        new_kimbiale = kimbiale_repo.create(get_model_dict(kimbiale_data))
        db.commit()
        db.refresh(new_kimbiale)
        
        return PaginatedKimbialeResponse(
            status_code=status.HTTP_201_CREATED,
            message="Kimbiale created successfully",
            data={
                "data": KimbialeResponse.from_orm(new_kimbiale).dict()
            }
        )
        
    except UniqueViolation as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except ValueError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create Kimbiale: {str(e)}"
        )

@router.get("/", response_model=PaginatedKimbialeResponse)
async def get_all_kimbiales(
    page: int = Query(1, ge=1, description="Page number, starting from 1"),
    limit: int = Query(5, ge=1, le=1000, description="Number of kimbiales per page"),
    db: Session = Depends(get_db)
):
    try:
        kimbiale_repo = KimbialeRepository(db)
        
        total_items = kimbiale_repo.count_total_kimbiales()
        if total_items == 0:
            raise NoDataFound("No active Kimbiales found")
        
        total_pages = (total_items + limit - 1) // limit
        
        skip = (page - 1) * limit
        all_kimbiales = kimbiale_repo.read_paginated(skip=skip, limit=limit)
        
        kimbiale_data = [KimbialeResponse.from_orm(kimbiale).dict() for kimbiale in all_kimbiales]
        
        return PaginatedKimbialeResponse(
            status_code=status.HTTP_200_OK,
            message="Kimbiales retrieved successfully",
            data={
                "current_page": page,
                "total_pages": total_pages,
                "total_items": total_items,
                "data": [
                    {
                        "status_code": status.HTTP_200_OK,
                        "message": "Kimbiale retrieved successfully",
                        "data": kimbiale
                    } for kimbiale in kimbiale_data
                ]
            }
        )
        
    except NoDataFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve Kimbiales: {str(e)}"
        )

@router.get("/soft-deleted", response_model=PaginatedKimbialeResponse)
async def get_all_soft_deleted_kimbiales(
    page: int = Query(1, ge=1, description="Page number, starting from 1"),
    limit: int = Query(5, ge=1, le=1000, description="Number of kimbiales per page"),
    db: Session = Depends(get_db)
):
    try:
        kimbiale_repo = KimbialeRepository(db)
        total_items = kimbiale_repo.count_soft_deleted_kimbiales()
        if total_items == 0:
            raise NoDataFound("No soft-deleted Kimbiales found")
        
        total_pages = (total_items + limit - 1) // limit
        
        skip = (page - 1) * limit
        kimbiale_list = kimbiale_repo.get_all_soft_deleted_paginated(skip=skip, limit=limit)
        
        return PaginatedKimbialeResponse(
            status_code=status.HTTP_200_OK,
            message="Soft-deleted Kimbiales retrieved successfully",
            data={
                "current_page": page,
                "total_pages": total_pages,
                "total_items": total_items,
                "data": [
                    {
                        "status_code": status.HTTP_200_OK,
                        "message": "Kimbiale retrieved successfully",
                        "data": KimbialeResponse.from_orm(kimbiale).dict()
                    } for kimbiale in kimbiale_list
                ]
            }
        )
        
    except NoDataFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve soft-deleted Kimbiales: {str(e)}"
        )

@router.get("/{kimbiale_id}", response_model=PaginatedKimbialeResponse)
async def get_kimbiale_by_id(
    kimbiale_id: int = Path(..., gt=0, description="ID of the kimbiale to retrieve"),
    db: Session = Depends(get_db)
):
    try:
        kimbiale_repo = KimbialeRepository(db)
        kimbiale = kimbiale_repo.read_by_id(kimbiale_id)
        
        if not kimbiale:
            raise NoDataFound(f"Kimbiale with ID {kimbiale_id} not found")
        
        kimbiale_data = KimbialeResponse.from_orm(kimbiale).dict()
        
        return PaginatedKimbialeResponse(
            status_code=status.HTTP_200_OK,
            message="Kimbiale retrieved successfully",
            data={
                "data": {
                    "status_code": status.HTTP_200_OK,
                    "message": "Kimbiale retrieved successfully",
                    "data": kimbiale_data
                }
            }
        )
        
    except NoDataFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve Kimbiale: {str(e)}"
        )

@router.put("/{kimbiale_id}", response_model=PaginatedKimbialeResponse)
async def update_kimbiale(
    kimbiale_id: int = Path(..., gt=0, description="ID of the kimbiale to update"),
    kimbiale_data: KimbialeUpdate = ...,
    db: Session = Depends(get_db)
):
    try:
        kimbiale_repo = KimbialeRepository(db)
        
        existing_kimbiale = kimbiale_repo.read_by_id(kimbiale_id)
        if not existing_kimbiale:
            raise NoDataFound(f"Kimbiale with ID {kimbiale_id} not found")
        
        update_data = get_model_dict(kimbiale_data, exclude_unset=True)
        if 'numero_kimbiale' in update_data:
            existing_kimbiale_with_id = kimbiale_repo.read_including_deleted(update_data['numero_kimbiale'])
            if existing_kimbiale_with_id and existing_kimbiale_with_id.id != kimbiale_id:
                raise UniqueViolation("Kimbiale with this numero_kimbiale already exists")
        
        updated_kimbiale = kimbiale_repo.update_by_id(kimbiale_id, update_data)
        
        if not updated_kimbiale:
            raise NoDataFound(f"Kimbiale with ID {kimbiale_id} not found or could not be updated")
        
        refresh_database_session(db)
        
        return PaginatedKimbialeResponse(
            status_code=status.HTTP_200_OK,
            message="Kimbiale updated successfully",
            data={
                "data": KimbialeResponse.from_orm(updated_kimbiale).dict()
            }
        )
        
    except NoDataFound as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except UniqueViolation as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except ValueError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update Kimbiale: {str(e)}"
        )

@router.delete("/{kimbiale_id}", response_model=PaginatedKimbialeResponse)
async def soft_delete_kimbiale(
    kimbiale_id: int = Path(..., gt=0, description="ID of the kimbiale to soft delete"),
    db: Session = Depends(get_db)
):
    try:
        kimbiale_repo = KimbialeRepository(db)
        
        existing_kimbiale = kimbiale_repo.read_by_id(kimbiale_id)
        if not existing_kimbiale:
            raise NoDataFound(f"Kimbiale with ID {kimbiale_id} not found")
        
        deleted_kimbiale = kimbiale_repo.delete_by_id(kimbiale_id)
        
        if not deleted_kimbiale:
            raise NoDataFound(f"Kimbiale with ID {kimbiale_id} not found or could not be deleted")
        
        kimbiale_response_data = KimbialeResponse.from_orm(deleted_kimbiale).dict()
        
        refresh_database_session(db)
        
        return PaginatedKimbialeResponse(
            status_code=status.HTTP_200_OK,
            message=f"Kimbiale {kimbiale_id} has been soft deleted successfully",
            data={
                "data": kimbiale_response_data
            }
        )
        
    except NoDataFound as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to soft delete Kimbiale: {str(e)}"
        )

@router.delete("/{kimbiale_id}/hard-delete", response_model=PaginatedKimbialeResponse)
async def hard_delete_kimbiale(
    kimbiale_id: int = Path(..., gt=0, description="ID of the kimbiale to permanently delete"),
    db: Session = Depends(get_db)
):
    try:
        kimbiale_repo = KimbialeRepository(db)
        kimbiale = kimbiale_repo.read_including_deleted_by_id(kimbiale_id)
        if not kimbiale:
            raise NoDataFound(f"Kimbiale with ID {kimbiale_id} not found")
        if not kimbiale.deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Kimbiale must be soft-deleted before permanent deletion"
            )
        
        kimbiale_response_data = KimbialeResponse.from_orm(kimbiale).dict()
        
        deleted_id = kimbiale_repo.hard_delete(kimbiale_id)
        if not deleted_id:
            raise NoDataFound(f"Kimbiale with ID {kimbiale_id} not found")
        
        refresh_database_session(db)
        
        return PaginatedKimbialeResponse(
            status_code=status.HTTP_200_OK,
            message=f"Kimbiale {kimbiale_id} has been permanently deleted",
            data={
                "data": kimbiale_response_data
            }
        )
        
    except NoDataFound as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to hard delete Kimbiale: {str(e)}"
        )

@router.post("/{kimbiale_id}/restore", response_model=PaginatedKimbialeResponse)
async def restore_kimbiale(
    kimbiale_id: int = Path(..., gt=0, description="ID of the kimbiale to restore"),
    db: Session = Depends(get_db)
):
    try:
        kimbiale_repo = KimbialeRepository(db)
        restored_kimbiale = kimbiale_repo.restore(kimbiale_id)
        
        if not restored_kimbiale:
            raise NoDataFound(f"Soft-deleted Kimbiale with ID {kimbiale_id} not found")
        
        kimbiale_response_data = KimbialeResponse.from_orm(restored_kimbiale).dict()
        
        refresh_database_session(db)
        
        return PaginatedKimbialeResponse(
            status_code=status.HTTP_200_OK,
            message="Kimbiale restored successfully",
            data={
                "data": kimbiale_response_data
            }
        )
        
    except NoDataFound as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to restore Kimbiale: {str(e)}"
        )

@router.post("/restore-all", response_model=PaginatedKimbialeResponse)
async def restore_all_soft_deleted_kimbiales(db: Session = Depends(get_db)):
    try:
        kimbiale_repo = KimbialeRepository(db)
        
        soft_deleted_kimbiales = kimbiale_repo.get_all_soft_deleted()
        if not soft_deleted_kimbiales:
            raise NoDataFound("No soft-deleted Kimbiales found to restore")
        
        restored_kimbiale_list = []
        restored_count = 0
        
        for kimbiale in soft_deleted_kimbiales:
            restored_kimbiale = kimbiale_repo.restore(kimbiale.id)
            if restored_kimbiale:
                restored_count += 1
                kimbiale_data = KimbialeResponse.from_orm(restored_kimbiale).dict()
                restored_kimbiale_list.append(kimbiale_data)
        
        refresh_database_session(db)
        
        return PaginatedKimbialeResponse(
            status_code=status.HTTP_200_OK,
            message=f"Successfully restored {restored_count} Kimbiales",
            data={
                "total_restored": restored_count,
                "data": restored_kimbiale_list
            }
        )
        
    except NoDataFound as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to restore all Kimbiales: {str(e)}"
        )
@router.get("/stats/summary")
async def get_kimbiale_statistics(db: Session = Depends(get_db)):
    try:
        logger.info("GET /kimbiales/stats/summary called")
        from sqlalchemy import func
        
        total_active = db.query(Kimbiale).filter(Kimbiale.deleted == False).count()
        total_deleted = db.query(Kimbiale).filter(Kimbiale.deleted == True).count()
        total_amount = db.query(func.sum(Kimbiale.montant)).filter(Kimbiale.deleted == False).scalar() or 0
        
        result = {
            "total_active": total_active,
            "total_deleted": total_deleted,
            "total_count": total_active + total_deleted,
            "total_amount": float(total_amount),
            "deletion_rate": f"{(total_deleted / (total_active + total_deleted) * 100):.1f}%" if (total_active + total_deleted) > 0 else "0%"
        }
        logger.info(f"Stats generated: {result}")
        return result
    except Exception as e:
        logger.error(f"Unexpected error in get_kimbiale_statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(e)}"
        )

@router.get("/debug/raw")
async def debug_raw_kimbiales(db: Session = Depends(get_db)):
    try:
        kimbiales = db.query(Kimbiale).filter(Kimbiale.deleted == False).limit(1).all()
        if not kimbiales:
            return {"message": "No kimbiales found"}
        
        kimbiale = kimbiales[0]
        debug_info = {
            "type": str(type(kimbiale)),
            "attributes": [attr for attr in dir(kimbiale) if not attr.startswith('_')],
            "values": {}
        }
        
        for attr in debug_info["attributes"]:
            try:
                value = getattr(kimbiale, attr)
                debug_info["values"][attr] = {
                    "value": str(value),
                    "type": str(type(value))
                }
            except Exception as e:
                debug_info["values"][attr] = f"Error getting value: {str(e)}"
        
        return debug_info
    except Exception as e:
        return {"error": str(e)}