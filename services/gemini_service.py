"""
Gemini Service for AI content generation
"""
import json
import logging
import os
from typing import Dict, Any, List, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel

logger = logging.getLogger(__name__)

class ContentRequest(BaseModel):
    """Content generation request model"""
    topic: str
    user_preferences: Dict[str, Any]
    context: Optional[str] = None
    content_type: str = "marketing"

class GeminiService:
    """Service for interacting with Google Gemini AI"""
    
    def __init__(self):
        self.client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        self.model_name = "gemini-2.5-flash"
        self.pro_model_name = "gemini-2.5-pro"
    
    async def generate_marketing_content(
        self, 
        user_preferences: Dict[str, Any],
        rag_content: str = "",
        web_content: str = ""
    ) -> Dict[str, Any]:
        """Generate personalized marketing content"""
        try:
            topics = user_preferences.get("topics", [])
            frequency = user_preferences.get("frequency", "weekly")
            
            prompt = self._build_marketing_prompt(topics, frequency, rag_content, web_content)
            
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            
            if response.text:
                # Parse the response to extract subject and content
                content_data = self._parse_marketing_response(response.text)
                
                return {
                    "subject": content_data.get("subject", "Poultry Market Update"),
                    "content": content_data.get("content", response.text),
                    "status": "success"
                }
            else:
                raise ValueError("Empty response from Gemini")
                
        except Exception as e:
            logger.error(f"Error generating marketing content: {e}")
            return {
                "subject": "Poultry Market Update",
                "content": self._get_fallback_content(user_preferences),
                "status": "error",
                "error": str(e)
            }
    
    def _build_marketing_prompt(
        self, 
        topics: List[str], 
        frequency: str, 
        rag_content: str, 
        web_content: str
    ) -> str:
        """Build marketing content generation prompt"""
        prompt = f"""You are an expert content creator for a Poultry Market in Kenya.

Create engaging, informative marketing content for poultry farmers and enthusiasts.
Focus on these user-selected topics: {', '.join(topics) if topics else 'general poultry farming'}

The email frequency is: {frequency}

Use the following sources for accurate information:

Document Knowledge Base:
{rag_content or "No specific documents available"}

Current Web Information:
{web_content or "No current web data available"}

Create content that is:
- Relevant to Kenyan poultry farmers
- Practical and actionable
- Engaging and informative
- Focused on the user's selected topics
- Appropriate for {frequency} frequency

Include:
- A compelling subject line
- Main content with specific tips or insights
- Current market trends if available
- Call-to-action relevant to poultry farming

Format as:
SUBJECT: [subject line]
CONTENT:
[main content]

Make it professional but friendly, and ensure it provides real value to poultry farmers in Kenya."""

        return prompt
    
    def _parse_marketing_response(self, response: str) -> Dict[str, str]:
        """Parse marketing content response"""
        try:
            lines = response.split('\n')
            subject = "Poultry Market Update"
            content = response
            
            # Look for SUBJECT: line
            for i, line in enumerate(lines):
                if line.upper().startswith('SUBJECT:'):
                    subject = line.split(':', 1)[1].strip()
                    # Content starts after subject
                    content_start = i + 1
                    while content_start < len(lines) and not lines[content_start].strip():
                        content_start += 1
                    if content_start < len(lines):
                        content = '\n'.join(lines[content_start:])
                    break
                elif line.upper().startswith('CONTENT:'):
                    content = '\n'.join(lines[i+1:])
                    break
            
            return {"subject": subject, "content": content.strip()}
            
        except Exception as e:
            logger.error(f"Error parsing marketing response: {e}")
            return {"subject": "Poultry Market Update", "content": response}
    
    async def enhance_search_query(self, query: str, user_preferences: Dict[str, Any] = None) -> str:
        """Enhance search query with context"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            prompt = f"""You are a search query optimizer for poultry farming information in Kenya.

Enhance this search query to get better, more relevant results:
Original query: {query}
User interests: {', '.join(topics) if topics else 'general poultry farming'}

Make the query more specific for current poultry farming information in Kenya.
Add relevant keywords but keep it natural.
Include current/recent timeframe if appropriate.

Return only the enhanced search query, nothing else."""

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            
            if response.text:
                enhanced_query = response.text.strip()
                # Add Kenya context if not present
                if "kenya" not in enhanced_query.lower():
                    enhanced_query += " Kenya"
                return enhanced_query
            else:
                return f"{query} poultry farming Kenya"
                
        except Exception as e:
            logger.error(f"Error enhancing search query: {e}")
            return f"{query} poultry farming Kenya"
    
    async def format_search_results(
        self, 
        results: List[Dict[str, Any]], 
        user_preferences: Dict[str, Any] = None
    ) -> str:
        """Format search results into coherent content"""
        try:
            if not results:
                return "No current information found on this topic."
            
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            # Prepare results text
            results_text = "\n\n".join([
                f"Source: {result.get('url', 'Unknown')}\n"
                f"Title: {result.get('title', 'No title')}\n"
                f"Content: {result.get('content', 'No content')[:500]}..."
                for result in results[:3]
            ])
            
            prompt = f"""You are a content formatter for poultry farming information in Kenya.

Format these search results into a coherent, informative summary:

User interests: {', '.join(topics) if topics else 'general poultry farming'}

Search results:
{results_text}

Create a well-structured summary that:
1. Highlights information relevant to the user's interests
2. Focuses on actionable insights for Kenyan poultry farmers
3. Includes current market trends and prices if available
4. Provides practical recommendations
5. Cites sources appropriately

Make it informative and engaging for poultry farmers."""

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            
            return response.text if response.text else self._fallback_format_results(results)
            
        except Exception as e:
            logger.error(f"Error formatting search results: {e}")
            return self._fallback_format_results(results)
    
    def _fallback_format_results(self, results: List[Dict[str, Any]]) -> str:
        """Fallback formatting for search results"""
        formatted = "🔍 **Current Information:**\n\n"
        for i, result in enumerate(results[:3], 1):
            formatted += f"**{i}. {result.get('title', 'Information Update')}**\n"
            formatted += f"{result.get('content', 'No details available')[:200]}...\n"
            if result.get('url'):
                formatted += f"Source: {result['url']}\n\n"
        return formatted
    
    async def generate_rag_response(
        self, 
        query: str, 
        documents: List[Dict[str, Any]], 
        user_preferences: Dict[str, Any] = None
    ) -> str:
        """Generate response using retrieved documents"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            doc_context = "\n\n".join([
                f"Document: {doc['title']}\n"
                f"Type: {doc['file_type']}\n"
                f"Content: {doc['content'][:1500]}..."
                for doc in documents[:3]
            ])
            
            prompt = f"""You are a knowledgeable poultry farming expert in Kenya.

Based on the provided documents, answer this question comprehensively:
Question: {query}

User interests: {', '.join(topics) if topics else 'general poultry farming'}

Document context:
{doc_context}

Guidelines:
1. Focus on information from the provided documents
2. Relate to the user's specific interests when possible
3. Provide practical, actionable advice
4. Structure the response clearly
5. Include specific details and examples from the documents

Generate a helpful, comprehensive response based on the document knowledge."""

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            
            if response.text:
                # Add source information
                doc_titles = [doc['title'] for doc in documents[:3]]
                source_info = f"\n\n📚 **Sources**: {', '.join(doc_titles)}"
                return response.text + source_info
            else:
                return "Unable to generate response from the provided documents."
                
        except Exception as e:
            logger.error(f"Error generating RAG response: {e}")
            return "Error processing document information."
    
    async def extract_email_from_text(self, text: str) -> Optional[str]:
        """Extract email address from text using AI"""
        try:
            prompt = f"""Extract the email address from this text.
Return only the email address, nothing else.
If no email is found, return "NONE".

Text: {text}"""

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            
            if response.text and response.text.strip() != "NONE":
                extracted = response.text.strip()
                # Basic email validation
                if "@" in extracted and "." in extracted:
                    return extracted
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting email: {e}")
            return None
    
    async def extract_topics_from_text(self, text: str, available_topics: List[str]) -> List[str]:
        """Extract topic preferences from text using AI"""
        try:
            prompt = f"""Extract topic preferences from this user message.

Available topics: {', '.join(available_topics)}

User message: {text}

Return only the topic names that match the user's interests, separated by commas.
Use the exact topic names from the available list.
If no clear topics are mentioned, return "NONE".

User message: {text}"""

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            
            if response.text and response.text.strip() != "NONE":
                mentioned_topics = [t.strip() for t in response.text.split(",")]
                valid_topics = [t for t in mentioned_topics if t in available_topics]
                return valid_topics
            
            return []
            
        except Exception as e:
            logger.error(f"Error extracting topics: {e}")
            return []
    
    def _get_fallback_content(self, user_preferences: Dict[str, Any]) -> str:
        """Get fallback content when AI generation fails"""
        topics = user_preferences.get("topics", [])
        frequency = user_preferences.get("frequency", "weekly")
        
        content = f"""Welcome to your {frequency} Poultry Market update!

We're currently updating our content systems, but here's what we wanted to share:

🐔 **For Your Interests**: {', '.join(topics) if topics else 'General poultry farming'}

📈 **Key Focus Areas**:
- Best practices for poultry farming in Kenya
- Market trends and pricing updates
- Health and nutrition guidelines
- Equipment and infrastructure tips

🔄 **What's Next**:
We're working to bring you more personalized content based on your preferences.

Thank you for your patience as we improve our service!

Best regards,
Poultry Market Team

---
This is an automated message. Please check back for updated content."""

        return content
    
    async def summarize_text(self, text: str, max_length: int = 500) -> str:
        """Summarize text content"""
        try:
            prompt = f"""Summarize this text concisely while maintaining key points.
Maximum length: {max_length} characters.

Text to summarize:
{text[:2000]}"""  # Limit input text

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            
            return response.text if response.text else text[:max_length]
            
        except Exception as e:
            logger.error(f"Error summarizing text: {e}")
            return text[:max_length] + "..." if len(text) > max_length else text
