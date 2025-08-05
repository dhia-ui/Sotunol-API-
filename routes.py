from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from db.session import get_db
from repository.cheque import (
    get_all as cheque_get_all, 
    get_all_soft_deleted as cheque_get_all_soft_deleted, 
    get_by_id as cheque_get_by_id, 
    create as cheque_create, 
    update as cheque_update, 
    soft_delete as cheque_soft_delete, 
    restore as cheque_restore,
    hard_delete as cheque_hard_delete
)
from repository.kimbiale import (
    get_all as kimbiale_get_all, 
    get_all_soft_deleted as kimbiale_get_all_soft_deleted, 
    get_by_id as kimbiale_get_by_id, 
    create as kimbiale_create, 
    update as kimbiale_update, 
    soft_delete as kimbiale_soft_delete, 
    restore as kimbiale_restore,
    hard_delete as kimbiale_hard_delete
)
from repository.pos import (
    get_all as pos_get_all, 
    get_all_soft_deleted as pos_get_all_soft_deleted, 
    get_by_id as pos_get_by_id, 
    create as pos_create, 
    update as pos_update, 
    soft_delete as pos_soft_delete, 
    restore as pos_restore,
    hard_delete as pos_hard_delete
)
from schemas.cheque import Cheque, ChequeCreate, ChequeUpdate
from schemas.kimbiale import Kimbiale, KimbialeCreate, KimbialeUpdate
from schemas.pos import Pos, PosCreate, PosUpdate

router = APIRouter()

# Remove duplicate get_db function - use the one from session import

# Cheque Endpoints
@router.get("/cheques/", response_model=List[Cheque], tags=["cheques"])
def read_cheques(db: Session = Depends(get_db)):
    """Get all active cheques"""
    return cheque_get_all(db)

@router.get("/cheques/deleted", response_model=List[Cheque], tags=["cheques"])
def read_deleted_cheques(db: Session = Depends(get_db)):
    """Get all soft-deleted cheques"""
    return cheque_get_all_soft_deleted(db)

@router.get("/cheques/{cheque_id}", response_model=Cheque, tags=["cheques"])
def read_one_cheque(cheque_id: int, db: Session = Depends(get_db)):
    """Get a specific cheque by ID"""
    cheque = cheque_get_by_id(db, cheque_id)
    if not cheque:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Cheque not found"
        )
    return cheque

@router.post("/cheques/", response_model=Cheque, status_code=status.HTTP_201_CREATED, tags=["cheques"])
def create_cheque(cheque: ChequeCreate, db: Session = Depends(get_db)):
    """Create a new cheque"""
    return cheque_create(db, cheque)

@router.put("/cheques/{cheque_id}", response_model=Cheque, tags=["cheques"])
def update_cheque(cheque_id: int, cheque: ChequeUpdate, db: Session = Depends(get_db)):
    """Update an existing cheque"""
    updated_cheque = cheque_update(db, cheque_id, cheque)
    if not updated_cheque:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Cheque not found"
        )
    return updated_cheque

@router.delete("/cheques/{cheque_id}", response_model=Cheque, tags=["cheques"])
def soft_delete_cheque(cheque_id: int, db: Session = Depends(get_db)):
    """Soft delete a cheque (mark as deleted but keep in database)"""
    deleted_cheque = cheque_soft_delete(db, cheque_id)
    if not deleted_cheque:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Cheque not found"
        )
    return deleted_cheque

@router.delete("/cheques/hard/{cheque_id}", response_model=dict, tags=["cheques"])
def hard_delete_cheque(cheque_id: int, db: Session = Depends(get_db)):
    """Permanently delete a cheque from database"""
    # Check if cheque exists first
    cheque = cheque_get_by_id(db, cheque_id)
    if not cheque:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Cheque not found"
        )
    
    # Perform hard delete
    cheque_hard_delete(db, cheque_id)
    return {"message": "Cheque permanently deleted", "id": cheque_id}

@router.post("/cheques/restore/{cheque_id}", response_model=Cheque, tags=["cheques"])
def restore_cheque(cheque_id: int, db: Session = Depends(get_db)):
    """Restore a soft-deleted cheque"""
    restored_cheque = cheque_restore(db, cheque_id)
    if not restored_cheque:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Cheque not found or already active"
        )
    return restored_cheque

# Kimbiale Endpoints
@router.get("/kimbiales/", response_model=List[Kimbiale], tags=["kimbiales"])
def read_kimbiales(db: Session = Depends(get_db)):
    """Get all active kimbiales"""
    return kimbiale_get_all(db)

@router.get("/kimbiales/deleted", response_model=List[Kimbiale], tags=["kimbiales"])
def read_deleted_kimbiales(db: Session = Depends(get_db)):
    """Get all soft-deleted kimbiales"""
    return kimbiale_get_all_soft_deleted(db)

@router.get("/kimbiales/{kimbiale_id}", response_model=Kimbiale, tags=["kimbiales"])
def read_one_kimbiale(kimbiale_id: int, db: Session = Depends(get_db)):
    """Get a specific kimbiale by ID"""
    kimbiale = kimbiale_get_by_id(db, kimbiale_id)
    if not kimbiale:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Kimbiale not found"
        )
    return kimbiale

@router.post("/kimbiales/", response_model=Kimbiale, status_code=status.HTTP_201_CREATED, tags=["kimbiales"])
def create_kimbiale(kimbiale: KimbialeCreate, db: Session = Depends(get_db)):
    """Create a new kimbiale"""
    return kimbiale_create(db, kimbiale)

@router.put("/kimbiales/{kimbiale_id}", response_model=Kimbiale, tags=["kimbiales"])
def update_kimbiale(kimbiale_id: int, kimbiale: KimbialeUpdate, db: Session = Depends(get_db)):
    """Update an existing kimbiale"""
    updated_kimbiale = kimbiale_update(db, kimbiale_id, kimbiale)
    if not updated_kimbiale:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Kimbiale not found"
        )
    return updated_kimbiale

@router.delete("/kimbiales/{kimbiale_id}", response_model=Kimbiale, tags=["kimbiales"])
def soft_delete_kimbiale(kimbiale_id: int, db: Session = Depends(get_db)):
    """Soft delete a kimbiale (mark as deleted but keep in database)"""
    deleted_kimbiale = kimbiale_soft_delete(db, kimbiale_id)
    if not deleted_kimbiale:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Kimbiale not found"
        )
    return deleted_kimbiale

@router.delete("/kimbiales/hard/{kimbiale_id}", response_model=dict, tags=["kimbiales"])
def hard_delete_kimbiale(kimbiale_id: int, db: Session = Depends(get_db)):
    """Permanently delete a kimbiale from database"""
    # Check if kimbiale exists first
    kimbiale = kimbiale_get_by_id(db, kimbiale_id)
    if not kimbiale:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Kimbiale not found"
        )
    
    # Perform hard delete
    kimbiale_hard_delete(db, kimbiale_id)
    return {"message": "Kimbiale permanently deleted", "id": kimbiale_id}

@router.post("/kimbiales/restore/{kimbiale_id}", response_model=Kimbiale, tags=["kimbiales"])
def restore_kimbiale(kimbiale_id: int, db: Session = Depends(get_db)):
    """Restore a soft-deleted kimbiale"""
    restored_kimbiale = kimbiale_restore(db, kimbiale_id)
    if not restored_kimbiale:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Kimbiale not found or already active"
        )
    return restored_kimbiale

# Pos Endpoints
@router.get("/pos/", response_model=List[Pos], tags=["pos"])
def read_pos(db: Session = Depends(get_db)):
    """Get all active pos"""
    return pos_get_all(db)

@router.get("/pos/deleted", response_model=List[Pos], tags=["pos"])
def read_deleted_pos(db: Session = Depends(get_db)):
    """Get all soft-deleted pos"""
    return pos_get_all_soft_deleted(db)

@router.get("/pos/{pos_id}", response_model=Pos, tags=["pos"])
def read_one_pos(pos_id: int, db: Session = Depends(get_db)):
    """Get a specific pos by ID"""
    pos = pos_get_by_id(db, pos_id)
    if not pos:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Pos not found"
        )
    return pos

@router.post("/pos/", response_model=Pos, status_code=status.HTTP_201_CREATED, tags=["pos"])
def create_pos(pos: PosCreate, db: Session = Depends(get_db)):
    """Create a new pos"""
    return pos_create(db, pos)

@router.put("/pos/{pos_id}", response_model=Pos, tags=["pos"])
def update_pos(pos_id: int, pos: PosUpdate, db: Session = Depends(get_db)):
    """Update an existing pos"""
    updated_pos = pos_update(db, pos_id, pos)
    if not updated_pos:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Pos not found"
        )
    return updated_pos

@router.delete("/pos/{pos_id}", response_model=Pos, tags=["pos"])
def soft_delete_pos(pos_id: int, db: Session = Depends(get_db)):
    """Soft delete a pos (mark as deleted but keep in database)"""
    deleted_pos = pos_soft_delete(db, pos_id)
    if not deleted_pos:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Pos not found"
        )
    return deleted_pos

@router.delete("/pos/hard/{pos_id}", response_model=dict, tags=["pos"])
def hard_delete_pos(pos_id: int, db: Session = Depends(get_db)):
    """Permanently delete a pos from database"""
    # Check if pos exists first
    pos = pos_get_by_id(db, pos_id)
    if not pos:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Pos not found"
        )
    
    # Perform hard delete
    pos_hard_delete(db, pos_id)
    return {"message": "Pos permanently deleted", "id": pos_id}

@router.post("/pos/restore/{pos_id}", response_model=Pos, tags=["pos"])
def restore_pos(pos_id: int, db: Session = Depends(get_db)):
    """Restore a soft-deleted pos"""
    restored_pos = pos_restore(db, pos_id)
    if not restored_pos:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Pos not found or already active"
        )
    return restored_pos