"""
Email Agent for handling email operations and content generation
"""
import logging
from typing import Dict, Any, List, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import Settings
from services.email_service import EmailService
from services.gemini_service import GeminiService

logger = logging.getLogger(__name__)

class EmailAgent:
    """Agent responsible for email content generation and sending"""
    
    def __init__(self):
        self.settings = Settings()
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=self.settings.gemini_api_key,
            temperature=0.7
        )
        self.email_service = EmailService()
        self.gemini_service = GeminiService()
    
    async def generate_marketing_content(
        self, 
        user_preferences: Dict[str, Any],
        rag_content: str = "",
        web_content: str = ""
    ) -> Dict[str, Any]:
        """Generate personalized marketing content based on user preferences"""
        try:
            topics = user_preferences.get("topics", [])
            frequency = user_preferences.get("frequency", "weekly")
            
            system_prompt = """You are an expert content creator for a Poultry Market in Kenya.
            
            Create engaging, informative marketing content for poultry farmers and enthusiasts.
            Focus on these user-selected topics: {topics}
            
            The email frequency is: {frequency}
            
            Use the following sources for accurate information:
            
            Document Knowledge Base:
            {rag_content}
            
            Current Web Information:
            {web_content}
            
            Create content that is:
            - Relevant to Kenyan poultry farmers
            - Practical and actionable
            - Engaging and informative
            - Focused on the user's selected topics
            - Appropriate for {frequency} frequency
            
            Include:
            - A compelling subject line
            - Main content with specific tips or insights
            - Current market trends if available
            - Call-to-action relevant to poultry farming
            
            Format as JSON with 'subject' and 'content' fields.
            """
            
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=system_prompt.format(
                    topics=", ".join(topics) if topics else "general poultry farming",
                    frequency=frequency,
                    rag_content=rag_content or "No specific documents available",
                    web_content=web_content or "No current web data available"
                ))
            ])
            
            response = await self.llm.ainvoke(prompt.format_messages())
            
            # Parse the response to extract subject and content
            content_data = self._parse_content_response(response.content)
            
            return {
                "subject": content_data.get("subject", "Poultry Market Update"),
                "content": content_data.get("content", response.content),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error generating marketing content: {e}")
            return {
                "subject": "Poultry Market Update",
                "content": "We're currently updating our content. Please check back soon for the latest poultry farming insights.",
                "status": "error",
                "error": str(e)
            }
    
    def _parse_content_response(self, response: str) -> Dict[str, str]:
        """Parse the LLM response to extract subject and content"""
        try:
            import json
            # Try to parse as JSON first
            data = json.loads(response)
            return data
        except json.JSONDecodeError:
            # If not JSON, extract manually
            lines = response.split('\n')
            subject = "Poultry Market Update"
            content = response
            
            for line in lines:
                if line.lower().startswith('subject:'):
                    subject = line.split(':', 1)[1].strip()
                    break
            
            return {"subject": subject, "content": content}
    
    async def send_email(self, to_email: str, subject: str, content: str) -> Dict[str, Any]:
        """Send email using the email service"""
        try:
            result = await self.email_service.send_email(to_email, subject, content)
            return result
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return {
                "status": "error",
                "message": f"Failed to send email: {str(e)}"
            }
    
    async def generate_verification_email(self, code: str) -> Dict[str, str]:
        """Generate verification email content"""
        subject = "Verify Your Email - Poultry Market Newsletter"
        
        content = f"""
        Welcome to Poultry Market Newsletter!
        
        To complete your subscription, please use this verification code:
        
        {code}
        
        This code will expire in 10 minutes.
        
        If you didn't request this subscription, please ignore this email.
        
        Best regards,
        Poultry Market Team
        """
        
        return {"subject": subject, "content": content}
    
    async def generate_welcome_email(self, preferences: Dict[str, Any]) -> Dict[str, str]:
        """Generate welcome email after successful subscription"""
        topics = preferences.get("topics", [])
        frequency = preferences.get("frequency", "weekly")
        
        subject = "Welcome to Poultry Market Newsletter!"
        
        content = f"""
        Welcome to Poultry Market Newsletter!
        
        Thank you for subscribing. Here's what you can expect:
        
        📧 Email Frequency: {frequency.title()}
        🎯 Your Selected Topics: {', '.join(topics) if topics else 'General poultry farming'}
        
        You'll receive personalized content about:
        - Latest poultry farming techniques
        - Market prices and trends in Kenya
        - Disease prevention and health tips
        - Feed management strategies
        - Equipment recommendations
        
        Your first newsletter will arrive according to your chosen schedule.
        
        Welcome aboard!
        
        Best regards,
        Poultry Market Team
        """
        
        return {"subject": subject, "content": content}
    
    async def send_bulk_emails(self, user_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Send bulk emails to multiple users with personalized content"""
        try:
            results = {
                "sent": 0,
                "failed": 0,
                "errors": []
            }
            
            for user in user_list:
                try:
                    email = user.get("email")
                    preferences = user.get("preferences", {})
                    
                    # Generate personalized content for this user
                    content_data = await self.generate_marketing_content(preferences)
                    
                    # Send the email
                    send_result = await self.send_email(
                        email,
                        content_data["subject"],
                        content_data["content"]
                    )
                    
                    if send_result.get("status") == "success":
                        results["sent"] += 1
                    else:
                        results["failed"] += 1
                        results["errors"].append(f"{email}: {send_result.get('message', 'Unknown error')}")
                        
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append(f"{user.get('email', 'unknown')}: {str(e)}")
            
            return {
                "status": "completed",
                "results": results
            }
            
        except Exception as e:
            logger.error(f"Error in bulk email sending: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
