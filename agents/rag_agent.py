"""
RAG Agent for handling document retrieval and knowledge base queries
"""
import logging
from typing import Dict, Any, List, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import Settings
from services.embedding_service import EmbeddingService
from database.connection import get_db_session
from models import Document, Topic

logger = logging.getLogger(__name__)

class RAGAgent:
    """Agent responsible for document retrieval and knowledge base operations"""
    
    def __init__(self):
        self.settings = Settings()
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=self.settings.gemini_api_key,
            temperature=0.3
        )
        self.embedding_service = EmbeddingService()
    
    async def query_documents(self, query: str, user_preferences: Dict[str, Any] = None) -> Dict[str, Any]:
        """Query documents from the knowledge base using RAG"""
        try:
            # Enhance query with user context
            enhanced_query = await self._enhance_query_with_context(query, user_preferences)
            
            # Retrieve relevant documents
            relevant_docs = await self._retrieve_relevant_documents(enhanced_query, user_preferences)
            
            if not relevant_docs:
                return {
                    "content": "I don't have specific documents about that topic in my knowledge base. Let me search for current information online.",
                    "status": "no_documents"
                }
            
            # Generate response using retrieved documents
            response = await self._generate_rag_response(enhanced_query, relevant_docs, user_preferences)
            
            return {
                "content": response,
                "documents_used": len(relevant_docs),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error in RAG query: {e}")
            return {
                "content": "I encountered an error while searching our document library. Please try again.",
                "status": "error"
            }
    
    async def _enhance_query_with_context(self, query: str, user_preferences: Dict[str, Any] = None) -> str:
        """Enhance query with user preferences and context"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            system_prompt = """You are a query enhancement specialist for poultry farming documents.
            
            Enhance the user's query to better match document content by:
            1. Adding relevant keywords related to poultry farming
            2. Including the user's preferred topics: {topics}
            3. Making it more specific for document retrieval
            4. Adding synonyms and related terms
            
            Original query: {query}
            
            Return only the enhanced query for better document matching.
            """
            
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=system_prompt.format(
                    topics=", ".join(topics) if topics else "general poultry farming",
                    query=query
                ))
            ])
            
            response = await self.llm.ainvoke(prompt.format_messages())
            return response.content.strip()
            
        except Exception as e:
            logger.error(f"Error enhancing query: {e}")
            return query
    
    async def _retrieve_relevant_documents(
        self, 
        query: str, 
        user_preferences: Dict[str, Any] = None,
        max_docs: int = 5
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant documents using vector similarity"""
        try:
            # Get query embedding
            query_embedding = await self.embedding_service.get_embedding(query)
            
            if not query_embedding:
                logger.warning("Could not get query embedding")
                return await self._fallback_document_retrieval(query, user_preferences, max_docs)
            
            # Search ChromaDB for similar documents
            similar_docs = await self.embedding_service.similarity_search(
                query_embedding, 
                max_results=max_docs
            )
            
            if not similar_docs:
                return await self._fallback_document_retrieval(query, user_preferences, max_docs)
            
            # Get document details from database
            document_details = []
            async with get_db_session() as session:
                for doc_data in similar_docs:
                    doc_id = doc_data.get("metadata", {}).get("doc_id")
                    if doc_id:
                        doc = session.query(Document).filter(Document.id == doc_id).first()
                        if doc:
                            document_details.append({
                                "id": doc.id,
                                "title": doc.title or doc.filename,
                                "content": doc.content[:2000],  # Limit content length
                                "file_type": doc.file_type,
                                "similarity_score": doc_data.get("score", 0),
                                "metadata": doc.metadata or {}
                            })
            
            return document_details
            
        except Exception as e:
            logger.error(f"Error retrieving documents: {e}")
            return await self._fallback_document_retrieval(query, user_preferences, max_docs)
    
    async def _fallback_document_retrieval(
        self, 
        query: str, 
        user_preferences: Dict[str, Any] = None,
        max_docs: int = 5
    ) -> List[Dict[str, Any]]:
        """Fallback document retrieval using text search"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            async with get_db_session() as session:
                # Build query for text search
                query_lower = query.lower()
                search_terms = query_lower.split()
                
                # Start with base query
                query_builder = session.query(Document)
                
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
                    "similarity_score": 0.5,  # Default score for fallback
                    "metadata": doc.metadata or {}
                } for doc in docs]
                
        except Exception as e:
            logger.error(f"Error in fallback document retrieval: {e}")
            return []
    
    async def _generate_rag_response(
        self, 
        query: str, 
        documents: List[Dict[str, Any]], 
        user_preferences: Dict[str, Any] = None
    ) -> str:
        """Generate response using retrieved documents"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            # Prepare document context
            doc_context = "\n\n".join([
                f"Document: {doc['title']}\n"
                f"Type: {doc['file_type']}\n"
                f"Content: {doc['content'][:1500]}..."
                for doc in documents[:3]  # Limit to top 3 documents
            ])
            
            system_prompt = """You are a knowledgeable poultry farming expert in Kenya.
            
            Based on the documents provided, answer the user's question comprehensively.
            
            User's query: {query}
            User's interests: {topics}
            
            Document context:
            {doc_context}
            
            Guidelines:
            1. Focus on information from the provided documents
            2. Relate to the user's specific interests when possible
            3. Provide practical, actionable advice
            4. If documents don't fully answer the question, acknowledge this
            5. Structure the response clearly with relevant headings if needed
            6. Include specific details and examples from the documents
            
            Generate a helpful, comprehensive response based on the document knowledge.
            """
            
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=system_prompt.format(
                    query=query,
                    topics=", ".join(topics) if topics else "general poultry farming",
                    doc_context=doc_context
                ))
            ])
            
            response = await self.llm.ainvoke(prompt.format_messages())
            
            # Add document source information
            source_info = f"\n\n📚 **Sources**: Information from {len(documents)} document(s) in our knowledge base"
            if documents:
                doc_titles = [doc['title'] for doc in documents[:3]]
                source_info += f": {', '.join(doc_titles)}"
            
            return response.content + source_info
            
        except Exception as e:
            logger.error(f"Error generating RAG response: {e}")
            return "I found relevant documents but encountered an error processing them. Please try rephrasing your question."
    
    async def get_document_summary(self, doc_id: int) -> Dict[str, Any]:
        """Get a summary of a specific document"""
        try:
            async with get_db_session() as session:
                doc = session.query(Document).filter(Document.id == doc_id).first()
                
                if not doc:
                    return {
                        "content": "Document not found.",
                        "status": "not_found"
                    }
                
                # Generate summary using LLM
                system_prompt = """You are a document summarizer for poultry farming content.
                
                Create a comprehensive summary of this document that includes:
                1. Main topics covered
                2. Key insights and recommendations
                3. Practical applications for poultry farmers
                4. Important statistics or data points if present
                
                Document Title: {title}
                Document Type: {file_type}
                Document Content: {content}
                
                Generate a well-structured summary that helps users understand the document's value.
                """
                
                prompt = ChatPromptTemplate.from_messages([
                    SystemMessage(content=system_prompt.format(
                        title=doc.title or doc.filename,
                        file_type=doc.file_type,
                        content=doc.content[:3000]  # Limit for summarization
                    ))
                ])
                
                response = await self.llm.ainvoke(prompt.format_messages())
                
                return {
                    "content": response.content,
                    "document_title": doc.title or doc.filename,
                    "document_type": doc.file_type,
                    "status": "success"
                }
                
        except Exception as e:
            logger.error(f"Error getting document summary: {e}")
            return {
                "content": "I encountered an error while summarizing the document.",
                "status": "error"
            }
    
    async def list_available_topics(self) -> Dict[str, Any]:
        """List all available topics in the knowledge base"""
        try:
            async with get_db_session() as session:
                topics = session.query(Topic).filter(Topic.is_active == True).all()
                
                topic_list = []
                for topic in topics:
                    doc_count = session.query(Document).filter(Document.topic_id == topic.id).count()
                    topic_list.append({
                        "name": topic.name,
                        "description": topic.description,
                        "document_count": doc_count,
                        "keywords": topic.keywords or []
                    })
                
                if not topic_list:
                    return {
                        "content": "No topics are currently available in the knowledge base.",
                        "status": "empty"
                    }
                
                # Format topic list for user
                content = "📚 **Available Topics in Knowledge Base:**\n\n"
                for topic in topic_list:
                    content += f"**{topic['name']}**\n"
                    if topic['description']:
                        content += f"   {topic['description']}\n"
                    content += f"   Documents: {topic['document_count']}\n\n"
                
                return {
                    "content": content,
                    "topics": topic_list,
                    "status": "success"
                }
                
        except Exception as e:
            logger.error(f"Error listing topics: {e}")
            return {
                "content": "I encountered an error while retrieving topic information.",
                "status": "error"
            }
