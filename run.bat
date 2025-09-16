@echo off
echo Starting FastAPI LangGraph MCP Server...
echo.
echo Make sure you have:
echo 1. Set OPENAI in your environment
echo 2. Installed n8n-mcp: npm install -g n8n-mcp
echo 3. Installed postgres MCP: npm install -g @modelcontextprotocol/server-postgres
echo.
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python main.py
