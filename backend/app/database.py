"""
Database Connection and Management
MongoDB with Motor (async driver) + ChromaDB for vector storage
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional
import logging
import chromadb

from app.config import settings

logger = logging.getLogger(__name__)


class Database:
    """MongoDB database manager"""
    
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    
    @classmethod
    async def connect_db(cls):
        """Connect to MongoDB"""
        try:
            logger.info(f"Connecting to MongoDB at {settings.MONGODB_URL}")
            cls.client = AsyncIOMotorClient(
                settings.MONGODB_URL,
                minPoolSize=settings.MONGODB_MIN_POOL_SIZE,
                maxPoolSize=settings.MONGODB_MAX_POOL_SIZE,
                serverSelectionTimeoutMS=5000  # 5 seconds timeout
            )
            cls.db = cls.client[settings.MONGODB_DB_NAME]
            
            # Test connection
            await cls.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB")
            
        except Exception as e:
            logger.warning(f"Failed to connect to MongoDB: {e}")
            logger.warning("Application will start without database connection")
            logger.warning("Start MongoDB to enable database features")
            cls.client = None
            cls.db = None
    
    @classmethod
    async def close_db(cls):
        """Close MongoDB connection"""
        if cls.client:
            cls.client.close()
            logger.info("MongoDB connection closed")
    
    @classmethod
    def get_db(cls) -> Optional[AsyncIOMotorDatabase]:
        """Get database instance"""
        if cls.db is None:
            logger.warning("Database not connected. Some features may not work.")
        return cls.db


class VectorDatabase:
    """ChromaDB vector database manager"""
    
    client: Optional[chromadb.Client] = None
    
    @classmethod
    async def connect_chroma(cls):
        """Connect to ChromaDB"""
        try:
            logger.info(f"Connecting to ChromaDB (Persistent mode)")
            
            # Create ChromaDB client in persistent mode (local storage)
            cls.client = chromadb.PersistentClient(
                path="./chromadb_data"
            )
            
            # Test connection
            cls.client.heartbeat()
            logger.info("Successfully connected to ChromaDB (Persistent mode)")
            
        except Exception as e:
            logger.warning(f"Failed to connect to ChromaDB: {e}")
            logger.warning("Application will start without ChromaDB connection")
            logger.warning("Start ChromaDB to enable vector search features")
            cls.client = None
    
    @classmethod
    async def close_chroma(cls):
        """Close ChromaDB connection"""
        if cls.client:
            logger.info("ChromaDB connection closed")
            cls.client = None
    
    @classmethod
    def get_client(cls) -> Optional[chromadb.Client]:
        """Get ChromaDB client instance"""
        if cls.client is None:
            logger.warning("ChromaDB not connected. Vector search features unavailable.")
        return cls.client


# Dependency for FastAPI
async def get_database() -> Optional[AsyncIOMotorDatabase]:
    """FastAPI dependency for database access"""
    db = Database.get_db()
    if db is None:
        logger.warning("Database not available for this request")
    return db


def get_vector_db() -> Optional[chromadb.Client]:
    """FastAPI dependency for ChromaDB access"""
    client = VectorDatabase.get_client()
    if client is None:
        logger.warning("ChromaDB not available for this request")
    return client
