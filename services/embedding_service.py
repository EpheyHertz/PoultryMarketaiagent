"""
Embedding Service using Hugging Face API and ChromaDB
"""
import asyncio
import logging
import os
from typing import List, Dict, Any, Optional
import httpx
import chromadb
from chromadb.config import Settings as ChromaSettings

logger = logging.getLogger(__name__)

class EmbeddingService:
    """Service for generating and managing embeddings"""
    
    def __init__(self):
        self.hf_api_key = os.getenv("HUGGINGFACE_API_KEY", "")
        self.hf_api_url = "https://api-inference.huggingface.co/pipeline/feature-extraction"
        self.model_name = "sentence-transformers/all-MiniLM-L6-v2"
        
        # Initialize ChromaDB
        try:
            self.chroma_client = chromadb.PersistentClient(
                path="./chromadb_storage",
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Get or create collection
            self.collection = self.chroma_client.get_or_create_collection(
                name="poultry_documents",
                metadata={"description": "Poultry farming documents and content"}
            )
            
            logger.info("ChromaDB initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing ChromaDB: {e}")
            self.chroma_client = None
            self.collection = None
    
    async def get_embedding(self, text: str) -> Optional[List[float]]:
        """Get embedding for text using Hugging Face API"""
        try:
            if not self.hf_api_key:
                logger.warning("Hugging Face API key not found, using fallback")
                return await self._get_fallback_embedding(text)
            
            headers = {
                "Authorization": f"Bearer {self.hf_api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "inputs": text[:1000],  # Limit text length
                "options": {"wait_for_model": True}
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.hf_api_url}/{self.model_name}",
                    headers=headers,
                    json=payload
                )
                
                if response.status_code == 200:
                    embedding = response.json()
                    
                    # Handle different response formats
                    if isinstance(embedding, list):
                        if isinstance(embedding[0], list):
                            return embedding[0]  # Batch response
                        else:
                            return embedding  # Single response
                    else:
                        logger.error(f"Unexpected embedding format: {type(embedding)}")
                        return await self._get_fallback_embedding(text)
                else:
                    logger.error(f"Hugging Face API error: {response.status_code} - {response.text}")
                    return await self._get_fallback_embedding(text)
                    
        except Exception as e:
            logger.error(f"Error getting embedding from Hugging Face: {e}")
            return await self._get_fallback_embedding(text)
    
    async def _get_fallback_embedding(self, text: str) -> Optional[List[float]]:
        """Fallback embedding generation using simple text features"""
        try:
            # Simple text-based features as fallback
            # This is a basic approach for when HF API is unavailable
            words = text.lower().split()
            
            # Create a simple 384-dimensional vector (same as all-MiniLM-L6-v2)
            embedding = [0.0] * 384
            
            # Fill embedding with simple text features
            if words:
                # Word count features
                embedding[0] = min(len(words) / 100.0, 1.0)  # Normalized word count
                embedding[1] = min(len(text) / 1000.0, 1.0)  # Normalized character count
                
                # Simple word frequency features
                word_freq = {}
                for word in words:
                    word_freq[word] = word_freq.get(word, 0) + 1
                
                # Fill some dimensions with normalized word frequencies
                for i, (word, freq) in enumerate(list(word_freq.items())[:50]):
                    if i + 2 < len(embedding):
                        embedding[i + 2] = min(freq / len(words), 1.0)
                
                # Add some random variation to make embeddings more distinguishable
                import hashlib
                hash_val = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
                for i in range(100, 150):
                    if i < len(embedding):
                        embedding[i] = ((hash_val >> (i % 32)) & 1) * 0.1
            
            return embedding
            
        except Exception as e:
            logger.error(f"Error generating fallback embedding: {e}")
            return None
    
    async def store_embedding(
        self, 
        text: str, 
        embedding: List[float], 
        metadata: Dict[str, Any]
    ) -> bool:
        """Store embedding in ChromaDB"""
        try:
            if not self.collection:
                logger.error("ChromaDB collection not available")
                return False
            
            # Generate unique ID
            import hashlib
            import time
            text_hash = hashlib.md5(text.encode()).hexdigest()
            unique_id = f"{metadata.get('doc_id', 'unknown')}_{text_hash}_{int(time.time())}"
            
            # Store in ChromaDB
            self.collection.add(
                embeddings=[embedding],
                documents=[text],
                metadatas=[metadata],
                ids=[unique_id]
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error storing embedding: {e}")
            return False
    
    async def similarity_search(
        self, 
        query_embedding: List[float], 
        max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for similar embeddings"""
        try:
            if not self.collection:
                logger.error("ChromaDB collection not available")
                return []
            
            # Query ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=max_results,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            similar_docs = []
            
            if results and results['documents'] and results['documents'][0]:
                documents = results['documents'][0]
                metadatas = results['metadatas'][0]
                distances = results['distances'][0]
                
                for i in range(len(documents)):
                    similar_docs.append({
                        "document": documents[i],
                        "metadata": metadatas[i],
                        "score": 1.0 - distances[i],  # Convert distance to similarity
                        "distance": distances[i]
                    })
            
            return similar_docs
            
        except Exception as e:
            logger.error(f"Error in similarity search: {e}")
            return []
    
    async def delete_document_embeddings(self, doc_id: int) -> bool:
        """Delete all embeddings for a specific document"""
        try:
            if not self.collection:
                logger.error("ChromaDB collection not available")
                return False
            
            # Get all embeddings for this document
            results = self.collection.get(
                where={"doc_id": doc_id},
                include=["metadatas"]
            )
            
            if results and results['ids']:
                # Delete the embeddings
                self.collection.delete(ids=results['ids'])
                logger.info(f"Deleted {len(results['ids'])} embeddings for document {doc_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document embeddings: {e}")
            return False
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the embedding collection"""
        try:
            if not self.collection:
                return {
                    "status": "error",
                    "message": "ChromaDB collection not available"
                }
            
            # Get collection count
            count = self.collection.count()
            
            # Get sample of metadata to analyze
            sample_results = self.collection.get(
                limit=100,
                include=["metadatas"]
            )
            
            # Analyze document distribution
            doc_distribution = {}
            if sample_results and sample_results['metadatas']:
                for metadata in sample_results['metadatas']:
                    doc_id = metadata.get('doc_id', 'unknown')
                    doc_distribution[doc_id] = doc_distribution.get(doc_id, 0) + 1
            
            return {
                "status": "success",
                "total_embeddings": count,
                "documents_with_embeddings": len(doc_distribution),
                "sample_distribution": dict(list(doc_distribution.items())[:10])
            }
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {
                "status": "error",
                "message": f"Failed to get stats: {str(e)}"
            }
    
    async def search_by_text(self, query_text: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Search for similar documents using text query"""
        try:
            # Get embedding for query
            query_embedding = await self.get_embedding(query_text)
            
            if not query_embedding:
                return []
            
            # Perform similarity search
            return await self.similarity_search(query_embedding, max_results)
            
        except Exception as e:
            logger.error(f"Error in text search: {e}")
            return []
    
    async def batch_embed_texts(self, texts: List[str]) -> List[Optional[List[float]]]:
        """Get embeddings for multiple texts"""
        try:
            # Process in batches to avoid overwhelming the API
            batch_size = 5
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                # Get embeddings for batch
                batch_embeddings = []
                for text in batch:
                    embedding = await self.get_embedding(text)
                    batch_embeddings.append(embedding)
                
                all_embeddings.extend(batch_embeddings)
                
                # Small delay between batches
                if i + batch_size < len(texts):
                    await asyncio.sleep(0.5)
            
            return all_embeddings
            
        except Exception as e:
            logger.error(f"Error in batch embedding: {e}")
            return [None] * len(texts)
    
    async def find_similar_texts(
        self, 
        reference_text: str, 
        candidate_texts: List[str]
    ) -> List[Dict[str, Any]]:
        """Find most similar texts from a list of candidates"""
        try:
            # Get embedding for reference text
            ref_embedding = await self.get_embedding(reference_text)
            
            if not ref_embedding:
                return []
            
            # Get embeddings for candidates
            candidate_embeddings = await self.batch_embed_texts(candidate_texts)
            
            # Calculate similarities
            similarities = []
            
            for i, candidate_embedding in enumerate(candidate_embeddings):
                if candidate_embedding:
                    # Calculate cosine similarity
                    similarity = self._cosine_similarity(ref_embedding, candidate_embedding)
                    similarities.append({
                        "text": candidate_texts[i],
                        "similarity": similarity,
                        "index": i
                    })
            
            # Sort by similarity
            similarities.sort(key=lambda x: x["similarity"], reverse=True)
            
            return similarities
            
        except Exception as e:
            logger.error(f"Error finding similar texts: {e}")
            return []
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            # Ensure vectors are same length
            if len(vec1) != len(vec2):
                return 0.0
            
            # Calculate dot product and magnitudes
            dot_product = sum(a * b for a, b in zip(vec1, vec2))
            magnitude1 = sum(a * a for a in vec1) ** 0.5
            magnitude2 = sum(b * b for b in vec2) ** 0.5
            
            if magnitude1 == 0 or magnitude2 == 0:
                return 0.0
            
            return dot_product / (magnitude1 * magnitude2)
            
        except Exception as e:
            logger.error(f"Error calculating cosine similarity: {e}")
            return 0.0
    
    async def reset_collection(self) -> bool:
        """Reset the entire embedding collection (use with caution)"""
        try:
            if not self.chroma_client:
                return False
            
            # Delete the collection
            self.chroma_client.delete_collection("poultry_documents")
            
            # Recreate it
            self.collection = self.chroma_client.create_collection(
                name="poultry_documents",
                metadata={"description": "Poultry farming documents and content"}
            )
            
            logger.info("Embedding collection reset successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")
            return False
