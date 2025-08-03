"""
Logging configuration and utilities
"""
import logging
import logging.handlers
import os
import sys
from datetime import datetime
from typing import Optional

def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    app_name: str = "PoultryMarketAI"
):
    """Set up application logging"""
    
    # Convert string log level to logging constant
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (if specified)
    if log_file:
        try:
            # Create log directory if it doesn't exist
            log_dir = os.path.dirname(log_file)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir)
            
            # Rotating file handler
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5
            )
            file_handler.setLevel(numeric_level)
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)
            
        except Exception as e:
            logging.error(f"Failed to set up file logging: {e}")
    
    # Set specific logger levels
    _configure_specific_loggers()
    
    # Log startup message
    logging.info(f"{app_name} logging initialized - Level: {log_level}")

def _configure_specific_loggers():
    """Configure specific loggers with appropriate levels"""
    
    # Reduce noise from third-party libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)
    logging.getLogger("multipart").setLevel(logging.WARNING)
    
    # LangChain and LangGraph loggers
    logging.getLogger("langchain").setLevel(logging.WARNING)
    logging.getLogger("langgraph").setLevel(logging.INFO)
    logging.getLogger("langchain_core").setLevel(logging.WARNING)
    logging.getLogger("langchain_google_genai").setLevel(logging.WARNING)
    
    # Database loggers
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)
    logging.getLogger("alembic").setLevel(logging.INFO)
    
    # ChromaDB logger
    logging.getLogger("chromadb").setLevel(logging.WARNING)
    
    # FastAPI and Uvicorn
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("fastapi").setLevel(logging.INFO)
    
    # APScheduler
    logging.getLogger("apscheduler").setLevel(logging.INFO)

class ContextLogger:
    """Logger with additional context information"""
    
    def __init__(self, name: str, context: dict = None):
        self.logger = logging.getLogger(name)
        self.context = context or {}
    
    def _format_message(self, message: str) -> str:
        """Add context to log message"""
        if self.context:
            context_str = " | ".join([f"{k}={v}" for k, v in self.context.items()])
            return f"{message} | {context_str}"
        return message
    
    def debug(self, message: str, **kwargs):
        self.logger.debug(self._format_message(message), **kwargs)
    
    def info(self, message: str, **kwargs):
        self.logger.info(self._format_message(message), **kwargs)
    
    def warning(self, message: str, **kwargs):
        self.logger.warning(self._format_message(message), **kwargs)
    
    def error(self, message: str, **kwargs):
        self.logger.error(self._format_message(message), **kwargs)
    
    def critical(self, message: str, **kwargs):
        self.logger.critical(self._format_message(message), **kwargs)

def get_logger(name: str, context: dict = None) -> ContextLogger:
    """Get a context-aware logger"""
    return ContextLogger(name, context)

class LogCapture:
    """Context manager to capture log messages for testing"""
    
    def __init__(self, logger_name: str = None, level: int = logging.INFO):
        self.logger_name = logger_name
        self.level = level
        self.handler = None
        self.messages = []
    
    def __enter__(self):
        # Create memory handler
        self.handler = logging.handlers.MemoryHandler(capacity=1000)
        self.handler.setLevel(self.level)
        
        # Add to logger
        if self.logger_name:
            logger = logging.getLogger(self.logger_name)
        else:
            logger = logging.getLogger()
        
        logger.addHandler(self.handler)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        # Remove handler and collect messages
        if self.logger_name:
            logger = logging.getLogger(self.logger_name)
        else:
            logger = logging.getLogger()
        
        logger.removeHandler(self.handler)
        
        # Extract messages
        self.messages = [record.getMessage() for record in self.handler.buffer]
    
    def get_messages(self) -> list:
        """Get captured log messages"""
        return self.messages

def log_function_call(func_name: str, args: tuple = None, kwargs: dict = None):
    """Log function call details"""
    logger = logging.getLogger("function_calls")
    
    # Build argument string
    arg_parts = []
    if args:
        arg_parts.extend([str(arg) for arg in args])
    if kwargs:
        arg_parts.extend([f"{k}={v}" for k, v in kwargs.items()])
    
    arg_str = ", ".join(arg_parts)
    logger.debug(f"Calling {func_name}({arg_str})")

def log_performance(func_name: str, duration: float, success: bool = True):
    """Log function performance metrics"""
    logger = logging.getLogger("performance")
    
    status = "SUCCESS" if success else "FAILED"
    logger.info(f"Performance: {func_name} - {duration:.3f}s - {status}")

class TimedLogger:
    """Context manager for timing operations"""
    
    def __init__(self, operation_name: str, logger_name: str = "performance"):
        self.operation_name = operation_name
        self.logger = logging.getLogger(logger_name)
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        self.logger.debug(f"Starting: {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (datetime.now() - self.start_time).total_seconds()
        
        if exc_type is None:
            self.logger.info(f"Completed: {self.operation_name} in {duration:.3f}s")
        else:
            self.logger.error(f"Failed: {self.operation_name} after {duration:.3f}s - {exc_val}")

def setup_structured_logging():
    """Set up structured logging for production"""
    import json
    
    class JSONFormatter(logging.Formatter):
        def format(self, record):
            log_entry = {
                "timestamp": datetime.fromtimestamp(record.created).isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "module": record.module,
                "function": record.funcName,
                "line": record.lineno
            }
            
            # Add exception info if present
            if record.exc_info:
                log_entry["exception"] = self.formatException(record.exc_info)
            
            return json.dumps(log_entry)
    
    # Apply JSON formatter to all handlers
    json_formatter = JSONFormatter()
    
    for handler in logging.getLogger().handlers:
        handler.setFormatter(json_formatter)

def get_log_stats() -> dict:
    """Get logging statistics"""
    try:
        # Get all loggers
        loggers = [logging.getLogger(name) for name in logging.getLogger().manager.loggerDict]
        loggers.append(logging.getLogger())  # Add root logger
        
        # Count handlers and their levels
        handler_count = 0
        handler_types = {}
        levels = {}
        
        for logger in loggers:
            for handler in logger.handlers:
                handler_count += 1
                handler_type = type(handler).__name__
                handler_types[handler_type] = handler_types.get(handler_type, 0) + 1
                
                level_name = logging.getLevelName(handler.level)
                levels[level_name] = levels.get(level_name, 0) + 1
        
        return {
            "total_loggers": len(loggers),
            "total_handlers": handler_count,
            "handler_types": handler_types,
            "handler_levels": levels,
            "root_level": logging.getLevelName(logging.getLogger().level)
        }
        
    except Exception as e:
        return {"error": f"Failed to get log stats: {str(e)}"}

# Convenience functions
def info(message: str):
    """Quick info log"""
    logging.info(message)

def error(message: str):
    """Quick error log"""
    logging.error(message)

def debug(message: str):
    """Quick debug log"""
    logging.debug(message)

def warning(message: str):
    """Quick warning log"""
    logging.warning(message)
