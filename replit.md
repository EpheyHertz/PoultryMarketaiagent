# Poultry Market AI Agent System

## Overview

The Poultry Market AI Agent System is a comprehensive multi-agent AI platform designed to provide personalized newsletter services for poultry farmers and enthusiasts in Kenya. The system uses LangGraph to orchestrate multiple specialized agents that handle email verification, preference collection, content generation, scheduling, and delivery.

The platform combines AI-powered content generation using Google Gemini, document retrieval through RAG (Retrieval-Augmented Generation), web search capabilities, and automated email scheduling to deliver relevant, timely information about poultry farming topics including breeding, feed management, disease prevention, market prices, and business management.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Multi-Agent Architecture
The system implements a sophisticated multi-agent architecture using LangGraph for orchestration:

- **Supervisor Agent**: Main coordinator that manages the conversation flow and delegates tasks to specialized agents
- **Verification Agent**: Handles email verification processes with 6-digit codes
- **Preference Agent**: Collects user preferences for topics and email frequency
- **Email Agent**: Generates personalized email content using AI
- **RAG Agent**: Retrieves relevant information from the document knowledge base
- **Search Agent**: Performs web searches for current information
- **Storage Agent**: Manages database operations and user data persistence
- **Schedule Agent**: Handles automated email scheduling and job management

### Backend Technology Stack
- **Framework**: FastAPI for REST API endpoints
- **AI/ML**: Google Gemini 2.5 Flash for content generation and natural language processing
- **Database**: PostgreSQL with SQLAlchemy ORM for data persistence
- **Vector Database**: ChromaDB for document embeddings and similarity search
- **Scheduler**: APScheduler for automated email job management
- **Email Service**: SMTP-based email delivery system

### Data Storage and Management
- **User Management**: Stores user accounts, preferences, and verification status
- **Topic System**: Predefined topics (breeding, feed management, disease prevention, etc.) with many-to-many user relationships
- **Document Processing**: Supports PDF, DOCX, and text file processing with vector embeddings
- **Email History**: Tracks all sent emails for analytics and compliance
- **Scheduled Jobs**: Manages daily and weekly email delivery schedules
- **Chat Management**: Thread-based conversation storage with message history
- **Memory Management**: In-memory conversation context with database persistence

### Content Generation Pipeline
The system employs a multi-source content generation approach:
1. **RAG Integration**: Retrieves relevant information from processed documents using vector similarity search
2. **Web Search**: Fetches current market information and trends using Tavily API
3. **AI Synthesis**: Combines retrieved information with user preferences to generate personalized content
4. **Template System**: Structures content into professional newsletter format with subject lines and body content

### Authentication and Security
- **Email-based Verification**: 6-digit verification codes with expiration times
- **User State Management**: Tracks user verification status and preferences
- **Input Validation**: Comprehensive validation for emails, verification codes, and user inputs
- **Environment-based Configuration**: Secure API key management through environment variables

## Chat API and Thread Management

### Conversation System
- **Thread-based Memory**: Each conversation has a unique thread ID for continuity
- **User Context Tracking**: Maintains conversation history and user preferences across sessions
- **Multi-Agent Coordination**: Supervisor agent routes requests to specialized agents
- **Real-time Responses**: WebSocket-ready architecture for instant messaging

### Marketing Email System
- **Daily Email Generation**: AI-powered content promoting poultry farming and business resources
- **Weekly Newsletter**: Comprehensive guides with business promotion and community links
- **Business Promotion**: Integrated marketing for:
  - Website: https://poultrymarketke.vercel.app
  - WhatsApp Group: https://chat.whatsapp.com/IbiitCQgb1KB4Aowo23nBQ?mode=ac_t
  - Facebook Group: https://www.facebook.com/groups/4228746564014783/?ref=share&mibextid=NSMWBT
  - WhatsApp Channel: https://whatsapp.com/channel/0029Vb6ZKYi4dTnHKXcni644

### API Endpoints
- **POST /api/chat/message**: Send message to AI agent with optional thread ID and email
- **GET /api/chat/threads**: Retrieve user's conversation threads
- **GET /api/chat/thread/{thread_id}/messages**: Get message history for specific thread
- **DELETE /api/chat/thread/{thread_id}**: Delete conversation thread and messages

## External Dependencies

### AI and ML Services
- **Google Gemini API**: Primary AI service for content generation and natural language processing
- **Hugging Face API**: Backup embedding service using sentence-transformers/all-MiniLM-L6-v2 model
- **Tavily Search API**: Web search capabilities for current information retrieval (optional)

### Database and Storage
- **PostgreSQL**: Primary database for user data, preferences, and system state
- **ChromaDB**: Vector database for document embeddings and similarity search operations

### Communication Services
- **SMTP Email Service**: Gmail SMTP for email delivery (configurable for other providers)
- **Email Validation**: Professional email address validation and formatting

### Document Processing
- **PyPDF2**: PDF text extraction capabilities
- **PyMuPDF (fitz)**: Advanced PDF processing for complex documents
- **python-docx**: Microsoft Word document processing

### Development and Deployment
- **LangGraph**: Agent orchestration and conversation flow management
- **LangChain**: AI framework integration and prompt templates
- **APScheduler**: Automated job scheduling for email delivery
- **Pydantic**: Data validation and settings management
- **SQLAlchemy**: Database ORM with async support