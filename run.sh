#!/bin/bash
echo "Starting FastAPI LangGraph MCP Server..."
echo ""
echo "Make sure you have:"
echo "1. Set ANTHROPIC_API_KEY in your environment"
echo "2. Installed n8n-mcp: npm install -g n8n-mcp"
echo "3. Installed postgres MCP: npm install -g @modelcontextprotocol/server-postgres"
echo ""
cd "$(dirname "$0")"
python main.py
