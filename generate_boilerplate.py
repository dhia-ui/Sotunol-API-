import os
import subprocess
import sys
from pathlib import Path

project_structure = {
    "models": {
        "__init__.py": "",
        "cheque.py": "",
        "kimbiale.py": "",
        "pos.py": ""
    },
    "repository": {
        "__init__.py": "",
        "cheque.py": "",
        "kimbiale.py": "",
        "pos.py": ""
    },
    "endpoints": {
        "__init__.py": "",
        "cheque.py": "",
        "kimbiale.py": "",
        "pos.py": ""
    },
    "database.py": "",
    "main.py": "",
    "requirements.txt": ""
}

base_code = {
    "database.py": '''from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "postgresql://user:password@localhost:5432/yourdb"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
''',

    "main.py": '''from fastapi import FastAPI
from database import Base, engine
from models import cheque, kimbiale, pos

Base.metadata.create_all(bind=engine)

app = FastAPI()

from endpoints import cheque as cheque_routes
from endpoints import kimbiale as kimbiale_routes
from endpoints import pos as pos_routes

app.include_router(cheque_routes.router)
app.include_router(kimbiale_routes.router)
app.include_router(pos_routes.router)
''',

    "models/cheque.py": '''from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from database import Base

class Cheque(Base):
    __tablename__ = "cheques"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    deleted = Column(Boolean, default=False)
    pos_id = Column(Integer, ForeignKey("pos.id"))
    pos = relationship("POS", back_populates="cheques")
''',

    "models/kimbiale.py": '''from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from database import Base

class Kimbiale(Base):
    __tablename__ = "kimbiales"
    id = Column(Integer, primary_key=True, index=True)
    value = Column(String)
    deleted = Column(Boolean, default=False)
    pos_id = Column(Integer, ForeignKey("pos.id"))
    pos = relationship("POS", back_populates="kimbiales")
''',

    "models/pos.py": '''from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from database import Base

class POS(Base):
    __tablename__ = "pos"
    id = Column(Integer, primary_key=True, index=True)
    location = Column(String)

    cheques = relationship("Cheque", back_populates="pos")
    kimbiales = relationship("Kimbiale", back_populates="pos")
''',

    "repository/__init__.py": "",
    "models/__init__.py": '''from .cheque import Cheque
from .kimbiale import Kimbiale
from .pos import POS
''',
    "repository/cheque.py": "",
    "repository/kimbiale.py": "",
    "repository/pos.py": "",
    "endpoints/__init__.py": "",
    "endpoints/cheque.py": "",
    "endpoints/kimbiale.py": "",
    "endpoints/pos.py": "",

    "requirements.txt": '''fastapi
sqlalchemy
psycopg2-binary
uvicorn'''
}


def create_structure(structure, base_path="."):
    for name, content in structure.items():
        path = os.path.join(base_path, name)
        if isinstance(content, dict):
            os.makedirs(path, exist_ok=True)
            create_structure(content, path)
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                code = base_code.get(name, base_code.get(os.path.basename(path), ""))
                f.write(code)


def setup_venv(venv_dir="venv"):
    print("🔧 Creating virtual environment...")
    subprocess.run([sys.executable, "-m", "venv", venv_dir])

    print("📦 Installing dependencies into the virtual environment...")
    pip_path = Path(venv_dir) / "bin" / "pip" if os.name != "nt" else Path(venv_dir) / "Scripts" / "pip.exe"
    subprocess.run([str(pip_path), "install", "-r", "requirements.txt"])


if __name__ == "__main__":
    create_structure(project_structure)
    setup_venv()

    print("\n✅ Boilerplate generated successfully!")
    print("📁 To activate your environment:")
    if os.name == "nt":
        print("    venv\\Scripts\\activate")
    else:
        print("    source venv/bin/activate")
    print("🚀 Then run the app with:")
    print("    uvicorn main:app --reload")
