"""
FastAPI routes for scheduler management
"""
import logging
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from services.scheduler_service import SchedulerService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/schedule", tags=["Scheduler"])

# Initialize scheduler service
scheduler_service = SchedulerService()

class ScheduleRequest(BaseModel):
    """Request model for schedule operations"""
    frequency: str = "both"  # daily, weekly, both

class ImmediateSendRequest(BaseModel):
    """Request model for immediate send"""
    frequency: str = "both"
    test_mode: bool = False

@router.post("/start")
async def start_schedule(request: ScheduleRequest = None) -> Dict[str, Any]:
    """Start email scheduling jobs"""
    try:
        frequency = request.frequency if request else "both"
        
        if frequency not in ["daily", "weekly", "both"]:
            raise HTTPException(
                status_code=400,
                detail="Frequency must be 'daily', 'weekly', or 'both'"
            )
        
        results = {}
        
        if frequency in ["daily", "both"]:
            daily_result = await scheduler_service.start_daily_job()
            results["daily"] = daily_result
        
        if frequency in ["weekly", "both"]:
            weekly_result = await scheduler_service.start_weekly_job()
            results["weekly"] = weekly_result
        
        return {
            "status": "success",
            "message": f"Started {frequency} email jobs",
            "results": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting schedule: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start schedule: {str(e)}"
        )

@router.post("/stop")
async def stop_schedule(request: ScheduleRequest = None) -> Dict[str, Any]:
    """Stop email scheduling jobs"""
    try:
        frequency = request.frequency if request else "both"
        
        if frequency not in ["daily", "weekly", "both"]:
            raise HTTPException(
                status_code=400,
                detail="Frequency must be 'daily', 'weekly', or 'both'"
            )
        
        results = {}
        
        if frequency in ["daily", "both"]:
            daily_result = await scheduler_service.stop_daily_job()
            results["daily"] = daily_result
        
        if frequency in ["weekly", "both"]:
            weekly_result = await scheduler_service.stop_weekly_job()
            results["weekly"] = weekly_result
        
        return {
            "status": "success",
            "message": f"Stopped {frequency} email jobs",
            "results": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error stopping schedule: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to stop schedule: {str(e)}"
        )

@router.get("/status")
async def get_schedule_status() -> Dict[str, Any]:
    """Get current scheduling status"""
    try:
        status = await scheduler_service.get_status()
        
        return {
            "status": "success",
            "data": status,
            "message": "Schedule status retrieved successfully"
        }
        
    except Exception as e:
        logger.error(f"Error getting schedule status: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get schedule status: {str(e)}"
        )

@router.post("/trigger")
async def trigger_immediate_send(
    request: ImmediateSendRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """Trigger immediate email send for testing"""
    try:
        if request.frequency not in ["daily", "weekly", "both"]:
            raise HTTPException(
                status_code=400,
                detail="Frequency must be 'daily', 'weekly', or 'both'"
            )
        
        if request.test_mode:
            # Run in background for testing
            background_tasks.add_task(
                scheduler_service.trigger_immediate_send,
                request.frequency
            )
            
            return {
                "status": "success",
                "message": f"Immediate send triggered in background for {request.frequency} subscribers",
                "test_mode": True
            }
        else:
            # Run immediately and wait for completion
            result = await scheduler_service.trigger_immediate_send(request.frequency)
            
            return {
                "status": "success",
                "message": result.get("message", "Immediate send completed"),
                "results": result.get("results", {}),
                "test_mode": False
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error triggering immediate send: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to trigger immediate send: {str(e)}"
        )

@router.get("/metrics")
async def get_system_metrics() -> Dict[str, Any]:
    """Get system performance metrics"""
    try:
        metrics = await scheduler_service.get_system_metrics()
        
        return {
            "status": "success",
            "data": metrics,
            "message": "System metrics retrieved successfully"
        }
        
    except Exception as e:
        logger.error(f"Error getting system metrics: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get system metrics: {str(e)}"
        )

@router.get("/history/{user_id}")
async def get_user_email_history(user_id: int, limit: int = 10) -> Dict[str, Any]:
    """Get email history for a specific user"""
    try:
        if limit < 1 or limit > 100:
            raise HTTPException(
                status_code=400,
                detail="Limit must be between 1 and 100"
            )
        
        history = await scheduler_service.get_user_email_history(user_id, limit)
        
        return {
            "status": "success",
            "data": {
                "user_id": user_id,
                "history": history,
                "count": len(history)
            },
            "message": f"Retrieved {len(history)} email records for user {user_id}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user email history: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get email history: {str(e)}"
        )

@router.put("/modify/{job_id}")
async def modify_job(job_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Modify job parameters"""
    try:
        result = await scheduler_service.modify_job(job_id, parameters)
        
        if result.get("status") == "success":
            return {
                "status": "success",
                "message": result.get("message", "Job modified successfully"),
                "job_id": job_id,
                "parameters": parameters
            }
        else:
            raise HTTPException(
                status_code=400,
                detail=result.get("message", "Failed to modify job")
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error modifying job {job_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to modify job: {str(e)}"
        )

@router.get("/jobs")
async def list_scheduled_jobs() -> Dict[str, Any]:
    """List all scheduled jobs"""
    try:
        status = await scheduler_service.get_status()
        
        jobs = []
        for job_key in ["daily_job", "weekly_job"]:
            if job_key in status:
                job_data = status[job_key]
                jobs.append({
                    "job_id": "daily_email_job" if job_key == "daily_job" else "weekly_email_job",
                    "job_type": job_key,
                    "status": job_data.get("status", "unknown"),
                    "next_run": job_data.get("next_run"),
                    "last_run": job_data.get("last_run")
                })
        
        return {
            "status": "success",
            "data": {
                "jobs": jobs,
                "active_jobs": status.get("active_jobs", 0),
                "system_status": status.get("system_status", "unknown")
            },
            "message": f"Retrieved {len(jobs)} scheduled jobs"
        }
        
    except Exception as e:
        logger.error(f"Error listing scheduled jobs: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list jobs: {str(e)}"
        )

@router.post("/test-connection")
async def test_scheduler_connection() -> Dict[str, Any]:
    """Test scheduler service connectivity"""
    try:
        # Test basic scheduler functionality
        status = await scheduler_service.get_status()
        
        # Check if scheduler is running
        scheduler_running = status.get("system_status") == "running"
        
        # Count active jobs
        active_jobs = status.get("active_jobs", 0)
        
        return {
            "status": "success",
            "data": {
                "scheduler_running": scheduler_running,
                "active_jobs": active_jobs,
                "jobs_status": {
                    "daily_job": status.get("daily_job", {}).get("status", "unknown"),
                    "weekly_job": status.get("weekly_job", {}).get("status", "unknown")
                }
            },
            "message": "Scheduler connection test completed"
        }
        
    except Exception as e:
        logger.error(f"Error testing scheduler connection: {e}")
        return {
            "status": "error",
            "data": {
                "scheduler_running": False,
                "active_jobs": 0,
                "error": str(e)
            },
            "message": "Scheduler connection test failed"
        }

@router.get("/health")
async def scheduler_health_check() -> Dict[str, Any]:
    """Health check endpoint for scheduler service"""
    try:
        status = await scheduler_service.get_status()
        
        # Determine health based on status
        healthy = True
        issues = []
        
        if status.get("system_status") != "running":
            healthy = False
            issues.append("Scheduler not running")
        
        # Check job status
        for job_key in ["daily_job", "weekly_job"]:
            job_status = status.get(job_key, {}).get("status")
            if job_status == "error":
                healthy = False
                issues.append(f"{job_key} has errors")
        
        return {
            "status": "healthy" if healthy else "unhealthy",
            "data": {
                "healthy": healthy,
                "issues": issues,
                "scheduler_status": status.get("system_status"),
                "active_jobs": status.get("active_jobs", 0),
                "last_updated": status.get("last_updated")
            },
            "message": "Scheduler health check completed"
        }
        
    except Exception as e:
        logger.error(f"Error in scheduler health check: {e}")
        return {
            "status": "unhealthy",
            "data": {
                "healthy": False,
                "issues": [f"Health check failed: {str(e)}"],
                "error": str(e)
            },
            "message": "Scheduler health check failed"
        }
