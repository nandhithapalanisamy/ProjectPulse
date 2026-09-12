import logging
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import settings

logger = logging.getLogger(__name__)

class DatabaseManager:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    is_mock: bool = False

db_manager = DatabaseManager()

async def connect_to_mongo():
    logger.info(f"Connecting to MongoDB at {settings.MONGODB_URL}...")
    try:
        # First attempt real MongoDB connection with a short serverSelectionTimeoutMS
        client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=2000
        )
        # Verify connection
        await client.admin.command('ping')
        db_manager.client = client
        db_manager.db = client[settings.DATABASE_NAME]
        db_manager.is_mock = False
        logger.info(f"Successfully connected to MongoDB database '{settings.DATABASE_NAME}'!")
    except Exception as e:
        logger.warning(f"Could not connect to live MongoDB instance: {e}")
        if settings.USE_MOCK_DB_IF_UNAVAILABLE:
            try:
                from mongomock_motor import AsyncMongoMockClient
                mock_client = AsyncMongoMockClient()
                db_manager.client = mock_client
                db_manager.db = mock_client[settings.DATABASE_NAME]
                db_manager.is_mock = True
                logger.info(f"Initialized high-fidelity in-memory MongoDB mock database '{settings.DATABASE_NAME}'!")
            except Exception as mock_err:
                logger.error(f"Failed to initialize mock database: {mock_err}")
                raise e
        else:
            raise e

async def close_mongo_connection():
    if db_manager.client is not None:
        db_manager.client.close()
        logger.info("MongoDB connection closed.")

def get_database() -> AsyncIOMotorDatabase:
    if db_manager.db is None:
        raise RuntimeError("Database not initialized. Call connect_to_mongo() first.")
    return db_manager.db

def get_collection(name: str):
    return get_database()[name]
