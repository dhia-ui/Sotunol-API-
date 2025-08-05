from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException, status
from models.pos import POS
from schemas.pos import POSCreate, POSUpdate
from typing import List, Optional

class POSRepository:
    @staticmethod
    def get_all(db: Session, skip: int = 0, limit: int = 100) -> List[POS]:
        try:
            return db.query(POS).filter(POS.deleted == False).offset(skip).limit(limit).all()
        except SQLAlchemyError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error: {str(e)}"
            )

    @staticmethod
    def get_by_id(db: Session, pos_id: int) -> Optional[POS]:
        pos = db.query(POS).filter(POS.id == pos_id).first()
        if not pos:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"POS with ID {pos_id} not found"
            )
        return pos

    @staticmethod
    def create(db: Session, pos: POSCreate) -> POS:
        try:
            db_pos = POS(**pos.model_dump())
            db.add(db_pos)
            db.commit()
            db.refresh(db_pos)
            return db_pos
        except SQLAlchemyError as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create POS: {str(e)}"
            )

    @staticmethod
    def update(db: Session, pos_id: int, pos: POSUpdate) -> POS:
        db_pos = POSRepository.get_by_id(db, pos_id)
        try:
            for key, value in pos.model_dump(exclude_unset=True).items():
                setattr(db_pos, key, value)
            db.commit()
            db.refresh(db_pos)
            return db_pos
        except SQLAlchemyError as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to update POS: {str(e)}"
            )

    @staticmethod
    def soft_delete(db: Session, pos_id: int) -> POS:
        db_pos = POSRepository.get_by_id(db, pos_id)
        if db_pos.deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="POS already deleted"
            )
        try:
            db_pos.deleted = True
            db.commit()
            db.refresh(db_pos)
            return db_pos
        except SQLAlchemyError as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete POS: {str(e)}"
            )

    @staticmethod
    def restore(db: Session, pos_id: int) -> POS:
        db_pos = POSRepository.get_by_id(db, pos_id)
        if not db_pos.deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="POS is not deleted"
            )
        try:
            db_pos.deleted = False
            db.commit()
            db.refresh(db_pos)
            return db_pos
        except SQLAlchemyError as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to restore POS: {str(e)}"
            )