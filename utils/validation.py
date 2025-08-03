"""
Validation utilities for the application
"""
import re
import logging
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from email_validator import validate_email as email_validator_validate, EmailNotValidError

logger = logging.getLogger(__name__)

def validate_email(email: str) -> bool:
    """Validate email address format"""
    try:
        if not email or not isinstance(email, str):
            return False
        
        # Basic regex check first
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            return False
        
        # Use email-validator for more thorough validation (but be more lenient)
        try:
            email_validator_validate(email)
            return True
        except EmailNotValidError:
            # Allow common domain patterns even if validator is strict
            if re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
                return True
            return False
            
    except Exception as e:
        logger.error(f"Error validating email {email}: {e}")
        return False

def validate_verification_code(code: str) -> bool:
    """Validate 6-digit verification code"""
    try:
        if not code or not isinstance(code, str):
            return False
        
        # Check if it's exactly 6 digits
        return bool(re.match(r'^\d{6}$', code.strip()))
        
    except Exception as e:
        logger.error(f"Error validating verification code: {e}")
        return False

def validate_frequency(frequency: str) -> bool:
    """Validate email frequency setting"""
    valid_frequencies = ["daily", "weekly"]
    return isinstance(frequency, str) and frequency.lower() in valid_frequencies

def validate_topics(topics: List[str]) -> Dict[str, Any]:
    """Validate topic list"""
    try:
        if not isinstance(topics, list):
            return {
                "valid": False,
                "errors": ["Topics must be a list"]
            }
        
        valid_topics = {
            "breeding", "feed_management", "disease_prevention", 
            "market_prices", "equipment", "business_management",
            "processing", "organic_farming", "regulations", "technology"
        }
        
        errors = []
        valid_topic_list = []
        
        for topic in topics:
            if not isinstance(topic, str):
                errors.append(f"Topic must be string, got {type(topic)}")
                continue
                
            topic = topic.strip().lower()
            if topic in valid_topics:
                valid_topic_list.append(topic)
            else:
                errors.append(f"Invalid topic: {topic}")
        
        # Check for duplicates
        if len(valid_topic_list) != len(set(valid_topic_list)):
            errors.append("Duplicate topics found")
            valid_topic_list = list(set(valid_topic_list))
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "valid_topics": valid_topic_list,
            "invalid_count": len(topics) - len(valid_topic_list)
        }
        
    except Exception as e:
        logger.error(f"Error validating topics: {e}")
        return {
            "valid": False,
            "errors": [f"Validation error: {str(e)}"]
        }

def validate_user_preferences(preferences: Dict[str, Any]) -> Dict[str, Any]:
    """Validate complete user preferences"""
    try:
        errors = []
        warnings = []
        
        # Validate frequency
        frequency = preferences.get("frequency")
        if not frequency:
            errors.append("Frequency is required")
        elif not validate_frequency(frequency):
            errors.append("Invalid frequency. Must be 'daily' or 'weekly'")
        
        # Validate topics
        topics = preferences.get("topics", [])
        topic_validation = validate_topics(topics)
        
        if not topic_validation["valid"]:
            errors.extend(topic_validation["errors"])
        
        if topic_validation.get("invalid_count", 0) > 0:
            warnings.append(f"{topic_validation['invalid_count']} invalid topics were ignored")
        
        # Check if at least one topic is selected
        valid_topics = topic_validation.get("valid_topics", [])
        if len(valid_topics) == 0:
            warnings.append("No valid topics selected. General topics will be used.")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "validated_preferences": {
                "frequency": frequency,
                "topics": valid_topics
            }
        }
        
    except Exception as e:
        logger.error(f"Error validating user preferences: {e}")
        return {
            "valid": False,
            "errors": [f"Preference validation error: {str(e)}"]
        }

def validate_search_query(query: str) -> Dict[str, Any]:
    """Validate search query"""
    try:
        if not query or not isinstance(query, str):
            return {
                "valid": False,
                "errors": ["Query is required and must be a string"]
            }
        
        query = query.strip()
        
        errors = []
        warnings = []
        
        # Check length
        if len(query) < 3:
            errors.append("Query must be at least 3 characters long")
        
        if len(query) > 500:
            errors.append("Query must be less than 500 characters")
        
        # Check for potentially harmful content
        suspicious_patterns = [
            r'<script', r'javascript:', r'vbscript:', r'onload=', 
            r'onerror=', r'eval\(', r'document\.cookie'
        ]
        
        for pattern in suspicious_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                errors.append("Query contains potentially harmful content")
                break
        
        # Check for SQL injection patterns
        sql_patterns = [
            r"union\s+select", r"drop\s+table", r"delete\s+from",
            r"insert\s+into", r"update\s+set", r"exec\s*\("
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                errors.append("Query contains potentially harmful SQL patterns")
                break
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "cleaned_query": query
        }
        
    except Exception as e:
        logger.error(f"Error validating search query: {e}")
        return {
            "valid": False,
            "errors": [f"Query validation error: {str(e)}"]
        }

def validate_file_upload(filename: str, file_content: bytes = None) -> Dict[str, Any]:
    """Validate file upload"""
    try:
        errors = []
        warnings = []
        
        if not filename:
            errors.append("Filename is required")
            return {
                "valid": False,
                "errors": errors
            }
        
        # Check file extension
        allowed_extensions = {'.pdf', '.docx', '.txt'}
        file_extension = os.path.splitext(filename.lower())[1]
        
        if file_extension not in allowed_extensions:
            errors.append(f"File type {file_extension} not allowed. Allowed types: {', '.join(allowed_extensions)}")
        
        # Check filename for security issues
        if '..' in filename or '/' in filename or '\\' in filename:
            errors.append("Filename contains invalid characters")
        
        # Check file size if content provided
        if file_content:
            max_size = 10 * 1024 * 1024  # 10MB
            if len(file_content) > max_size:
                errors.append(f"File size ({len(file_content)} bytes) exceeds maximum allowed size ({max_size} bytes)")
            
            if len(file_content) == 0:
                errors.append("File is empty")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "file_extension": file_extension,
            "file_size": len(file_content) if file_content else None
        }
        
    except Exception as e:
        logger.error(f"Error validating file upload: {e}")
        return {
            "valid": False,
            "errors": [f"File validation error: {str(e)}"]
        }

def validate_api_request(data: Dict[str, Any], required_fields: List[str] = None) -> Dict[str, Any]:
    """Validate API request data"""
    try:
        errors = []
        warnings = []
        
        if not isinstance(data, dict):
            errors.append("Request data must be a dictionary")
            return {
                "valid": False,
                "errors": errors
            }
        
        # Check required fields
        if required_fields:
            for field in required_fields:
                if field not in data:
                    errors.append(f"Required field '{field}' is missing")
                elif data[field] is None or data[field] == "":
                    errors.append(f"Required field '{field}' cannot be empty")
        
        # Check for excessively large payloads
        import json
        try:
            json_size = len(json.dumps(data))
            max_size = 1024 * 1024  # 1MB
            
            if json_size > max_size:
                errors.append(f"Request payload too large ({json_size} bytes)")
        except:
            warnings.append("Could not determine request payload size")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
        
    except Exception as e:
        logger.error(f"Error validating API request: {e}")
        return {
            "valid": False,
            "errors": [f"Request validation error: {str(e)}"]
        }

def sanitize_input(input_str: str, max_length: int = 1000) -> str:
    """Sanitize user input"""
    try:
        if not isinstance(input_str, str):
            return ""
        
        # Remove null bytes
        sanitized = input_str.replace('\x00', '')
        
        # Strip whitespace
        sanitized = sanitized.strip()
        
        # Truncate if too long
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        # Remove control characters except common ones
        allowed_chars = '\n\r\t'
        sanitized = ''.join(char for char in sanitized 
                           if char.isprintable() or char in allowed_chars)
        
        return sanitized
        
    except Exception as e:
        logger.error(f"Error sanitizing input: {e}")
        return ""

def validate_pagination(page: int = 1, limit: int = 10, max_limit: int = 100) -> Dict[str, Any]:
    """Validate pagination parameters"""
    try:
        errors = []
        
        # Validate page
        if not isinstance(page, int) or page < 1:
            errors.append("Page must be a positive integer")
            page = 1
        
        # Validate limit
        if not isinstance(limit, int) or limit < 1:
            errors.append("Limit must be a positive integer")
            limit = 10
        elif limit > max_limit:
            errors.append(f"Limit cannot exceed {max_limit}")
            limit = max_limit
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "page": page,
            "limit": limit,
            "offset": (page - 1) * limit
        }
        
    except Exception as e:
        logger.error(f"Error validating pagination: {e}")
        return {
            "valid": False,
            "errors": [f"Pagination validation error: {str(e)}"],
            "page": 1,
            "limit": 10,
            "offset": 0
        }

def validate_datetime_range(start_date: str = None, end_date: str = None) -> Dict[str, Any]:
    """Validate datetime range"""
    try:
        errors = []
        warnings = []
        
        start_dt = None
        end_dt = None
        
        # Parse start date
        if start_date:
            try:
                start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            except ValueError:
                errors.append("Invalid start date format. Use ISO format (YYYY-MM-DDTHH:MM:SS)")
        
        # Parse end date
        if end_date:
            try:
                end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            except ValueError:
                errors.append("Invalid end date format. Use ISO format (YYYY-MM-DDTHH:MM:SS)")
        
        # Validate range
        if start_dt and end_dt:
            if start_dt >= end_dt:
                errors.append("Start date must be before end date")
            
            # Check if range is too large (more than 1 year)
            if (end_dt - start_dt).days > 365:
                warnings.append("Date range is very large (>1 year)")
        
        # Check if dates are in the future
        now = datetime.now()
        if start_dt and start_dt > now:
            warnings.append("Start date is in the future")
        
        if end_dt and end_dt > now:
            warnings.append("End date is in the future")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "start_date": start_dt,
            "end_date": end_dt
        }
        
    except Exception as e:
        logger.error(f"Error validating datetime range: {e}")
        return {
            "valid": False,
            "errors": [f"Datetime validation error: {str(e)}"]
        }

# Validation decorators
def validate_email_required(func):
    """Decorator to validate email parameter"""
    def wrapper(*args, **kwargs):
        email = kwargs.get('email') or (args[0] if args else None)
        if not email or not validate_email(email):
            raise ValueError("Valid email address is required")
        return func(*args, **kwargs)
    return wrapper

def validate_non_empty_string(param_name: str):
    """Decorator to validate non-empty string parameter"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            value = kwargs.get(param_name)
            if not value or not isinstance(value, str) or not value.strip():
                raise ValueError(f"{param_name} must be a non-empty string")
            return func(*args, **kwargs)
        return wrapper
    return decorator
