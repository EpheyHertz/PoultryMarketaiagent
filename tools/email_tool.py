"""
Email Tool for LangGraph agents
"""
import logging
from typing import Dict, Any, List
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from services.email_service import EmailService

logger = logging.getLogger(__name__)

class EmailInput(BaseModel):
    """Input schema for email tool"""
    to_email: str = Field(description="Recipient email address")
    subject: str = Field(description="Email subject")
    content: str = Field(description="Email content/body")
    email_type: str = Field(default="marketing", description="Type of email (marketing, verification, notification)")

class EmailTool(BaseTool):
    """Tool for sending emails through the email service"""
    
    name: str = "send_email"
    description: str = "Send emails to users for marketing, verification, or notifications"
    args_schema: type[BaseModel] = EmailInput
    
    def __init__(self):
        super().__init__()
        self.email_service = EmailService()
    
    async def _arun(self, to_email: str, subject: str, content: str, email_type: str = "marketing") -> Dict[str, Any]:
        """Send email asynchronously"""
        try:
            result = await self.email_service.send_email(to_email, subject, content, email_type)
            return {
                "status": "success",
                "message": f"Email sent successfully to {to_email}",
                "result": result
            }
        except Exception as e:
            logger.error(f"Error in email tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to send email: {str(e)}"
            }
    
    def _run(self, to_email: str, subject: str, content: str, email_type: str = "marketing") -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous email sending not supported. Use async version."
        }

class BulkEmailInput(BaseModel):
    """Input schema for bulk email tool"""
    recipient_list: List[Dict[str, Any]] = Field(description="List of recipients with email and preferences")
    subject_template: str = Field(description="Email subject template")
    content_template: str = Field(description="Email content template")

class BulkEmailTool(BaseTool):
    """Tool for sending bulk emails"""
    
    name: str = "send_bulk_emails"
    description: str = "Send personalized emails to multiple recipients"
    args_schema: type[BaseModel] = BulkEmailInput
    
    def __init__(self):
        super().__init__()
        self.email_service = EmailService()
    
    async def _arun(self, recipient_list: List[Dict[str, Any]], subject_template: str, content_template: str) -> Dict[str, Any]:
        """Send bulk emails asynchronously"""
        try:
            results = {
                "sent": 0,
                "failed": 0,
                "errors": []
            }
            
            for recipient in recipient_list:
                try:
                    email = recipient.get("email")
                    preferences = recipient.get("preferences", {})
                    
                    # Personalize subject and content
                    personalized_subject = self._personalize_template(subject_template, preferences)
                    personalized_content = self._personalize_template(content_template, preferences)
                    
                    # Send email
                    result = await self.email_service.send_email(
                        email, 
                        personalized_subject, 
                        personalized_content
                    )
                    
                    if result.get("status") == "success":
                        results["sent"] += 1
                    else:
                        results["failed"] += 1
                        results["errors"].append(f"{email}: {result.get('message', 'Unknown error')}")
                        
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append(f"{recipient.get('email', 'unknown')}: {str(e)}")
            
            return {
                "status": "completed",
                "results": results,
                "message": f"Bulk email completed: {results['sent']} sent, {results['failed']} failed"
            }
            
        except Exception as e:
            logger.error(f"Error in bulk email tool: {e}")
            return {
                "status": "error",
                "message": f"Bulk email failed: {str(e)}"
            }
    
    def _personalize_template(self, template: str, preferences: Dict[str, Any]) -> str:
        """Personalize email template with user preferences"""
        try:
            # Simple template personalization
            topics = preferences.get("topics", [])
            frequency = preferences.get("frequency", "weekly")
            
            personalized = template.replace("{topics}", ", ".join(topics) if topics else "general poultry farming")
            personalized = personalized.replace("{frequency}", frequency)
            
            return personalized
            
        except Exception as e:
            logger.error(f"Error personalizing template: {e}")
            return template
    
    def _run(self, recipient_list: List[Dict[str, Any]], subject_template: str, content_template: str) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error", 
            "message": "Synchronous bulk email not supported. Use async version."
        }
