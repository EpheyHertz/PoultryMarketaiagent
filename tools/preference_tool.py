"""
Preference Tool for LangGraph agents
"""
import logging
from typing import Dict, Any, List, Optional
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from agents.preference_agent import PreferenceAgent

logger = logging.getLogger(__name__)

class PreferenceCollectionInput(BaseModel):
    """Input schema for preference collection"""
    step: str = Field(default="start", description="Current step in preference collection")

class PreferenceCollectionTool(BaseTool):
    """Tool for starting preference collection"""
    
    name: str = "start_preference_collection"
    description: str = "Start the user preference collection process"
    args_schema: type[BaseModel] = PreferenceCollectionInput
    
    def __init__(self):
        super().__init__()
        self.preference_agent = PreferenceAgent()
    
    async def _arun(self, step: str = "start") -> Dict[str, Any]:
        """Start preference collection asynchronously"""
        try:
            result = await self.preference_agent.start_preference_collection()
            
            return {
                "status": "success",
                "message": result.get("message", "Preference collection started"),
                "step": result.get("step", "frequency"),
                "data": result
            }
            
        except Exception as e:
            logger.error(f"Error in preference collection tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to start preference collection: {str(e)}",
                "step": "error",
                "data": {}
            }
    
    def _run(self, step: str = "start") -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous preference collection not supported. Use async version."
        }

class PreferenceProcessInput(BaseModel):
    """Input schema for processing preferences"""
    user_message: str = Field(description="User's preference response")
    current_step: str = Field(default="frequency", description="Current step in preference flow")

class PreferenceProcessTool(BaseTool):
    """Tool for processing user preference responses"""
    
    name: str = "process_preferences"
    description: str = "Process user preference input and guide through preference collection"
    args_schema: type[BaseModel] = PreferenceProcessInput
    
    def __init__(self):
        super().__init__()
        self.preference_agent = PreferenceAgent()
    
    async def _arun(self, user_message: str, current_step: str = "frequency") -> Dict[str, Any]:
        """Process preferences asynchronously"""
        try:
            result = await self.preference_agent.process_preferences(user_message, current_step)
            
            return {
                "status": "success",
                "message": result.get("message", "Preferences processed"),
                "step": result.get("step", current_step),
                "complete": result.get("complete", False),
                "preferences": result.get("preferences", {}),
                "frequency": result.get("frequency"),
                "topics": result.get("topics", []),
                "data": result
            }
            
        except Exception as e:
            logger.error(f"Error in preference process tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to process preferences: {str(e)}",
                "step": current_step,
                "complete": False,
                "preferences": {},
                "data": {}
            }
    
    def _run(self, user_message: str, current_step: str = "frequency") -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous preference processing not supported. Use async version."
        }

class PreferenceUpdateInput(BaseModel):
    """Input schema for updating preferences"""
    email: str = Field(description="User email address")
    new_preferences: Dict[str, Any] = Field(description="New preference values")

class PreferenceUpdateTool(BaseTool):
    """Tool for updating existing user preferences"""
    
    name: str = "update_preferences"
    description: str = "Update existing user preferences"
    args_schema: type[BaseModel] = PreferenceUpdateInput
    
    def __init__(self):
        super().__init__()
        self.preference_agent = PreferenceAgent()
    
    async def _arun(self, email: str, new_preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Update preferences asynchronously"""
        try:
            result = await self.preference_agent.update_user_preferences(email, new_preferences)
            
            return {
                "status": "success",
                "message": result.get("message", "Preferences updated successfully"),
                "preferences": result.get("preferences", {}),
                "data": result
            }
            
        except Exception as e:
            logger.error(f"Error in preference update tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to update preferences: {str(e)}",
                "preferences": {},
                "data": {}
            }
    
    def _run(self, email: str, new_preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous preference update not supported. Use async version."
        }

class PreferenceSummaryInput(BaseModel):
    """Input schema for preference summary"""
    preferences: Dict[str, Any] = Field(description="User preferences to summarize")

class PreferenceSummaryTool(BaseTool):
    """Tool for generating preference summaries"""
    
    name: str = "get_preference_summary"
    description: str = "Generate a summary of user preferences"
    args_schema: type[BaseModel] = PreferenceSummaryInput
    
    def __init__(self):
        super().__init__()
        self.preference_agent = PreferenceAgent()
    
    async def _arun(self, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Get preference summary asynchronously"""
        try:
            summary = await self.preference_agent.get_preference_summary(preferences)
            
            return {
                "status": "success",
                "message": "Preference summary generated",
                "summary": summary,
                "preferences": preferences
            }
            
        except Exception as e:
            logger.error(f"Error in preference summary tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to generate preference summary: {str(e)}",
                "summary": "",
                "preferences": preferences
            }
    
    def _run(self, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous preference summary not supported. Use async version."
        }

class PreferenceValidationInput(BaseModel):
    """Input schema for preference validation"""
    preferences: Dict[str, Any] = Field(description="User preferences to validate")

class PreferenceValidationTool(BaseTool):
    """Tool for validating user preferences"""
    
    name: str = "validate_preferences"
    description: str = "Validate user preference data"
    args_schema: type[BaseModel] = PreferenceValidationInput
    
    def __init__(self):
        super().__init__()
        self.preference_agent = PreferenceAgent()
    
    async def _arun(self, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Validate preferences asynchronously"""
        try:
            validation_result = self.preference_agent.validate_preferences(preferences)
            
            return {
                "status": "success",
                "message": "Preference validation completed",
                "valid": validation_result.get("valid", False),
                "errors": validation_result.get("errors", []),
                "preferences": preferences
            }
            
        except Exception as e:
            logger.error(f"Error in preference validation tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to validate preferences: {str(e)}",
                "valid": False,
                "errors": [str(e)],
                "preferences": preferences
            }
    
    def _run(self, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous preference validation not supported. Use async version."
        }

class AvailableTopicsTool(BaseTool):
    """Tool for getting available preference topics"""
    
    name: str = "get_available_topics"
    description: str = "Get list of available topics for user preferences"
    
    def __init__(self):
        super().__init__()
        self.preference_agent = PreferenceAgent()
    
    async def _arun(self) -> Dict[str, Any]:
        """Get available topics asynchronously"""
        try:
            topics = self.preference_agent.available_topics
            
            # Format topics for display
            topic_list = []
            topic_descriptions = []
            
            for topic_key, description in topics.items():
                topic_display_name = topic_key.replace('_', ' ').title()
                topic_list.append(topic_key)
                topic_descriptions.append(f"**{topic_display_name}**: {description}")
            
            formatted_content = "🎯 **Available Newsletter Topics:**\n\n" + "\n".join(topic_descriptions)
            
            return {
                "status": "success",
                "message": f"Retrieved {len(topics)} available topics",
                "topics": topic_list,
                "topic_details": topics,
                "content": formatted_content,
                "count": len(topics)
            }
            
        except Exception as e:
            logger.error(f"Error in available topics tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to get available topics: {str(e)}",
                "topics": [],
                "topic_details": {},
                "content": "",
                "count": 0
            }
    
    def _run(self) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous topic retrieval not supported. Use async version."
        }
