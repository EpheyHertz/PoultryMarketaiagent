"""
Database connection management for PostgreSQL
"""
import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool

from models import Base

logger = logging.getLogger(__name__)

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "")

# Convert postgres:// to postgresql:// if needed for SQLAlchemy 1.4+
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Clean URL for asyncpg (remove sslmode and other incompatible parameters)
def clean_url_for_asyncpg(url: str) -> str:
    """Clean database URL for asyncpg compatibility"""
    if "?" in url:
        base_url, params = url.split("?", 1)
        # Remove sslmode and other incompatible parameters
        param_pairs = params.split("&")
        cleaned_params = []
        for param in param_pairs:
            if not param.startswith("sslmode"):
                cleaned_params.append(param)
        if cleaned_params:
            return f"{base_url}?{'&'.join(cleaned_params)}"
        else:
            return base_url
    return url

# Create async URL
async_url = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://") if "postgresql://" in DATABASE_URL else DATABASE_URL
async_url = clean_url_for_asyncpg(async_url)

# Create async engine for async operations
async_engine = create_async_engine(
    async_url,
    echo=False,
    poolclass=NullPool,  # Disable connection pooling for serverless environments
    pool_pre_ping=True,
    pool_recycle=300
)

# Create sync engine for migrations and initial setup
sync_engine = create_engine(
    DATABASE_URL,
    echo=False,
    poolclass=NullPool,
    pool_pre_ping=True,
    pool_recycle=300
)

# Session makers
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

SessionLocal = sessionmaker(
    bind=sync_engine,
    autocommit=False,
    autoflush=False
)

@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session with automatic cleanup"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            await session.close()

def get_sync_session() -> Session:
    """Get synchronous database session"""
    return SessionLocal()

async def init_database():
    """Initialize database connection and create tables"""
    try:
        # Test connection
        async with async_engine.begin() as conn:
            # Create all tables
            await conn.run_sync(Base.metadata.create_all)
        
        logger.info("Database initialized successfully")
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise

async def close_database():
    """Close database connections"""
    try:
        await async_engine.dispose()
        sync_engine.dispose()
        logger.info("Database connections closed")
        
    except Exception as e:
        logger.error(f"Error closing database: {e}")

def create_tables():
    """Create database tables synchronously"""
    try:
        Base.metadata.create_all(bind=sync_engine)
        logger.info("Database tables created successfully")
        
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        raise

def drop_tables():
    """Drop all database tables (use with caution!)"""
    try:
        Base.metadata.drop_all(bind=sync_engine)
        logger.info("Database tables dropped")
        
    except Exception as e:
        logger.error(f"Error dropping tables: {e}")
        raise

async def test_connection():
    """Test database connection"""
    try:
        async with get_db_session() as session:
            # Simple query to test connection
            result = await session.execute("SELECT 1")
            test_value = result.scalar()
            
            if test_value == 1:
                logger.info("Database connection test successful")
                return True
            else:
                logger.error("Database connection test failed: unexpected result")
                return False
                
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        return False

def get_database_info():
    """Get database connection information"""
    try:
        # Parse DATABASE_URL to get connection info (without exposing password)
        if DATABASE_URL:
            # Extract host, port, database name
            import urllib.parse
            parsed = urllib.parse.urlparse(DATABASE_URL)
            
            return {
                "host": parsed.hostname,
                "port": parsed.port,
                "database": parsed.path.lstrip('/') if parsed.path else None,
                "username": parsed.username,
                "connected": True
            }
        else:
            return {
                "connected": False,
                "error": "DATABASE_URL not configured"
            }
            
    except Exception as e:
        logger.error(f"Error getting database info: {e}")
        return {
            "connected": False,
            "error": str(e)
        }

async def check_database_health():
    """Check database health and connectivity"""
    try:
        # Test basic connection
        connection_ok = await test_connection()
        
        if not connection_ok:
            return {
                "status": "unhealthy",
                "issues": ["Database connection failed"],
                "connected": False
            }
        
        # Test table existence
        async with get_db_session() as session:
            try:
                # Check if main tables exist
                from models import User, Topic, Document
                
                user_count = await session.execute("SELECT COUNT(*) FROM users")
                topic_count = await session.execute("SELECT COUNT(*) FROM topics")
                
                user_total = user_count.scalar()
                topic_total = topic_count.scalar()
                
                return {
                    "status": "healthy",
                    "connected": True,
                    "tables": {
                        "users": user_total,
                        "topics": topic_total
                    }
                }
                
            except Exception as table_error:
                return {
                    "status": "degraded",
                    "connected": True,
                    "issues": [f"Table access error: {str(table_error)}"]
                }
                
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "unhealthy",
            "connected": False,
            "issues": [str(e)]
        }

class DatabaseManager:
    """Database manager class for advanced operations"""
    
    def __init__(self):
        self.async_engine = async_engine
        self.sync_engine = sync_engine
    
    async def backup_tables(self, table_names: list = None):
        """Backup specific tables (placeholder for future implementation)"""
        # This would implement table backup functionality
        logger.info(f"Backup requested for tables: {table_names}")
        return {"status": "not_implemented"}
    
    async def get_table_stats(self):
        """Get statistics for all tables"""
        try:
            stats = {}
            
            async with get_db_session() as session:
                # Get count for each table
                tables_to_check = [
                    ("users", "SELECT COUNT(*) FROM users"),
                    ("topics", "SELECT COUNT(*) FROM topics"),
                    ("documents", "SELECT COUNT(*) FROM documents"),
                    ("email_history", "SELECT COUNT(*) FROM email_history"),
                    ("verification_codes", "SELECT COUNT(*) FROM verification_codes"),
                    ("scheduled_jobs", "SELECT COUNT(*) FROM scheduled_jobs")
                ]
                
                for table_name, query in tables_to_check:
                    try:
                        result = await session.execute(query)
                        count = result.scalar()
                        stats[table_name] = count
                    except Exception as e:
                        stats[table_name] = f"Error: {str(e)}"
            
            return {
                "status": "success",
                "stats": stats
            }
            
        except Exception as e:
            logger.error(f"Error getting table stats: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    async def cleanup_old_data(self, days_old: int = 30):
        """Clean up old data (placeholder for future implementation)"""
        logger.info(f"Cleanup requested for data older than {days_old} days")
        return {"status": "not_implemented"}
