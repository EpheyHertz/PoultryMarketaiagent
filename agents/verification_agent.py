"""
Verification Agent for handling email verification processes
"""
import re
import random
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import Settings
from database.connection import get_db_session
from models import User, VerificationCode
from services.email_service import EmailService
from agents.email_agent import EmailAgent

logger = logging.getLogger(__name__)

class VerificationAgent:
    """Agent responsible for email verification processes"""
    
    def __init__(self):
        self.settings = Settings()
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=self.settings.gemini_api_key,
            temperature=0.1  # Low temperature for consistent email extraction
        )
        self.email_service = EmailService()
        self.email_agent = EmailAgent()
    
    async def collect_email(self, user_message: str) -> Dict[str, Any]:
        """Extract and validate email from user message"""
        try:
            # Use regex to find email patterns
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, user_message)
            
            if emails:
                email = emails[0].lower()
                
                # Validate email format more thoroughly
                if self._is_valid_email(email):
                    return {
                        "email": email,
                        "message": f"Great! I found your email: {email}. I'll send you a verification code shortly.",
                        "status": "success"
                    }
                else:
                    return {
                        "message": "The email format doesn't look quite right. Please provide a valid email address.",
                        "status": "invalid_format"
                    }
            else:
                # Use LLM to ask for email if not found
                system_prompt = """You are helping users subscribe to a poultry market newsletter in Kenya.
                The user's message doesn't contain a clear email address.
                Respond in a friendly, conversational way asking them to provide their email address.
                Keep it brief and encouraging."""
                
                prompt = ChatPromptTemplate.from_messages([
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_message)
                ])
                
                response = await self.llm.ainvoke(prompt.format_messages())
                
                return {
                    "message": response.content,
                    "status": "email_needed"
                }
                
        except Exception as e:
            logger.error(f"Error collecting email: {e}")
            return {
                "message": "I encountered an error while processing your email. Please try again with your email address.",
                "status": "error"
            }
    
    def _is_valid_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    async def send_verification_code(self, email: str) -> Dict[str, Any]:
        """Generate and send verification code"""
        try:
            async with get_db_session() as session:
                # Check if user already exists
                existing_user = session.query(User).filter(User.email == email).first()
                
                if existing_user and existing_user.is_verified:
                    return {
                        "message": "This email is already verified and subscribed to our newsletter!",
                        "status": "already_verified"
                    }
                
                # Generate 6-digit code
                code = str(random.randint(100000, 999999))
                
                # Create or update user
                if not existing_user:
                    user = User(email=email)
                    session.add(user)
                    session.flush()  # Get the ID
                else:
                    user = existing_user
                
                # Store verification code
                verification = VerificationCode(
                    user_id=user.id,
                    code=code,
                    expires_at=datetime.utcnow() + timedelta(minutes=10)
                )
                session.add(verification)
                session.commit()
                
                # Generate and send verification email
                email_content = await self.email_agent.generate_verification_email(code)
                
                send_result = await self.email_service.send_email(
                    email,
                    email_content["subject"],
                    email_content["content"]
                )
                
                if send_result.get("status") == "success":
                    return {
                        "message": f"I've sent a 6-digit verification code to {email}. Please check your email and reply with the code to complete your subscription.",
                        "status": "code_sent"
                    }
                else:
                    return {
                        "message": "I couldn't send the verification email. Please check your email address and try again.",
                        "status": "send_failed"
                    }
                    
        except Exception as e:
            logger.error(f"Error sending verification code: {e}")
            return {
                "message": "I encountered an error while sending the verification code. Please try again.",
                "status": "error"
            }
    
    async def verify_code(self, email: str, user_message: str) -> Dict[str, Any]:
        """Verify the code provided by user"""
        try:
            # Extract code from message
            code = self._extract_code(user_message)
            
            if not code:
                return {
                    "message": "I couldn't find a valid 6-digit code in your message. Please provide the 6-digit verification code I sent to your email.",
                    "status": "code_not_found"
                }
            
            async with get_db_session() as session:
                # Find user and verification code
                user = session.query(User).filter(User.email == email).first()
                
                if not user:
                    return {
                        "message": "I couldn't find your email in our system. Please start the subscription process again.",
                        "status": "user_not_found"
                    }
                
                # Find valid verification code
                verification = session.query(VerificationCode).filter(
                    VerificationCode.user_id == user.id,
                    VerificationCode.code == code,
                    VerificationCode.is_used == False,
                    VerificationCode.expires_at > datetime.utcnow()
                ).first()
                
                if not verification:
                    return {
                        "message": "The verification code is invalid or has expired. Please request a new code.",
                        "status": "invalid_code"
                    }
                
                # Mark code as used and user as verified
                verification.is_used = True
                user.is_verified = True
                user.updated_at = datetime.utcnow()
                
                session.commit()
                
                return {
                    "message": "Perfect! Your email has been verified. Now let's set up your newsletter preferences.",
                    "status": "verified",
                    "verified": True
                }
                
        except Exception as e:
            logger.error(f"Error verifying code: {e}")
            return {
                "message": "I encountered an error while verifying your code. Please try again.",
                "status": "error"
            }
    
    def _extract_code(self, message: str) -> Optional[str]:
        """Extract 6-digit code from user message"""
        # Look for 6-digit numbers
        code_pattern = r'\b\d{6}\b'
        codes = re.findall(code_pattern, message)
        
        return codes[0] if codes else None
    
    async def resend_verification_code(self, email: str) -> Dict[str, Any]:
        """Resend verification code to user"""
        try:
            async with get_db_session() as session:
                user = session.query(User).filter(User.email == email).first()
                
                if not user:
                    return {
                        "message": "Email not found. Please start the subscription process again.",
                        "status": "user_not_found"
                    }
                
                if user.is_verified:
                    return {
                        "message": "Your email is already verified!",
                        "status": "already_verified"
                    }
                
                # Mark previous codes as used
                session.query(VerificationCode).filter(
                    VerificationCode.user_id == user.id,
                    VerificationCode.is_used == False
                ).update({"is_used": True})
                
                session.commit()
                
                # Send new code
                return await self.send_verification_code(email)
                
        except Exception as e:
            logger.error(f"Error resending verification code: {e}")
            return {
                "message": "I encountered an error while resending the code. Please try again.",
                "status": "error"
            }
