from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import Dict, Any, List, Optional
import json
import logging
import os
from datetime import datetime, date
from decimal import Decimal

from db.session import get_db
from models.cheque import Cheque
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
from pydantic import BaseModel, Field

class ChequeCreate(BaseModel):
    numero_de_cheque: str = Field(..., min_length=1, max_length=100)
    valeur_maximale: float = Field(..., ge=0)
    terms: Optional[str] = Field(None, max_length=500)
    nom_de_partenaire: str = Field(..., max_length=100)
    titulaire_du_compte: str = Field(..., max_length=100)
    date_de_debut: str = Field(...)
    date_de_fin: str = Field(...)
    signature: Optional[str] = Field(None, max_length=255)
    qr_code: Optional[str] = Field(None, max_length=255)
    nom_du_compte: str = Field(..., max_length=100)
    nom_de_banque: str = Field(..., max_length=100)
    adresse: Optional[str] = Field(None, max_length=255)
    pos_id: int = Field(..., gt=0)
    image_path: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = Field(default=True)

    class Config:
        from_attributes = True
        orm_mode = True

class ChequeUpdate(BaseModel):
    numero_de_cheque: Optional[str] = Field(None, min_length=1, max_length=100)
    valeur_maximale: Optional[float] = Field(None, ge=0)
    terms: Optional[str] = Field(None, max_length=500)
    nom_de_partenaire: Optional[str] = Field(None, max_length=100)
    titulaire_du_compte: Optional[str] = Field(None, max_length=100)
    date_de_debut: Optional[str] = None
    date_de_fin: Optional[str] = None
    signature: Optional[str] = Field(None, max_length=255)
    qr_code: Optional[str] = Field(None, max_length=255)
    nom_du_compte: Optional[str] = Field(None, max_length=100)
    nom_de_banque: Optional[str] = Field(None, max_length=100)
    adresse: Optional[str] = Field(None, max_length=255)
    pos_id: Optional[int] = Field(None, gt=0)
    image_path: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None

    class Config:
        from_attributes = True
        orm_mode = True

class ChequeResponse(BaseModel):
    id: int
    numero_de_cheque: str
    valeur_maximale: float
    terms: Optional[str] = None
    nom_de_partenaire: Optional[str] = None
    titulaire_du_compte: Optional[str] = None
    date_de_debut: Optional[str] = None
    date_de_fin: Optional[str] = None
    signature: Optional[str] = None
    qr_code: Optional[str] = None
    nom_du_compte: Optional[str] = None
    nom_de_banque: Optional[str] = None
    adresse: Optional[str] = None
    pos_id: Optional[int] = None
    deleted: bool
    image_path: Optional[str] = None
    is_active: Optional[bool] = None

    @classmethod
    def from_orm(cls, obj):
        return cls(
            id=obj.id,
            numero_de_cheque=obj.numero_de_cheque,
            valeur_maximale=float(obj.valeur_maximale) if obj.valeur_maximale is not None else 0.0,
            terms=obj.terms,
            nom_de_partenaire=obj.nom_de_partenaire,
            titulaire_du_compte=obj.titulaire_du_compte,
            date_de_debut=obj.date_de_debut.isoformat() if obj.date_de_debut else None,
            date_de_fin=obj.date_de_fin.isoformat() if obj.date_de_fin else None,
            signature=obj.signature,
            qr_code=obj.qr_code,
            nom_du_compte=obj.nom_du_compte,
            nom_de_banque=obj.nom_de_banque,
            adresse=obj.adresse,
            pos_id=obj.pos_id,
            deleted=bool(obj.deleted),
            image_path=getattr(obj, 'image_path', None),
            is_active=bool(getattr(obj, 'is_active', True))
        )

    class Config:
        from_attributes = True
        orm_mode = True

class PaginatedChequeResponse(BaseModel):
    status_code: int
    message: str
    data: Dict[str, Any]

    class Config:
        from_attributes = True
        orm_mode = True

class BulkOperationRequest(BaseModel):
    cheque_ids: List[int] = Field(..., min_items=1, max_items=100)

    class Config:
        from_attributes = True
        orm_mode = True

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Helper function to get dict from Pydantic model (v1/v2 compatible)
def get_model_dict(model_instance, exclude_unset=False):
    """Get dict from Pydantic model, compatible with both v1 and v2"""
    try:
        # Try Pydantic v2 method first
        if hasattr(model_instance, 'model_dump'):
            return model_instance.model_dump(exclude_unset=exclude_unset)
        # Fallback to Pydantic v1 method
        elif hasattr(model_instance, 'dict'):
            return model_instance.dict(exclude_unset=exclude_unset)
        else:
            raise AttributeError("Neither model_dump nor dict method found")
    except Exception as e:
        logger.error(f"Error getting model dict: {str(e)}")
        raise

def refresh_database_session(db: Session):
    """Refresh database session to avoid stale data"""
    try:
        db.commit()
        db.expunge_all()
    except Exception as e:
        logger.error(f"Error refreshing database session: {str(e)}")
        db.rollback()

# Repository Class
class ChequeRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, cheque_data: dict):
        """Create a new cheque"""
        try:
            # Convert string dates to date objects if needed
            if isinstance(cheque_data.get('date_de_debut'), str):
                try:
                    cheque_data['date_de_debut'] = datetime.strptime(cheque_data['date_de_debut'], '%Y-%m-%d').date()
                except ValueError:
                    raise ValueError("Invalid date_de_debut format. Use YYYY-MM-DD")
            
            if isinstance(cheque_data.get('date_de_fin'), str):
                try:
                    cheque_data['date_de_fin'] = datetime.strptime(cheque_data['date_de_fin'], '%Y-%m-%d').date()
                except ValueError:
                    raise ValueError("Invalid date_de_fin format. Use YYYY-MM-DD")
            
            db_cheque = Cheque(**cheque_data, deleted=False)
            self.db.add(db_cheque)
            self.db.flush()
            return db_cheque
        except Exception as e:
            logger.error(f"Error creating cheque: {str(e)}")
            raise

    def read_by_id(self, cheque_id: int):
        """Get active cheque by ID"""
        return self.db.query(Cheque).filter(
            Cheque.id == cheque_id,
            Cheque.deleted == False
        ).first()

    def read_including_deleted(self, numero_de_cheque: str):
        """Get cheque by numero including deleted ones"""
        return self.db.query(Cheque).filter(
            Cheque.numero_de_cheque == numero_de_cheque
        ).first()

    def read_including_deleted_by_id(self, cheque_id: int):
        """Get cheque by ID including deleted ones"""
        return self.db.query(Cheque).filter(Cheque.id == cheque_id).first()

    def read_paginated(self, skip: int = 0, limit: int = 100):
        """Get paginated active cheques"""
        return self.db.query(Cheque).filter(
            Cheque.deleted == False
        ).offset(skip).limit(limit).all()

    def get_all_soft_deleted(self):
        """Get all soft deleted cheques"""
        return self.db.query(Cheque).filter(Cheque.deleted == True).all()

    def get_all_soft_deleted_paginated(self, skip: int = 0, limit: int = 100):
        """Get paginated soft deleted cheques"""
        return self.db.query(Cheque).filter(
            Cheque.deleted == True
        ).offset(skip).limit(limit).all()

    def count_total_cheques(self):
        """Count total active cheques"""
        return self.db.query(Cheque).filter(Cheque.deleted == False).count()

    def count_soft_deleted_cheques(self):
        """Count soft deleted cheques"""
        return self.db.query(Cheque).filter(Cheque.deleted == True).count()

    def update_by_id(self, cheque_id: int, update_data: dict):
        """Update cheque by ID"""
        try:
            db_cheque = self.read_by_id(cheque_id)
            if not db_cheque:
                return None

            # Handle date conversions
            for date_field in ['date_de_debut', 'date_de_fin']:
                if date_field in update_data and isinstance(update_data[date_field], str):
                    try:
                        update_data[date_field] = datetime.strptime(update_data[date_field], '%Y-%m-%d').date()
                    except ValueError:
                        raise ValueError(f"Invalid {date_field} format. Use YYYY-MM-DD")

            for field, value in update_data.items():
                setattr(db_cheque, field, value)
            
            self.db.flush()
            return db_cheque
        except Exception as e:
            logger.error(f"Error updating cheque {cheque_id}: {str(e)}")
            raise

    def delete_by_id(self, cheque_id: int):
        """Soft delete cheque by ID"""
        try:
            db_cheque = self.read_by_id(cheque_id)
            if not db_cheque:
                return None
            
            db_cheque.deleted = True
            self.db.flush()
            return db_cheque
        except Exception as e:
            logger.error(f"Error soft deleting cheque {cheque_id}: {str(e)}")
            raise

    def hard_delete(self, cheque_id: int):
        """Permanently delete cheque"""
        try:
            db_cheque = self.read_including_deleted_by_id(cheque_id)
            if not db_cheque:
                return None
            
            self.db.delete(db_cheque)
            self.db.flush()
            return cheque_id
        except Exception as e:
            logger.error(f"Error hard deleting cheque {cheque_id}: {str(e)}")
            raise

    def restore(self, cheque_id: int):
        """Restore soft deleted cheque"""
        try:
            db_cheque = self.db.query(Cheque).filter(
                Cheque.id == cheque_id,
                Cheque.deleted == True
            ).first()
            
            if not db_cheque:
                return None
            
            db_cheque.deleted = False
            self.db.flush()
            return db_cheque
        except Exception as e:
            logger.error(f"Error restoring cheque {cheque_id}: {str(e)}")
            raise

# Router setup
router = APIRouter(prefix="/api/v1/cheques", tags=["Cheque Management"])

# API Endpoints
@router.post("/", response_model=PaginatedChequeResponse, status_code=status.HTTP_201_CREATED)
async def create_cheque(cheque_data: ChequeCreate, db: Session = Depends(get_db)):
    """Create a new cheque"""
    try:
        cheque_repo = ChequeRepository(db)
        
        existing_cheque = cheque_repo.read_including_deleted(cheque_data.numero_de_cheque)
        if existing_cheque:
            raise UniqueViolation("Cheque with this numero_de_cheque already exists")
        
        new_cheque = cheque_repo.create(get_model_dict(cheque_data))
        db.commit()
        db.refresh(new_cheque)
        
        return PaginatedChequeResponse(
            status_code=status.HTTP_201_CREATED,
            message="Cheque created successfully",
            data={
                "data": ChequeResponse.from_orm(new_cheque).dict()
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
            detail=f"Failed to create Cheque: {str(e)}"
        )

@router.get("/", response_model=PaginatedChequeResponse)
async def get_all_cheques(
    page: int = Query(1, ge=1, description="Page number, starting from 1"),
    limit: int = Query(5, ge=1, le=1000, description="Number of cheques per page"),
    db: Session = Depends(get_db)
):
    """Get all active cheques with pagination"""
    try:
        cheque_repo = ChequeRepository(db)
        
        total_items = cheque_repo.count_total_cheques()
        if total_items == 0:
            raise NoDataFound("No active Cheques found")
        
        total_pages = (total_items + limit - 1) // limit
        
        skip = (page - 1) * limit
        all_cheques = cheque_repo.read_paginated(skip=skip, limit=limit)
        
        cheque_data = [ChequeResponse.from_orm(cheque).dict() for cheque in all_cheques]
        
        return PaginatedChequeResponse(
            status_code=status.HTTP_200_OK,
            message="Cheques retrieved successfully",
            data={
                "current_page": page,
                "total_pages": total_pages,
                "total_items": total_items,
                "data": [
                    {
                        "status_code": status.HTTP_200_OK,
                        "message": "Cheque retrieved successfully",
                        "data": cheque
                    } for cheque in cheque_data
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
            detail=f"Failed to retrieve Cheques: {str(e)}"
        )

@router.get("/soft-deleted", response_model=PaginatedChequeResponse)
async def get_all_soft_deleted_cheques(
    page: int = Query(1, ge=1, description="Page number, starting from 1"),
    limit: int = Query(5, ge=1, le=1000, description="Number of cheques per page"),
    db: Session = Depends(get_db)
):
    """Get all soft-deleted cheques with pagination"""
    try:
        cheque_repo = ChequeRepository(db)
        total_items = cheque_repo.count_soft_deleted_cheques()
        if total_items == 0:
            raise NoDataFound("No soft-deleted Cheques found")
        
        total_pages = (total_items + limit - 1) // limit
        
        skip = (page - 1) * limit
        cheque_list = cheque_repo.get_all_soft_deleted_paginated(skip=skip, limit=limit)
        
        return PaginatedChequeResponse(
            status_code=status.HTTP_200_OK,
            message="Soft-deleted Cheques retrieved successfully",
            data={
                "current_page": page,
                "total_pages": total_pages,
                "total_items": total_items,
                "data": [
                    {
                        "status_code": status.HTTP_200_OK,
                        "message": "Cheque retrieved successfully",
                        "data": ChequeResponse.from_orm(cheque).dict()
                    } for cheque in cheque_list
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
            detail=f"Failed to retrieve soft-deleted Cheques: {str(e)}"
        )

@router.get("/{cheque_id}", response_model=PaginatedChequeResponse)
async def get_cheque_by_id(
    cheque_id: int = Path(..., gt=0, description="ID of the cheque to retrieve"),
    db: Session = Depends(get_db)
):
    """Get a specific cheque by ID"""
    try:
        cheque_repo = ChequeRepository(db)
        cheque = cheque_repo.read_by_id(cheque_id)
        
        if not cheque:
            raise NoDataFound(f"Cheque with ID {cheque_id} not found")
        
        cheque_data = ChequeResponse.from_orm(cheque).dict()
        
        return PaginatedChequeResponse(
            status_code=status.HTTP_200_OK,
            message="Cheque retrieved successfully",
            data={
                "data": {
                    "status_code": status.HTTP_200_OK,
                    "message": "Cheque retrieved successfully",
                    "data": cheque_data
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
            detail=f"Failed to retrieve Cheque: {str(e)}"
        )

@router.put("/{cheque_id}", response_model=PaginatedChequeResponse)
async def update_cheque(
    cheque_id: int = Path(..., gt=0, description="ID of the cheque to update"),
    cheque_data: ChequeUpdate = ...,
    db: Session = Depends(get_db)
):
    """Update a cheque"""
    try:
        cheque_repo = ChequeRepository(db)
        
        existing_cheque = cheque_repo.read_by_id(cheque_id)
        if not existing_cheque:
            raise NoDataFound(f"Cheque with ID {cheque_id} not found")
        
        update_data = get_model_dict(cheque_data, exclude_unset=True)
        if 'numero_de_cheque' in update_data:
            existing_cheque_with_id = cheque_repo.read_including_deleted(update_data['numero_de_cheque'])
            if existing_cheque_with_id and existing_cheque_with_id.id != cheque_id:
                raise UniqueViolation("Cheque with this numero_de_cheque already exists")
        
        updated_cheque = cheque_repo.update_by_id(cheque_id, update_data)
        
        if not updated_cheque:
            raise NoDataFound(f"Cheque with ID {cheque_id} not found or could not be updated")
        
        refresh_database_session(db)
        
        return PaginatedChequeResponse(
            status_code=status.HTTP_200_OK,
            message="Cheque updated successfully",
            data={
                "data": ChequeResponse.from_orm(updated_cheque).dict()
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
            detail=f"Failed to update Cheque: {str(e)}"
        )

@router.delete("/{cheque_id}", response_model=PaginatedChequeResponse)
async def soft_delete_cheque(
    cheque_id: int = Path(..., gt=0, description="ID of the cheque to soft delete"),
    db: Session = Depends(get_db)
):
    """Soft delete a cheque"""
    try:
        cheque_repo = ChequeRepository(db)
        
        existing_cheque = cheque_repo.read_by_id(cheque_id)
        if not existing_cheque:
            raise NoDataFound(f"Cheque with ID {cheque_id} not found")
        
        deleted_cheque = cheque_repo.delete_by_id(cheque_id)
        
        if not deleted_cheque:
            raise NoDataFound(f"Cheque with ID {cheque_id} not found or could not be deleted")
        
        cheque_response_data = ChequeResponse.from_orm(deleted_cheque).dict()
        
        refresh_database_session(db)
        
        return PaginatedChequeResponse(
            status_code=status.HTTP_200_OK,
            message=f"Cheque {cheque_id} has been soft deleted successfully",
            data={
                "data": cheque_response_data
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
            detail=f"Failed to soft delete Cheque: {str(e)}"
        )

@router.delete("/{cheque_id}/hard-delete", response_model=PaginatedChequeResponse)
async def hard_delete_cheque(
    cheque_id: int = Path(..., gt=0, description="ID of the cheque to permanently delete"),
    db: Session = Depends(get_db)
):
    """Permanently delete a soft-deleted cheque"""
    try:
        cheque_repo = ChequeRepository(db)
        cheque = cheque_repo.read_including_deleted_by_id(cheque_id)
        if not cheque:
            raise NoDataFound(f"Cheque with ID {cheque_id} not found")
        if not cheque.deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cheque must be soft-deleted before permanent deletion"
            )
        
        cheque_response_data = ChequeResponse.from_orm(cheque).dict()
        
        deleted_id = cheque_repo.hard_delete(cheque_id)
        if not deleted_id:
            raise NoDataFound(f"Cheque with ID {cheque_id} not found")
        
        refresh_database_session(db)
        
        return PaginatedChequeResponse(
            status_code=status.HTTP_200_OK,
            message=f"Cheque {cheque_id} has been permanently deleted",
            data={
                "data": cheque_response_data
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
            detail=f"Failed to hard delete Cheque: {str(e)}"
        )

@router.post("/{cheque_id}/restore", response_model=PaginatedChequeResponse)
async def restore_cheque(
    cheque_id: int = Path(..., gt=0, description="ID of the cheque to restore"),
    db: Session = Depends(get_db)
):
    """Restore a soft-deleted cheque"""
    try:
        cheque_repo = ChequeRepository(db)
        restored_cheque = cheque_repo.restore(cheque_id)
        
        if not restored_cheque:
            raise NoDataFound(f"Soft-deleted Cheque with ID {cheque_id} not found")
        
        cheque_response_data = ChequeResponse.from_orm(restored_cheque).dict()
        
        refresh_database_session(db)
        
        return PaginatedChequeResponse(
            status_code=status.HTTP_200_OK,
            message="Cheque restored successfully",
            data={
                "data": cheque_response_data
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
            detail=f"Failed to restore Cheque: {str(e)}"
        )

@router.post("/restore-all", response_model=PaginatedChequeResponse)
async def restore_all_soft_deleted_cheques(db: Session = Depends(get_db)):
    """Restore all soft-deleted cheques"""
    try:
        cheque_repo = ChequeRepository(db)
        
        soft_deleted_cheques = cheque_repo.get_all_soft_deleted()
        if not soft_deleted_cheques:
            raise NoDataFound("No soft-deleted Cheques found to restore")
        
        restored_cheque_list = []
        restored_count = 0
        
        for cheque in soft_deleted_cheques:
            restored_cheque = cheque_repo.restore(cheque.id)
            if restored_cheque:
                restored_count += 1
                cheque_data = ChequeResponse.from_orm(restored_cheque).dict()
                restored_cheque_list.append(cheque_data)
        
        refresh_database_session(db)
        
        return PaginatedChequeResponse(
            status_code=status.HTTP_200_OK,
            message=f"Successfully restored {restored_count} Cheques",
            data={
                "total_restored": restored_count,
                "data": restored_cheque_list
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
            detail=f"Failed to restore all Cheques: {str(e)}"
        )

@router.get("/stats/summary")
async def get_cheque_statistics(db: Session = Depends(get_db)):
    """Get summary statistics for cheques"""
    try:
        logger.info("GET /cheques/stats/summary called")
        from sqlalchemy import func
        
        total_active = db.query(Cheque).filter(Cheque.deleted == False).count()
        total_deleted = db.query(Cheque).filter(Cheque.deleted == True).count()
        total_value = db.query(func.sum(Cheque.valeur_maximale)).filter(Cheque.deleted == False).scalar() or 0
        
        result = {
            "total_active": total_active,
            "total_deleted": total_deleted,
            "total_count": total_active + total_deleted,
            "total_value": float(total_value),
            "deletion_rate": f"{(total_deleted / (total_active + total_deleted) * 100):.1f}%" if (total_active + total_deleted) > 0 else "0%"
        }
        logger.info(f"Stats generated: {result}")
        return result
    except Exception as e:
        logger.error(f"Unexpected error in get_cheque_statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(e)}"
        )

# Debug endpoint to check what's being returned (can be removed in production)
@router.get("/debug/raw")
async def debug_raw_cheques(db: Session = Depends(get_db)):
    """Debug endpoint to see raw database objects"""
    try:
        cheques = db.query(Cheque).filter(Cheque.deleted == False).limit(1).all()
        if not cheques:
            return {"message": "No cheques found"}
        
        cheque = cheques[0]
        debug_info = {
            "type": str(type(cheque)),
            "attributes": [attr for attr in dir(cheque) if not attr.startswith('_')],
            "values": {}
        }
        
        # Try to get all attribute values
        for attr in debug_info["attributes"]:
            try:
                value = getattr(cheque, attr)
                debug_info["values"][attr] = {
                    "value": str(value),
                    "type": str(type(value))
                }
            except Exception as e:
                debug_info["values"][attr] = f"Error getting value: {str(e)}"
        
        return debug_info
    except Exception as e:
        return {"error": str(e)}