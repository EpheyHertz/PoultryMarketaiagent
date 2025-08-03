"""
Alternative entry point for the Poultry Market AI Agent System
This can be used as an alternative to main.py for different deployment scenarios
"""
import asyncio
import logging
import os
import sys
from pathlib import Path

# Add the current directory to Python path to ensure imports work
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

from main import app, lifespan
from config.settings import Settings
from utils.logger import setup_logging

def setup_application():
    """Setup application configuration and logging"""
    try:
        # Load settings
        settings = Settings()
        
        # Setup logging
        setup_logging(
            log_level=settings.log_level,
            log_file=settings.log_file,
            app_name=settings.app_name
        )
        
        logger = logging.getLogger(__name__)
        logger.info(f"Starting {settings.app_name} v{settings.app_version}")
        
        # Validate configuration
        missing_settings = settings.validate_required_settings()
        if missing_settings:
            logger.error("Missing required configuration:")
            for setting in missing_settings:
                logger.error(f"  - {setting}")
            sys.exit(1)
        
        # Log environment info
        env_info = settings.get_environment_info()
        logger.info(f"Environment: {env_info}")
        
        return settings
        
    except Exception as e:
        print(f"Failed to setup application: {e}")
        sys.exit(1)

def run_server(settings: Settings):
    """Run the FastAPI server"""
    try:
        import uvicorn
        
        logger = logging.getLogger(__name__)
        logger.info(f"Starting server on {settings.host}:{settings.port}")
        
        # Run the server
        uvicorn.run(
            "main:app",
            host=settings.host,
            port=settings.port,
            reload=False,  # Disable reload in production
            log_level=settings.log_level.lower(),
            access_log=True,
            server_header=False,
            date_header=False
        )
        
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)

async def run_async_server(settings: Settings):
    """Run the FastAPI server with async context"""
    try:
        import uvicorn
        
        logger = logging.getLogger(__name__)
        logger.info(f"Starting async server on {settings.host}:{settings.port}")
        
        # Create uvicorn config
        config = uvicorn.Config(
            app="main:app",
            host=settings.host,
            port=settings.port,
            reload=False,
            log_level=settings.log_level.lower(),
            access_log=True,
            server_header=False,
            date_header=False
        )
        
        # Create and run server
        server = uvicorn.Server(config)
        await server.serve()
        
    except KeyboardInterrupt:
        logger.info("Async server stopped by user")
    except Exception as e:
        logger.error(f"Async server error: {e}")
        sys.exit(1)

def health_check():
    """Perform basic health check"""
    try:
        from database.connection import test_connection
        from services.scheduler_service import SchedulerService
        
        logger = logging.getLogger(__name__)
        logger.info("Performing health check...")
        
        # Test database connection
        try:
            asyncio.run(test_connection())
            logger.info("✓ Database connection: OK")
        except Exception as e:
            logger.error(f"✗ Database connection: FAILED - {e}")
            return False
        
        # Test scheduler service
        try:
            scheduler = SchedulerService()
            logger.info("✓ Scheduler service: OK")
        except Exception as e:
            logger.error(f"✗ Scheduler service: FAILED - {e}")
            return False
        
        logger.info("Health check completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return False

def run_migrations():
    """Run database migrations"""
    try:
        from database.migrations import run_migrations, check_migration_status
        
        logger = logging.getLogger(__name__)
        logger.info("Running database migrations...")
        
        # Check current status
        status = check_migration_status()
        logger.info(f"Migration status: {status}")
        
        # Run migrations
        asyncio.run(run_migrations())
        logger.info("Migrations completed successfully")
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        sys.exit(1)

def run_document_processing():
    """Process documents in the documents directory"""
    try:
        from services.document_processor import DocumentProcessor
        
        logger = logging.getLogger(__name__)
        logger.info("Processing documents...")
        
        processor = DocumentProcessor()
        result = asyncio.run(processor.process_documents_directory("documents/"))
        
        logger.info(f"Document processing completed: {result}")
        
    except Exception as e:
        logger.error(f"Document processing failed: {e}")
        sys.exit(1)

def show_help():
    """Show help information"""
    help_text = """
Poultry Market AI Agent System

Usage: python app.py [COMMAND]

Commands:
  run           Start the web server (default)
  async         Start the web server with async context
  health        Perform health check
  migrate       Run database migrations
  docs          Process documents in documents/ directory
  help          Show this help message

Environment Variables:
  DATABASE_URL          - PostgreSQL connection string
  GEMINI_API_KEY       - Google Gemini API key
  HUGGINGFACE_API_KEY  - Hugging Face API key
  TAVILY_API_KEY       - Tavily search API key
  SMTP_EMAIL           - Gmail address for sending emails
  SMTP_PASSWORD        - Gmail app password

Examples:
  python app.py                    # Start the server
  python app.py run               # Start the server
  python app.py health            # Check system health
  python app.py migrate           # Run database migrations
  python app.py docs              # Process documents

For more information, see the README.md file.
"""
    print(help_text)

def main():
    """Main entry point"""
    try:
        # Get command line argument
        command = sys.argv[1] if len(sys.argv) > 1 else "run"
        
        if command in ["help", "-h", "--help"]:
            show_help()
            return
        
        # Setup application for all commands except help
        settings = setup_application()
        
        # Execute command
        if command == "run":
            run_server(settings)
        elif command == "async":
            asyncio.run(run_async_server(settings))
        elif command == "health":
            success = health_check()
            sys.exit(0 if success else 1)
        elif command == "migrate":
            run_migrations()
        elif command == "docs":
            run_document_processing()
        else:
            print(f"Unknown command: {command}")
            print("Use 'python app.py help' for available commands")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\nApplication stopped by user")
    except Exception as e:
        print(f"Application error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
