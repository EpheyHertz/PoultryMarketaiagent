"""
Document Processor Service for handling PDF, DOCX, and text files
"""
import asyncio
import logging
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
import tempfile

# Document processing libraries
import PyPDF2
import fitz  # PyMuPDF
from docx import Document as DocxDocument

from database.connection import get_db_session
from models import Document, Topic
from services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

class DocumentProcessor:
    """Service for processing and storing documents"""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.supported_extensions = {'.pdf', '.docx', '.txt'}
        
        # Create documents directory if it doesn't exist
        os.makedirs("documents", exist_ok=True)
    
    async def process_documents_directory(self, directory_path: str) -> Dict[str, Any]:
        """Process all documents in a directory"""
        try:
            directory = Path(directory_path)
            if not directory.exists():
                logger.info(f"Documents directory {directory_path} does not exist, creating it")
                directory.mkdir(parents=True, exist_ok=True)
                return {
                    "status": "success",
                    "message": "Documents directory created",
                    "processed": 0,
                    "failed": 0
                }
            
            results = {
                "processed": 0,
                "failed": 0,
                "errors": []
            }
            
            # Get all supported files
            files_to_process = []
            for ext in self.supported_extensions:
                files_to_process.extend(directory.glob(f"*{ext}"))
            
            if not files_to_process:
                logger.info(f"No supported documents found in {directory_path}")
                return {
                    "status": "success",
                    "message": "No documents to process",
                    "processed": 0,
                    "failed": 0
                }
            
            # Process files
            for file_path in files_to_process:
                try:
                    result = await self.process_single_document(str(file_path))
                    if result.get("status") == "success":
                        results["processed"] += 1
                    else:
                        results["failed"] += 1
                        results["errors"].append(f"{file_path.name}: {result.get('message', 'Unknown error')}")
                        
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append(f"{file_path.name}: {str(e)}")
                    logger.error(f"Error processing {file_path}: {e}")
            
            return {
                "status": "success",
                "message": f"Processed {results['processed']} documents, {results['failed']} failed",
                "results": results
            }
            
        except Exception as e:
            logger.error(f"Error processing documents directory: {e}")
            return {
                "status": "error",
                "message": f"Failed to process documents: {str(e)}"
            }
    
    async def process_single_document(self, file_path: str) -> Dict[str, Any]:
        """Process a single document file"""
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                return {
                    "status": "error",
                    "message": f"File not found: {file_path}"
                }
            
            if file_path.suffix.lower() not in self.supported_extensions:
                return {
                    "status": "error",
                    "message": f"Unsupported file type: {file_path.suffix}"
                }
            
            # Check if already processed
            async with get_db_session() as session:
                existing_doc = session.query(Document).filter(
                    Document.file_path == str(file_path)
                ).first()
                
                if existing_doc:
                    logger.info(f"Document already processed: {file_path.name}")
                    return {
                        "status": "skipped",
                        "message": "Document already processed",
                        "document_id": existing_doc.id
                    }
            
            # Extract content based on file type
            content_data = await self._extract_content(file_path)
            
            if not content_data.get("content"):
                return {
                    "status": "error",
                    "message": "No content extracted from document"
                }
            
            # Store document in database
            doc_id = await self._store_document(file_path, content_data)
            
            # Generate and store embeddings
            await self._process_embeddings(doc_id, content_data["content"])
            
            return {
                "status": "success",
                "message": f"Document processed successfully: {file_path.name}",
                "document_id": doc_id
            }
            
        except Exception as e:
            logger.error(f"Error processing document {file_path}: {e}")
            return {
                "status": "error",
                "message": f"Failed to process document: {str(e)}"
            }
    
    async def _extract_content(self, file_path: Path) -> Dict[str, Any]:
        """Extract content from document based on file type"""
        try:
            file_extension = file_path.suffix.lower()
            
            if file_extension == '.pdf':
                return await self._extract_pdf_content(file_path)
            elif file_extension == '.docx':
                return await self._extract_docx_content(file_path)
            elif file_extension == '.txt':
                return await self._extract_txt_content(file_path)
            else:
                raise ValueError(f"Unsupported file extension: {file_extension}")
                
        except Exception as e:
            logger.error(f"Error extracting content from {file_path}: {e}")
            return {"content": "", "title": file_path.stem, "metadata": {}}
    
    async def _extract_pdf_content(self, file_path: Path) -> Dict[str, Any]:
        """Extract content from PDF file"""
        content = ""
        title = file_path.stem
        metadata = {}
        
        try:
            # Try PyMuPDF first (better for complex PDFs)
            doc = fitz.open(str(file_path))
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                content += page.get_text()
            
            # Extract metadata
            metadata = {
                "page_count": len(doc),
                "creator": doc.metadata.get("creator", ""),
                "producer": doc.metadata.get("producer", ""),
                "title": doc.metadata.get("title", title)
            }
            
            if doc.metadata.get("title"):
                title = doc.metadata["title"]
            
            doc.close()
            
        except Exception as e:
            logger.warning(f"PyMuPDF failed for {file_path}, trying PyPDF2: {e}")
            
            # Fallback to PyPDF2
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    
                    for page in pdf_reader.pages:
                        content += page.extract_text()
                    
                    metadata = {
                        "page_count": len(pdf_reader.pages),
                        "extractor": "PyPDF2"
                    }
                    
            except Exception as e2:
                logger.error(f"Both PDF extractors failed for {file_path}: {e2}")
                content = f"Error extracting PDF content: {str(e2)}"
        
        return {
            "content": content.strip(),
            "title": title,
            "metadata": metadata
        }
    
    async def _extract_docx_content(self, file_path: Path) -> Dict[str, Any]:
        """Extract content from DOCX file"""
        try:
            doc = DocxDocument(str(file_path))
            
            content = ""
            for paragraph in doc.paragraphs:
                content += paragraph.text + "\n"
            
            # Extract table content
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        content += cell.text + " "
                    content += "\n"
            
            # Get document properties
            props = doc.core_properties
            title = props.title or file_path.stem
            
            metadata = {
                "title": props.title or "",
                "author": props.author or "",
                "subject": props.subject or "",
                "created": str(props.created) if props.created else "",
                "modified": str(props.modified) if props.modified else ""
            }
            
            return {
                "content": content.strip(),
                "title": title,
                "metadata": metadata
            }
            
        except Exception as e:
            logger.error(f"Error extracting DOCX content from {file_path}: {e}")
            return {
                "content": f"Error extracting DOCX content: {str(e)}",
                "title": file_path.stem,
                "metadata": {}
            }
    
    async def _extract_txt_content(self, file_path: Path) -> Dict[str, Any]:
        """Extract content from text file"""
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'ascii']
            content = ""
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        content = file.read()
                    break
                except UnicodeDecodeError:
                    continue
            
            if not content:
                raise ValueError("Could not decode text file with any supported encoding")
            
            return {
                "content": content.strip(),
                "title": file_path.stem,
                "metadata": {
                    "encoding": encoding,
                    "size": len(content)
                }
            }
            
        except Exception as e:
            logger.error(f"Error extracting text content from {file_path}: {e}")
            return {
                "content": f"Error extracting text content: {str(e)}",
                "title": file_path.stem,
                "metadata": {}
            }
    
    async def _store_document(self, file_path: Path, content_data: Dict[str, Any]) -> int:
        """Store document in database"""
        try:
            async with get_db_session() as session:
                # Determine topic based on content keywords
                topic = await self._determine_topic(content_data["content"])
                
                document = Document(
                    filename=file_path.name,
                    file_path=str(file_path),
                    file_type=file_path.suffix[1:].lower(),  # Remove the dot
                    title=content_data["title"],
                    content=content_data["content"],
                    topic_id=topic.id if topic else None,
                    metadata=content_data["metadata"]
                )
                
                session.add(document)
                session.commit()
                session.refresh(document)
                
                logger.info(f"Stored document: {file_path.name} (ID: {document.id})")
                return document.id
                
        except Exception as e:
            logger.error(f"Error storing document {file_path}: {e}")
            raise
    
    async def _determine_topic(self, content: str) -> Optional[object]:
        """Determine topic based on content keywords"""
        try:
            async with get_db_session() as session:
                topics = session.query(Topic).filter(Topic.is_active == True).all()
                
                content_lower = content.lower()
                
                for topic in topics:
                    if topic.keywords:
                        for keyword in topic.keywords:
                            if keyword.lower() in content_lower:
                                return topic
                
                # Create general topic if no match
                general_topic = session.query(Topic).filter(Topic.name == "general").first()
                if not general_topic:
                    general_topic = Topic(
                        name="general",
                        description="General poultry farming content",
                        keywords=["poultry", "chicken", "farming", "agriculture"]
                    )
                    session.add(general_topic)
                    session.commit()
                
                return general_topic
                
        except Exception as e:
            logger.error(f"Error determining topic: {e}")
            return None
    
    async def _process_embeddings(self, doc_id: int, content: str):
        """Generate and store embeddings for document"""
        try:
            # Split content into chunks for better embedding
            chunks = self._split_content(content)
            
            for i, chunk in enumerate(chunks):
                if len(chunk.strip()) < 50:  # Skip very short chunks
                    continue
                
                # Generate embedding
                embedding = await self.embedding_service.get_embedding(chunk)
                
                if embedding:
                    # Store in ChromaDB
                    await self.embedding_service.store_embedding(
                        text=chunk,
                        embedding=embedding,
                        metadata={
                            "doc_id": doc_id,
                            "chunk_id": i,
                            "type": "document_chunk"
                        }
                    )
            
            logger.info(f"Generated embeddings for document {doc_id} ({len(chunks)} chunks)")
            
        except Exception as e:
            logger.error(f"Error processing embeddings for document {doc_id}: {e}")
    
    def _split_content(self, content: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split content into overlapping chunks"""
        if len(content) <= chunk_size:
            return [content]
        
        chunks = []
        start = 0
        
        while start < len(content):
            end = start + chunk_size
            
            # Try to break at sentence boundaries
            if end < len(content):
                # Find the last sentence ending before the chunk limit
                for i in range(end, start, -1):
                    if content[i] in '.!?':
                        end = i + 1
                        break
            
            chunk = content[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
            if start >= len(content):
                break
        
        return chunks
    
    async def reprocess_document(self, doc_id: int) -> Dict[str, Any]:
        """Reprocess an existing document"""
        try:
            async with get_db_session() as session:
                document = session.query(Document).filter(Document.id == doc_id).first()
                
                if not document:
                    return {
                        "status": "error",
                        "message": "Document not found"
                    }
                
                file_path = Path(document.file_path)
                
                if not file_path.exists():
                    return {
                        "status": "error",
                        "message": "Document file not found on disk"
                    }
                
                # Extract content again
                content_data = await self._extract_content(file_path)
                
                # Update document
                document.content = content_data["content"]
                document.title = content_data["title"]
                document.metadata = content_data["metadata"]
                document.processed_at = datetime.utcnow()
                
                session.commit()
                
                # Regenerate embeddings
                # First, remove old embeddings
                await self.embedding_service.delete_document_embeddings(doc_id)
                
                # Generate new embeddings
                await self._process_embeddings(doc_id, content_data["content"])
                
                return {
                    "status": "success",
                    "message": f"Document {doc_id} reprocessed successfully"
                }
                
        except Exception as e:
            logger.error(f"Error reprocessing document {doc_id}: {e}")
            return {
                "status": "error",
                "message": f"Failed to reprocess document: {str(e)}"
            }
    
    async def delete_document(self, doc_id: int) -> Dict[str, Any]:
        """Delete a document and its embeddings"""
        try:
            async with get_db_session() as session:
                document = session.query(Document).filter(Document.id == doc_id).first()
                
                if not document:
                    return {
                        "status": "error",
                        "message": "Document not found"
                    }
                
                # Delete embeddings
                await self.embedding_service.delete_document_embeddings(doc_id)
                
                # Delete from database
                session.delete(document)
                session.commit()
                
                return {
                    "status": "success",
                    "message": f"Document {doc_id} deleted successfully"
                }
                
        except Exception as e:
            logger.error(f"Error deleting document {doc_id}: {e}")
            return {
                "status": "error",
                "message": f"Failed to delete document: {str(e)}"
            }
    
    async def get_processing_stats(self) -> Dict[str, Any]:
        """Get document processing statistics"""
        try:
            async with get_db_session() as session:
                total_docs = session.query(Document).count()
                
                # Count by file type
                pdf_count = session.query(Document).filter(Document.file_type == "pdf").count()
                docx_count = session.query(Document).filter(Document.file_type == "docx").count()
                txt_count = session.query(Document).filter(Document.file_type == "txt").count()
                
                # Count by topic
                topic_stats = {}
                topics = session.query(Topic).all()
                for topic in topics:
                    count = session.query(Document).filter(Document.topic_id == topic.id).count()
                    topic_stats[topic.name] = count
                
                return {
                    "total_documents": total_docs,
                    "by_type": {
                        "pdf": pdf_count,
                        "docx": docx_count,
                        "txt": txt_count
                    },
                    "by_topic": topic_stats,
                    "status": "success"
                }
                
        except Exception as e:
            logger.error(f"Error getting processing stats: {e}")
            return {
                "status": "error",
                "message": f"Failed to get stats: {str(e)}"
            }
