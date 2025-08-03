"""
Storage Agent for handling database operations
"""
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

from sqlalchemy.orm import selectinload

from config.settings import Settings
from database.connection import get_db_session
from models import User, Topic, user_topics, EmailHistory, ScheduledJob
from agents.email_agent import EmailAgent

logger = logging.getLogger(__name__)

class StorageAgent:
    """Agent responsible for database storage operations"""
    
    def __init__(self):
        self.settings = Settings()
        self.email_agent = EmailAgent()
    
    async def store_user_data(self, email: str, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Store user subscription data and preferences"""
        try:
            async with get_db_session() as session:
                # Get user
                user = session.query(User).filter(User.email == email).first()
                
                if not user:
                    return {
                        "message": "User not found. Please complete the verification process first.",
                        "status": "user_not_found"
                    }
                
                # Update user preferences
                frequency = preferences.get("frequency", "weekly")
                topics = preferences.get("topics", [])
                
                user.email_frequency = frequency
                user.updated_at = datetime.utcnow()
                
                # Handle topics
                await self._update_user_topics(session, user, topics)
                
                session.commit()
                
                # Send welcome email
                welcome_content = await self.email_agent.generate_welcome_email(preferences)
                await self.email_agent.send_email(
                    email,
                    welcome_content["subject"],
                    welcome_content["content"]
                )
                
                return {
                    "message": f"Perfect! Your subscription is now active. You'll receive {frequency} emails about {', '.join(topics) if topics else 'general poultry farming'}. Check your email for a welcome message!",
                    "status": "success"
                }
                
        except Exception as e:
            logger.error(f"Error storing user data: {e}")
            return {
                "message": "I encountered an error while saving your preferences. Please try again.",
                "status": "error"
            }
    
    async def _update_user_topics(self, session, user: User, topic_names: List[str]):
        """Update user's topic preferences"""
        # Clear existing topics
        session.execute(
            user_topics.delete().where(user_topics.c.user_id == user.id)
        )
        
        # Add new topics
        for topic_name in topic_names:
            topic = session.query(Topic).filter(Topic.name == topic_name).first()
            
            if not topic:
                # Create new topic if it doesn't exist
                topic = Topic(
                    name=topic_name,
                    description=f"Content related to {topic_name}",
                    keywords=[topic_name.lower().replace(' ', '_')]
                )
                session.add(topic)
                session.flush()
            
            # Add user-topic relationship
            session.execute(
                user_topics.insert().values(user_id=user.id, topic_id=topic.id)
            )
    
    async def get_users_for_frequency(self, frequency: str) -> List[Dict[str, Any]]:
        """Get users who should receive emails for a specific frequency"""
        try:
            async with get_db_session() as session:
                users = session.query(User).options(
                    selectinload(User.topics)
                ).filter(
                    User.is_verified == True,
                    User.is_active == True,
                    User.email_frequency == frequency
                ).all()
                
                user_list = []
                for user in users:
                    user_list.append({
                        "id": user.id,
                        "email": user.email,
                        "preferences": {
                            "frequency": user.email_frequency,
                            "topics": [topic.name for topic in user.topics]
                        },
                        "last_email_sent": user.last_email_sent
                    })
                
                return user_list
                
        except Exception as e:
            logger.error(f"Error getting users for frequency {frequency}: {e}")
            return []
    
    async def update_last_email_sent(self, user_id: int) -> bool:
        """Update the last email sent timestamp for a user"""
        try:
            async with get_db_session() as session:
                user = session.query(User).filter(User.id == user_id).first()
                if user:
                    user.last_email_sent = datetime.utcnow()
                    session.commit()
                    return True
                return False
                
        except Exception as e:
            logger.error(f"Error updating last email sent for user {user_id}: {e}")
            return False
    
    async def log_email_history(
        self, 
        user_id: int, 
        subject: str, 
        content: str, 
        status: str = "sent",
        error_message: str = None,
        email_type: str = "marketing"
    ) -> bool:
        """Log email sending history"""
        try:
            async with get_db_session() as session:
                email_history = EmailHistory(
                    user_id=user_id,
                    subject=subject,
                    content=content,
                    status=status,
                    error_message=error_message,
                    email_type=email_type
                )
                session.add(email_history)
                session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error logging email history: {e}")
            return False
    
    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user data by email"""
        try:
            async with get_db_session() as session:
                user = session.query(User).options(
                    selectinload(User.topics)
                ).filter(User.email == email).first()
                
                if user:
                    return {
                        "id": user.id,
                        "email": user.email,
                        "is_verified": user.is_verified,
                        "email_frequency": user.email_frequency,
                        "topics": [topic.name for topic in user.topics],
                        "created_at": user.created_at,
                        "last_email_sent": user.last_email_sent
                    }
                return None
                
        except Exception as e:
            logger.error(f"Error getting user by email: {e}")
            return None
    
    async def get_subscription_stats(self) -> Dict[str, Any]:
        """Get subscription statistics"""
        try:
            async with get_db_session() as session:
                total_users = session.query(User).count()
                verified_users = session.query(User).filter(User.is_verified == True).count()
                active_users = session.query(User).filter(
                    User.is_verified == True,
                    User.is_active == True
                ).count()
                
                daily_users = session.query(User).filter(
                    User.email_frequency == "daily",
                    User.is_verified == True,
                    User.is_active == True
                ).count()
                
                weekly_users = session.query(User).filter(
                    User.email_frequency == "weekly",
                    User.is_verified == True,
                    User.is_active == True
                ).count()
                
                # Get topic distribution
                topics = session.query(Topic).all()
                topic_stats = {}
                for topic in topics:
                    count = session.query(User).join(user_topics).filter(
                        user_topics.c.topic_id == topic.id,
                        User.is_verified == True,
                        User.is_active == True
                    ).count()
                    topic_stats[topic.name] = count
                
                return {
                    "total_users": total_users,
                    "verified_users": verified_users,
                    "active_users": active_users,
                    "daily_subscribers": daily_users,
                    "weekly_subscribers": weekly_users,
                    "topic_distribution": topic_stats
                }
                
        except Exception as e:
            logger.error(f"Error getting subscription stats: {e}")
            return {}
    
    async def store_scheduled_job(self, job_data: Dict[str, Any]) -> bool:
        """Store scheduled job information"""
        try:
            async with get_db_session() as session:
                job = ScheduledJob(
                    job_id=job_data["job_id"],
                    job_type=job_data["job_type"],
                    frequency=job_data["frequency"],
                    next_run=job_data["next_run"],
                    metadata=job_data.get("metadata", {})
                )
                session.add(job)
                session.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error storing scheduled job: {e}")
            return False
    
    async def update_scheduled_job(self, job_id: str, updates: Dict[str, Any]) -> bool:
        """Update scheduled job information"""
        try:
            async with get_db_session() as session:
                job = session.query(ScheduledJob).filter(ScheduledJob.job_id == job_id).first()
                if job:
                    for key, value in updates.items():
                        if hasattr(job, key):
                            setattr(job, key, value)
                    job.updated_at = datetime.utcnow()
                    session.commit()
                    return True
                return False
                
        except Exception as e:
            logger.error(f"Error updating scheduled job: {e}")
            return False
