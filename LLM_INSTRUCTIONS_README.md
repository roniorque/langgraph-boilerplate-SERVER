# LLM Instructions Documentation

This document explains how the LLM instructions are structured and used in the LangGraph MCP Automation Server.

## Overview

The LLM instructions have been separated into a dedicated file (`llm_instructions.py`) to improve maintainability, allow easy updates to the AI behavior, and provide clear documentation of the system's capabilities.

## File Structure

### `llm_instructions.py`
Contains all prompts, instructions, and guidelines for the LLM:

- **SYSTEM_PROMPT**: Core system message defining the LLM's role and capabilities
- **N8N_INSTRUCTIONS**: Specific guidelines for N8N workflow operations
- **POSTGRES_INSTRUCTIONS**: Database operation guidelines
- **ERROR_HANDLING_INSTRUCTIONS**: How to handle and communicate errors
- **TOOL_SELECTION_GUIDELINES**: Logic for choosing appropriate tools

### Key Functions

#### `get_system_message()`
Returns the complete system message combining all instruction components.

#### `get_context_aware_prompt(session_history_length)`
Provides context-aware prompts that adapt based on:
- Whether it's a new conversation or continuing session
- Length of conversation history
- Session state

## Integration with main.py

The instructions are integrated into the LangGraph workflow through:

1. **System Message Injection**: Every conversation starts with a SystemMessage containing the full instructions
2. **Context Awareness**: Different prompts for new vs. continuing conversations
3. **Tool Guidance**: Instructions help the LLM choose appropriate MCP tools

## Customization

To modify the LLM behavior:

1. Edit the relevant instruction sections in `llm_instructions.py`
2. The changes will automatically apply to new conversations
3. No need to restart the server for instruction updates

## Instruction Categories

### 1. Role Definition
- Defines the LLM as an automation assistant
- Specifies expertise areas (N8N, PostgreSQL)
- Sets communication style expectations

### 2. Tool Usage Guidelines
- When to use N8N MCP tools vs PostgreSQL MCP tools
- How to handle tool errors and failures
- Best practices for tool selection

### 3. Communication Style
- Professional and helpful tone
- Clear explanations of technical concepts
- Step-by-step guidance for complex operations

### 4. Safety and Best Practices
- Data integrity considerations
- Error handling approaches
- Security-conscious operations

## Benefits of Separate Instructions File

1. **Maintainability**: Easy to update AI behavior without touching core logic
2. **Version Control**: Track changes to instructions separately
3. **Testing**: Can experiment with different instruction sets
4. **Documentation**: Clear separation of AI behavior from system functionality
5. **Collaboration**: Non-technical team members can review and suggest instruction improvements

## Future Enhancements

The instruction system can be extended to support:
- Role-based instruction sets for different user types
- Dynamic instruction loading based on conversation context
- A/B testing of different instruction approaches
- Integration with external configuration systems
