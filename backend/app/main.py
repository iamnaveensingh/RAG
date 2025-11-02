from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.config import get_settings
from app.routes import chat, history
from app.services.document_processor import DocumentProcessor
from app.services.qdrant_client import QdrantService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events for the application"""
    # Startup
    logger.info("Starting RAG Chatbot Backend...")
    settings = get_settings()

    # Initialize Qdrant
    try:
        qdrant_service = QdrantService()
        await qdrant_service.initialize()
        app.state.qdrant_service = qdrant_service
        logger.info("Qdrant initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Qdrant: {e}")
        raise

    # Initialize MongoDB
    try:
        from motor.motor_asyncio import AsyncIOMotorClient
        mongo_client = AsyncIOMotorClient(
            f"mongodb://{settings.mongo_username}:{settings.mongo_password}@"
            f"{settings.mongo_host}:{settings.mongo_port}"
        )
        app.state.mongo_db = mongo_client[settings.mongo_database]
        logger.info("MongoDB initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize MongoDB: {e}")
        raise

    # Initialize and start document processor
    try:
        doc_processor = DocumentProcessor(qdrant_service)
        app.state.doc_processor = doc_processor
        await doc_processor.start()
        logger.info(f"Document processor started, monitoring: {settings.documents_path}")
    except Exception as e:
        logger.error(f"Failed to start document processor: {e}")
        raise

    logger.info("Backend startup complete!")

    yield

    # Shutdown
    logger.info("Shutting down...")
    if hasattr(app.state, 'doc_processor'):
        await app.state.doc_processor.stop()
    if hasattr(app.state, 'mongo_db'):
        app.state.mongo_db.client.close()
        logger.info("MongoDB connection closed")
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="RAG Chatbot API",
    description="Backend API for RAG-based chatbot with document processing",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(history.router, prefix="/api/history", tags=["History"])


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "rag-chatbot-backend"}


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "RAG Chatbot API",
        "docs": "/docs",
        "health": "/health"
    }
