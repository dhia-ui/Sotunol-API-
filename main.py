from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
import logging
from db.session import engine, Base
from models import Cheque, Kimbiale, POS 
from endpoints.cheque import router as cheque_router
from endpoints.kimbiale import router as kimbiale_router
from endpoints.pos import router as pos_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Sotunol API",
    description="API for managing Cheques, Kimbiales and POS",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(cheque_router)
app.include_router(kimbiale_router)
app.include_router(pos_router)

@app.get("/")
async def root():
    return {"message": "Welcome to the Sotunol API", "status": "running"}

@app.on_event("startup")
async def on_startup():
    """Initialize database tables on startup"""
    try:
        logger.info("Creating database tables...")
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except SQLAlchemyError as e:
        logger.error(f"Failed to create database tables: {e}")
        raise HTTPException(
            status_code=500,
            detail="Database initialization failed"
        )

@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    try:
        logger.info("Closing database connections...")
        await engine.dispose()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")
