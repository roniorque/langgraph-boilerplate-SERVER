import asyncio
import os
import uuid
import time
import json
import requests
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from openai import OpenAI
import httpx
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.language_models.base import BaseLanguageModel
from langchain_core.callbacks.manager import CallbackManagerForLLMRun
from langchain_core.outputs import LLMResult, Generation
import logging
from llm_instructions import get_system_message, get_context_aware_prompt

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="LangGraph MCP Server", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# LLM Configuration
API_URL = os.getenv("LLM_API_URL", "https://api.openai.com/v1/responses")
MODEL = os.getenv("LLM_MODEL", "gpt-5")
API_KEY = os.getenv("MODEL_ACCESS_KEY", "dummy-key")

# Custom LLM class using the working requests approach
class CustomLLM(BaseLanguageModel):
    """Custom LLM that uses the working API implementation"""
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Store API configuration as private attributes
        self._api_url = API_URL
        self._model = MODEL
        self._api_key = API_KEY
    
    def _call(self, prompt: str, stop: Optional[List[str]] = None, run_manager: Optional[CallbackManagerForLLMRun] = None, **kwargs) -> str:
        """Synchronous call - not used in our async setup"""
        raise NotImplementedError("Use ainvoke for async calls")
    
    def predict(self, text: str, *, stop: Optional[List[str]] = None, **kwargs) -> str:
        """Predict method required by base class"""
        raise NotImplementedError("Use ainvoke for async calls")
    
    def predict_messages(self, messages: List, *, stop: Optional[List[str]] = None, **kwargs) -> AIMessage:
        """Predict messages method required by base class"""
        raise NotImplementedError("Use ainvoke for async calls")
    
    async def apredict(self, text: str, *, stop: Optional[List[str]] = None, **kwargs) -> str:
        """Async predict method required by base class"""
        messages = [HumanMessage(content=text)]
        result = await self.ainvoke(messages, **kwargs)
        return result.content
    
    async def apredict_messages(self, messages: List, *, stop: Optional[List[str]] = None, **kwargs) -> AIMessage:
        """Async predict messages method required by base class"""
        return await self.ainvoke(messages, **kwargs)
    
    def invoke(self, input, config=None, **kwargs):
        """Synchronous invoke - not used in our async setup"""
        raise NotImplementedError("Use ainvoke for async calls")
    
    def generate_prompt(self, prompts, stop: Optional[List[str]] = None, **kwargs) -> LLMResult:
        """Generate prompt method required by base class"""
        raise NotImplementedError("Use ainvoke for async calls")
    
    async def agenerate_prompt(self, prompts, stop: Optional[List[str]] = None, **kwargs) -> LLMResult:
        """Async generate prompt method required by base class"""
        results = []
        for prompt in prompts:
            if hasattr(prompt, 'to_messages'):
                messages = prompt.to_messages()
            else:
                messages = [HumanMessage(content=str(prompt))]
            
            result = await self.ainvoke(messages, **kwargs)
            generation = Generation(text=result.content)
            results.append([generation])
        
        return LLMResult(generations=results)
    
    async def ainvoke(self, messages, config=None, **kwargs):
        """Async invoke method that converts LangChain messages to API format"""
        # Convert LangChain messages to API format
        api_messages = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                api_messages.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                api_messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                api_messages.append({"role": "assistant", "content": msg.content})
        
        # Call the working API implementation
        response_content = await self._call_api(api_messages)
        
        # Return as AIMessage
        return AIMessage(content=response_content)
    
    async def _call_api(self, messages, max_tokens=5512, state=None):
        """The working API implementation from openai_utils.py"""
        # Check if analysis request is flagged in state
        use_web_search = state and state.get("is_analysis_request", False)
        
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json"
        }
        
       
        payload = {
            "model": self._model,
            "input": messages
        }
        timeout = 500  
        
        logger.info(f"API Call Debug - URL: {self._api_url}")
        logger.info(f"API Call Debug - Model: {self._model}")
        logger.info(f"API Call Debug - Payload: {payload}")
        logger.info(f"API Call Debug - API Key: {self._api_key[:10]}...")
        
        try:
            # Use httpx for async requests
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(self._api_url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                
                # Debug: Log the response structure to understand the format
                logger.info(f"API Response Debug: {data}")
                
                # Handle OpenAI Responses API format
                if "output" in data and isinstance(data["output"], list):
                    # Look for message type in output array
                    for item in data["output"]:
                        if item.get("type") == "message" and "content" in item:
                            # Extract text from content array
                            content_items = item["content"]
                            if isinstance(content_items, list):
                                for content_item in content_items:
                                    if content_item.get("type") == "output_text" and "text" in content_item:
                                        return content_item["text"]
                            elif isinstance(content_items, str):
                                return content_items
                    
                    # Fallback: if no message found, look for any text content
                    for item in data["output"]:
                        if "text" in item:
                            return item["text"]
                        elif "content" in item and isinstance(item["content"], str):
                            return item["content"]
                
                # Handle different response formats (fallback for other APIs)
                elif "choices" in data:
                    # Standard OpenAI Chat Completions format
                    return data["choices"][0]["message"]["content"]
                elif "content" in data:
                    # Direct content format
                    return data["content"]
                elif "response" in data:
                    # Response wrapper format
                    return data["response"]
                else:
                    # Fallback: return the whole response as string
                    logger.warning(f"Unknown response format: {data}")
                    return str(data)
                
        except httpx.HTTPStatusError as e:
            logger.error(f"API HTTP Error: {e.response.status_code} - {e.response.text}")
            try:
                err_json = e.response.json()
                if "error" in err_json and "message" in err_json["error"]:
                    return f"[LLM API Error: {err_json['error']['message']}]"
            except json.JSONDecodeError:
                pass
            return f"[LLM API Error: {e}]"
        except Exception as e:
            logger.error(f"Network or unexpected error during API call: {e}")
            return f"[LLM Network Error: {e}]"
    
    def bind_tools(self, tools):
        """Bind tools to this LLM - return a wrapped version"""
        return CustomLLMWithTools(self, tools)
    
    @property
    def _llm_type(self) -> str:
        return "custom_llm"

class CustomLLMWithTools:
    """Wrapper that handles tool binding"""
    
    def __init__(self, llm, tools):
        self.llm = llm
        self.tools = tools
    
    async def ainvoke(self, messages, config=None, **kwargs):
        """Invoke with tool support"""
        response = await self.llm.ainvoke(messages, config, **kwargs)
        
        # Check if the response content is a string and contains tool calls in JSON format
        if isinstance(response.content, str):
            try:
                # Attempt to parse the content as JSON
                content_json = json.loads(response.content)
                
                # Check for tool_calls key
                if "tool_calls" in content_json and isinstance(content_json["tool_calls"], list):
                    # Create a new AIMessage with the parsed tool calls
                    return AIMessage(
                        content="",  # No direct text content when making tool calls
                        tool_calls=content_json["tool_calls"]
                    )
            except json.JSONDecodeError:
                # If it's not valid JSON, treat it as a regular message
                pass
        
        # Return the original response if no tool calls are found
        return response

# Pydantic models for API
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    tool_calls: List[Dict[str, Any]] = []
    session_id: str

class SessionRequest(BaseModel):
    session_id: Optional[str] = None

class SessionResponse(BaseModel):
    session_id: str
    message_count: int
    messages: List[ChatMessage]

# Global variables
mcp_client = None
graph = None
model_with_tools = None

# Session memory storage - In production, consider using Redis or database
session_memory: Dict[str, List[Dict[str, str]]] = {}

# Import MCP Configuration from llm_instructions to avoid duplication
from llm_instructions import get_mcp_config
MCP_CONFIG = get_mcp_config()

# Session management functions
def create_session() -> str:
    """Create a new session and return session ID"""
    session_id = str(uuid.uuid4())
    session_memory[session_id] = []
    logger.info(f"Created new session: {session_id}")
    return session_id

def get_session_messages(session_id: str) -> List[Dict[str, str]]:
    """Get conversation history for a session"""
    return session_memory.get(session_id, [])

def add_message_to_session(session_id: str, role: str, content: str):
    """Add a message to session history"""
    if session_id not in session_memory:
        session_memory[session_id] = []
    
    session_memory[session_id].append({
        "role": role,
        "content": content
    })
    
    # Limit session history to prevent memory issues (keep last 20 messages)
    if len(session_memory[session_id]) > 20:
        session_memory[session_id] = session_memory[session_id][-20:]

def clear_session(session_id: str) -> bool:
    """Clear a session's conversation history"""
    if session_id in session_memory:
        del session_memory[session_id]
        logger.info(f"Cleared session: {session_id}")
        return True
    return False

def get_session_stats() -> Dict[str, int]:
    """Get statistics about active sessions"""
    return {
        "active_sessions": len(session_memory),
        "total_messages": sum(len(messages) for messages in session_memory.values())
    }

async def initialize_mcp_and_graph():
    """Initialize MCP client and LangGraph"""
    global mcp_client, graph, model_with_tools
    
    try:
        # Initialize the custom model using the working API implementation
        logger.info(f"Initializing custom model: {MODEL} with API URL: {API_URL}")
        
        # Use our custom LLM implementation
        model = CustomLLM()
        logger.info(f"Successfully initialized custom model with API: {API_URL}")
        
        # Set up MCP client with your configuration
        mcp_client = MultiServerMCPClient(MCP_CONFIG)
        
        # Get tools from MCP servers
        tools = await mcp_client.get_tools()
        logger.info(f"Loaded {len(tools)} tools from MCP servers")
        
        # Bind tools to model
        model_with_tools = model.bind_tools(tools)
        
        # Create ToolNode with logging
        def log_tool_calls(state: MessagesState):
            """Log tool calls and their results for debugging"""
            messages = state["messages"]
            last_message = messages[-1]
            
            if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
                for tool_call in last_message.tool_calls:
                    logger.info(f"Executing tool: {tool_call.get('name', 'unknown')}")
                    logger.info(f"Tool args: {tool_call.get('args', {})}")
            
            return state
        
        tool_node = ToolNode(tools)
        
        async def tool_node_with_logging(state: MessagesState):
            """Wrapper around tool node to add response logging"""
            result = await tool_node.ainvoke(state)
            
            # Log tool responses for debugging
            if "messages" in result:
                for msg in result["messages"]:
                    if hasattr(msg, 'name') and 'n8n' in msg.name.lower():
                        logger.info(f"N8N tool response: {msg.content}")
                    elif hasattr(msg, 'content'):
                        logger.info(f"Tool response content: {msg.content[:200]}...")
            
            return result
        
        def should_continue(state: MessagesState):
            messages = state["messages"]
            last_message = messages[-1]
            if last_message.tool_calls:
                return "tools"
            return END
        
        # Define call_model function with retry logic and system instructions
        async def call_model(state: MessagesState):
            messages = state["messages"]
            
            # Add system message if not present (should be first message)
            if not messages or not isinstance(messages[0], SystemMessage):
                system_msg = SystemMessage(content=get_system_message())
                messages = [system_msg] + messages
            
            # Retry logic for intermittent API failures
            max_retries = 3
            base_delay = 1  # seconds
            
            for attempt in range(max_retries):
                try:
                    logger.info(f"Attempting API call (attempt {attempt + 1}/{max_retries})")
                    response = await model_with_tools.ainvoke(messages)
                    logger.info("API call successful")
                    
                    # Log tool calls for debugging n8n issues
                    if hasattr(response, 'tool_calls') and response.tool_calls:
                        for tool_call in response.tool_calls:
                            logger.info(f"Tool call: {tool_call.get('name', 'unknown')} with args: {tool_call.get('args', {})}")
                    
                    return {"messages": [response]}
                except Exception as api_error:
                    logger.error(f"API error on attempt {attempt + 1}: {api_error}")
                    
                    if attempt < max_retries - 1:  # Don't delay on last attempt
                        delay = base_delay * (2 ** attempt)  # Exponential backoff
                        logger.info(f"Retrying in {delay} seconds...")
                        await asyncio.sleep(delay)
                    else:
                        # Final attempt failed
                        logger.error("All retry attempts failed")
                        error_message = AIMessage(content="I apologize, but I'm experiencing technical difficulties with the AI model. Please try again in a moment.")
                        return {"messages": [error_message]}
        
        # Build the graph
        builder = StateGraph(MessagesState)
        builder.add_node("call_model", call_model)
        builder.add_node("tools", tool_node_with_logging)
        
        builder.add_edge(START, "call_model")
        builder.add_conditional_edges(
            "call_model",
            should_continue,
        )
        builder.add_edge("tools", "call_model")
        
        # Compile the graph
        graph = builder.compile()
        
        logger.info("LangGraph and MCP client initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize MCP and graph: {e}")
        raise

@app.on_event("startup")
async def startup_event():
    """Initialize the application on startup"""
    await initialize_mcp_and_graph()

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global mcp_client
    if mcp_client:
        await mcp_client.close()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    session_stats = get_session_stats()
    return {
        "status": "healthy", 
        "mcp_initialized": mcp_client is not None,
        "session_stats": session_stats
    }

@app.post("/session/create", response_model=SessionResponse)
async def create_new_session():
    """Create a new conversation session"""
    session_id = create_session()
    return SessionResponse(
        session_id=session_id,
        message_count=0,
        messages=[]
    )

@app.get("/session/{session_id}", response_model=SessionResponse)
async def get_session_history(session_id: str):
    """Get conversation history for a session"""
    messages = get_session_messages(session_id)
    return SessionResponse(
        session_id=session_id,
        message_count=len(messages),
        messages=[ChatMessage(role=msg["role"], content=msg["content"]) for msg in messages]
    )

@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """Clear a conversation session"""
    success = clear_session(session_id)
    if success:
        return {"message": f"Session {session_id} cleared successfully"}
    else:
        raise HTTPException(status_code=404, detail="Session not found")

@app.get("/sessions")
async def list_sessions():
    """List all active sessions"""
    sessions = []
    for session_id, messages in session_memory.items():
        sessions.append({
            "session_id": session_id,
            "message_count": len(messages),
            "last_activity": messages[-1]["content"][:50] + "..." if messages else "No messages"
        })
    return {
        "sessions": sessions,
        "total_sessions": len(sessions)
    }

@app.get("/tools")
async def get_available_tools():
    """Get list of available tools from MCP servers"""
    if not mcp_client:
        raise HTTPException(status_code=503, detail="MCP client not initialized")
    
    try:
        tools = await mcp_client.get_tools()
        return {
            "tools": [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.args
                }
                for tool in tools
            ],
            "count": len(tools)
        }
    except Exception as e:
        logger.error(f"Failed to get tools: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get tools: {str(e)}")

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint using LangGraph with MCP tools and session memory"""
    if not graph:
        raise HTTPException(status_code=503, detail="Graph not initialized")
    
    try:
        # Handle session ID
        session_id = request.session_id
        if not session_id:
            session_id = create_session()
        elif session_id not in session_memory:
            # Create session if it doesn't exist
            session_memory[session_id] = []
        
        # Get conversation history from session
        conversation_history = get_session_messages(session_id)
        
        # Convert conversation history to LangChain message format
        langchain_messages = []
        
        # Add system message at the beginning with context awareness
        session_history_length = len(conversation_history)
        system_prompt = get_context_aware_prompt(session_history_length)
        langchain_messages.append(SystemMessage(content=system_prompt))
        
        for msg in conversation_history:
            if msg["role"] == "user":
                langchain_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                langchain_messages.append(AIMessage(content=msg["content"]))
        
        # Add new user message(s) from request
        for msg in request.messages:
            if msg.role == "user":
                langchain_messages.append(HumanMessage(content=msg.content))
                # Store user message in session
                add_message_to_session(session_id, "user", msg.content)
        
        # Invoke the graph with full conversation context
        response = await graph.ainvoke({"messages": langchain_messages})
        
        # Extract the last message from the response
        last_message = response["messages"][-1]
        
        # Handle different message types
        if hasattr(last_message, 'content'):
            response_content = last_message.content
        else:
            response_content = str(last_message)
        
        # Store assistant response in session
        add_message_to_session(session_id, "assistant", response_content)
        
        # Extract tool calls if any
        tool_calls = []
        if hasattr(last_message, 'tool_calls'):
            tool_calls = [
                {
                    "name": tool_call.get("name", ""),
                    "args": tool_call.get("args", {}),
                    "id": tool_call.get("id", "")
                }
                for tool_call in last_message.tool_calls
            ]
        
        return ChatResponse(
            response=response_content,
            tool_calls=tool_calls,
            session_id=session_id
        )
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")

@app.post("/test-n8n")
async def test_n8n():
    """Test endpoint specifically for n8n MCP integration"""
    if not graph:
        raise HTTPException(status_code=503, detail="Graph not initialized")
    
    try:
        # Create a temporary session for testing
        session_id = create_session()
        
        # Include system message for proper context
        system_msg = SystemMessage(content=get_system_message())
        test_message = [
            system_msg,
            HumanMessage(content="List available n8n workflows and their status")
        ]
        
        response = await graph.ainvoke({"messages": test_message})
        last_message = response["messages"][-1]
        
        response_content = last_message.content if hasattr(last_message, 'content') else str(last_message)
        
        return {
            "status": "success",
            "response": response_content,
            "session_id": session_id
        }
        
    except Exception as e:
        logger.error(f"N8N test error: {e}")
        raise HTTPException(status_code=500, detail=f"N8N test failed: {str(e)}")

@app.post("/test-postgres")
async def test_postgres():
    """Test endpoint specifically for PostgreSQL MCP integration"""
    if not graph:
        raise HTTPException(status_code=503, detail="Graph not initialized")
    
    try:
        # Create a temporary session for testing
        session_id = create_session()
        
        # Include system message for proper context
        system_msg = SystemMessage(content=get_system_message())
        test_message = [
            system_msg,
            HumanMessage(content="Show me the available tables in the database")
        ]
        
        response = await graph.ainvoke({"messages": test_message})
        last_message = response["messages"][-1]
        
        response_content = last_message.content if hasattr(last_message, 'content') else str(last_message)
        
        return {
            "status": "success",
            "response": response_content,
            "session_id": session_id
        }
        
    except Exception as e:
        logger.error(f"PostgreSQL test error: {e}")
        raise HTTPException(status_code=500, detail=f"PostgreSQL test failed: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
