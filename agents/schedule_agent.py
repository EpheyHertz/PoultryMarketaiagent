"""
Schedule Agent for handling email scheduling operations
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import Settings
from services.scheduler_service import SchedulerService

logger = logging.getLogger(__name__)

class ScheduleAgent:
    """Agent responsible for handling scheduling operations"""
    
    def __init__(self):
        self.settings = Settings()
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=self.settings.gemini_api_key,
            temperature=0.3
        )
        self.scheduler_service = SchedulerService()
    
    async def handle_scheduling(self, user_message: str) -> Dict[str, Any]:
        """Handle scheduling-related requests"""
        try:
            # Analyze the user's scheduling request
            system_prompt = """You are a scheduling assistant for a poultry market newsletter system.
            
            Analyze the user's message to understand what scheduling action they want:
            - Start email jobs
            - Stop email jobs
            - Check scheduling status
            - Modify scheduling frequency
            - Get scheduling information
            
            Respond with a JSON object containing:
            {
                "action": "start|stop|status|modify|info",
                "frequency": "daily|weekly|both" (if applicable),
                "message": "Response message to user"
            }
            """
            
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_message)
            ])
            
            response = await self.llm.ainvoke(prompt.format_messages())
            
            # Parse the response
            action_data = self._parse_scheduling_response(response.content, user_message)
            
            # Execute the appropriate action
            return await self._execute_scheduling_action(action_data)
            
        except Exception as e:
            logger.error(f"Error handling scheduling: {e}")
            return {
                "message": "I encountered an error while handling your scheduling request. Please try again.",
                "status": "error"
            }
    
    def _parse_scheduling_response(self, response: str, original_message: str) -> Dict[str, Any]:
        """Parse the LLM response and extract scheduling action"""
        try:
            import json
            data = json.loads(response)
            return data
        except json.JSONDecodeError:
            # Fallback parsing based on keywords
            message_lower = original_message.lower()
            
            if "start" in message_lower:
                return {
                    "action": "start",
                    "frequency": "both",
                    "message": "Starting email scheduling jobs..."
                }
            elif "stop" in message_lower:
                return {
                    "action": "stop",
                    "frequency": "both",
                    "message": "Stopping email scheduling jobs..."
                }
            elif "status" in message_lower:
                return {
                    "action": "status",
                    "message": "Checking scheduling status..."
                }
            else:
                return {
                    "action": "info",
                    "message": "Getting scheduling information..."
                }
    
    async def _execute_scheduling_action(self, action_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the appropriate scheduling action"""
        action = action_data.get("action", "info")
        frequency = action_data.get("frequency", "both")
        
        try:
            if action == "start":
                return await self._start_scheduling(frequency)
            elif action == "stop":
                return await self._stop_scheduling(frequency)
            elif action == "status":
                return await self._get_scheduling_status()
            elif action == "modify":
                return await self._modify_scheduling(action_data)
            else:
                return await self._get_scheduling_info()
                
        except Exception as e:
            logger.error(f"Error executing scheduling action {action}: {e}")
            return {
                "message": f"I encountered an error while {action}ing the schedule. Please try again.",
                "status": "error"
            }
    
    async def _start_scheduling(self, frequency: str) -> Dict[str, Any]:
        """Start email scheduling jobs"""
        try:
            results = []
            
            if frequency in ["daily", "both"]:
                daily_result = await self.scheduler_service.start_daily_job()
                results.append(f"Daily emails: {daily_result.get('status', 'unknown')}")
            
            if frequency in ["weekly", "both"]:
                weekly_result = await self.scheduler_service.start_weekly_job()
                results.append(f"Weekly emails: {weekly_result.get('status', 'unknown')}")
            
            return {
                "message": f"Email scheduling started! Status: {', '.join(results)}",
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error starting scheduling: {e}")
            return {
                "message": "I couldn't start the email scheduling. Please check the system status and try again.",
                "status": "error"
            }
    
    async def _stop_scheduling(self, frequency: str) -> Dict[str, Any]:
        """Stop email scheduling jobs"""
        try:
            results = []
            
            if frequency in ["daily", "both"]:
                daily_result = await self.scheduler_service.stop_daily_job()
                results.append(f"Daily emails: {daily_result.get('status', 'unknown')}")
            
            if frequency in ["weekly", "both"]:
                weekly_result = await self.scheduler_service.stop_weekly_job()
                results.append(f"Weekly emails: {weekly_result.get('status', 'unknown')}")
            
            return {
                "message": f"Email scheduling stopped! Status: {', '.join(results)}",
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error stopping scheduling: {e}")
            return {
                "message": "I couldn't stop the email scheduling. Please check the system status and try again.",
                "status": "error"
            }
    
    async def _get_scheduling_status(self) -> Dict[str, Any]:
        """Get current scheduling status"""
        try:
            status = await self.scheduler_service.get_status()
            
            daily_status = status.get("daily_job", {})
            weekly_status = status.get("weekly_job", {})
            
            message = "📊 **Email Scheduling Status**\n\n"
            message += f"🔄 **Daily Emails**: {daily_status.get('status', 'Unknown')}\n"
            if daily_status.get('next_run'):
                message += f"   Next run: {daily_status['next_run']}\n"
            
            message += f"📅 **Weekly Emails**: {weekly_status.get('status', 'Unknown')}\n"
            if weekly_status.get('next_run'):
                message += f"   Next run: {weekly_status['next_run']}\n"
            
            message += f"\n📈 **Statistics**:\n"
            message += f"   Total active jobs: {status.get('active_jobs', 0)}\n"
            message += f"   Last update: {status.get('last_updated', 'Unknown')}"
            
            return {
                "message": message,
                "status": "success",
                "data": status
            }
            
        except Exception as e:
            logger.error(f"Error getting scheduling status: {e}")
            return {
                "message": "I couldn't retrieve the scheduling status. Please try again.",
                "status": "error"
            }
    
    async def _modify_scheduling(self, action_data: Dict[str, Any]) -> Dict[str, Any]:
        """Modify scheduling parameters"""
        try:
            # Implementation for modifying schedule parameters
            # This could include changing frequencies, times, etc.
            return {
                "message": "Schedule modification is not yet implemented. Please use start/stop commands for now.",
                "status": "not_implemented"
            }
            
        except Exception as e:
            logger.error(f"Error modifying scheduling: {e}")
            return {
                "message": "I couldn't modify the schedule. Please try again.",
                "status": "error"
            }
    
    async def _get_scheduling_info(self) -> Dict[str, Any]:
        """Get general scheduling information"""
        try:
            info_message = """📋 **Email Scheduling Information**

🎯 **Available Commands**:
- "Start email scheduling" - Begin automated email jobs
- "Stop email scheduling" - Stop automated email jobs  
- "Check scheduling status" - View current job status

⏰ **Email Frequencies**:
- **Daily**: Sent every day at 9:00 AM EAT
- **Weekly**: Sent every Monday at 9:00 AM EAT

🔄 **How it works**:
1. Jobs run automatically based on user preferences
2. Content is personalized for each subscriber
3. Emails include latest poultry market information
4. Users can update preferences anytime

📊 **Current System**:
- Multi-agent AI content generation
- Document knowledge base integration
- Real-time web search capabilities
- Personalized topic-based content

Need help with scheduling? Just ask!"""

            return {
                "message": info_message,
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error getting scheduling info: {e}")
            return {
                "message": "I couldn't retrieve scheduling information. Please try again.",
                "status": "error"
            }
    
    async def schedule_immediate_send(self, frequency: str = "both") -> Dict[str, Any]:
        """Schedule an immediate email send for testing"""
        try:
            result = await self.scheduler_service.trigger_immediate_send(frequency)
            
            return {
                "message": f"Immediate email send triggered for {frequency} subscribers. Check the logs for results.",
                "status": "success",
                "data": result
            }
            
        except Exception as e:
            logger.error(f"Error scheduling immediate send: {e}")
            return {
                "message": "I couldn't trigger the immediate email send. Please try again.",
                "status": "error"
            }
