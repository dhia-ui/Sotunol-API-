from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, Date
from sqlalchemy.orm import relationship
from db.session import Base

class Cheque(Base):
    __tablename__ = "cheques"
    id = Column(Integer, primary_key=True, index=True)
    numero_de_cheque = Column(String, nullable=False, unique=True, index=True)
    valeur_maximale = Column(Float, nullable=False)
    terms = Column(String, nullable=True)
    nom_de_partenaire = Column(String, index=True, nullable=False)
    titulaire_du_compte = Column(String, nullable=False)
    date_de_debut = Column(Date, nullable=False)
    date_de_fin = Column(Date, nullable=False)
    signature = Column(String, nullable=True)
    qr_code = Column(String, nullable=True)
    nom_du_compte = Column(String, nullable=False)
    nom_de_banque = Column(String, nullable=False)
    adresse = Column(String, nullable=True)
    pos_id = Column(Integer, ForeignKey("pos.id"), nullable=False)
    deleted = Column(Boolean, default=False)
    image_path = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    pos = relationship("POS", back_populates="cheques")
    
    def __repr__(self):
        return f"<Cheque {self.numero_de_cheque}>"