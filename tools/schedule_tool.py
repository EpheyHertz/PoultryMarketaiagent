"""
Schedule Tool for LangGraph agents
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from services.scheduler_service import SchedulerService

logger = logging.getLogger(__name__)

class ScheduleJobInput(BaseModel):
    """Input schema for scheduling jobs"""
    job_type: str = Field(description="Type of job (daily_email, weekly_email)")
    frequency: str = Field(description="Job frequency (daily, weekly)")

class ScheduleTool(BaseTool):
    """Tool for managing scheduled jobs"""
    
    name: str = "manage_schedule"
    description: str = "Start, stop, or check status of scheduled email jobs"
    args_schema: type[BaseModel] = ScheduleJobInput
    
    def __init__(self):
        super().__init__()
        self.scheduler_service = SchedulerService()
    
    async def _arun(self, job_type: str, frequency: str) -> Dict[str, Any]:
        """Manage schedule asynchronously"""
        try:
            if job_type == "start":
                if frequency == "daily":
                    result = await self.scheduler_service.start_daily_job()
                elif frequency == "weekly":
                    result = await self.scheduler_service.start_weekly_job()
                else:
                    # Start both
                    daily_result = await self.scheduler_service.start_daily_job()
                    weekly_result = await self.scheduler_service.start_weekly_job()
                    result = {
                        "status": "success",
                        "daily": daily_result,
                        "weekly": weekly_result
                    }
                
                return {
                    "status": "success",
                    "message": f"Started {frequency} email jobs",
                    "result": result
                }
                
            elif job_type == "stop":
                if frequency == "daily":
                    result = await self.scheduler_service.stop_daily_job()
                elif frequency == "weekly":
                    result = await self.scheduler_service.stop_weekly_job()
                else:
                    # Stop both
                    daily_result = await self.scheduler_service.stop_daily_job()
                    weekly_result = await self.scheduler_service.stop_weekly_job()
                    result = {
                        "status": "success",
                        "daily": daily_result,
                        "weekly": weekly_result
                    }
                
                return {
                    "status": "success",
                    "message": f"Stopped {frequency} email jobs",
                    "result": result
                }
                
            elif job_type == "status":
                result = await self.scheduler_service.get_status()
                return {
                    "status": "success",
                    "message": "Retrieved scheduler status",
                    "result": result
                }
                
            else:
                return {
                    "status": "error",
                    "message": f"Unknown job type: {job_type}"
                }
                
        except Exception as e:
            logger.error(f"Error in schedule tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to manage schedule: {str(e)}"
            }
    
    def _run(self, job_type: str, frequency: str) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous scheduling not supported. Use async version."
        }

class ImmediateSendInput(BaseModel):
    """Input schema for immediate email sending"""
    frequency: str = Field(default="both", description="Frequency group to send to (daily, weekly, both)")

class ImmediateSendTool(BaseTool):
    """Tool for triggering immediate email sends"""
    
    name: str = "trigger_immediate_send"
    description: str = "Trigger immediate email send for testing or manual execution"
    args_schema: type[BaseModel] = ImmediateSendInput
    
    def __init__(self):
        super().__init__()
        self.scheduler_service = SchedulerService()
    
    async def _arun(self, frequency: str = "both") -> Dict[str, Any]:
        """Trigger immediate send asynchronously"""
        try:
            result = await self.scheduler_service.trigger_immediate_send(frequency)
            
            return {
                "status": "success",
                "message": f"Triggered immediate email send for {frequency} subscribers",
                "result": result
            }
            
        except Exception as e:
            logger.error(f"Error in immediate send tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to trigger immediate send: {str(e)}"
            }
    
    def _run(self, frequency: str = "both") -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous immediate send not supported. Use async version."
        }

class ScheduleStatusTool(BaseTool):
    """Tool for getting detailed schedule status"""
    
    name: str = "get_schedule_status"
    description: str = "Get detailed status of all scheduled jobs"
    
    def __init__(self):
        super().__init__()
        self.scheduler_service = SchedulerService()
    
    async def _arun(self) -> Dict[str, Any]:
        """Get schedule status asynchronously"""
        try:
            status = await self.scheduler_service.get_status()
            
            # Format status for better readability
            formatted_status = {
                "active_jobs": status.get("active_jobs", 0),
                "daily_job": {
                    "status": status.get("daily_job", {}).get("status", "Unknown"),
                    "next_run": status.get("daily_job", {}).get("next_run"),
                    "last_run": status.get("daily_job", {}).get("last_run")
                },
                "weekly_job": {
                    "status": status.get("weekly_job", {}).get("status", "Unknown"),
                    "next_run": status.get("weekly_job", {}).get("next_run"),
                    "last_run": status.get("weekly_job", {}).get("last_run")
                },
                "last_updated": status.get("last_updated"),
                "system_status": status.get("system_status", "Unknown")
            }
            
            return {
                "status": "success",
                "message": "Retrieved detailed schedule status",
                "data": formatted_status
            }
            
        except Exception as e:
            logger.error(f"Error in schedule status tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to get schedule status: {str(e)}",
                "data": {}
            }
    
    def _run(self) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous status check not supported. Use async version."
        }

class ScheduleModifyInput(BaseModel):
    """Input schema for modifying schedule parameters"""
    job_id: str = Field(description="Job ID to modify")
    parameters: Dict[str, Any] = Field(description="Parameters to update")

class ScheduleModifyTool(BaseTool):
    """Tool for modifying schedule parameters"""
    
    name: str = "modify_schedule"
    description: str = "Modify parameters of existing scheduled jobs"
    args_schema: type[BaseModel] = ScheduleModifyInput
    
    def __init__(self):
        super().__init__()
        self.scheduler_service = SchedulerService()
    
    async def _arun(self, job_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Modify schedule asynchronously"""
        try:
            result = await self.scheduler_service.modify_job(job_id, parameters)
            
            return {
                "status": "success",
                "message": f"Modified schedule for job {job_id}",
                "result": result
            }
            
        except Exception as e:
            logger.error(f"Error in schedule modify tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to modify schedule: {str(e)}"
            }
    
    def _run(self, job_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous schedule modification not supported. Use async version."
        }
