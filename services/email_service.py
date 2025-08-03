"""
Email Service for sending emails via SMTP
"""
import asyncio
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, Optional
import os
from datetime import datetime

from database.connection import get_db_session
from models import EmailHistory
from utils.validation import validate_email

logger = logging.getLogger(__name__)

class EmailService:
    """Service for sending emails using SMTP"""
    
    def __init__(self):
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587
        self.email_address = os.getenv("SMTP_EMAIL", "")
        self.email_password = os.getenv("SMTP_PASSWORD", "")
        
        if not self.email_address or not self.email_password:
            logger.warning("SMTP credentials not found in environment variables")
    
    async def send_email(
        self, 
        to_email: str, 
        subject: str, 
        content: str,
        email_type: str = "marketing"
    ) -> Dict[str, Any]:
        """Send email asynchronously"""
        try:
            # Validate email address
            if not validate_email(to_email):
                return {
                    "status": "error",
                    "message": "Invalid email address format"
                }
            
            # Prepare email
            msg = MIMEMultipart()
            msg['From'] = self.email_address
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add content
            if email_type == "verification":
                html_content = self._format_verification_email(content)
            else:
                html_content = self._format_marketing_email(content)
            
            msg.attach(MIMEText(html_content, 'html'))
            
            # Send email in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, 
                self._send_smtp_email, 
                msg, 
                to_email
            )
            
            # Log email history
            await self._log_email_history(
                to_email, 
                subject, 
                content, 
                result.get("status", "failed"),
                result.get("error"),
                email_type
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Error sending email to {to_email}: {e}")
            await self._log_email_history(
                to_email, 
                subject, 
                content, 
                "failed", 
                str(e), 
                email_type
            )
            return {
                "status": "error",
                "message": f"Failed to send email: {str(e)}"
            }
    
    def _send_smtp_email(self, msg: MIMEMultipart, to_email: str) -> Dict[str, Any]:
        """Send email via SMTP (synchronous, runs in thread pool)"""
        try:
            # Create SMTP session
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()  # Enable TLS
            server.login(self.email_address, self.email_password)
            
            # Send email
            text = msg.as_string()
            server.sendmail(self.email_address, to_email, text)
            server.quit()
            
            logger.info(f"Email sent successfully to {to_email}")
            return {
                "status": "success",
                "message": f"Email sent successfully to {to_email}"
            }
            
        except smtplib.SMTPAuthenticationError:
            error_msg = "SMTP authentication failed. Check email credentials."
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "error": "authentication_failed"
            }
            
        except smtplib.SMTPRecipientsRefused:
            error_msg = f"Recipient {to_email} was refused by the server."
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "error": "recipient_refused"
            }
            
        except smtplib.SMTPException as e:
            error_msg = f"SMTP error occurred: {str(e)}"
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "error": "smtp_error"
            }
            
        except Exception as e:
            error_msg = f"Unexpected error sending email: {str(e)}"
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "error": "unexpected_error"
            }
    
    def _format_verification_email(self, content: str) -> str:
        """Format verification email as HTML"""
        html_template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Email Verification</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #28a745; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #f8f9fa; }}
                .code {{ font-size: 24px; font-weight: bold; color: #007bff; text-align: center; padding: 20px; background-color: white; border: 2px dashed #007bff; margin: 20px 0; }}
                .footer {{ padding: 20px; text-align: center; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🐔 Poultry Market Newsletter</h1>
                </div>
                <div class="content">
                    {content.replace(chr(10), '<br>')}
                </div>
                <div class="footer">
                    <p>This is an automated message from Poultry Market Newsletter.<br>
                    If you didn't request this verification, please ignore this email.</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html_template
    
    def _format_marketing_email(self, content: str) -> str:
        """Format marketing email as HTML"""
        # Convert basic markdown-like formatting to HTML
        formatted_content = content.replace('\n', '<br>')
        formatted_content = formatted_content.replace('**', '<strong>').replace('**', '</strong>')
        formatted_content = formatted_content.replace('*', '<em>').replace('*', '</em>')
        
        html_template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Poultry Market Newsletter</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #28a745; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #ffffff; }}
                .highlight {{ background-color: #e8f5e8; padding: 15px; border-left: 4px solid #28a745; margin: 15px 0; }}
                .footer {{ padding: 20px; text-align: center; color: #666; font-size: 12px; background-color: #f8f9fa; }}
                h2 {{ color: #28a745; }}
                h3 {{ color: #007bff; }}
                .cta {{ background-color: #007bff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 15px 0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🐔 Poultry Market Newsletter</h1>
                    <p>Your Source for Poultry Farming Excellence in Kenya</p>
                </div>
                <div class="content">
                    {formatted_content}
                </div>
                <div class="footer">
                    <p><strong>Poultry Market Newsletter</strong><br>
                    Supporting Kenyan Poultry Farmers with Expert Insights</p>
                    <p>To update your preferences or unsubscribe, please contact us.<br>
                    This email was sent to you because you subscribed to our newsletter.</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html_template
    
    async def _log_email_history(
        self,
        to_email: str,
        subject: str,
        content: str,
        status: str,
        error_message: Optional[str] = None,
        email_type: str = "marketing"
    ):
        """Log email sending history to database"""
        try:
            async with get_db_session() as session:
                # Find user by email (if exists)
                from models import User
                user = session.query(User).filter(User.email == to_email).first()
                
                if user:
                    email_history = EmailHistory(
                        user_id=user.id,
                        subject=subject,
                        content=content[:1000],  # Truncate content for storage
                        status=status,
                        error_message=error_message,
                        email_type=email_type
                    )
                    session.add(email_history)
                    session.commit()
                    
        except Exception as e:
            logger.error(f"Error logging email history: {e}")
    
    async def send_bulk_emails(self, email_list: list) -> Dict[str, Any]:
        """Send emails to multiple recipients"""
        try:
            results = {
                "sent": 0,
                "failed": 0,
                "errors": []
            }
            
            # Process emails in batches to avoid overwhelming the SMTP server
            batch_size = 10
            for i in range(0, len(email_list), batch_size):
                batch = email_list[i:i + batch_size]
                
                # Send batch concurrently
                tasks = []
                for email_data in batch:
                    task = self.send_email(
                        email_data["to_email"],
                        email_data["subject"],
                        email_data["content"],
                        email_data.get("email_type", "marketing")
                    )
                    tasks.append(task)
                
                # Wait for batch to complete
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results
                for j, result in enumerate(batch_results):
                    if isinstance(result, Exception):
                        results["failed"] += 1
                        results["errors"].append(f"{batch[j]['to_email']}: {str(result)}")
                    elif result.get("status") == "success":
                        results["sent"] += 1
                    else:
                        results["failed"] += 1
                        results["errors"].append(f"{batch[j]['to_email']}: {result.get('message', 'Unknown error')}")
                
                # Small delay between batches
                if i + batch_size < len(email_list):
                    await asyncio.sleep(1)
            
            return {
                "status": "completed",
                "results": results,
                "message": f"Bulk email completed: {results['sent']} sent, {results['failed']} failed"
            }
            
        except Exception as e:
            logger.error(f"Error in bulk email sending: {e}")
            return {
                "status": "error",
                "message": f"Bulk email failed: {str(e)}",
                "results": {"sent": 0, "failed": 0, "errors": []}
            }
    
    async def test_smtp_connection(self) -> Dict[str, Any]:
        """Test SMTP connection and credentials"""
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, self._test_smtp_sync)
            return result
            
        except Exception as e:
            logger.error(f"Error testing SMTP connection: {e}")
            return {
                "status": "error",
                "message": f"SMTP test failed: {str(e)}"
            }
    
    def _test_smtp_sync(self) -> Dict[str, Any]:
        """Test SMTP connection synchronously"""
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email_address, self.email_password)
            server.quit()
            
            return {
                "status": "success",
                "message": "SMTP connection successful"
            }
            
        except smtplib.SMTPAuthenticationError:
            return {
                "status": "error",
                "message": "SMTP authentication failed. Check credentials."
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": f"SMTP connection failed: {str(e)}"
            }
    
    def format_verification_code_email(self, code: str) -> Dict[str, str]:
        """Format verification code email"""
        subject = "Verify Your Email - Poultry Market Newsletter"
        
        content = f"""
        <div style="text-align: center; padding: 20px;">
            <h2>Welcome to Poultry Market Newsletter!</h2>
            <p>To complete your subscription, please use this verification code:</p>
            <div class="code">{code}</div>
            <p>This code will expire in 10 minutes.</p>
            <p>If you didn't request this subscription, please ignore this email.</p>
        </div>
        """
        
        return {"subject": subject, "content": content}
    
    def format_welcome_email(self, preferences: Dict[str, Any]) -> Dict[str, str]:
        """Format welcome email"""
        topics = preferences.get("topics", [])
        frequency = preferences.get("frequency", "weekly")
        
        subject = "Welcome to Poultry Market Newsletter!"
        
        content = f"""
        <div style="padding: 20px;">
            <h2>Welcome to Poultry Market Newsletter!</h2>
            <p>Thank you for subscribing. Here's what you can expect:</p>
            
            <div class="highlight">
                <h3>Your Subscription Details:</h3>
                <p><strong>📧 Email Frequency:</strong> {frequency.title()}</p>
                <p><strong>🎯 Your Selected Topics:</strong> {', '.join(topics) if topics else 'General poultry farming'}</p>
            </div>
            
            <h3>You'll receive personalized content about:</h3>
            <ul>
                <li>Latest poultry farming techniques</li>
                <li>Market prices and trends in Kenya</li>
                <li>Disease prevention and health tips</li>
                <li>Feed management strategies</li>
                <li>Equipment recommendations</li>
            </ul>
            
            <p>Your first newsletter will arrive according to your chosen schedule.</p>
            
            <div style="text-align: center; margin: 30px 0;">
                <p><strong>Welcome aboard!</strong> 🎉</p>
            </div>
        </div>
        """
        
        return {"subject": subject, "content": content}
