"""Chat functionality with Claude API and MCP."""

from .mcp_server_manager import MCPServerManager
from .mcp_client import MCPClient, MCPError
from .chat_handler import (
    initialize_claude_client,
    get_database_schema_context,
    build_system_prompt,
    handle_chat_message,
    format_sql_results_for_display
)

__all__ = [
    "MCPServerManager",
    "MCPClient",
    "MCPError",
    "initialize_claude_client",
    "get_database_schema_context",
    "build_system_prompt",
    "handle_chat_message",
    "format_sql_results_for_display"
]
