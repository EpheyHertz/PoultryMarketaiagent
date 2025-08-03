"""
Database migrations and schema management
"""
import logging
from datetime import datetime
from typing import Dict, Any

from sqlalchemy import text
from database.connection import get_sync_session, create_tables
from models import Base, Topic

logger = logging.getLogger(__name__)

async def run_migrations():
    """Run database migrations"""
    try:
        logger.info("Starting database migrations...")
        
        # Create tables if they don't exist
        create_tables()
        
        # Run initial data setup
        await setup_initial_data()
        
        logger.info("Database migrations completed successfully")
        
    except Exception as e:
        logger.error(f"Error running migrations: {e}")
        raise

async def setup_initial_data():
    """Set up initial data like default topics"""
    try:
        session = get_sync_session()
        
        # Create default topics if they don't exist
        default_topics = [
            {
                "name": "breeding",
                "description": "Poultry breeding techniques and genetics",
                "keywords": ["breeding", "genetics", "reproduction", "incubation", "hatching"]
            },
            {
                "name": "feed_management",
                "description": "Feed formulation and nutrition management",
                "keywords": ["feed", "nutrition", "feeding", "diet", "supplements"]
            },
            {
                "name": "disease_prevention",
                "description": "Disease prevention and health management",
                "keywords": ["disease", "health", "vaccine", "medicine", "treatment", "prevention"]
            },
            {
                "name": "market_prices",
                "description": "Current market prices and trends",
                "keywords": ["price", "market", "selling", "buying", "cost", "profit"]
            },
            {
                "name": "equipment",
                "description": "Poultry equipment and housing",
                "keywords": ["equipment", "housing", "coop", "infrastructure", "tools"]
            },
            {
                "name": "business_management",
                "description": "Farm business and financial management",
                "keywords": ["business", "management", "finance", "accounting", "planning"]
            },
            {
                "name": "processing",
                "description": "Poultry processing and value addition",
                "keywords": ["processing", "slaughter", "packaging", "value", "addition"]
            },
            {
                "name": "organic_farming",
                "description": "Organic and free-range poultry farming",
                "keywords": ["organic", "free range", "natural", "sustainable", "pasture"]
            },
            {
                "name": "regulations",
                "description": "Government policies and regulations",
                "keywords": ["regulation", "policy", "government", "permit", "legal", "compliance"]
            },
            {
                "name": "technology",
                "description": "Modern farming technology and innovations",
                "keywords": ["technology", "innovation", "automation", "digital", "modern"]
            }
        ]
        
        for topic_data in default_topics:
            existing_topic = session.query(Topic).filter(Topic.name == topic_data["name"]).first()
            
            if not existing_topic:
                topic = Topic(
                    name=topic_data["name"],
                    description=topic_data["description"],
                    keywords=topic_data["keywords"]
                )
                session.add(topic)
                logger.info(f"Created topic: {topic_data['name']}")
        
        session.commit()
        session.close()
        
        logger.info("Initial data setup completed")
        
    except Exception as e:
        logger.error(f"Error setting up initial data: {e}")
        if 'session' in locals():
            session.rollback()
            session.close()
        raise

def check_migration_status() -> Dict[str, Any]:
    """Check current migration status"""
    try:
        session = get_sync_session()
        
        # Check if main tables exist
        tables_status = {}
        
        table_checks = [
            ("users", "SELECT COUNT(*) FROM users"),
            ("topics", "SELECT COUNT(*) FROM topics"),
            ("documents", "SELECT COUNT(*) FROM documents"),
            ("email_history", "SELECT COUNT(*) FROM email_history"),
            ("verification_codes", "SELECT COUNT(*) FROM verification_codes"),
            ("scheduled_jobs", "SELECT COUNT(*) FROM scheduled_jobs")
        ]
        
        for table_name, query in table_checks:
            try:
                result = session.execute(text(query))
                count = result.scalar()
                tables_status[table_name] = {
                    "exists": True,
                    "row_count": count
                }
            except Exception as e:
                tables_status[table_name] = {
                    "exists": False,
                    "error": str(e)
                }
        
        session.close()
        
        # Check if topics are populated
        topics_populated = (
            tables_status.get("topics", {}).get("row_count", 0) >= 5
        )
        
        return {
            "status": "success",
            "tables": tables_status,
            "topics_populated": topics_populated,
            "migration_needed": not all(
                table["exists"] for table in tables_status.values()
            )
        }
        
    except Exception as e:
        logger.error(f"Error checking migration status: {e}")
        if 'session' in locals():
            session.close()
        return {
            "status": "error",
            "message": str(e)
        }

def reset_database():
    """Reset database (WARNING: This will delete all data!)"""
    try:
        logger.warning("Resetting database - ALL DATA WILL BE LOST!")
        
        session = get_sync_session()
        
        # Drop all tables
        Base.metadata.drop_all(bind=session.bind)
        
        # Recreate tables
        Base.metadata.create_all(bind=session.bind)
        
        session.close()
        
        logger.info("Database reset completed")
        
    except Exception as e:
        logger.error(f"Error resetting database: {e}")
        if 'session' in locals():
            session.close()
        raise

async def migrate_user_preferences():
    """Migrate user preferences if schema changes"""
    try:
        session = get_sync_session()
        
        # Example migration: Add default topics to users without any
        from models import User
        
        users_without_topics = session.query(User).filter(
            ~User.topics.any()
        ).all()
        
        if users_without_topics:
            # Get default topic (general)
            default_topic = session.query(Topic).filter(Topic.name == "general").first()
            
            if not default_topic:
                # Create general topic if it doesn't exist
                default_topic = Topic(
                    name="general",
                    description="General poultry farming content",
                    keywords=["poultry", "chicken", "farming", "general"]
                )
                session.add(default_topic)
                session.flush()
            
            # Assign default topic to users without topics
            for user in users_without_topics:
                user.topics.append(default_topic)
            
            session.commit()
            logger.info(f"Migrated {len(users_without_topics)} users to have default topics")
        
        session.close()
        
    except Exception as e:
        logger.error(f"Error migrating user preferences: {e}")
        if 'session' in locals():
            session.rollback()
            session.close()
        raise

def add_new_column_migration():
    """Example migration for adding new columns"""
    try:
        session = get_sync_session()
        
        # Example: Add new column to users table if it doesn't exist
        try:
            session.execute(text("""
                ALTER TABLE users 
                ADD COLUMN IF NOT EXISTS preferred_language VARCHAR(10) DEFAULT 'en'
            """))
            session.commit()
            logger.info("Added preferred_language column to users table")
            
        except Exception as e:
            # Column might already exist
            logger.info(f"Column migration skipped: {e}")
            session.rollback()
        
        session.close()
        
    except Exception as e:
        logger.error(f"Error in column migration: {e}")
        if 'session' in locals():
            session.close()
        raise

async def create_indexes():
    """Create database indexes for better performance"""
    try:
        session = get_sync_session()
        
        indexes_to_create = [
            "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)",
            "CREATE INDEX IF NOT EXISTS idx_users_verified ON users(is_verified)",
            "CREATE INDEX IF NOT EXISTS idx_users_frequency ON users(email_frequency)",
            "CREATE INDEX IF NOT EXISTS idx_email_history_user_id ON email_history(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_email_history_status ON email_history(status)",
            "CREATE INDEX IF NOT EXISTS idx_verification_codes_user_id ON verification_codes(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_verification_codes_expires ON verification_codes(expires_at)",
            "CREATE INDEX IF NOT EXISTS idx_documents_topic_id ON documents(topic_id)",
            "CREATE INDEX IF NOT EXISTS idx_documents_file_type ON documents(file_type)"
        ]
        
        for index_sql in indexes_to_create:
            try:
                session.execute(text(index_sql))
                logger.info(f"Created index: {index_sql.split()[-1]}")
            except Exception as e:
                logger.warning(f"Index creation skipped: {e}")
        
        session.commit()
        session.close()
        
        logger.info("Database indexes created successfully")
        
    except Exception as e:
        logger.error(f"Error creating indexes: {e}")
        if 'session' in locals():
            session.rollback()
            session.close()
        raise

def get_schema_version() -> str:
    """Get current schema version"""
    try:
        session = get_sync_session()
        
        # Try to get schema version from a metadata table
        try:
            result = session.execute(text("""
                SELECT value FROM system_settings 
                WHERE key = 'schema_version'
            """))
            version = result.scalar()
            
            if version:
                session.close()
                return version
                
        except:
            # Table might not exist yet
            pass
        
        session.close()
        return "1.0.0"  # Default version
        
    except Exception as e:
        logger.error(f"Error getting schema version: {e}")
        return "unknown"

def set_schema_version(version: str):
    """Set schema version"""
    try:
        session = get_sync_session()
        
        # Create system_settings table if it doesn't exist
        session.execute(text("""
            CREATE TABLE IF NOT EXISTS system_settings (
                id SERIAL PRIMARY KEY,
                key VARCHAR(100) UNIQUE NOT NULL,
                value TEXT NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        
        # Insert or update schema version
        session.execute(text("""
            INSERT INTO system_settings (key, value, description) 
            VALUES ('schema_version', :version, 'Database schema version')
            ON CONFLICT (key) 
            DO UPDATE SET 
                value = :version, 
                updated_at = CURRENT_TIMESTAMP
        """), {"version": version})
        
        session.commit()
        session.close()
        
        logger.info(f"Schema version set to: {version}")
        
    except Exception as e:
        logger.error(f"Error setting schema version: {e}")
        if 'session' in locals():
            session.rollback()
            session.close()
        raise
