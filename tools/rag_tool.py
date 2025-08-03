"""
RAG Tool for LangGraph agents
"""
import logging
from typing import Dict, Any, List, Optional
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from services.embedding_service import EmbeddingService
from database.connection import get_db_session
from models import Document, Topic
from sqlalchemy.orm import selectinload

logger = logging.getLogger(__name__)

class RAGQueryInput(BaseModel):
    """Input schema for RAG queries"""
    query: str = Field(description="Query to search in document knowledge base")
    max_docs: int = Field(default=5, description="Maximum number of documents to retrieve")
    user_preferences: Optional[Dict[str, Any]] = Field(default=None, description="User preferences for filtering")

class RAGTool(BaseTool):
    """Tool for querying documents using RAG"""
    
    name: str = "query_documents"
    description: str = "Search and retrieve information from the poultry farming document knowledge base"
    args_schema: type[BaseModel] = RAGQueryInput
    
    def __init__(self):
        super().__init__()
        self.embedding_service = EmbeddingService()
    
    async def _arun(
        self, 
        query: str, 
        max_docs: int = 5, 
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Query documents asynchronously"""
        try:
            # Get query embedding
            query_embedding = await self.embedding_service.get_embedding(query)
            
            if not query_embedding:
                # Fallback to text search
                documents = await self._text_search_fallback(query, user_preferences, max_docs)
            else:
                # Vector similarity search
                similar_docs = await self.embedding_service.similarity_search(
                    query_embedding, 
                    max_results=max_docs
                )
                documents = await self._get_document_details(similar_docs)
            
            if not documents:
                return {
                    "status": "no_documents",
                    "message": "No relevant documents found in knowledge base",
                    "query": query,
                    "documents": [],
                    "content": ""
                }
            
            # Format response content
            formatted_content = await self._format_document_response(query, documents, user_preferences)
            
            return {
                "status": "success",
                "message": f"Retrieved {len(documents)} relevant documents",
                "query": query,
                "documents": documents,
                "content": formatted_content,
                "document_count": len(documents)
            }
            
        except Exception as e:
            logger.error(f"Error in RAG tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to query documents: {str(e)}",
                "query": query,
                "documents": [],
                "content": "",
                "document_count": 0
            }
    
    async def _get_document_details(self, similar_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Get document details from database"""
        document_details = []
        
        try:
            async with get_db_session() as session:
                for doc_data in similar_docs:
                    doc_id = doc_data.get("metadata", {}).get("doc_id")
                    if doc_id:
                        doc = session.query(Document).options(
                            selectinload(Document.topic)
                        ).filter(Document.id == doc_id).first()
                        
                        if doc:
                            document_details.append({
                                "id": doc.id,
                                "title": doc.title or doc.filename,
                                "content": doc.content[:2000],  # Limit content length
                                "file_type": doc.file_type,
                                "topic": doc.topic.name if doc.topic else None,
                                "similarity_score": doc_data.get("score", 0),
                                "metadata": doc.metadata or {}
                            })
        except Exception as e:
            logger.error(f"Error getting document details: {e}")
        
        return document_details
    
    async def _text_search_fallback(
        self, 
        query: str, 
        user_preferences: Optional[Dict[str, Any]] = None,
        max_docs: int = 5
    ) -> List[Dict[str, Any]]:
        """Fallback text search when vector search fails"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            async with get_db_session() as session:
                # Build query for text search
                query_lower = query.lower()
                search_terms = query_lower.split()
                
                # Start with base query
                query_builder = session.query(Document).options(
                    selectinload(Document.topic)
                )
                
                # Filter by topics if user has preferences
                if topics:
                    topic_objects = session.query(Topic).filter(Topic.name.in_(topics)).all()
                    if topic_objects:
                        topic_ids = [topic.id for topic in topic_objects]
                        query_builder = query_builder.filter(Document.topic_id.in_(topic_ids))
                
                # Add text search conditions
                for term in search_terms:
                    query_builder = query_builder.filter(
                        (Document.content.ilike(f"%{term}%")) |
                        (Document.title.ilike(f"%{term}%"))
                    )
                
                docs = query_builder.limit(max_docs).all()
                
                return [{
                    "id": doc.id,
                    "title": doc.title or doc.filename,
                    "content": doc.content[:2000],
                    "file_type": doc.file_type,
                    "topic": doc.topic.name if doc.topic else None,
                    "similarity_score": 0.5,  # Default score for fallback
                    "metadata": doc.metadata or {}
                } for doc in docs]
                
        except Exception as e:
            logger.error(f"Error in text search fallback: {e}")
            return []
    
    async def _format_document_response(
        self, 
        query: str, 
        documents: List[Dict[str, Any]], 
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> str:
        """Format document response for user consumption"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            content = f"📚 **Information from Knowledge Base** (Query: {query})\n\n"
            
            for i, doc in enumerate(documents[:3], 1):  # Limit to top 3
                content += f"**{i}. {doc['title']}**\n"
                content += f"Type: {doc['file_type'].upper()}"
                
                if doc['topic']:
                    content += f" | Topic: {doc['topic']}"
                
                content += f"\n\n{doc['content'][:800]}...\n\n"
                content += "---\n\n"
            
            # Add source information
            content += f"📋 **Sources**: {len(documents)} document(s) from knowledge base"
            if len(documents) > 3:
                content += f" (showing top 3 of {len(documents)} results)"
            
            return content
            
        except Exception as e:
            logger.error(f"Error formatting document response: {e}")
            return "Error formatting document information."
    
    def _run(
        self, 
        query: str, 
        max_docs: int = 5, 
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous document query not supported. Use async version."
        }

class DocumentSummaryInput(BaseModel):
    """Input schema for document summary"""
    doc_id: int = Field(description="Document ID to summarize")

class DocumentSummaryTool(BaseTool):
    """Tool for getting document summaries"""
    
    name: str = "get_document_summary"
    description: str = "Get a summary of a specific document from the knowledge base"
    args_schema: type[BaseModel] = DocumentSummaryInput
    
    async def _arun(self, doc_id: int) -> Dict[str, Any]:
        """Get document summary asynchronously"""
        try:
            async with get_db_session() as session:
                doc = session.query(Document).options(
                    selectinload(Document.topic)
                ).filter(Document.id == doc_id).first()
                
                if not doc:
                    return {
                        "status": "not_found",
                        "message": "Document not found",
                        "doc_id": doc_id,
                        "summary": ""
                    }
                
                # Create summary from content
                summary = await self._create_document_summary(doc)
                
                return {
                    "status": "success",
                    "message": "Document summary generated",
                    "doc_id": doc_id,
                    "title": doc.title or doc.filename,
                    "file_type": doc.file_type,
                    "topic": doc.topic.name if doc.topic else None,
                    "summary": summary
                }
                
        except Exception as e:
            logger.error(f"Error in document summary tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to get document summary: {str(e)}",
                "doc_id": doc_id,
                "summary": ""
            }
    
    async def _create_document_summary(self, doc: Document) -> str:
        """Create a summary of the document"""
        try:
            content = doc.content[:1000] if doc.content else "No content available"
            
            summary = f"**{doc.title or doc.filename}**\n\n"
            summary += f"**Type**: {doc.file_type.upper()}\n"
            
            if doc.topic:
                summary += f"**Topic**: {doc.topic.name}\n"
            
            summary += f"**Content Preview**: {content}...\n\n"
            
            if doc.metadata:
                summary += f"**Additional Info**: {doc.metadata}\n"
            
            return summary
            
        except Exception as e:
            logger.error(f"Error creating document summary: {e}")
            return "Unable to create document summary."
    
    def _run(self, doc_id: int) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous document summary not supported. Use async version."
        }

class TopicListTool(BaseTool):
    """Tool for listing available topics"""
    
    name: str = "list_topics"
    description: str = "List all available topics in the knowledge base"
    
    async def _arun(self) -> Dict[str, Any]:
        """List topics asynchronously"""
        try:
            async with get_db_session() as session:
                topics = session.query(Topic).filter(Topic.is_active == True).all()
                
                topic_list = []
                for topic in topics:
                    doc_count = session.query(Document).filter(Document.topic_id == topic.id).count()
                    topic_list.append({
                        "id": topic.id,
                        "name": topic.name,
                        "description": topic.description,
                        "document_count": doc_count,
                        "keywords": topic.keywords or []
                    })
                
                if not topic_list:
                    return {
                        "status": "empty",
                        "message": "No topics available in knowledge base",
                        "topics": [],
                        "content": "No topics currently available in the knowledge base."
                    }
                
                # Format topic list for user
                content = "📚 **Available Topics in Knowledge Base:**\n\n"
                for topic in topic_list:
                    content += f"**{topic['name']}** ({topic['document_count']} documents)\n"
                    if topic['description']:
                        content += f"   {topic['description']}\n"
                    content += "\n"
                
                return {
                    "status": "success",
                    "message": f"Retrieved {len(topic_list)} topics",
                    "topics": topic_list,
                    "content": content,
                    "topic_count": len(topic_list)
                }
                
        except Exception as e:
            logger.error(f"Error in topic list tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to list topics: {str(e)}",
                "topics": [],
                "content": "",
                "topic_count": 0
            }
    
    def _run(self) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous topic listing not supported. Use async version."
        }
