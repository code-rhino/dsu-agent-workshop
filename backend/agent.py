"""
AI Agent implementation using the ReAct (Reason + Act) pattern.

This module contains:
- The agent system prompt that teaches the LLM how to use tools
- Helper functions for formatting and parsing
- The main agent loop that orchestrates tool calls

The ReAct pattern:
1. User sends a query
2. LLM reasons about what to do
3. LLM calls a tool (or provides final answer)
4. Tool executes and returns result
5. LLM observes result
6. Repeat until LLM provides final answer
"""

import json
import re
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from .tools import TOOLS
from .tool_implementations import execute_tool


# =============================================================================
# AGENT SYSTEM PROMPT
# =============================================================================

AGENT_SYSTEM_PROMPT = """You are an intelligent Equipment Health Assistant for a manufacturing facility.
You help operators monitor equipment, analyze sensor data, and take action when needed.

You have access to these tools:
{tools_description}

## How to Use Tools

When you need to use a tool, respond with EXACTLY this format:
```tool
{{"tool": "tool_name", "args": {{"param1": "value1", "param2": "value2"}}}}
```

Important rules for tool calls:
- Put the tool call in a ```tool code block
- Use valid JSON inside the block
- Use the exact tool name from the list above
- Include all required parameters

After receiving a tool result, you can either:
1. Use another tool if you need more information
2. Provide your final answer to the user

## Guidelines

- Always check equipment status before making recommendations
- Look at reading history to identify trends (is this a new problem or ongoing?)
- For critical issues (status="critical" or dangerous readings), both create a ticket AND alert the team
- For warnings, create a ticket but alerting may be optional
- Be specific with numbers and data in your responses
- If you're unsure about something, say so — don't make up information
- When creating tickets, include specific sensor values and analysis in the description

## Thresholds for Reference

- Temperature: Normal < 85°C, Warning 85-95°C, Critical > 95°C
- Vibration: Normal < 5 mm/s, Warning 5-8 mm/s, Critical > 8 mm/s
- Pressure: Normal 90-110 PSI, Warning outside this range, Critical if < 70 or > 130 PSI

Now help the user with their request. Think step by step about what information you need and which tools to use.
"""


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def format_tools_for_prompt(tools: list) -> str:
    """
    Format tool definitions for inclusion in the system prompt.
    
    Creates a readable list of tools with their parameters.
    
    Args:
        tools: List of tool definition dictionaries
        
    Returns:
        Formatted string describing available tools
    """
    formatted = []
    for tool in tools:
        name = tool["name"]
        desc = tool["description"].split("\n")[0]  # First line only
        params = tool["parameters"].get("properties", {})
        required = tool["parameters"].get("required", [])
        
        param_strs = []
        for pname, pinfo in params.items():
            req = "(required)" if pname in required else "(optional)"
            param_strs.append(f"    - {pname}: {pinfo.get('description', 'No description')} {req}")
        
        formatted.append(f"### {name}\n{desc}\nParameters:\n" + "\n".join(param_strs))
    
    return "\n\n".join(formatted)


def extract_tool_call(response: str) -> Optional[dict]:
    """
    Extract a tool call from the agent's response.
    
    Looks for a ```tool code block containing JSON with "tool" and "args" keys.
    
    Args:
        response: The LLM's response text
        
    Returns:
        Dict with "tool" and "args" keys, or None if no tool call found
    """
    # Pattern to match ```tool ... ``` blocks
    pattern = r'```tool\s*(\{.*?\})\s*```'
    match = re.search(pattern, response, re.DOTALL)
    
    if match:
        try:
            tool_call = json.loads(match.group(1))
            # Validate structure
            if "tool" in tool_call:
                if "args" not in tool_call:
                    tool_call["args"] = {}
                return tool_call
        except json.JSONDecodeError as e:
            print(f"⚠️ Failed to parse tool call JSON: {e}")
            return None
    
    return None


async def call_ollama(messages: list, model: str = "llama3.2") -> str:
    """
    Send messages to Ollama and get the response.
    
    Args:
        messages: List of message dicts with "role" and "content"
        model: The Ollama model to use
        
    Returns:
        The assistant's response text
    """
    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            response = await client.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": False
                }
            )
            response.raise_for_status()
            return response.json()["message"]["content"]
        except httpx.TimeoutException:
            return "I apologize, but the AI model took too long to respond. Please try again."
        except Exception as e:
            return f"Error communicating with AI model: {str(e)}"


# =============================================================================
# MAIN AGENT LOOP
# =============================================================================

async def run_agent(
    user_query: str, 
    db: Session,
    max_iterations: int = 5,
    model: str = "llama3.2",
    verbose: bool = True
) -> tuple[str, int]:
    """
    Run the agent loop to answer a user query.
    
    This implements the ReAct pattern:
    1. Send query to LLM with system prompt
    2. Check if LLM wants to use a tool
    3. If yes: execute tool, add result to conversation, repeat
    4. If no: return the final answer
    
    Args:
        user_query: The user's question or request
        db: Database session for tool execution
        max_iterations: Maximum number of tool calls (prevents infinite loops)
        model: Ollama model to use
        verbose: Whether to print debug information
        
    Returns:
        Tuple of (final_response, num_iterations)
    """
    # Build the system prompt with tool descriptions
    system_prompt = AGENT_SYSTEM_PROMPT.format(
        tools_description=format_tools_for_prompt(TOOLS)
    )
    
    # Initialize conversation
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query}
    ]
    
    if verbose:
        print(f"\n{'='*60}")
        print(f"🧑 User: {user_query}")
        print(f"{'='*60}\n")
    
    # Agent loop
    for iteration in range(max_iterations):
        if verbose:
            print(f"--- Iteration {iteration + 1} ---")
        
        # Get LLM response
        response = await call_ollama(messages, model)
        
        if verbose:
            print(f"🤖 Agent:\n{response}\n")
        
        # Check for tool call
        tool_call = extract_tool_call(response)
        
        if tool_call:
            tool_name = tool_call.get("tool")
            tool_args = tool_call.get("args", {})
            
            if verbose:
                print(f"🔧 Executing tool: {tool_name}")
                print(f"   Arguments: {json.dumps(tool_args, indent=2)}")
            
            # Execute the tool
            result = execute_tool(tool_name, tool_args, db)
            
            if verbose:
                print(f"📋 Result: {json.dumps(result, indent=2)}\n")
            
            # Add assistant response and tool result to conversation
            messages.append({"role": "assistant", "content": response})
            messages.append({
                "role": "user", 
                "content": f"Tool '{tool_name}' returned:\n```json\n{json.dumps(result, indent=2)}\n```\n\nContinue with your analysis or provide your final answer."
            })
        else:
            # No tool call = final answer
            if verbose:
                print(f"✅ Final answer (after {iteration + 1} iterations)")
            return response, iteration + 1
    
    # Hit max iterations - return last response
    if verbose:
        print(f"⚠️ Reached max iterations ({max_iterations})")
    return response, max_iterations
