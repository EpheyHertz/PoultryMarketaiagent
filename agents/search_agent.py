"""
Search Agent for handling web search operations
"""
import logging
from typing import Dict, Any, List, Optional
import asyncio

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.tools import TavilySearchResults

from config.settings import Settings

logger = logging.getLogger(__name__)

class SearchAgent:
    """Agent responsible for web search operations"""
    
    def __init__(self):
        self.settings = Settings()
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=self.settings.gemini_api_key,
            temperature=0.5
        )
        
        # Initialize search tool
        try:
            self.search_tool = TavilySearchResults(
                max_results=5,
                api_wrapper=self._get_tavily_wrapper()
            )
        except Exception as e:
            logger.warning(f"Could not initialize Tavily search: {e}")
            self.search_tool = None
    
    def _get_tavily_wrapper(self):
        """Get Tavily search wrapper with API key"""
        try:
            from langchain_community.utilities import TavilySearchAPIWrapper
            return TavilySearchAPIWrapper(
                tavily_api_key=self.settings.tavily_api_key
            )
        except Exception as e:
            logger.error(f"Error initializing Tavily wrapper: {e}")
            return None
    
    async def search_web(self, query: str, user_preferences: Dict[str, Any] = None) -> Dict[str, Any]:
        """Perform web search with topic filtering"""
        try:
            if not self.search_tool:
                return await self._fallback_search_response(query, user_preferences)
            
            # Enhance query with Kenyan poultry market context
            enhanced_query = await self._enhance_search_query(query, user_preferences)
            
            # Perform search
            search_results = await self._perform_search(enhanced_query)
            
            # Process and format results
            formatted_results = await self._format_search_results(search_results, user_preferences)
            
            return {
                "content": formatted_results,
                "query": enhanced_query,
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error in web search: {e}")
            return await self._fallback_search_response(query, user_preferences)
    
    async def _enhance_search_query(self, query: str, user_preferences: Dict[str, Any] = None) -> str:
        """Enhance search query with context and user preferences"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            system_prompt = """You are a search query optimizer for poultry farming information in Kenya.
            
            Enhance the user's search query to:
            1. Include relevant Kenyan context
            2. Focus on the user's preferred topics if provided
            3. Make it more specific for better results
            4. Include current/recent timeframe if appropriate
            
            User's preferred topics: {topics}
            Original query: {query}
            
            Return only the enhanced search query, nothing else.
            """
            
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=system_prompt.format(
                    topics=", ".join(topics) if topics else "general poultry farming",
                    query=query
                ))
            ])
            
            response = await self.llm.ainvoke(prompt.format_messages())
            enhanced_query = response.content.strip()
            
            # Add Kenya context if not present
            if "kenya" not in enhanced_query.lower():
                enhanced_query += " Kenya"
                
            return enhanced_query
            
        except Exception as e:
            logger.error(f"Error enhancing search query: {e}")
            return f"{query} poultry farming Kenya"
    
    async def _perform_search(self, query: str) -> List[Dict[str, Any]]:
        """Perform the actual web search"""
        try:
            # Use asyncio to run the search in a thread pool
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self.search_tool.run, query)
            
            return results if isinstance(results, list) else [results]
            
        except Exception as e:
            logger.error(f"Error performing search: {e}")
            return []
    
    async def _format_search_results(self, results: List[Dict[str, Any]], user_preferences: Dict[str, Any] = None) -> str:
        """Format search results for user consumption"""
        try:
            if not results:
                return "I couldn't find current information on that topic. Please try a different search or check our document library."
            
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            system_prompt = """You are a content formatter for poultry farming information in Kenya.
            
            Format the search results into a coherent, informative summary that:
            1. Highlights information relevant to the user's topics: {topics}
            2. Focuses on actionable insights for Kenyan poultry farmers
            3. Includes current market trends and prices if available
            4. Provides practical recommendations
            5. Cites sources appropriately
            
            Search results:
            {results}
            
            Create a well-structured summary that's informative and engaging.
            """
            
            results_text = "\n\n".join([
                f"Source: {result.get('url', 'Unknown')}\n"
                f"Title: {result.get('title', 'No title')}\n"
                f"Content: {result.get('content', 'No content')[:500]}..."
                for result in results[:3]  # Limit to top 3 results
            ])
            
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=system_prompt.format(
                    topics=", ".join(topics) if topics else "general poultry farming",
                    results=results_text
                ))
            ])
            
            response = await self.llm.ainvoke(prompt.format_messages())
            return response.content
            
        except Exception as e:
            logger.error(f"Error formatting search results: {e}")
            # Fallback formatting
            formatted = "🔍 **Current Information:**\n\n"
            for i, result in enumerate(results[:3], 1):
                formatted += f"**{i}. {result.get('title', 'Information Update')}**\n"
                formatted += f"{result.get('content', 'No details available')[:200]}...\n"
                if result.get('url'):
                    formatted += f"Source: {result['url']}\n\n"
            return formatted
    
    async def _fallback_search_response(self, query: str, user_preferences: Dict[str, Any] = None) -> Dict[str, Any]:
        """Provide a fallback response when search is unavailable"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            system_prompt = """You are a knowledgeable poultry farming expert in Kenya.
            
            The user is asking about: {query}
            Their interests include: {topics}
            
            Provide helpful information based on your knowledge about poultry farming in Kenya.
            Include practical advice, common practices, and general guidelines.
            Mention that this is based on general knowledge and recommend checking current sources.
            """
            
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=system_prompt.format(
                    query=query,
                    topics=", ".join(topics) if topics else "general poultry farming"
                ))
            ])
            
            response = await self.llm.ainvoke(prompt.format_messages())
            
            fallback_content = f"💡 **Based on general knowledge:**\n\n{response.content}\n\n"
            fallback_content += "📝 *Note: This information is based on general knowledge. "
            fallback_content += "For the most current information, please check recent market reports and agricultural extension services.*"
            
            return {
                "content": fallback_content,
                "query": query,
                "status": "fallback"
            }
            
        except Exception as e:
            logger.error(f"Error in fallback search response: {e}")
            return {
                "content": "I'm currently unable to search for current information. Please try again later or check our document library for helpful resources.",
                "query": query,
                "status": "error"
            }
    
    async def search_market_prices(self, location: str = "Kenya") -> Dict[str, Any]:
        """Specialized search for poultry market prices"""
        try:
            query = f"poultry chicken prices market {location} current 2024"
            return await self.search_web(query, {"topics": ["market prices"]})
            
        except Exception as e:
            logger.error(f"Error searching market prices: {e}")
            return {
                "content": "I couldn't retrieve current market prices. Please check local agricultural market reports.",
                "status": "error"
            }
    
    async def search_disease_info(self, disease_query: str) -> Dict[str, Any]:
        """Specialized search for poultry disease information"""
        try:
            query = f"poultry chicken disease {disease_query} prevention treatment Kenya"
            return await self.search_web(query, {"topics": ["disease prevention", "health management"]})
            
        except Exception as e:
            logger.error(f"Error searching disease info: {e}")
            return {
                "content": "I couldn't retrieve current disease information. Please consult with a veterinarian.",
                "status": "error"
            }
    
    async def search_feed_info(self, feed_query: str) -> Dict[str, Any]:
        """Specialized search for poultry feed information"""
        try:
            query = f"poultry chicken feed {feed_query} nutrition Kenya suppliers"
            return await self.search_web(query, {"topics": ["feed management", "nutrition"]})
            
        except Exception as e:
            logger.error(f"Error searching feed info: {e}")
            return {
                "content": "I couldn't retrieve current feed information. Please check with local feed suppliers.",
                "status": "error"
            }
