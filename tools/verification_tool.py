"""
Verification Tool for LangGraph agents
"""
import logging
import random
from datetime import datetime, timedelta
from typing import Dict, Any
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from database.connection import get_db_session
from models import User, VerificationCode
from services.email_service import EmailService

logger = logging.getLogger(__name__)

class VerificationInput(BaseModel):
    """Input schema for verification tool"""
    email: str = Field(description="Email address to send verification code to")

class VerificationTool(BaseTool):
    """Tool for sending email verification codes"""
    
    name: str = "send_verification_code"
    description: str = "Send a 6-digit verification code to email address"
    args_schema: type[BaseModel] = VerificationInput
    
    def __init__(self):
        super().__init__()
        self.email_service = EmailService()
    
    async def _arun(self, email: str) -> Dict[str, Any]:
        """Send verification code asynchronously"""
        try:
            async with get_db_session() as session:
                # Check if user exists
                user = session.query(User).filter(User.email == email).first()
                
                if user and user.is_verified:
                    return {
                        "status": "already_verified",
                        "message": "Email is already verified"
                    }
                
                # Create user if doesn't exist
                if not user:
                    user = User(email=email)
                    session.add(user)
                    session.flush()
                
                # Generate 6-digit code
                code = str(random.randint(100000, 999999))
                
                # Store verification code
                verification = VerificationCode(
                    user_id=user.id,
                    code=code,
                    expires_at=datetime.utcnow() + timedelta(minutes=10)
                )
                session.add(verification)
                session.commit()
                
                # Send verification email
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
                
                result = await self.email_service.send_email(email, subject, content, "verification")
                
                if result.get("status") == "success":
                    return {
                        "status": "code_sent",
                        "message": f"Verification code sent to {email}",
                        "code": code  # For testing purposes only
                    }
                else:
                    return {
                        "status": "send_failed",
                        "message": "Failed to send verification email"
                    }
                    
        except Exception as e:
            logger.error(f"Error in verification tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to send verification code: {str(e)}"
            }
    
    def _run(self, email: str) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous verification not supported. Use async version."
        }

class CodeVerificationInput(BaseModel):
    """Input schema for code verification"""
    email: str = Field(description="Email address")
    code: str = Field(description="6-digit verification code")

class CodeVerificationTool(BaseTool):
    """Tool for verifying email codes"""
    
    name: str = "verify_email_code"
    description: str = "Verify a 6-digit email verification code"
    args_schema: type[BaseModel] = CodeVerificationInput
    
    async def _arun(self, email: str, code: str) -> Dict[str, Any]:
        """Verify code asynchronously"""
        try:
            async with get_db_session() as session:
                # Find user
                user = session.query(User).filter(User.email == email).first()
                
                if not user:
                    return {
                        "status": "user_not_found",
                        "message": "Email not found in system"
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
                        "status": "invalid_code",
                        "message": "Invalid or expired verification code"
                    }
                
                # Mark code as used and user as verified
                verification.is_used = True
                user.is_verified = True
                user.updated_at = datetime.utcnow()
                
                session.commit()
                
                return {
                    "status": "verified",
                    "message": "Email successfully verified",
                    "user_id": user.id
                }
                
        except Exception as e:
            logger.error(f"Error in code verification tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to verify code: {str(e)}"
            }
    
    def _run(self, email: str, code: str) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous code verification not supported. Use async version."
        }

class ResendCodeInput(BaseModel):
    """Input schema for resending verification code"""
    email: str = Field(description="Email address to resend code to")

class ResendCodeTool(BaseTool):
    """Tool for resending verification codes"""
    
    name: str = "resend_verification_code"
    description: str = "Resend verification code to email address"
    args_schema: type[BaseModel] = ResendCodeInput
    
    def __init__(self):
        super().__init__()
        self.verification_tool = VerificationTool()
    
    async def _arun(self, email: str) -> Dict[str, Any]:
        """Resend verification code asynchronously"""
        try:
            async with get_db_session() as session:
                user = session.query(User).filter(User.email == email).first()
                
                if not user:
                    return {
                        "status": "user_not_found",
                        "message": "Email not found. Please start subscription process again."
                    }
                
                if user.is_verified:
                    return {
                        "status": "already_verified",
                        "message": "Email is already verified"
                    }
                
                # Mark previous codes as used
                session.query(VerificationCode).filter(
                    VerificationCode.user_id == user.id,
                    VerificationCode.is_used == False
                ).update({"is_used": True})
                
                session.commit()
                
                # Send new verification code
                return await self.verification_tool._arun(email)
                
        except Exception as e:
            logger.error(f"Error in resend code tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to resend verification code: {str(e)}"
            }
    
    def _run(self, email: str) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous resend not supported. Use async version."
        }
