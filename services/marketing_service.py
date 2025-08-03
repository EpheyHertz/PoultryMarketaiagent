"""
Marketing content generation service for Poultry Market business promotion
"""
import logging
from datetime import datetime
from typing import Dict, List, Any

from services.gemini_service import GeminiService
from services.search_service import SearchService

logger = logging.getLogger(__name__)

class MarketingService:
    """Service for generating marketing content promoting Poultry Market business"""
    
    def __init__(self):
        self.gemini_service = GeminiService()
        self.search_service = SearchService()
        
        # Business information
        self.business_info = {
            "website": "https://poultrymarketke.vercel.app",
            "whatsapp_group": "https://chat.whatsapp.com/IbiitCQgb1KB4Aowo23nBQ?mode=ac_t",
            "facebook_group": "https://www.facebook.com/groups/4228746564014783/?ref=share&mibextid=NSMWBT",
            "whatsapp_channel": "https://whatsapp.com/channel/0029Vb6ZKYi4dTnHKXcni644",
            "name": "Poultry Market Kenya",
            "description": "Kenya's leading platform for poultry farming resources, market insights, and community support"
        }
    
    async def generate_daily_marketing_email(self, user_preferences: List[str] = None) -> Dict[str, str]:
        """Generate daily marketing email with poultry farming tips and business promotion"""
        try:
            # Get current poultry farming insights
            search_query = "poultry farming tips Kenya market prices feed management"
            current_info = await self.search_service.search_poultry_info(search_query)
            
            # Generate content prompt
            prompt = self._create_daily_email_prompt(current_info, user_preferences)
            
            # Generate email content
            email_content = await self.gemini_service.generate_text(prompt)
            
            # Extract subject and body
            parts = email_content.split("SUBJECT:", 1)
            if len(parts) > 1:
                subject_and_body = parts[1].split("BODY:", 1)
                subject = subject_and_body[0].strip()
                body = subject_and_body[1].strip() if len(subject_and_body) > 1 else email_content
            else:
                subject = "Daily Poultry Farming Insights from Poultry Market Kenya"
                body = email_content
            
            return {
                "subject": subject,
                "content": body,
                "type": "daily_marketing"
            }
            
        except Exception as e:
            logger.error(f"Error generating daily marketing email: {e}")
            return self._get_fallback_daily_email()
    
    async def generate_weekly_marketing_email(self, user_preferences: List[str] = None) -> Dict[str, str]:
        """Generate weekly marketing email with comprehensive poultry farming guide"""
        try:
            # Get comprehensive poultry farming information
            search_queries = [
                "poultry farming business opportunities Kenya",
                "chicken breeding best practices",
                "poultry feed management cost optimization",
                "poultry disease prevention vaccination schedule"
            ]
            
            all_info = []
            for query in search_queries:
                info = await self.search_service.search_poultry_info(query)
                all_info.extend(info)
            
            # Generate content prompt
            prompt = self._create_weekly_email_prompt(all_info, user_preferences)
            
            # Generate email content
            email_content = await self.gemini_service.generate_text(prompt)
            
            # Extract subject and body
            parts = email_content.split("SUBJECT:", 1)
            if len(parts) > 1:
                subject_and_body = parts[1].split("BODY:", 1)
                subject = subject_and_body[0].strip()
                body = subject_and_body[1].strip() if len(subject_and_body) > 1 else email_content
            else:
                subject = "Weekly Poultry Farming Guide - Poultry Market Kenya"
                body = email_content
            
            return {
                "subject": subject,
                "content": body,
                "type": "weekly_marketing"
            }
            
        except Exception as e:
            logger.error(f"Error generating weekly marketing email: {e}")
            return self._get_fallback_weekly_email()
    
    def _create_daily_email_prompt(self, current_info: List[Dict], user_preferences: List[str] = None) -> str:
        """Create prompt for daily marketing email"""
        preferences_text = ", ".join(user_preferences) if user_preferences else "general poultry farming"
        
        current_info_text = ""
        if current_info:
            current_info_text = "\\n".join([f"- {info.get('snippet', '')}" for info in current_info[:3]])
        
        return f"""
Generate a daily poultry farming newsletter email that provides value to Kenyan farmers while promoting Poultry Market Kenya platform.

BUSINESS INFORMATION:
- Website: {self.business_info['website']}
- WhatsApp Group: {self.business_info['whatsapp_group']}
- Facebook Group: {self.business_info['facebook_group']}
- WhatsApp Channel: {self.business_info['whatsapp_channel']}

USER INTERESTS: {preferences_text}

CURRENT MARKET INFORMATION:
{current_info_text}

REQUIREMENTS:
1. Start with "SUBJECT:" followed by an engaging subject line
2. Follow with "BODY:" and the email content
3. Include practical poultry farming tips relevant to Kenya
4. Mention current market insights or seasonal advice
5. Naturally promote our platform and community groups
6. Include clear call-to-action to visit our website or join WhatsApp group
7. Keep tone friendly, informative, and professional
8. Focus on value for poultry farmers
9. Include emojis sparingly for engagement
10. End with invitation to join our community

Format as HTML email with proper structure and styling cues.
"""
    
    def _create_weekly_email_prompt(self, all_info: List[Dict], user_preferences: List[str] = None) -> str:
        """Create prompt for weekly marketing email"""
        preferences_text = ", ".join(user_preferences) if user_preferences else "comprehensive poultry farming"
        
        info_summary = ""
        if all_info:
            info_summary = "\\n".join([f"- {info.get('snippet', '')}" for info in all_info[:5]])
        
        return f"""
Generate a comprehensive weekly poultry farming newsletter that serves as a valuable resource guide while promoting Poultry Market Kenya.

BUSINESS INFORMATION:
- Website: {self.business_info['website']}
- WhatsApp Group: {self.business_info['whatsapp_group']}
- Facebook Group: {self.business_info['facebook_group']}
- WhatsApp Channel: {self.business_info['whatsapp_channel']}

USER INTERESTS: {preferences_text}

COMPREHENSIVE FARMING INFORMATION:
{info_summary}

REQUIREMENTS:
1. Start with "SUBJECT:" followed by an engaging subject line
2. Follow with "BODY:" and the detailed email content
3. Create a comprehensive guide covering:
   - Breeding tips and best practices
   - Feed management and cost optimization
   - Disease prevention and health management
   - Market insights and pricing trends
   - Business management advice
4. Include success stories or case studies
5. Prominently feature Poultry Market Kenya platform benefits
6. Multiple call-to-actions throughout the email
7. Resource section with links to our platforms
8. Community highlights and member benefits
9. Upcoming opportunities or seasonal advice
10. Professional yet approachable tone

Format as an engaging HTML newsletter with sections, headers, and proper styling.
"""
    
    def _get_fallback_daily_email(self) -> Dict[str, str]:
        """Fallback daily email content"""
        return {
            "subject": "Daily Poultry Farming Tips - Join Poultry Market Kenya Community",
            "content": f"""
<h2>🐔 Daily Poultry Farming Insights</h2>

<p>Hello Poultry Farmer,</p>

<p>Today's tip: <strong>Maintain consistent feeding schedules</strong> to optimize egg production and bird health. Feed your chickens at the same times each day to establish a routine that maximizes productivity.</p>

<h3>Why Join Poultry Market Kenya?</h3>
<ul>
<li>🎯 Daily farming tips and insights</li>
<li>💰 Market price updates and trends</li>
<li>🤝 Connect with fellow farmers</li>
<li>📚 Access to expert knowledge</li>
</ul>

<p><strong>Ready to grow your poultry business?</strong></p>

<p>
<a href="{self.business_info['website']}" style="background-color: #28a745; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px;">Visit Our Website</a>
</p>

<p>Join our active community:</p>
<ul>
<li>📱 <a href="{self.business_info['whatsapp_group']}">WhatsApp Group</a></li>
<li>📘 <a href="{self.business_info['facebook_group']}">Facebook Community</a></li>
<li>📢 <a href="{self.business_info['whatsapp_channel']}">WhatsApp Channel</a></li>
</ul>

<p>Happy farming!<br>
The Poultry Market Kenya Team</p>
""",
            "type": "daily_marketing"
        }
    
    def _get_fallback_weekly_email(self) -> Dict[str, str]:
        """Fallback weekly email content"""
        return {
            "subject": "Weekly Poultry Farming Guide - Transform Your Business with Poultry Market Kenya",
            "content": f"""
<h1>🐓 Weekly Poultry Farming Success Guide</h1>

<p>Dear Poultry Entrepreneur,</p>

<p>This week's comprehensive guide covers everything you need to build a successful poultry business in Kenya.</p>

<h2>🎯 This Week's Focus Areas</h2>

<h3>1. Breeding Excellence</h3>
<p>Select high-quality breeding stock and maintain proper breeding ratios. One rooster for every 8-10 hens ensures optimal fertility rates.</p>

<h3>2. Feed Management</h3>
<p>Optimize feed costs by purchasing in bulk and storing properly. Consider supplementing with locally available ingredients like maize and green vegetables.</p>

<h3>3. Health Management</h3>
<p>Implement a vaccination schedule and maintain clean living conditions. Prevention is always cheaper than treatment.</p>

<h3>4. Market Strategy</h3>
<p>Diversify your income streams with eggs, meat, and value-added products. Build relationships with local buyers and restaurants.</p>

<h2>🚀 Why Poultry Market Kenya is Your Success Partner</h2>

<div style="background-color: #e8f5e8; padding: 20px; border-left: 4px solid #28a745; margin: 20px 0;">
<h3>Platform Benefits:</h3>
<ul>
<li>📊 Real-time market price tracking</li>
<li>🎓 Expert training resources</li>
<li>🤝 Direct connection with buyers</li>
<li>💡 Innovation and technology updates</li>
<li>📈 Business growth strategies</li>
</ul>
</div>

<h2>🎯 Take Action Today</h2>

<p style="text-align: center;">
<a href="{self.business_info['website']}" style="background-color: #007bff; color: white; padding: 15px 30px; text-decoration: none; border-radius: 5px; font-weight: bold;">Explore Our Platform</a>
</p>

<h3>Join Our Thriving Community</h3>
<p>Connect with over 1,000+ poultry farmers across Kenya:</p>

<ul>
<li>💬 <a href="{self.business_info['whatsapp_group']}"><strong>WhatsApp Group</strong></a> - Daily discussions and support</li>
<li>📘 <a href="{self.business_info['facebook_group']}"><strong>Facebook Community</strong></a> - Share experiences and learn</li>
<li>📢 <a href="{self.business_info['whatsapp_channel']}"><strong>WhatsApp Channel</strong></a> - Latest updates and opportunities</li>
</ul>

<p><strong>Success starts with community. Join us today!</strong></p>

<p>To your poultry farming success,<br>
<strong>The Poultry Market Kenya Team</strong></p>

<hr>
<p style="font-size: 12px; color: #666;">
Visit our website: <a href="{self.business_info['website']}">{self.business_info['website']}</a><br>
Follow us for daily tips and market insights.
</p>
""",
            "type": "weekly_marketing"
        }