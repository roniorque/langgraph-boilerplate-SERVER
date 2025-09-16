# FastAPI LangGraph MCP Server

A FastAPI server that integrates LangGraph with Model Context Protocol (MCP) servers for n8n and PostgreSQL automation.

## Features

- **FastAPI Backend**: RESTful API with automatic documentation
- **LangGraph Integration**: Workflow orchestration with conditional logic
- **MCP Support**: Connects to n8n and PostgreSQL MCP servers
- **Tool Integration**: Automatic tool discovery and binding
- **CORS Enabled**: Ready for frontend integration

## Setup

1. **Install Dependencies**:
   ```bash
   cd server
   pip install -r requirements.txt
   ```

2. **Environment Configuration**:
   ```bash
   copy .env.example .env
   ```
   Then edit `.env` with your actual API keys.

3. **Install MCP Servers**:
   ```bash
   npm install -g n8n-mcp
   npm install -g @modelcontextprotocol/server-postgres
   ```

## Running the Server

```bash
cd server
python main.py
```

The server will start on http://localhost:8000

## API Endpoints

### Health Check
- `GET /health` - Check server status

### Tools
- `GET /tools` - List available MCP tools

### Chat
- `POST /chat` - Main chat interface with LangGraph
  ```json
  {
    "messages": [
      {"role": "user", "content": "Your message here"}
    ]
  }
  ```

### Testing
- `POST /test-n8n` - Test n8n MCP integration
- `POST /test-postgres` - Test PostgreSQL MCP integration

## MCP Configuration

The server is configured to use:

1. **n8n MCP Server**: For workflow automation
   - API URL: http://172.17.21.23:5678
   - Provides tools for managing n8n workflows

2. **PostgreSQL MCP Server**: For database operations
   - Connection: postgresql://postgres:apple@172.17.21.23:5432/agency_data
   - Provides tools for database queries and operations

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Architecture

```
Client Request → FastAPI → LangGraph → MCP Tools → n8n/PostgreSQL
                    ↓
              Tool Results ← ← ← ← ← ← ← ← ← ← ← ← ← ←
                    ↓
              Response → → → → → → → → → → → → → → Client
```

## Example Usage

```python
import requests

# Chat with the system
response = requests.post("http://localhost:8000/chat", json={
    "messages": [
        {"role": "user", "content": "List all n8n workflows and show database tables"}
    ]
})

print(response.json())
```
