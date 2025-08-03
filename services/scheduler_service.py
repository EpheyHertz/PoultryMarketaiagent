"""
Scheduler Service for managing automated email jobs
"""
import asyncio
import logging
from datetime import datetime, timedelta, time
from typing import Dict, Any, List, Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from database.connection import get_db_session
from models import User, ScheduledJob
from agents.email_agent import EmailAgent
from services.marketing_service import MarketingService
from agents.storage_agent import StorageAgent
from agents.rag_agent import RAGAgent
from agents.search_agent import SearchAgent
from services.gemini_service import GeminiService

logger = logging.getLogger(__name__)

class SchedulerService:
    """Service for managing scheduled email jobs"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.email_agent = EmailAgent()
        self.marketing_service = MarketingService()
        self.storage_agent = StorageAgent()
        self.rag_agent = RAGAgent()
        self.search_agent = SearchAgent()
        self.gemini_service = GeminiService()
        
        self.daily_job_id = "daily_email_job"
        self.weekly_job_id = "weekly_email_job"
        
        # Job status tracking
        self._job_status = {
            "daily_job": {"status": "stopped", "next_run": None, "last_run": None},
            "weekly_job": {"status": "stopped", "next_run": None, "last_run": None},
            "active_jobs": 0,
            "last_updated": datetime.utcnow().isoformat()
        }
    
    async def start(self):
        """Start the scheduler service"""
        try:
            if not self.scheduler.running:
                self.scheduler.start()
                logger.info("Scheduler service started")
                
                # Start default jobs
                await self.start_daily_job()
                await self.start_weekly_job()
                
        except Exception as e:
            logger.error(f"Error starting scheduler service: {e}")
    
    async def stop(self):
        """Stop the scheduler service"""
        try:
            if self.scheduler.running:
                self.scheduler.shutdown(wait=False)
                logger.info("Scheduler service stopped")
        except Exception as e:
            logger.error(f"Error stopping scheduler service: {e}")
    
    async def start_daily_job(self) -> Dict[str, Any]:
        """Start daily email job"""
        try:
            # Remove existing daily job if any
            try:
                self.scheduler.remove_job(self.daily_job_id)
            except:
                pass
            
            # Schedule daily job at 9:00 AM EAT (UTC+3)
            trigger = CronTrigger(
                hour=6,  # 9 AM EAT = 6 AM UTC
                minute=0,
                timezone="UTC"
            )
            
            self.scheduler.add_job(
                func=self._execute_daily_emails,
                trigger=trigger,
                id=self.daily_job_id,
                name="Daily Email Job",
                replace_existing=True,
                misfire_grace_time=300  # 5 minutes grace time
            )
            
            # Update status
            next_run = self.scheduler.get_job(self.daily_job_id).next_run_time
            self._job_status["daily_job"] = {
                "status": "active",
                "next_run": next_run.isoformat() if next_run else None,
                "last_run": self._job_status["daily_job"]["last_run"]
            }
            
            await self._update_job_status()
            
            logger.info("Daily email job started successfully")
            return {
                "status": "success",
                "message": "Daily email job started",
                "next_run": next_run.isoformat() if next_run else None
            }
            
        except Exception as e:
            logger.error(f"Error starting daily job: {e}")
            return {
                "status": "error",
                "message": f"Failed to start daily job: {str(e)}"
            }
    
    async def start_weekly_job(self) -> Dict[str, Any]:
        """Start weekly email job"""
        try:
            # Remove existing weekly job if any
            try:
                self.scheduler.remove_job(self.weekly_job_id)
            except:
                pass
            
            # Schedule weekly job on Mondays at 9:00 AM EAT
            trigger = CronTrigger(
                day_of_week='mon',
                hour=6,  # 9 AM EAT = 6 AM UTC
                minute=0,
                timezone="UTC"
            )
            
            self.scheduler.add_job(
                func=self._execute_weekly_emails,
                trigger=trigger,
                id=self.weekly_job_id,
                name="Weekly Email Job",
                replace_existing=True,
                misfire_grace_time=300  # 5 minutes grace time
            )
            
            # Update status
            next_run = self.scheduler.get_job(self.weekly_job_id).next_run_time
            self._job_status["weekly_job"] = {
                "status": "active",
                "next_run": next_run.isoformat() if next_run else None,
                "last_run": self._job_status["weekly_job"]["last_run"]
            }
            
            await self._update_job_status()
            
            logger.info("Weekly email job started successfully")
            return {
                "status": "success",
                "message": "Weekly email job started",
                "next_run": next_run.isoformat() if next_run else None
            }
            
        except Exception as e:
            logger.error(f"Error starting weekly job: {e}")
            return {
                "status": "error",
                "message": f"Failed to start weekly job: {str(e)}"
            }
    
    async def stop_daily_job(self) -> Dict[str, Any]:
        """Stop daily email job"""
        try:
            self.scheduler.remove_job(self.daily_job_id)
            
            self._job_status["daily_job"] = {
                "status": "stopped",
                "next_run": None,
                "last_run": self._job_status["daily_job"]["last_run"]
            }
            
            await self._update_job_status()
            
            logger.info("Daily email job stopped")
            return {
                "status": "success",
                "message": "Daily email job stopped"
            }
            
        except Exception as e:
            logger.error(f"Error stopping daily job: {e}")
            return {
                "status": "error",
                "message": f"Failed to stop daily job: {str(e)}"
            }
    
    async def stop_weekly_job(self) -> Dict[str, Any]:
        """Stop weekly email job"""
        try:
            self.scheduler.remove_job(self.weekly_job_id)
            
            self._job_status["weekly_job"] = {
                "status": "stopped",
                "next_run": None,
                "last_run": self._job_status["weekly_job"]["last_run"]
            }
            
            await self._update_job_status()
            
            logger.info("Weekly email job stopped")
            return {
                "status": "success",
                "message": "Weekly email job stopped"
            }
            
        except Exception as e:
            logger.error(f"Error stopping weekly job: {e}")
            return {
                "status": "error",
                "message": f"Failed to stop weekly job: {str(e)}"
            }
    
    async def _execute_daily_emails(self):
        """Execute daily email sending job"""
        try:
            logger.info("Starting daily email job execution")
            
            # Get users with daily frequency
            users = await self.storage_agent.get_users_for_frequency("daily")
            
            if not users:
                logger.info("No users found for daily emails")
                return
            
            # Process emails using marketing service
            results = await self._process_user_emails(users, "daily")
            
            # Update last run status
            self._job_status["daily_job"]["last_run"] = datetime.utcnow().isoformat()
            await self._update_job_status()
            
            logger.info(f"Daily email job completed: {results['sent']} sent, {results['failed']} failed")
            
        except Exception as e:
            logger.error(f"Error in daily email job: {e}")
    
    async def _execute_weekly_emails(self):
        """Execute weekly email sending job"""
        try:
            logger.info("Starting weekly email job execution")
            
            # Get users with weekly frequency
            users = await self.storage_agent.get_users_for_frequency("weekly")
            
            if not users:
                logger.info("No users found for weekly emails")
                return
            
            # Process emails using marketing service
            results = await self._process_user_emails(users, "weekly")
            
            # Update last run status
            self._job_status["weekly_job"]["last_run"] = datetime.utcnow().isoformat()
            await self._update_job_status()
            
            logger.info(f"Weekly email job completed: {results['sent']} sent, {results['failed']} failed")
            
        except Exception as e:
            logger.error(f"Error in weekly email job: {e}")
    
    async def _process_user_emails(self, users: List[Dict[str, Any]], frequency: str) -> Dict[str, int]:
        """Process email sending for a list of users"""
        results = {"sent": 0, "failed": 0}
        
        # Process users in batches to avoid overwhelming systems
        batch_size = 5
        
        for i in range(0, len(users), batch_size):
            batch = users[i:i + batch_size]
            
            # Process batch concurrently
            tasks = []
            for user in batch:
                task = self._send_personalized_email(user, frequency)
                tasks.append(task)
            
            # Wait for batch completion
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Count results
            for result in batch_results:
                if isinstance(result, Exception):
                    results["failed"] += 1
                    logger.error(f"Email task failed: {result}")
                elif result and result.get("status") == "success":
                    results["sent"] += 1
                else:
                    results["failed"] += 1
            
            # Small delay between batches
            if i + batch_size < len(users):
                await asyncio.sleep(2)
        
        return results
    
    async def _send_personalized_email(self, user: Dict[str, Any], frequency: str) -> Dict[str, Any]:
        """Send personalized email to a user"""
        try:
            email = user["email"]
            preferences = user["preferences"]
            topics = preferences.get("topics", [])
            
            logger.info(f"Generating content for {email} with topics: {topics}")
            
            # Generate content based on user preferences
            # Get RAG content
            rag_query = f"poultry farming tips for {', '.join(topics) if topics else 'general farming'}"
            rag_result = await self.rag_agent.query_documents(rag_query, preferences)
            rag_content = rag_result.get("content", "")
            
            # Get current web information
            web_query = f"latest poultry farming news {', '.join(topics) if topics else 'Kenya'}"
            web_result = await self.search_agent.search_web(web_query, preferences)
            web_content = web_result.get("content", "")
            
            # Generate marketing email content using marketing service
            if frequency == "daily":
                content_result = await self.marketing_service.generate_daily_marketing_email(topics)
            else:
                content_result = await self.marketing_service.generate_weekly_marketing_email(topics)
            
            # Convert to expected format
            content_result = {
                "status": "success",
                "subject": content_result["subject"],
                "content": content_result["content"]
            }
            
            if content_result.get("status") != "success":
                logger.error(f"Content generation failed for {email}")
                return {"status": "error", "message": "Content generation failed"}
            
            # Send email
            send_result = await self.email_agent.send_email(
                email,
                content_result["subject"],
                content_result["content"]
            )
            
            if send_result.get("status") == "success":
                # Update user's last email sent timestamp
                await self.storage_agent.update_last_email_sent(user["id"])
                
                # Log email history
                await self.storage_agent.log_email_history(
                    user["id"],
                    content_result["subject"],
                    content_result["content"],
                    "sent",
                    None,
                    f"{frequency}_marketing"
                )
                
                logger.info(f"Email sent successfully to {email}")
                return {"status": "success"}
            else:
                logger.error(f"Email sending failed for {email}: {send_result.get('message')}")
                
                # Log failed email
                await self.storage_agent.log_email_history(
                    user["id"],
                    content_result["subject"],
                    content_result["content"],
                    "failed",
                    send_result.get("message"),
                    f"{frequency}_marketing"
                )
                
                return {"status": "error", "message": send_result.get("message")}
                
        except Exception as e:
            logger.error(f"Error sending email to {user.get('email', 'unknown')}: {e}")
            return {"status": "error", "message": str(e)}
    
    async def trigger_immediate_send(self, frequency: str = "both") -> Dict[str, Any]:
        """Trigger immediate email send for testing"""
        try:
            results = {"daily": None, "weekly": None}
            
            if frequency in ["daily", "both"]:
                await self._execute_daily_emails()
                results["daily"] = "executed"
            
            if frequency in ["weekly", "both"]:
                await self._execute_weekly_emails()
                results["weekly"] = "executed"
            
            return {
                "status": "success",
                "message": f"Immediate send triggered for {frequency}",
                "results": results
            }
            
        except Exception as e:
            logger.error(f"Error in immediate send: {e}")
            return {
                "status": "error",
                "message": f"Immediate send failed: {str(e)}"
            }
    
    async def get_status(self) -> Dict[str, Any]:
        """Get current scheduler status"""
        try:
            # Update job statuses
            for job_id, job_key in [(self.daily_job_id, "daily_job"), (self.weekly_job_id, "weekly_job")]:
                try:
                    job = self.scheduler.get_job(job_id)
                    if job:
                        self._job_status[job_key]["status"] = "active"
                        self._job_status[job_key]["next_run"] = job.next_run_time.isoformat() if job.next_run_time else None
                    else:
                        self._job_status[job_key]["status"] = "stopped"
                        self._job_status[job_key]["next_run"] = None
                except:
                    self._job_status[job_key]["status"] = "stopped"
                    self._job_status[job_key]["next_run"] = None
            
            # Count active jobs
            active_jobs = sum(1 for job in self._job_status.values() 
                             if isinstance(job, dict) and job.get("status") == "active")
            
            self._job_status["active_jobs"] = active_jobs
            self._job_status["last_updated"] = datetime.utcnow().isoformat()
            self._job_status["system_status"] = "running" if self.scheduler.running else "stopped"
            
            return self._job_status
            
        except Exception as e:
            logger.error(f"Error getting scheduler status: {e}")
            return {
                "status": "error",
                "message": f"Failed to get status: {str(e)}"
            }
    
    async def _update_job_status(self):
        """Update job status in database"""
        try:
            async with get_db_session() as session:
                # Update or create scheduled job records
                for job_key, job_data in self._job_status.items():
                    if isinstance(job_data, dict) and "status" in job_data:
                        job_id = self.daily_job_id if job_key == "daily_job" else self.weekly_job_id
                        frequency = "daily" if job_key == "daily_job" else "weekly"
                        
                        # Check if job record exists
                        existing_job = session.query(ScheduledJob).filter(
                            ScheduledJob.job_id == job_id
                        ).first()
                        
                        if existing_job:
                            # Update existing
                            existing_job.is_active = job_data["status"] == "active"
                            if job_data.get("next_run"):
                                existing_job.next_run = datetime.fromisoformat(job_data["next_run"].replace('Z', '+00:00'))
                            if job_data.get("last_run"):
                                existing_job.last_run = datetime.fromisoformat(job_data["last_run"].replace('Z', '+00:00'))
                            existing_job.updated_at = datetime.utcnow()
                        else:
                            # Create new
                            new_job = ScheduledJob(
                                job_id=job_id,
                                job_type=f"{frequency}_email",
                                frequency=frequency,
                                is_active=job_data["status"] == "active",
                                next_run=datetime.fromisoformat(job_data["next_run"].replace('Z', '+00:00')) if job_data.get("next_run") else datetime.utcnow() + timedelta(days=1),
                                metadata={"job_key": job_key}
                            )
                            session.add(new_job)
                
                session.commit()
                
        except Exception as e:
            logger.error(f"Error updating job status in database: {e}")
    
    async def modify_job(self, job_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Modify job parameters"""
        try:
            # This is a placeholder for job modification functionality
            # Can be extended to modify schedule times, frequencies, etc.
            
            return {
                "status": "success",
                "message": f"Job {job_id} modification not yet implemented",
                "parameters": parameters
            }
            
        except Exception as e:
            logger.error(f"Error modifying job {job_id}: {e}")
            return {
                "status": "error",
                "message": f"Failed to modify job: {str(e)}"
            }
    
    async def get_user_email_history(self, user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """Get email history for a specific user"""
        try:
            async with get_db_session() as session:
                from models import EmailHistory
                
                history = session.query(EmailHistory).filter(
                    EmailHistory.user_id == user_id
                ).order_by(EmailHistory.sent_at.desc()).limit(limit).all()
                
                return [{
                    "id": record.id,
                    "subject": record.subject,
                    "status": record.status,
                    "email_type": record.email_type,
                    "sent_at": record.sent_at.isoformat(),
                    "error_message": record.error_message
                } for record in history]
                
        except Exception as e:
            logger.error(f"Error getting email history for user {user_id}: {e}")
            return []
    
    async def get_system_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics"""
        try:
            async with get_db_session() as session:
                from models import EmailHistory, User
                from sqlalchemy import func
                from datetime import datetime, timedelta
                
                # Get metrics for the last 24 hours
                yesterday = datetime.utcnow() - timedelta(days=1)
                
                # Email statistics
                emails_sent_24h = session.query(EmailHistory).filter(
                    EmailHistory.sent_at >= yesterday,
                    EmailHistory.status == "sent"
                ).count()
                
                emails_failed_24h = session.query(EmailHistory).filter(
                    EmailHistory.sent_at >= yesterday,
                    EmailHistory.status == "failed"
                ).count()
                
                # User statistics
                total_users = session.query(User).count()
                verified_users = session.query(User).filter(User.is_verified == True).count()
                active_daily = session.query(User).filter(
                    User.email_frequency == "daily",
                    User.is_verified == True,
                    User.is_active == True
                ).count()
                
                active_weekly = session.query(User).filter(
                    User.email_frequency == "weekly",
                    User.is_verified == True,
                    User.is_active == True
                ).count()
                
                return {
                    "email_metrics": {
                        "sent_24h": emails_sent_24h,
                        "failed_24h": emails_failed_24h,
                        "success_rate": (emails_sent_24h / (emails_sent_24h + emails_failed_24h)) * 100 if (emails_sent_24h + emails_failed_24h) > 0 else 0
                    },
                    "user_metrics": {
                        "total_users": total_users,
                        "verified_users": verified_users,
                        "active_daily": active_daily,
                        "active_weekly": active_weekly
                    },
                    "scheduler_status": await self.get_status(),
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
