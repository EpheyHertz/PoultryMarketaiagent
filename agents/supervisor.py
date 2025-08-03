"""
LangGraph Supervisor Agent for coordinating all other agents
"""
import asyncio
import logging
from typing import Dict, List, Any, Annotated

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import tools_condition
from langgraph.checkpoint.memory import MemorySaver

from agents.email_agent import EmailAgent
from agents.verification_agent import VerificationAgent
from agents.storage_agent import StorageAgent
from agents.schedule_agent import ScheduleAgent
from agents.search_agent import SearchAgent
from agents.rag_agent import RAGAgent
from agents.preference_agent import PreferenceAgent
from config.settings import Settings

logger = logging.getLogger(__name__)

class SupervisorState(MessagesState):
    """Extended state for supervisor with additional context"""
    user_email: str = ""
    verification_code: str = ""
    user_preferences: Dict[str, Any] = {}
    current_step: str = "start"
    context: Dict[str, Any] = {}

class SupervisorAgent:
    """Main supervisor agent coordinating all other agents using LangGraph"""
    
    def __init__(self):
        self.settings = Settings()
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=self.settings.gemini_api_key,
            temperature=0.7
        )
        
        # Initialize sub-agents
        self.email_agent = EmailAgent()
        self.verification_agent = VerificationAgent()
        self.storage_agent = StorageAgent()
        self.schedule_agent = ScheduleAgent()
        self.search_agent = SearchAgent()
        self.rag_agent = RAGAgent()
        self.preference_agent = PreferenceAgent()
        
        # Build the graph
        self.graph = self._build_graph()
    
    async def process_message(self, message: str, context: dict = None) -> dict:
        """Process a user message with context and return response"""
        try:
            # Initialize state with message and context
            initial_state = SupervisorState(
                messages=[HumanMessage(content=message)],
                user_email=context.get("user_email", "") if context else "",
                user_preferences=context.get("preferences", {}) if context else {},
                current_step="start",
                context=context or {}
            )
            
            # Run the graph
            result = await self.graph.ainvoke(initial_state)
            
            # Extract response from the last AI message
            response_message = "I'm here to help with your poultry farming needs!"
            if result.get("messages"):
                last_message = result["messages"][-1]
                if hasattr(last_message, 'content'):
                    response_message = last_message.content
            
            return {
                "response": response_message,
                "agent_type": result.get("current_step", "supervisor"),
                "user_context": result.get("context", {}),
                "next_step": result.get("current_step")
            }
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return {
                "response": "I apologize, but I encountered an error processing your request. Please try again or contact support if the issue persists.",
                "agent_type": "supervisor",
                "user_context": {},
                "next_step": None
            }
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(SupervisorState)
        
        # Add nodes
        workflow.add_node("supervisor", self._supervisor_node)
        workflow.add_node("email_subscription", self._email_subscription_node)
        workflow.add_node("email_verification", self._email_verification_node)
        workflow.add_node("preference_collection", self._preference_collection_node)
        workflow.add_node("storage_operation", self._storage_operation_node)
        workflow.add_node("content_generation", self._content_generation_node)
        workflow.add_node("email_sending", self._email_sending_node)
        workflow.add_node("web_search", self._web_search_node)
        workflow.add_node("rag_query", self._rag_query_node)
        workflow.add_node("scheduling", self._scheduling_node)
        
        # Add edges
        workflow.add_edge(START, "supervisor")
        workflow.add_conditional_edges(
            "supervisor",
            self._route_decision,
            {
                "email_subscription": "email_subscription",
                "email_verification": "email_verification",
                "preference_collection": "preference_collection",
                "storage_operation": "storage_operation",
                "content_generation": "content_generation",
                "email_sending": "email_sending",
                "web_search": "web_search",
                "rag_query": "rag_query",
                "scheduling": "scheduling",
                "end": END
            }
        )
        
        # Return to supervisor after each operation
        for node in ["email_subscription", "email_verification", "preference_collection", 
                    "storage_operation", "content_generation", "email_sending", 
                    "web_search", "rag_query", "scheduling"]:
            workflow.add_edge(node, "supervisor")
        
        return workflow.compile(checkpointer=MemorySaver())
    
    async def _supervisor_node(self, state: SupervisorState) -> SupervisorState:
        """Main supervisor decision-making node"""
        messages = state["messages"]
        last_message = messages[-1] if messages else None
        
        system_prompt = """You are the Supervisor Agent for a Poultry Market AI system in Kenya.
        
        Your role is to coordinate different specialized agents to help users:
        1. Subscribe to email newsletters with verification
        2. Set email frequency preferences (daily/weekly)
        3. Choose topic interests (breeding, feed management, disease prevention, market prices, equipment, etc.)
        4. Generate personalized marketing content
        5. Search for current poultry market information
        6. Retrieve relevant documents from knowledge base
        
        Based on the user's message, decide which agent should handle the request.
        
        Current conversation step: {current_step}
        User email: {user_email}
        User preferences: {user_preferences}
        
        Analyze the user's message and determine the next action needed.
        """
        
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=system_prompt.format(
                current_step=state.get("current_step", "start"),
                user_email=state.get("user_email", ""),
                user_preferences=state.get("user_preferences", {})
            )),
            *messages
        ])
        
        response = await self.llm.ainvoke(prompt.format_messages())
        
        # Update state with supervisor's decision
        state["messages"].append(response)
        state["context"]["supervisor_decision"] = response.content
        
        return state
    
    def _route_decision(self, state: SupervisorState) -> str:
        """Route to appropriate agent based on supervisor decision and context"""
        messages = state["messages"]
        last_message = messages[-1] if messages else None
        current_step = state.get("current_step", "start")
        user_email = state.get("user_email", "")
        
        if not last_message:
            return "end"
        
        message_content = last_message.content.lower()
        
        # Email subscription flow
        if "subscribe" in message_content or "newsletter" in message_content:
            if not user_email:
                return "email_subscription"
            elif current_step == "email_collected":
                return "email_verification"
            elif current_step == "email_verified":
                return "preference_collection"
            elif current_step == "preferences_collected":
                return "storage_operation"
        
        # Verification flow
        if current_step == "verification_sent" or ("code" in message_content and len(user_email) > 0):
            return "email_verification"
        
        # Content generation for existing users
        if "generate" in message_content or "content" in message_content:
            return "content_generation"
        
        # Web search requests
        if "search" in message_content or "current" in message_content or "latest" in message_content:
            return "web_search"
        
        # RAG queries
        if "document" in message_content or "information" in message_content or "tell me about" in message_content:
            return "rag_query"
        
        # Scheduling operations
        if "schedule" in message_content or "frequency" in message_content:
            return "scheduling"
        
        return "end"
    
    async def _email_subscription_node(self, state: SupervisorState) -> SupervisorState:
        """Handle email subscription process"""
        try:
            result = await self.verification_agent.collect_email(state["messages"][-1].content)
            
            if result.get("email"):
                state["user_email"] = result["email"]
                state["current_step"] = "email_collected"
                state["messages"].append(AIMessage(content=result["message"]))
            else:
                state["messages"].append(AIMessage(content="I couldn't extract a valid email address. Please provide your email address to subscribe."))
                
        except Exception as e:
            logger.error(f"Error in email subscription: {e}")
            state["messages"].append(AIMessage(content="I encountered an error while processing your email. Please try again."))
        
        return state
    
    async def _email_verification_node(self, state: SupervisorState) -> SupervisorState:
        """Handle email verification process"""
        try:
            if state["current_step"] == "email_collected":
                # Send verification code
                result = await self.verification_agent.send_verification_code(state["user_email"])
                state["current_step"] = "verification_sent"
                state["messages"].append(AIMessage(content=result["message"]))
            else:
                # Verify code
                user_message = state["messages"][-1].content
                result = await self.verification_agent.verify_code(state["user_email"], user_message)
                
                if result.get("verified"):
                    state["current_step"] = "email_verified"
                    state["messages"].append(AIMessage(content=result["message"]))
                else:
                    state["messages"].append(AIMessage(content=result["message"]))
                    
        except Exception as e:
            logger.error(f"Error in email verification: {e}")
            state["messages"].append(AIMessage(content="I encountered an error during verification. Please try again."))
        
        return state
    
    async def _preference_collection_node(self, state: SupervisorState) -> SupervisorState:
        """Handle user preference collection"""
        try:
            if not state.get("user_preferences"):
                # Start preference collection
                result = await self.preference_agent.start_preference_collection()
                state["messages"].append(AIMessage(content=result["message"]))
            else:
                # Process preference response
                user_message = state["messages"][-1].content
                result = await self.preference_agent.process_preferences(user_message)
                
                if result.get("complete"):
                    state["user_preferences"] = result["preferences"]
                    state["current_step"] = "preferences_collected"
                
                state["messages"].append(AIMessage(content=result["message"]))
                
        except Exception as e:
            logger.error(f"Error in preference collection: {e}")
            state["messages"].append(AIMessage(content="I encountered an error while collecting your preferences. Please try again."))
        
        return state
    
    async def _storage_operation_node(self, state: SupervisorState) -> SupervisorState:
        """Handle data storage operations"""
        try:
            result = await self.storage_agent.store_user_data(
                state["user_email"],
                state["user_preferences"]
            )
            
            state["current_step"] = "subscription_complete"
            state["messages"].append(AIMessage(content=result["message"]))
            
        except Exception as e:
            logger.error(f"Error in storage operation: {e}")
            state["messages"].append(AIMessage(content="I encountered an error while saving your information. Please try again."))
        
        return state
    
    async def _content_generation_node(self, state: SupervisorState) -> SupervisorState:
        """Handle content generation"""
        try:
            user_message = state["messages"][-1].content
            
            # Get user context if available
            user_preferences = state.get("user_preferences", {})
            
            # Generate content using RAG and web search
            rag_content = await self.rag_agent.query_documents(user_message, user_preferences)
            web_content = await self.search_agent.search_web(user_message)
            
            # Generate personalized content
            result = await self.email_agent.generate_marketing_content(
                user_preferences, rag_content, web_content
            )
            
            state["messages"].append(AIMessage(content=result["content"]))
            
        except Exception as e:
            logger.error(f"Error in content generation: {e}")
            state["messages"].append(AIMessage(content="I encountered an error while generating content. Please try again."))
        
        return state
    
    async def _email_sending_node(self, state: SupervisorState) -> SupervisorState:
        """Handle email sending operations"""
        try:
            # This would be called by scheduler for automated emails
            user_email = state.get("user_email")
            if user_email:
                result = await self.email_agent.send_email(
                    user_email,
                    "Poultry Market Update",
                    state["context"].get("generated_content", "")
                )
                state["messages"].append(AIMessage(content=result["message"]))
            
        except Exception as e:
            logger.error(f"Error in email sending: {e}")
            state["messages"].append(AIMessage(content="I encountered an error while sending the email."))
        
        return state
    
    async def _web_search_node(self, state: SupervisorState) -> SupervisorState:
        """Handle web search operations"""
        try:
            user_message = state["messages"][-1].content
            user_preferences = state.get("user_preferences", {})
            
            result = await self.search_agent.search_web(user_message, user_preferences)
            state["messages"].append(AIMessage(content=result["content"]))
            
        except Exception as e:
            logger.error(f"Error in web search: {e}")
            state["messages"].append(AIMessage(content="I encountered an error while searching for information."))
        
        return state
    
    async def _rag_query_node(self, state: SupervisorState) -> SupervisorState:
        """Handle RAG document queries"""
        try:
            user_message = state["messages"][-1].content
            user_preferences = state.get("user_preferences", {})
            
            result = await self.rag_agent.query_documents(user_message, user_preferences)
            state["messages"].append(AIMessage(content=result["content"]))
            
        except Exception as e:
            logger.error(f"Error in RAG query: {e}")
            state["messages"].append(AIMessage(content="I encountered an error while searching documents."))
        
        return state
    
    async def _scheduling_node(self, state: SupervisorState) -> SupervisorState:
        """Handle scheduling operations"""
        try:
            user_message = state["messages"][-1].content
            result = await self.schedule_agent.handle_scheduling(user_message)
            state["messages"].append(AIMessage(content=result["message"]))
            
        except Exception as e:
            logger.error(f"Error in scheduling: {e}")
            state["messages"].append(AIMessage(content="I encountered an error while handling scheduling."))
        
        return state
    
    async def process_message(self, message: str, thread_id: str = "default") -> str:
        """Process a user message through the agent system"""
        try:
            config = {"configurable": {"thread_id": thread_id}}
            
            # Create initial state
            initial_state = {
                "messages": [HumanMessage(content=message)],
                "current_step": "start",
                "user_email": "",
                "user_preferences": {},
                "context": {}
            }
            
            # Run the graph
            result = await self.graph.ainvoke(initial_state, config)
            
            # Return the last AI message
            ai_messages = [msg for msg in result["messages"] if isinstance(msg, AIMessage)]
            return ai_messages[-1].content if ai_messages else "I'm sorry, I couldn't process your request."
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return "I encountered an error while processing your message. Please try again."
