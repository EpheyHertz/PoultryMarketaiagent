"""
Preference Agent for handling user preference collection
"""
import logging
from typing import Dict, Any, List, Set
import re

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import Settings

logger = logging.getLogger(__name__)

class PreferenceAgent:
    """Agent responsible for collecting and managing user preferences"""
    
    def __init__(self):
        self.settings = Settings()
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=self.settings.gemini_api_key,
            temperature=0.4
        )
        
        # Define available topics
        self.available_topics = {
            "breeding": "Poultry breeding techniques and genetics",
            "feed_management": "Feed formulation and nutrition management",
            "disease_prevention": "Disease prevention and health management",
            "market_prices": "Current market prices and trends",
            "equipment": "Poultry equipment and housing",
            "business_management": "Farm business and financial management",
            "processing": "Poultry processing and value addition",
            "organic_farming": "Organic and free-range poultry farming",
            "regulations": "Government policies and regulations",
            "technology": "Modern farming technology and innovations"
        }
        
        # Available frequencies
        self.available_frequencies = ["daily", "weekly"]
    
    async def start_preference_collection(self) -> Dict[str, Any]:
        """Start the preference collection process"""
        try:
            message = """🎯 **Let's customize your newsletter experience!**

I'll help you set up your preferences so you receive the most relevant content.

**First, how often would you like to receive emails?**
- 📧 **Daily**: Get updates every day with fresh content
- 📅 **Weekly**: Get a comprehensive weekly digest

Just tell me "daily" or "weekly" - what works best for you?"""

            return {
                "message": message,
                "step": "frequency",
                "status": "started"
            }
            
        except Exception as e:
            logger.error(f"Error starting preference collection: {e}")
            return {
                "message": "I encountered an error starting preference collection. Please try again.",
                "status": "error"
            }
    
    async def process_preferences(self, user_message: str, current_step: str = "frequency") -> Dict[str, Any]:
        """Process user preference input"""
        try:
            if current_step == "frequency":
                return await self._process_frequency_preference(user_message)
            elif current_step == "topics":
                return await self._process_topic_preferences(user_message)
            else:
                return await self._finalize_preferences(user_message)
                
        except Exception as e:
            logger.error(f"Error processing preferences: {e}")
            return {
                "message": "I encountered an error processing your preferences. Please try again.",
                "status": "error"
            }
    
    async def _process_frequency_preference(self, user_message: str) -> Dict[str, Any]:
        """Process frequency preference selection"""
        try:
            message_lower = user_message.lower()
            
            frequency = None
            if "daily" in message_lower:
                frequency = "daily"
            elif "weekly" in message_lower:
                frequency = "weekly"
            
            if not frequency:
                # Use LLM to extract preference
                system_prompt = """Extract the email frequency preference from the user's message.
                
                Valid options are: daily, weekly
                
                User message: {message}
                
                Respond with only the frequency choice (daily/weekly) or "unclear" if not determinable.
                """
                
                prompt = ChatPromptTemplate.from_messages([
                    SystemMessage(content=system_prompt.format(message=user_message))
                ])
                
                response = await self.llm.ainvoke(prompt.format_messages())
                extracted_freq = response.content.strip().lower()
                
                if extracted_freq in self.available_frequencies:
                    frequency = extracted_freq
            
            if frequency:
                # Move to topic selection
                topics_message = f"""Perfect! You'll receive **{frequency}** newsletters. 📧

**Next, what topics interest you most?** (You can choose multiple)

🐔 **Available Topics:**
- **Breeding** - Genetics, breeding techniques, and flock management
- **Feed Management** - Nutrition, feed formulation, and feeding strategies  
- **Disease Prevention** - Health management, vaccines, and biosecurity
- **Market Prices** - Current prices, market trends, and selling strategies
- **Equipment** - Housing, tools, and farming equipment
- **Business Management** - Financial planning, record keeping, and profitability
- **Processing** - Slaughter, packaging, and value addition
- **Organic Farming** - Free-range and organic production methods
- **Regulations** - Government policies, permits, and compliance
- **Technology** - Modern farming innovations and digital tools

You can say things like:
- "I'm interested in breeding, feed management, and market prices"
- "Disease prevention and business management please"
- "All topics" or "everything"

What topics would you like to focus on?"""

                return {
                    "message": topics_message,
                    "step": "topics",
                    "frequency": frequency,
                    "status": "frequency_set"
                }
            else:
                return {
                    "message": "I didn't quite catch that. Please choose either **daily** or **weekly** for your email frequency. Which would you prefer?",
                    "step": "frequency",
                    "status": "frequency_unclear"
                }
                
        except Exception as e:
            logger.error(f"Error processing frequency preference: {e}")
            return {
                "message": "I encountered an error processing your frequency preference. Please try again.",
                "status": "error"
            }
    
    async def _process_topic_preferences(self, user_message: str) -> Dict[str, Any]:
        """Process topic preference selection"""
        try:
            selected_topics = await self._extract_topics_from_message(user_message)
            
            if not selected_topics:
                return {
                    "message": """I couldn't identify specific topics from your message. 

Please choose from these options:
- **Breeding** - Genetics and breeding techniques
- **Feed Management** - Nutrition and feeding strategies
- **Disease Prevention** - Health management and biosecurity
- **Market Prices** - Pricing and market trends
- **Equipment** - Housing and farming tools
- **Business Management** - Financial planning
- **Processing** - Value addition and processing
- **Organic Farming** - Free-range methods
- **Regulations** - Policies and compliance
- **Technology** - Modern farming innovations

You can say "breeding and feed management" or "disease prevention" - which topics interest you?""",
                    "step": "topics",
                    "status": "topics_unclear"
                }
            
            # Confirm selection and finalize
            topics_list = ", ".join(selected_topics)
            
            confirmation_message = f"""Excellent choices! ✅

**Your Newsletter Setup:**
- 📧 **Frequency**: {user_message} (assumed from previous step)
- 🎯 **Topics**: {topics_list}

Your personalized newsletters will focus on these areas with:
- Latest insights and best practices
- Current market information for Kenya
- Practical tips and recommendations
- Success stories and case studies

Everything looks good? I'll save these preferences and you're all set! 🎉"""

            return {
                "message": confirmation_message,
                "topics": selected_topics,
                "complete": True,
                "status": "topics_set"
            }
            
        except Exception as e:
            logger.error(f"Error processing topic preferences: {e}")
            return {
                "message": "I encountered an error processing your topic preferences. Please try again.",
                "status": "error"
            }
    
    async def _extract_topics_from_message(self, message: str) -> List[str]:
        """Extract topic selections from user message"""
        try:
            message_lower = message.lower()
            selected_topics = []
            
            # Check for "all" or "everything"
            if any(word in message_lower for word in ["all", "everything", "every"]):
                return list(self.available_topics.keys())
            
            # Check for each topic
            topic_mappings = {
                "breeding": ["breed", "genetic", "breeding", "flock management"],
                "feed_management": ["feed", "nutrition", "feeding", "diet", "food"],
                "disease_prevention": ["disease", "health", "vaccine", "sick", "prevention", "biosecurity"],
                "market_prices": ["market", "price", "pricing", "selling", "money", "profit"],
                "equipment": ["equipment", "tool", "housing", "coop", "infrastructure"],
                "business_management": ["business", "management", "financial", "record", "accounting"],
                "processing": ["processing", "slaughter", "packaging", "value addition"],
                "organic_farming": ["organic", "free range", "natural", "sustainable"],
                "regulations": ["regulation", "policy", "government", "permit", "legal"],
                "technology": ["technology", "digital", "modern", "innovation", "tech"]
            }
            
            for topic, keywords in topic_mappings.items():
                if any(keyword in message_lower for keyword in keywords):
                    selected_topics.append(topic)
            
            # If no automatic matches, use LLM
            if not selected_topics:
                selected_topics = await self._llm_extract_topics(message)
            
            return selected_topics
            
        except Exception as e:
            logger.error(f"Error extracting topics: {e}")
            return []
    
    async def _llm_extract_topics(self, message: str) -> List[str]:
        """Use LLM to extract topic preferences"""
        try:
            system_prompt = """Extract topic preferences from the user's message.
            
            Available topics: {topics}
            
            User message: {message}
            
            Return only the topic names that match the user's interests, separated by commas.
            If no clear topics are mentioned, return an empty string.
            """
            
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=system_prompt.format(
                    topics=", ".join(self.available_topics.keys()),
                    message=message
                ))
            ])
            
            response = await self.llm.ainvoke(prompt.format_messages())
            
            # Parse response
            topics_text = response.content.strip()
            if not topics_text:
                return []
            
            # Extract valid topics
            mentioned_topics = [t.strip() for t in topics_text.split(",")]
            valid_topics = [t for t in mentioned_topics if t in self.available_topics]
            
            return valid_topics
            
        except Exception as e:
            logger.error(f"Error in LLM topic extraction: {e}")
            return []
    
    async def update_user_preferences(
        self, 
        email: str, 
        new_preferences: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update existing user preferences"""
        try:
            # This would integrate with the storage agent
            # For now, returning success message
            
            frequency = new_preferences.get("frequency")
            topics = new_preferences.get("topics", [])
            
            message = f"""✅ **Preferences Updated Successfully!**

**Your Updated Settings:**
- 📧 **Email Frequency**: {frequency.title() if frequency else 'No change'}
- 🎯 **Topics**: {', '.join(topics) if topics else 'No change'}

You'll start receiving content based on these new preferences with your next scheduled newsletter."""

            return {
                "message": message,
                "preferences": new_preferences,
                "status": "updated"
            }
            
        except Exception as e:
            logger.error(f"Error updating preferences: {e}")
            return {
                "message": "I encountered an error updating your preferences. Please try again.",
                "status": "error"
            }
    
    async def get_preference_summary(self, preferences: Dict[str, Any]) -> str:
        """Generate a summary of user preferences"""
        try:
            frequency = preferences.get("frequency", "weekly")
            topics = preferences.get("topics", [])
            
            summary = f"""📋 **Your Current Preferences:**

📧 **Email Frequency**: {frequency.title()}
- You'll receive newsletters {frequency}

🎯 **Selected Topics** ({len(topics)} topics):"""

            for topic in topics:
                topic_desc = self.available_topics.get(topic, topic)
                summary += f"\n   • **{topic.replace('_', ' ').title()}**: {topic_desc}"
            
            summary += f"\n\n💡 Want to change anything? Just let me know!"
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating preference summary: {e}")
            return "Unable to generate preference summary."
    
    def validate_preferences(self, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Validate user preferences"""
        errors = []
        
        frequency = preferences.get("frequency")
        if frequency and frequency not in self.available_frequencies:
            errors.append(f"Invalid frequency: {frequency}. Must be 'daily' or 'weekly'.")
        
        topics = preferences.get("topics", [])
        invalid_topics = [t for t in topics if t not in self.available_topics]
        if invalid_topics:
            errors.append(f"Invalid topics: {', '.join(invalid_topics)}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
