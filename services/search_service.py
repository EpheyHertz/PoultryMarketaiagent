"""
Search Service for web search operations using Tavily
"""
import asyncio
import logging
from typing import Dict, Any, List, Optional
import os
import httpx

# from langchain_community.utilities import TavilySearchAPIWrapper  # Deprecated
try:
    from langchain_tavily import TavilySearchResults
except ImportError:
    from langchain_community.tools import TavilySearchResults
from services.gemini_service import GeminiService

logger = logging.getLogger(__name__)

class SearchService:
    """Service for web search operations"""
    
    def __init__(self):
        self.tavily_api_key = os.getenv("TAVILY_API_KEY", "")
        self.gemini_service = GeminiService()
        
        # Initialize Tavily search wrapper
        try:
            if self.tavily_api_key:
                self.search_wrapper = TavilySearchAPIWrapper(
                    tavily_api_key=self.tavily_api_key
                )
                logger.info("Tavily search initialized successfully")
            else:
                logger.warning("Tavily API key not found, web search will use fallback")
                self.search_wrapper = None
        except Exception as e:
            logger.error(f"Error initializing Tavily search: {e}")
            self.search_wrapper = None
    
    async def search_web(
        self, 
        query: str, 
        user_preferences: Optional[Dict[str, Any]] = None,
        max_results: int = 5
    ) -> Dict[str, Any]:
        """Perform web search with user preference filtering"""
        try:
            # Enhance query with context
            enhanced_query = await self.gemini_service.enhance_search_query(query, user_preferences)
            
            # Perform search
            if self.search_wrapper:
                search_results = await self._tavily_search(enhanced_query, max_results)
            else:
                search_results = await self._fallback_search(enhanced_query, user_preferences)
            
            if not search_results:
                return {
                    "content": await self._generate_fallback_content(query, user_preferences),
                    "results": [],
                    "query": enhanced_query,
                    "status": "fallback"
                }
            
            # Format results for user consumption
            formatted_content = await self.gemini_service.format_search_results(
                search_results, user_preferences
            )
            
            return {
                "content": formatted_content,
                "results": search_results,
                "query": enhanced_query,
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error in web search: {e}")
            return {
                "content": await self._generate_fallback_content(query, user_preferences),
                "results": [],
                "query": query,
                "status": "error"
            }
    
    async def _tavily_search(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Perform search using Tavily API"""
        try:
            # Run Tavily search in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None, 
                self._run_tavily_search, 
                query, 
                max_results
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Error in Tavily search: {e}")
            return []
    
    def _run_tavily_search(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Run Tavily search synchronously"""
        try:
            # Use Tavily search wrapper
            results = self.search_wrapper.results(
                query=query,
                max_results=max_results
            )
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "content": result.get("content", ""),
                    "score": result.get("score", 0.5)
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error running Tavily search: {e}")
            return []
    
    async def _fallback_search(
        self, 
        query: str, 
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Fallback search when Tavily is unavailable"""
        try:
            # Use alternative search methods or generate content based on query
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            # Create mock search results based on common poultry topics
            fallback_results = []
            
            if "price" in query.lower() or "market" in query.lower():
                fallback_results.append({
                    "title": "Current Poultry Market Prices in Kenya",
                    "url": "https://example.com/poultry-prices",
                    "content": "Current market prices for poultry in Kenya vary by region. Broiler chickens typically range from KES 250-350 per kg live weight. Layer hens are priced between KES 400-600 each. Eggs are selling at KES 12-15 per piece in wholesale markets.",
                    "score": 0.8
                })
            
            if "disease" in query.lower() or "health" in query.lower():
                fallback_results.append({
                    "title": "Poultry Disease Prevention in Kenya",
                    "url": "https://example.com/poultry-health",
                    "content": "Common poultry diseases in Kenya include Newcastle disease, fowl typhoid, and coccidiosis. Prevention involves proper vaccination schedules, biosecurity measures, and maintaining clean housing conditions.",
                    "score": 0.8
                })
            
            if "feed" in query.lower() or "nutrition" in query.lower():
                fallback_results.append({
                    "title": "Poultry Feed Management in Kenya",
                    "url": "https://example.com/poultry-feed",
                    "content": "Optimal poultry nutrition requires balanced feeds with proper protein, energy, vitamins, and minerals. Local feed ingredients include maize, wheat bran, sunflower cake, and fish meal.",
                    "score": 0.8
                })
            
            return fallback_results
            
        except Exception as e:
            logger.error(f"Error in fallback search: {e}")
            return []
    
    async def _generate_fallback_content(
        self, 
        query: str, 
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate fallback content when search fails"""
        try:
            topics = user_preferences.get("topics", []) if user_preferences else []
            
            content = f"🔍 **Search Query**: {query}\n\n"
            content += "💡 **General Information**:\n\n"
            
            if "price" in query.lower() or "market" in query.lower():
                content += """**Current Market Trends**:
- Poultry prices in Kenya are influenced by feed costs, seasonal demand, and regional factors
- Broiler prices typically range from KES 250-350 per kg
- Layer birds are valued at KES 400-600 each
- Egg prices fluctuate between KES 12-15 per piece

**Factors Affecting Prices**:
- Feed cost variations (70% of production cost)
- Seasonal demand patterns
- Transportation costs
- Market competition"""

            elif "disease" in query.lower() or "health" in query.lower():
                content += """**Common Health Challenges**:
- Newcastle Disease: Most common viral infection
- Fowl Typhoid: Bacterial infection affecting layers
- Coccidiosis: Parasitic infection in young birds
- Respiratory diseases: Common in poor ventilation

**Prevention Strategies**:
- Follow vaccination schedules
- Maintain biosecurity protocols
- Ensure proper ventilation
- Regular health monitoring"""

            elif "feed" in query.lower() or "nutrition" in query.lower():
                content += """**Feed Management Basics**:
- Protein requirements: 18-20% for layers, 22-24% for broilers
- Energy sources: Maize, wheat, sorghum
- Protein sources: Soybean meal, fish meal, sunflower cake
- Supplements: Vitamins, minerals, amino acids

**Local Feed Ingredients**:
- Maize: Primary energy source
- Wheat bran: Fiber and B-vitamins
- Sunflower cake: Protein supplement
- Fish meal: High-quality protein"""

            else:
                content += f"""**General Poultry Farming Tips**:
- Start with proper planning and market research
- Invest in quality breeds suitable for your goals
- Maintain strict hygiene and biosecurity
- Keep accurate records of performance
- Stay updated with market trends

**Recommended Focus Areas** (based on your interests: {', '.join(topics) if topics else 'general farming'}):
- Continuous learning and skill development
- Networking with other farmers
- Regular veterinary consultations
- Financial planning and record keeping"""
            
            content += "\n\n📝 *Note: This information is based on general knowledge. For current market data and specific advice, consult local agricultural extension services and market reports.*"
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating fallback content: {e}")
            return "I'm currently unable to provide search results. Please try again later or consult local agricultural resources."
    
    async def search_specific_topic(
        self, 
        topic: str, 
        location: str = "Kenya"
    ) -> Dict[str, Any]:
        """Search for specific poultry farming topics"""
        try:
            # Create topic-specific query
            query = f"poultry {topic} farming {location} latest information"
            
            # Perform search
            results = await self.search_web(query, {"topics": [topic]})
            
            return {
                "topic": topic,
                "location": location,
                "content": results.get("content", ""),
                "results": results.get("results", []),
                "status": results.get("status", "unknown")
            }
            
        except Exception as e:
            logger.error(f"Error in topic-specific search: {e}")
            return {
                "topic": topic,
                "location": location,
                "content": f"Unable to search for {topic} information at this time.",
                "results": [],
                "status": "error"
            }
    
    async def get_market_trends(self, region: str = "Kenya") -> Dict[str, Any]:
        """Get current poultry market trends"""
        try:
            query = f"poultry market trends prices {region} 2024 current"
            
            results = await self.search_web(
                query, 
                {"topics": ["market_prices", "business_management"]}
            )
            
            return {
                "region": region,
                "trends": results.get("content", ""),
                "sources": results.get("results", []),
                "status": results.get("status", "unknown")
            }
            
        except Exception as e:
            logger.error(f"Error getting market trends: {e}")
            return {
                "region": region,
                "trends": "Market trend information is currently unavailable.",
                "sources": [],
                "status": "error"
            }
    
    async def search_disease_info(self, disease_name: str) -> Dict[str, Any]:
        """Search for specific poultry disease information"""
        try:
            query = f"poultry {disease_name} symptoms treatment prevention Kenya"
            
            results = await self.search_web(
                query,
                {"topics": ["disease_prevention", "health_management"]}
            )
            
            return {
                "disease": disease_name,
                "information": results.get("content", ""),
                "sources": results.get("results", []),
                "status": results.get("status", "unknown")
            }
            
        except Exception as e:
            logger.error(f"Error searching disease info: {e}")
            return {
                "disease": disease_name,
                "information": f"Information about {disease_name} is currently unavailable.",
                "sources": [],
                "status": "error"
            }
    
    async def test_search_connection(self) -> Dict[str, Any]:
        """Test search service connectivity"""
        try:
            test_query = "poultry farming Kenya"
            
            if self.search_wrapper:
                # Test Tavily connection
                results = await self._tavily_search(test_query, 1)
                
                if results:
                    return {
                        "status": "success",
                        "service": "tavily",
                        "message": "Search service is working properly"
                    }
                else:
                    return {
                        "status": "limited",
                        "service": "fallback",
                        "message": "Tavily search available but no results returned"
                    }
            else:
                return {
                    "status": "limited",
                    "service": "fallback",
                    "message": "Using fallback search (Tavily not configured)"
                }
                
        except Exception as e:
            logger.error(f"Error testing search connection: {e}")
            return {
                "status": "error",
                "service": "none",
                "message": f"Search service test failed: {str(e)}"
            }
