"""
Chat API for user interaction with the AI agent system
"""
import logging
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from agents.supervisor import SupervisorAgent
from database.connection import get_db_session
from models import User, ChatThread, ChatMessage
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from utils.validation import validate_email

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])

# Request/Response Models
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="User message")
    email: Optional[str] = Field(None, description="User email for identification")
    thread_id: Optional[str] = Field(None, description="Existing thread ID for conversation continuity")

class ChatResponse(BaseModel):
    response: str = Field(..., description="AI agent response")
    thread_id: str = Field(..., description="Thread ID for conversation continuity")
    timestamp: datetime = Field(..., description="Response timestamp")
    agent_type: str = Field(..., description="Type of agent that handled the request")

class ThreadListResponse(BaseModel):
    threads: List[Dict[str, Any]] = Field(..., description="List of user's chat threads")
    total: int = Field(..., description="Total number of threads")

class MessageHistory(BaseModel):
    messages: List[Dict[str, Any]] = Field(..., description="Chat message history")
    thread_id: str = Field(..., description="Thread ID")

# Memory storage for active conversations
conversation_memory: Dict[str, Dict[str, Any]] = {}

def get_or_create_thread_memory(thread_id: str) -> Dict[str, Any]:
    """Get or create memory for a conversation thread"""
    if thread_id not in conversation_memory:
        conversation_memory[thread_id] = {
            "messages": [],
            "user_context": {},
            "preferences": {},
            "state": "initial",
            "created_at": datetime.utcnow()
        }
    return conversation_memory[thread_id]

async def get_or_create_user(email: str, session: AsyncSession) -> User:
    """Get existing user or create a new one"""
    try:
        # Check if user exists
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user:
            # Create new user
            user = User(
                email=email,
                is_verified=False,
                created_at=datetime.utcnow()
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            logger.info(f"Created new user: {email}")
        
        return user
    except Exception as e:
        logger.error(f"Error managing user {email}: {e}")
        try:
            await session.rollback()
        except:
            pass
        raise

async def get_or_create_thread(user_id: int, thread_id: Optional[str], session: AsyncSession) -> ChatThread:
    """Get existing thread or create a new one"""
    try:
        if thread_id:
            # Try to get existing thread
            result = await session.execute(
                select(ChatThread).where(
                    ChatThread.thread_id == thread_id,
                    ChatThread.user_id == user_id
                )
            )
            thread = result.scalar_one_or_none()
            if thread:
                return thread
        
        # Create new thread
        new_thread_id = str(uuid.uuid4())
        thread = ChatThread(
            thread_id=new_thread_id,
            user_id=user_id,
            title="Poultry Farming Chat",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        session.add(thread)
        await session.commit()
        await session.refresh(thread)
        logger.info(f"Created new thread: {new_thread_id}")
        
        return thread
    except Exception as e:
        logger.error(f"Error managing thread: {e}")
        try:
            await session.rollback()
        except:
            pass
        raise

async def save_message(thread_id: str, user_message: str, ai_response: str, agent_type: str, session: AsyncSession):
    """Save chat messages to database"""
    try:
        # Save user message
        user_msg = ChatMessage(
            thread_id=thread_id,
            message=user_message,
            sender="user",
            timestamp=datetime.utcnow()
        )
        session.add(user_msg)
        
        # Save AI response
        ai_msg = ChatMessage(
            thread_id=thread_id,
            message=ai_response,
            sender="assistant",
            agent_type=agent_type,
            timestamp=datetime.utcnow()
        )
        session.add(ai_msg)
        
        await session.commit()
    except Exception as e:
        logger.error(f"Error saving messages: {e}")
        try:
            await session.rollback()
        except:
            pass

@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest):
    """Send a message to the AI agent and get a response"""
    try:
        # Handle database session separately to avoid context manager issues
        async with get_db_session() as session:
            # Handle optional email - only validate if provided
            user = None
            if request.email:
                if not validate_email(request.email):
                    raise HTTPException(status_code=400, detail="Invalid email format")
                try:
                    user = await get_or_create_user(request.email, session)
                except Exception as e:
                    logger.error(f"Error creating user: {e}")
                    # Continue without user - treat as anonymous
                    user = None
        
            # Get or create thread
            thread = None
            if user:
                try:
                    thread = await get_or_create_thread(user.id, request.thread_id, session)
                except Exception as e:
                    logger.error(f"Error creating thread for user: {e}")
                    # Fallback to anonymous thread
                    thread_id = request.thread_id or str(uuid.uuid4())
                    thread = type('Thread', (), {'thread_id': thread_id})()
            else:
                # For anonymous users, use provided thread_id or create a new one
                thread_id = request.thread_id or str(uuid.uuid4())
                thread = type('Thread', (), {'thread_id': thread_id})()
        
            # Get thread memory
            memory = get_or_create_thread_memory(thread.thread_id)
            
            # Ensure memory has correct structure
            if not isinstance(memory, dict):
                memory = {
                    "messages": [],
                    "user_context": {},
                    "preferences": {}
                }
            
            # Ensure messages is a list
            if "messages" not in memory or not isinstance(memory["messages"], list):
                memory["messages"] = []
            
            # Add user message to memory
            memory["messages"].append({
                "role": "user",
                "content": request.message,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Generate AI response with subscription prompts for anonymous users
            base_response = _get_poultry_farming_response(request.message)
            
            # Add subscription prompt for anonymous users
            if not user and not _contains_subscription_decline(request.message):
                base_response += _get_subscription_prompt()
            
            response_data = {
                "response": base_response,
                "agent_type": "poultry_expert",
                "user_context": {},
                "next_step": None
            }
            
            # Add AI response to memory
            memory["messages"].append({
                "role": "assistant",
                "content": response_data["response"],
                "agent_type": response_data.get("agent_type", "supervisor"),
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Update memory context if provided
            if "user_context" in response_data:
                memory["user_context"].update(response_data["user_context"])
            
            # Save to database if user is registered
            if user and hasattr(thread, 'thread_id'):
                try:
                    await save_message(
                        thread.thread_id,
                        request.message,
                        response_data["response"],
                        response_data.get("agent_type", "supervisor"),
                        session
                    )
                except Exception as e:
                    logger.error(f"Error saving message to database: {e}")
                    # Continue without saving - in-memory conversation still works
            
            return ChatResponse(
                response=response_data["response"],
                thread_id=thread.thread_id,
                timestamp=datetime.utcnow(),
                agent_type=response_data.get("agent_type", "supervisor")
            )
        
    except Exception as e:
        logger.error(f"Error processing chat message: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")

@router.get("/threads", response_model=ThreadListResponse)
async def get_user_threads(
    email: str,
    session: AsyncSession = Depends(get_db_session)
):
    """Get all chat threads for a user"""
    try:
        if not validate_email(email):
            raise HTTPException(status_code=400, detail="Invalid email format")
        
        # Get user
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user:
            return ThreadListResponse(threads=[], total=0)
        
        # Get user's threads
        result = await session.execute(
            select(ChatThread).where(ChatThread.user_id == user.id)
            .order_by(ChatThread.updated_at.desc())
        )
        threads = result.scalars().all()
        
        thread_list = []
        for thread in threads:
            thread_list.append({
                "thread_id": thread.thread_id,
                "title": thread.title,
                "created_at": thread.created_at.isoformat(),
                "updated_at": thread.updated_at.isoformat()
            })
        
        return ThreadListResponse(threads=thread_list, total=len(thread_list))
        
    except Exception as e:
        logger.error(f"Error getting user threads: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving threads: {str(e)}")

@router.get("/thread/{thread_id}/messages", response_model=MessageHistory)
async def get_thread_messages(
    thread_id: str,
    email: str,
    session: AsyncSession = Depends(get_db_session)
):
    """Get message history for a specific thread"""
    try:
        if not validate_email(email):
            raise HTTPException(status_code=400, detail="Invalid email format")
        
        # Verify user owns the thread
        result = await session.execute(
            select(ChatThread)
            .join(User)
            .where(ChatThread.thread_id == thread_id, User.email == email)
        )
        thread = result.scalar_one_or_none()
        
        if not thread:
            raise HTTPException(status_code=404, detail="Thread not found")
        
        # Get messages
        result = await session.execute(
            select(ChatMessage)
            .where(ChatMessage.thread_id == thread_id)
            .order_by(ChatMessage.timestamp.asc())
        )
        messages = result.scalars().all()
        
        message_list = []
        for msg in messages:
            message_list.append({
                "id": msg.id,
                "message": msg.message,
                "sender": msg.sender,
                "agent_type": msg.agent_type,
                "timestamp": msg.timestamp.isoformat()
            })
        
        return MessageHistory(messages=message_list, thread_id=thread_id)
        
    except Exception as e:
        logger.error(f"Error getting thread messages: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving messages: {str(e)}")

@router.delete("/thread/{thread_id}")
async def delete_thread(
    thread_id: str,
    email: str,
    session: AsyncSession = Depends(get_db_session)
):
    """Delete a chat thread and its messages"""
    try:
        if not validate_email(email):
            raise HTTPException(status_code=400, detail="Invalid email format")
        
        # Verify user owns the thread
        result = await session.execute(
            select(ChatThread)
            .join(User)
            .where(ChatThread.thread_id == thread_id, User.email == email)
        )
        thread = result.scalar_one_or_none()
        
        if not thread:
            raise HTTPException(status_code=404, detail="Thread not found")
        
        # Delete messages first
        await session.execute(
            select(ChatMessage).where(ChatMessage.thread_id == thread_id)
        )
        
        # Delete thread
        await session.delete(thread)
        await session.commit()
        
        # Clean up memory
        if thread_id in conversation_memory:
            del conversation_memory[thread_id]
        
        return {"message": "Thread deleted successfully"}
        
    except Exception as e:
        logger.error(f"Error deleting thread: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Error deleting thread: {str(e)}")

def _get_poultry_farming_response(message: str) -> str:
    """Generate contextual poultry farming response"""
    message_lower = message.lower()
    
    # Business promotion content
    business_links = """
    
🌟 **Join our thriving poultry farming community:**
📱 WhatsApp Group: https://chat.whatsapp.com/IbiitCQgb1KB4Aowo23nBQ?mode=ac_t
📘 Facebook Group: https://www.facebook.com/groups/4228746564014783/?ref=share&mibextid=NSMWBT
📢 WhatsApp Channel: https://whatsapp.com/channel/0029Vb6ZKYi4dTnHKXcni644
🌐 Visit our website: https://poultrymarketke.vercel.app
"""
    
    if any(word in message_lower for word in ["hello", "hi", "start", "help"]):
        return f"""Hello! Welcome to Poultry Market Kenya's AI assistant! 

I'm here to help you succeed in poultry farming. Whether you're just starting out or looking to expand your operations, I can provide guidance on:

🐓 **Breeding & Genetics** - Selecting the right breeds for your goals
🌾 **Feed Management** - Optimizing nutrition and reducing costs  
💊 **Health & Disease Prevention** - Keeping your flock healthy
💰 **Market Strategies** - Maximizing profits and finding buyers
🏗️ **Equipment & Housing** - Setting up efficient operations
📊 **Business Management** - Planning and scaling your farm

What specific aspect of poultry farming would you like to learn about?{business_links}"""

    elif any(word in message_lower for word in ["breed", "chicken", "egg", "layer"]):
        return f"""🐓 **Poultry Breeding in Kenya**

For successful poultry farming in Kenya, consider these popular breeds:

**For Egg Production:**
- Rhode Island Red - Hardy, good layers (250-300 eggs/year)
- Leghorn - Excellent layers (300+ eggs/year)
- Australorp - Dual purpose, cold hardy

**For Meat Production:**
- Broilers - Fast growth (6-8 weeks to market)
- Kenbro - Local hybrid, disease resistant
- Rainbow Rooster - Good meat quality

**Key Tips:**
✅ Choose breeds suited to your climate
✅ Buy from certified suppliers
✅ Vaccinate according to schedule
✅ Maintain proper breeding ratios (1:10-12)

Need specific advice on breed selection for your location?{business_links}"""

    elif any(word in message_lower for word in ["feed", "nutrition", "cost", "reduce"]):
        return f"""🌾 **Poultry Feed Management in Kenya**

**Feed Types & Stages:**
- Starter (0-8 weeks): 20-24% protein
- Grower (8-18 weeks): 16-18% protein  
- Layer (18+ weeks): 16-18% protein + calcium
- Broiler finisher: 18-20% protein

**Cost-Saving Tips:**
💰 Buy feed in bulk during harvest season
💰 Supplement with local ingredients (maize, greens)
💰 Make your own feed if volume justifies it
💰 Store properly to prevent wastage

**Quality Indicators:**
✅ No mold or rancid smell
✅ Proper texture and color
✅ Check expiry dates
✅ Buy from reputable suppliers

Want a detailed feeding schedule for your flock size?{business_links}"""

    elif "disease" in message_lower or "health" in message_lower:
        return f"""💊 **Poultry Health Management**

**Essential Vaccinations:**
- Newcastle Disease (Day 1, repeat every 3 months)
- Infectious Bronchitis (Week 1, Week 6)
- Fowl Pox (Week 8-12)
- Gumboro (Week 2-3)

**Disease Prevention:**
🛡️ Maintain clean, dry housing
🛡️ Provide fresh water daily
🛡️ Quarantine new birds (2 weeks)
🛡️ Regular health monitoring
🛡️ Proper ventilation

**Warning Signs:**
⚠️ Reduced appetite or water intake
⚠️ Lethargy or unusual behavior
⚠️ Respiratory symptoms
⚠️ Diarrhea or unusual droppings
⚠️ Sudden mortality

Always consult a veterinarian for proper diagnosis and treatment.{business_links}"""

    elif "market" in message_lower or "sell" in message_lower or "price" in message_lower:
        return f"""💰 **Poultry Market Strategies in Kenya**

**Current Market Opportunities:**
📈 Fresh eggs: KES 12-15 per egg (retail)
📈 Broiler meat: KES 400-600 per kg
📈 Indigenous chicken: KES 800-1200 per bird
📈 Day-old chicks: KES 80-120 each

**Marketing Channels:**
🎯 Direct to consumers (highest margins)
🎯 Local markets and shops
🎯 Hotels and restaurants
🎯 Schools and institutions
🎯 Online platforms and social media

**Value Addition:**
✨ Processed products (sausages, nuggets)
✨ Free-range/organic certification
✨ Farm-fresh branding
✨ Home delivery services

Ready to connect with buyers and expand your market reach?{business_links}"""

    elif "start" in message_lower or "begin" in message_lower or "how" in message_lower:
        return f"""🚀 **Starting Your Poultry Farm - Step by Step**

**Phase 1: Planning (Week 1-2)**
1. Choose your focus (eggs, meat, or both)
2. Secure suitable land/space
3. Develop business plan and budget
4. Source reliable suppliers

**Phase 2: Setup (Week 3-4)**  
1. Build or prepare housing
2. Install feeding and watering systems
3. Set up biosecurity measures
4. Purchase initial equipment

**Phase 3: Launch (Week 5+)**
1. Buy your first batch of birds
2. Implement feeding and health programs
3. Start record keeping
4. Begin marketing your products

**Startup Costs (50 layers):**
- Housing: KES 30,000-50,000
- Birds: KES 5,000-8,000
- Feed (3 months): KES 15,000-20,000
- Equipment: KES 10,000-15,000

Need a detailed business plan template?{business_links}"""

    else:
        return f"""I'm here to help with all aspects of poultry farming! 

I can assist you with:
• Breed selection and genetics
• Feed management and nutrition
• Health and disease prevention  
• Housing and equipment
• Market strategies and pricing
• Business planning and scaling
• Record keeping and management

Please ask me about any specific topic you'd like to learn about, or let me know what challenges you're facing with your poultry operation.{business_links}"""

def _contains_subscription_decline(message: str) -> bool:
    """Check if message contains subscription decline keywords"""
    decline_words = ["no thanks", "not interested", "don't want", "no email", "decline", "skip"]
    return any(word in message.lower() for word in decline_words)

def _get_subscription_prompt() -> str:
    """Get subscription prompt for anonymous users"""
    return """

📧 **Want personalized poultry farming tips delivered to your inbox?**

Join thousands of successful Kenyan farmers who receive our expert guidance:
• Daily farming tips and market insights
• Weekly comprehensive guides and business strategies  
• Exclusive community access and networking opportunities

Simply provide your email address in your next message to subscribe to our free newsletter and unlock premium farming resources!"""