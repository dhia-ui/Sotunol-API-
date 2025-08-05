from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

class POSBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    location: Optional[str] = None
    identifier: str = Field(..., min_length=1, max_length=50)
    is_active: bool = True

class POSCreate(POSBase):
    pass

class POSUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    location: Optional[str] = None
    identifier: Optional[str] = Field(None, min_length=1, max_length=50)
    is_active: Optional[bool] = None

class POS(POSBase):
    id: int
    deleted: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True  # Updated for Pydantic v2

class PaginatedPOSResponse(BaseModel):
    status_code: int
    message: str
    data: Dict[str, Any]
