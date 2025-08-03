"""
Storage Tool for LangGraph agents
"""
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from database.connection import get_db_session
from models import User, Topic, user_topics, EmailHistory, ScheduledJob
from sqlalchemy.orm import selectinload

logger = logging.getLogger(__name__)

class UserDataInput(BaseModel):
    """Input schema for storing user data"""
    email: str = Field(description="User email address")
    preferences: Dict[str, Any] = Field(description="User preferences including frequency and topics")

class StorageTool(BaseTool):
    """Tool for storing user data and preferences"""
    
    name: str = "store_user_data"
    description: str = "Store user subscription data and preferences in database"
    args_schema: type[BaseModel] = UserDataInput
    
    async def _arun(self, email: str, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Store user data asynchronously"""
        try:
            async with get_db_session() as session:
                # Get user
                user = session.query(User).filter(User.email == email).first()
                
                if not user:
                    return {
                        "status": "user_not_found",
                        "message": "User not found. Please complete verification first."
                    }
                
                # Update user preferences
                frequency = preferences.get("frequency", "weekly")
                topics = preferences.get("topics", [])
                
                user.email_frequency = frequency
                user.updated_at = datetime.utcnow()
                
                # Update topics
                await self._update_user_topics(session, user, topics)
                
                session.commit()
                
                return {
                    "status": "success",
                    "message": f"User data stored successfully for {email}",
                    "user_id": user.id,
                    "preferences": preferences
                }
                
        except Exception as e:
            logger.error(f"Error in storage tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to store user data: {str(e)}"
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
    
    def _run(self, email: str, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous storage not supported. Use async version."
        }

class UserQueryInput(BaseModel):
    """Input schema for querying user data"""
    email: str = Field(description="User email address")

class UserQueryTool(BaseTool):
    """Tool for querying user data"""
    
    name: str = "get_user_data"
    description: str = "Retrieve user data and preferences from database"
    args_schema: type[BaseModel] = UserQueryInput
    
    async def _arun(self, email: str) -> Dict[str, Any]:
        """Get user data asynchronously"""
        try:
            async with get_db_session() as session:
                user = session.query(User).options(
                    selectinload(User.topics)
                ).filter(User.email == email).first()
                
                if not user:
                    return {
                        "status": "user_not_found",
                        "message": "User not found",
                        "data": None
                    }
                
                user_data = {
                    "id": user.id,
                    "email": user.email,
                    "is_verified": user.is_verified,
                    "email_frequency": user.email_frequency,
                    "topics": [topic.name for topic in user.topics],
                    "created_at": user.created_at.isoformat(),
                    "last_email_sent": user.last_email_sent.isoformat() if user.last_email_sent else None,
                    "is_active": user.is_active
                }
                
                return {
                    "status": "success",
                    "message": "User data retrieved successfully",
                    "data": user_data
                }
                
        except Exception as e:
            logger.error(f"Error in user query tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to retrieve user data: {str(e)}",
                "data": None
            }
    
    def _run(self, email: str) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous user query not supported. Use async version."
        }

class EmailHistoryInput(BaseModel):
    """Input schema for logging email history"""
    user_id: int = Field(description="User ID")
    subject: str = Field(description="Email subject")
    content: str = Field(description="Email content")
    status: str = Field(default="sent", description="Email status")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")
    email_type: str = Field(default="marketing", description="Type of email")

class EmailHistoryTool(BaseTool):
    """Tool for logging email history"""
    
    name: str = "log_email_history"
    description: str = "Log email sending history to database"
    args_schema: type[BaseModel] = EmailHistoryInput
    
    async def _arun(
        self, 
        user_id: int, 
        subject: str, 
        content: str, 
        status: str = "sent",
        error_message: Optional[str] = None,
        email_type: str = "marketing"
    ) -> Dict[str, Any]:
        """Log email history asynchronously"""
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
                
                return {
                    "status": "success",
                    "message": "Email history logged successfully",
                    "history_id": email_history.id
                }
                
        except Exception as e:
            logger.error(f"Error in email history tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to log email history: {str(e)}"
            }
    
    def _run(
        self, 
        user_id: int, 
        subject: str, 
        content: str, 
        status: str = "sent",
        error_message: Optional[str] = None,
        email_type: str = "marketing"
    ) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous email history logging not supported. Use async version."
        }

class FrequencyQueryInput(BaseModel):
    """Input schema for frequency-based user queries"""
    frequency: str = Field(description="Email frequency (daily or weekly)")

class FrequencyUsersTool(BaseTool):
    """Tool for getting users by email frequency"""
    
    name: str = "get_users_by_frequency"
    description: str = "Get all active users for a specific email frequency"
    args_schema: type[BaseModel] = FrequencyQueryInput
    
    async def _arun(self, frequency: str) -> Dict[str, Any]:
        """Get users by frequency asynchronously"""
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
                        "last_email_sent": user.last_email_sent.isoformat() if user.last_email_sent else None
                    })
                
                return {
                    "status": "success",
                    "message": f"Retrieved {len(user_list)} users for {frequency} frequency",
                    "users": user_list,
                    "count": len(user_list)
                }
                
        except Exception as e:
            logger.error(f"Error in frequency users tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to retrieve users: {str(e)}",
                "users": [],
                "count": 0
            }
    
    def _run(self, frequency: str) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous frequency query not supported. Use async version."
        }
