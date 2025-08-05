from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from db.session import Base
from datetime import datetime

class POS(Base):  # Changed from Pos to POS
    __tablename__ = "pos"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    location = Column(String)
    identifier = Column(String, unique=True, nullable=False)
    is_active = Column(Boolean, default=True)
    deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    cheques = relationship("Cheque", back_populates="pos")
    kimbiales = relationship("Kimbiale", back_populates="pos")