"""
Search Tool for LangGraph agents
"""
import logging
from typing import Dict, Any, List, Optional
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from services.search_service import SearchService

logger = logging.getLogger(__name__)

class SearchInput(BaseModel):
    """Input schema for web search"""
    query: str = Field(description="Search query")
    max_results: int = Field(default=5, description="Maximum number of search results")
    user_preferences: Optional[Dict[str, Any]] = Field(default=None, description="User preferences for filtering")

class SearchTool(BaseTool):
    """Tool for performing web searches"""
    
    name: str = "web_search"
    description: str = "Search the web for current poultry farming information"
    args_schema: type[BaseModel] = SearchInput
    
    def __init__(self):
        super().__init__()
        self.search_service = SearchService()
    
    async def _arun(
        self, 
        query: str, 
        max_results: int = 5, 
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Perform web search asynchronously"""
        try:
            result = await self.search_service.search_web(query, user_preferences, max_results)
            
            return {
                "status": "success",
                "message": "Web search completed successfully",
                "query": query,
                "results": result.get("results", []),
                "formatted_content": result.get("content", ""),
                "source_count": len(result.get("results", []))
            }
            
        except Exception as e:
            logger.error(f"Error in search tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to perform web search: {str(e)}",
                "query": query,
                "results": [],
                "formatted_content": "",
                "source_count": 0
            }
    
    def _run(
        self, 
        query: str, 
        max_results: int = 5, 
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous web search not supported. Use async version."
        }

class MarketPriceSearchInput(BaseModel):
    """Input schema for market price search"""
    location: str = Field(default="Kenya", description="Location for market price search")

class MarketPriceSearchTool(BaseTool):
    """Tool for searching poultry market prices"""
    
    name: str = "search_market_prices"
    description: str = "Search for current poultry market prices and trends"
    args_schema: type[BaseModel] = MarketPriceSearchInput
    
    def __init__(self):
        super().__init__()
        self.search_service = SearchService()
    
    async def _arun(self, location: str = "Kenya") -> Dict[str, Any]:
        """Search market prices asynchronously"""
        try:
            query = f"poultry chicken prices market {location} current 2024"
            result = await self.search_service.search_web(
                query, 
                {"topics": ["market_prices"]}, 
                max_results=3
            )
            
            return {
                "status": "success",
                "message": f"Market price search completed for {location}",
                "location": location,
                "content": result.get("content", ""),
                "results": result.get("results", [])
            }
            
        except Exception as e:
            logger.error(f"Error in market price search tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to search market prices: {str(e)}",
                "location": location,
                "content": "",
                "results": []
            }
    
    def _run(self, location: str = "Kenya") -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous market price search not supported. Use async version."
        }

class DiseaseSearchInput(BaseModel):
    """Input schema for disease information search"""
    disease_query: str = Field(description="Disease or health-related query")

class DiseaseSearchTool(BaseTool):
    """Tool for searching poultry disease information"""
    
    name: str = "search_disease_info"
    description: str = "Search for poultry disease prevention and treatment information"
    args_schema: type[BaseModel] = DiseaseSearchInput
    
    def __init__(self):
        super().__init__()
        self.search_service = SearchService()
    
    async def _arun(self, disease_query: str) -> Dict[str, Any]:
        """Search disease information asynchronously"""
        try:
            query = f"poultry chicken disease {disease_query} prevention treatment Kenya"
            result = await self.search_service.search_web(
                query, 
                {"topics": ["disease_prevention", "health_management"]}, 
                max_results=4
            )
            
            return {
                "status": "success",
                "message": f"Disease information search completed for: {disease_query}",
                "query": disease_query,
                "content": result.get("content", ""),
                "results": result.get("results", [])
            }
            
        except Exception as e:
            logger.error(f"Error in disease search tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to search disease information: {str(e)}",
                "query": disease_query,
                "content": "",
                "results": []
            }
    
    def _run(self, disease_query: str) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous disease search not supported. Use async version."
        }

class FeedSearchInput(BaseModel):
    """Input schema for feed information search"""
    feed_query: str = Field(description="Feed or nutrition-related query")

class FeedSearchTool(BaseTool):
    """Tool for searching poultry feed information"""
    
    name: str = "search_feed_info"
    description: str = "Search for poultry feed and nutrition information"
    args_schema: type[BaseModel] = FeedSearchInput
    
    def __init__(self):
        super().__init__()
        self.search_service = SearchService()
    
    async def _arun(self, feed_query: str) -> Dict[str, Any]:
        """Search feed information asynchronously"""
        try:
            query = f"poultry chicken feed {feed_query} nutrition Kenya suppliers"
            result = await self.search_service.search_web(
                query, 
                {"topics": ["feed_management", "nutrition"]}, 
                max_results=4
            )
            
            return {
                "status": "success",
                "message": f"Feed information search completed for: {feed_query}",
                "query": feed_query,
                "content": result.get("content", ""),
                "results": result.get("results", [])
            }
            
        except Exception as e:
            logger.error(f"Error in feed search tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to search feed information: {str(e)}",
                "query": feed_query,
                "content": "",
                "results": []
            }
    
    def _run(self, feed_query: str) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous feed search not supported. Use async version."
        }

class GeneralSearchTool(BaseTool):
    """Tool for general poultry farming searches"""
    
    name: str = "general_poultry_search"
    description: str = "Perform general searches about poultry farming topics"
    args_schema: type[BaseModel] = SearchInput
    
    def __init__(self):
        super().__init__()
        self.search_service = SearchService()
    
    async def _arun(
        self, 
        query: str, 
        max_results: int = 5, 
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Perform general search asynchronously"""
        try:
            # Enhance query with poultry context
            enhanced_query = f"poultry farming {query} Kenya"
            
            result = await self.search_service.search_web(
                enhanced_query, 
                user_preferences, 
                max_results
            )
            
            return {
                "status": "success",
                "message": f"General poultry search completed for: {query}",
                "original_query": query,
                "enhanced_query": enhanced_query,
                "content": result.get("content", ""),
                "results": result.get("results", []),
                "source_count": len(result.get("results", []))
            }
            
        except Exception as e:
            logger.error(f"Error in general search tool: {e}")
            return {
                "status": "error",
                "message": f"Failed to perform general search: {str(e)}",
                "original_query": query,
                "content": "",
                "results": [],
                "source_count": 0
            }
    
    def _run(
        self, 
        query: str, 
        max_results: int = 5, 
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Synchronous run (not implemented for async operations)"""
        return {
            "status": "error",
            "message": "Synchronous general search not supported. Use async version."
        }
