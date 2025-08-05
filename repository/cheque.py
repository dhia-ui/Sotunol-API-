from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from fastapi import HTTPException, status
from models.cheque import Cheque
from schemas.cheque import ChequeCreate, ChequeUpdate

class ChequeRepository:
    @staticmethod
    def get_all(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        active_only: bool = True
    ) -> List[Cheque]:
        """Get all cheques with optional filtering"""
        try:
            query = db.query(Cheque)
            
            if active_only:
                query = query.filter(Cheque.deleted == False)
                
            if search:
                query = query.filter(
                    or_(
                        Cheque.numero_cheque.ilike(f"%{search}%"),
                        Cheque.nom_partenaire.ilike(f"%{search}%")
                    )
                )
                
            return query.offset(skip).limit(limit).all()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error: {str(e)}"
            )

    @staticmethod
    def get_by_id(db: Session, cheque_id: int) -> Optional[Cheque]:
        """Get a specific cheque by ID"""
        try:
            cheque = db.query(Cheque).filter(Cheque.id == cheque_id).first()
            if not cheque:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Cheque with ID {cheque_id} not found"
                )
            return cheque
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error: {str(e)}"
            )

    @staticmethod
    def create(db: Session, cheque: ChequeCreate) -> Cheque:
        """Create a new cheque"""
        db_cheque = Cheque(**cheque.model_dump())
        try:
            db.add(db_cheque)
            db.commit()
            db.refresh(db_cheque)
            return db_cheque
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create cheque: {str(e)}"
            )

    @staticmethod
    def update(db: Session, cheque_id: int, cheque: ChequeUpdate) -> Cheque:
        """Update an existing cheque"""
        db_cheque = ChequeRepository.get_by_id(db, cheque_id)  # Raises 404 if not found
        try:
            update_data = cheque.model_dump(exclude_unset=True)
            for key, value in update_data.items():
                setattr(db_cheque, key, value)
            db.commit()
            db.refresh(db_cheque)
            return db_cheque
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to update cheque: {str(e)}"
            )

    @staticmethod
    def soft_delete(db: Session, cheque_id: int) -> Cheque:
        """Soft delete a cheque"""
        db_cheque = ChequeRepository.get_by_id(db, cheque_id)  # Raises 404 if not found
        try:
            db_cheque.deleted = True
            db.commit()
            db.refresh(db_cheque)
            return db_cheque
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete cheque: {str(e)}"
            )

    @staticmethod
    def restore(db: Session, cheque_id: int) -> Cheque:
        """Restore a soft-deleted cheque"""
        db_cheque = ChequeRepository.get_by_id(db, cheque_id)  # Raises 404 if not found
        try:
            db_cheque.deleted = False
            db.commit()
            db.refresh(db_cheque)
            return db_cheque
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to restore cheque: {str(e)}"
            )