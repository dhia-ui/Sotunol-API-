from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import Dict, Any, List, Optional
import json
import logging
from datetime import datetime
from decimal import Decimal

from db.session import get_db
from models.pos import POS
from exceptions.handlers import NoDataFound, UniqueViolation

# Custom JSON Encoder for datetime and Decimal
class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

# Pydantic Models
from pydantic import BaseModel, Field, validator

class POSCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    location: Optional[str] = Field(None, max_length=255)
    identifier: str = Field(..., min_length=1, max_length=100)
    is_active: Optional[bool] = Field(default=True)

    class Config:
        from_attributes = True
        orm_mode = True

class POSUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    location: Optional[str] = Field(None, max_length=255)
    identifier: Optional[str] = Field(None, min_length=1, max_length=100)
    is_active: Optional[bool] = None

    class Config:
        from_attributes = True
        orm_mode = True

class POSResponse(BaseModel):
    id: int
    name: str
    location: Optional[str] = None
    identifier: str
    is_active: bool
    deleted: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_orm(cls, obj):
        return cls(
            id=obj.id,
            name=obj.name,
            location=obj.location,
            identifier=obj.identifier,
            is_active=bool(obj.is_active),
            deleted=bool(obj.deleted),
            created_at=obj.created_at.isoformat() if obj.created_at else None,
            updated_at=obj.updated_at.isoformat() if obj.updated_at else None
        )

    class Config:
        from_attributes = True
        orm_mode = True

class PaginatedPOSResponse(BaseModel):
    status_code: int
    message: str
    data: Dict[str, Any]

    class Config:
        from_attributes = True
        orm_mode = True

class BulkOperationRequest(BaseModel):
    pos_ids: List[int] = Field(..., min_items=1, max_items=100)

    @validator('pos_ids')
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
class POSRepository:
    def __init__(self):
        pass

    def create(self, db: Session, pos_data: dict):
        try:
            db_pos = POS(**pos_data, deleted=False)
            db.add(db_pos)
            db.flush()
            return db_pos
        except Exception as e:
            logger.error(f"Error creating POS: {str(e)}")
            raise

    def read_by_id(self, db: Session, pos_id: int):
        return db.query(POS).filter(
            POS.id == pos_id,
            POS.deleted == False
        ).first()

    def read_including_deleted(self, db: Session, identifier: str):
        return db.query(POS).filter(
            POS.identifier == identifier
        ).first()

    def read_including_deleted_by_id(self, db: Session, pos_id: int):
        return db.query(POS).filter(POS.id == pos_id).first()

    def read_paginated(self, db: Session, skip: int = 0, limit: int = 100):
        return db.query(POS).filter(
            POS.deleted == False
        ).offset(skip).limit(limit).all()

    def get_all_soft_deleted(self, db: Session):
        return db.query(POS).filter(POS.deleted == True).all()

    def get_all_soft_deleted_paginated(self, db: Session, skip: int = 0, limit: int = 100):
        return db.query(POS).filter(
            POS.deleted == True
        ).offset(skip).limit(limit).all()

    def count_total_pos(self, db: Session):
        return db.query(POS).filter(POS.deleted == False).count()

    def count_soft_deleted_pos(self, db: Session):
        return db.query(POS).filter(POS.deleted == True).count()

    def update_by_id(self, db: Session, pos_id: int, update_data: dict):
        try:
            db_pos = self.read_by_id(db, pos_id)
            if not db_pos:
                return None

            for field, value in update_data.items():
                setattr(db_pos, field, value)
            
            db.flush()
            return db_pos
        except Exception as e:
            logger.error(f"Error updating POS {pos_id}: {str(e)}")
            raise

    def delete_by_id(self, db: Session, pos_id: int):
        try:
            db_pos = self.read_by_id(db, pos_id)
            if not db_pos:
                return None
            
            db_pos.deleted = True
            db.flush()
            return db_pos
        except Exception as e:
            logger.error(f"Error soft deleting POS {pos_id}: {str(e)}")
            raise

    def hard_delete(self, db: Session, pos_id: int):
        try:
            db_pos = self.read_including_deleted_by_id(db, pos_id)
            if not db_pos:
                return None
            
            db.delete(db_pos)
            db.flush()
            return pos_id
        except Exception as e:
            logger.error(f"Error hard deleting POS {pos_id}: {str(e)}")
            raise

    def restore(self, db: Session, pos_id: int):
        try:
            db_pos = db.query(POS).filter(
                POS.id == pos_id,
                POS.deleted == True
            ).first()
            
            if not db_pos:
                return None
            
            db_pos.deleted = False
            db.flush()
            return db_pos
        except Exception as e:
            logger.error(f"Error restoring POS {pos_id}: {str(e)}")
            raise

# Router setup
router = APIRouter(prefix="/api/v1/pos", tags=["POS Management"])

# API Endpoints
@router.post("/", response_model=PaginatedPOSResponse, status_code=status.HTTP_201_CREATED)
async def create_pos(pos_data: POSCreate, db: Session = Depends(get_db)):
    try:
        pos_repo = POSRepository()
        
        existing_pos = pos_repo.read_including_deleted(db, pos_data.identifier)
        if existing_pos:
            raise UniqueViolation("POS with this identifier already exists")
        
        new_pos = pos_repo.create(db, get_model_dict(pos_data))
        db.commit()
        db.refresh(new_pos)
        
        return PaginatedPOSResponse(
            status_code=status.HTTP_201_CREATED,
            message="POS created successfully",
            data={
                "data": POSResponse.from_orm(new_pos).dict()
            }
        )
        
    except UniqueViolation as e:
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
            detail=f"Failed to create POS: {str(e)}"
        )

@router.get("/", response_model=PaginatedPOSResponse)
async def get_all_pos(
    page: int = Query(1, ge=1, description="Page number, starting from 1"),
    limit: int = Query(5, ge=1, le=1000, description="Number of POS devices per page"),
    db: Session = Depends(get_db)
):
    try:
        pos_repo = POSRepository()
        
        total_items = pos_repo.count_total_pos(db)
        if total_items == 0:
            raise NoDataFound("No active POS devices found")
        
        total_pages = (total_items + limit - 1) // limit
        
        skip = (page - 1) * limit
        all_pos = pos_repo.read_paginated(db, skip=skip, limit=limit)
        
        pos_data = [POSResponse.from_orm(pos).dict() for pos in all_pos]
        
        return PaginatedPOSResponse(
            status_code=status.HTTP_200_OK,
            message="POS devices retrieved successfully",
            data={
                "current_page": page,
                "total_pages": total_pages,
                "total_items": total_items,
                "data": [
                    {
                        "status_code": status.HTTP_200_OK,
                        "message": "POS retrieved successfully",
                        "data": pos
                    } for pos in pos_data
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
            detail=f"Failed to retrieve POS devices: {str(e)}"
        )

@router.get("/soft-deleted", response_model=PaginatedPOSResponse)
async def get_all_soft_deleted_pos(
    page: int = Query(1, ge=1, description="Page number, starting from 1"),
    limit: int = Query(5, ge=1, le=1000, description="Number of POS devices per page"),
    db: Session = Depends(get_db)
):
    try:
        pos_repo = POSRepository()
        total_items = pos_repo.count_soft_deleted_pos(db)
        if total_items == 0:
            raise NoDataFound("No soft-deleted POS devices found")
        
        total_pages = (total_items + limit - 1) // limit
        
        skip = (page - 1) * limit
        pos_list = pos_repo.get_all_soft_deleted_paginated(db, skip=skip, limit=limit)
        
        return PaginatedPOSResponse(
            status_code=status.HTTP_200_OK,
            message="Soft-deleted POS devices retrieved successfully",
            data={
                "current_page": page,
                "total_pages": total_pages,
                "total_items": total_items,
                "data": [
                    {
                        "status_code": status.HTTP_200_OK,
                        "message": "POS retrieved successfully",
                        "data": POSResponse.from_orm(pos).dict()
                    } for pos in pos_list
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
            detail=f"Failed to retrieve soft-deleted POS devices: {str(e)}"
        )

@router.get("/{pos_id}", response_model=PaginatedPOSResponse)
async def get_pos_by_id(
    pos_id: int = Path(..., gt=0, description="ID of the POS to retrieve"),
    db: Session = Depends(get_db)
):
    try:
        pos_repo = POSRepository()
        pos = pos_repo.read_by_id(db, pos_id)
        
        if not pos:
            raise NoDataFound(f"POS with ID {pos_id} not found")
        
        pos_data = POSResponse.from_orm(pos).dict()
        
        return PaginatedPOSResponse(
            status_code=status.HTTP_200_OK,
            message="POS retrieved successfully",
            data={
                "data": {
                    "status_code": status.HTTP_200_OK,
                    "message": "POS retrieved successfully",
                    "data": pos_data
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
            detail=f"Failed to retrieve POS: {str(e)}"
        )

@router.put("/{pos_id}", response_model=PaginatedPOSResponse)
async def update_pos(
    pos_id: int = Path(..., gt=0, description="ID of the POS to update"),
    pos_data: POSUpdate = ...,
    db: Session = Depends(get_db)
):
    try:
        pos_repo = POSRepository()
        
        existing_pos = pos_repo.read_by_id(db, pos_id)
        if not existing_pos:
            raise NoDataFound(f"POS with ID {pos_id} not found")
        
        update_data = get_model_dict(pos_data, exclude_unset=True)
        if 'identifier' in update_data:
            existing_pos_with_id = pos_repo.read_including_deleted(db, update_data['identifier'])
            if existing_pos_with_id and existing_pos_with_id.id != pos_id:
                raise UniqueViolation("POS with this identifier already exists")
        
        updated_pos = pos_repo.update_by_id(db, pos_id, update_data)
        
        if not updated_pos:
            raise NoDataFound(f"POS with ID {pos_id} not found or could not be updated")
        
        refresh_database_session(db)
        
        return PaginatedPOSResponse(
            status_code=status.HTTP_200_OK,
            message="POS updated successfully",
            data={
                "data": POSResponse.from_orm(updated_pos).dict()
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
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update POS: {str(e)}"
        )

@router.delete("/{pos_id}", response_model=PaginatedPOSResponse)
async def soft_delete_pos(
    pos_id: int = Path(..., gt=0, description="ID of the POS to soft delete"),
    db: Session = Depends(get_db)
):
    try:
        pos_repo = POSRepository()
        
        existing_pos = pos_repo.read_by_id(db, pos_id)
        if not existing_pos:
            raise NoDataFound(f"POS with ID {pos_id} not found")
        
        deleted_pos = pos_repo.delete_by_id(db, pos_id)
        
        if not deleted_pos:
            raise NoDataFound(f"POS with ID {pos_id} not found or could not be deleted")
        
        pos_response_data = POSResponse.from_orm(deleted_pos).dict()
        
        refresh_database_session(db)
        
        return PaginatedPOSResponse(
            status_code=status.HTTP_200_OK,
            message=f"POS {pos_id} has been soft deleted successfully",
            data={
                "data": pos_response_data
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
            detail=f"Failed to soft delete POS: {str(e)}"
        )

@router.delete("/{pos_id}/hard-delete", response_model=PaginatedPOSResponse)
async def hard_delete_pos(
    pos_id: int = Path(..., gt=0, description="ID of the POS to permanently delete"),
    db: Session = Depends(get_db)
):
    try:
        pos_repo = POSRepository()
        pos = pos_repo.read_including_deleted_by_id(db, pos_id)
        if not pos:
            raise NoDataFound(f"POS with ID {pos_id} not found")
        if not pos.deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="POS must be soft-deleted before permanent deletion"
            )
        
        pos_response_data = POSResponse.from_orm(pos).dict()
        
        deleted_id = pos_repo.hard_delete(db, pos_id)
        if not deleted_id:
            raise NoDataFound(f"POS with ID {pos_id} not found")
        
        refresh_database_session(db)
        
        return PaginatedPOSResponse(
            status_code=status.HTTP_200_OK,
            message=f"POS {pos_id} has been permanently deleted",
            data={
                "data": pos_response_data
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
            detail=f"Failed to hard delete POS: {str(e)}"
        )

@router.post("/{pos_id}/restore", response_model=PaginatedPOSResponse)
async def restore_pos(
    pos_id: int = Path(..., gt=0, description="ID of the POS to restore"),
    db: Session = Depends(get_db)
):
    try:
        pos_repo = POSRepository()
        restored_pos = pos_repo.restore(db, pos_id)
        
        if not restored_pos:
            raise NoDataFound(f"Soft-deleted POS with ID {pos_id} not found")
        
        pos_response_data = POSResponse.from_orm(restored_pos).dict()
        
        refresh_database_session(db)
        
        return PaginatedPOSResponse(
            status_code=status.HTTP_200_OK,
            message="POS restored successfully",
            data={
                "data": pos_response_data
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
            detail=f"Failed to restore POS: {str(e)}"
        )

@router.post("/restore-all", response_model=PaginatedPOSResponse)
async def restore_all_soft_deleted_pos(db: Session = Depends(get_db)):
    try:
        pos_repo = POSRepository()
        
        soft_deleted_pos = pos_repo.get_all_soft_deleted(db)
        if not soft_deleted_pos:
            raise NoDataFound("No soft-deleted POS devices found to restore")
        
        restored_pos_list = []
        restored_count = 0
        
        for pos in soft_deleted_pos:
            restored_pos = pos_repo.restore(db, pos.id)
            if restored_pos:
                restored_count += 1
                pos_data = POSResponse.from_orm(restored_pos).dict()
                restored_pos_list.append(pos_data)
        
        refresh_database_session(db)
        
        return PaginatedPOSResponse(
            status_code=status.HTTP_200_OK,
            message=f"Successfully restored {restored_count} POS devices",
            data={
                "total_restored": restored_count,
                "data": restored_pos_list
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
            detail=f"Failed to restore all POS devices: {str(e)}"
        )
@router.get("/stats/summary")
async def get_pos_statistics(db: Session = Depends(get_db)):
    try:
        logger.info("GET /pos/stats/summary called")
        from sqlalchemy import func
        
        total_active = db.query(POS).filter(POS.deleted == False).count()
        total_deleted = db.query(POS).filter(POS.deleted == True).count()
        total_active_devices = db.query(POS).filter(POS.deleted == False, POS.is_active == True).count()
        
        result = {
            "total_active": total_active,
            "total_deleted": total_deleted,
            "total_count": total_active + total_deleted,
            "active_devices": total_active_devices,
            "deletion_rate": f"{(total_deleted / (total_active + total_deleted) * 100):.1f}%" if (total_active + total_deleted) > 0 else "0%"
        }
        logger.info(f"Stats generated: {result}")
        return result
    except Exception as e:
        logger.error(f"Unexpected error in get_pos_statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(e)}"
        )

@router.get("/debug/raw")
async def debug_raw_pos(db: Session = Depends(get_db)):
    try:
        pos_devices = db.query(POS).filter(POS.deleted == False).limit(1).all()
        if not pos_devices:
            return {"message": "No POS devices found"}
        
        pos = pos_devices[0]
        debug_info = {
            "type": str(type(pos)),
            "attributes": [attr for attr in dir(pos) if not attr.startswith('_')],
            "values": {}
        }
        
        for attr in debug_info["attributes"]:
            try:
                value = getattr(pos, attr)
                debug_info["values"][attr] = {
                    "value": str(value),
                    "type": str(type(value))
                }
            except Exception as e:
                debug_info["values"][attr] = f"Error getting value: {str(e)}"
        
        return debug_info
    except Exception as e:
        return {"error": str(e)}