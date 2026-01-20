"""MCP Client - JSON-RPC 2.0 client for Model Context Protocol communication."""

import json
import threading
import logging
import time
from typing import Dict, List, Any, Optional
from .mcp_server_manager import MCPServerManager

logger = logging.getLogger(__name__)


class MCPError(Exception):
    """MCP-specific error."""
    pass


class MCPClient:
    """
    JSON-RPC 2.0 client for communicating with MCP server via stdio.

    Implements thread-safe request/response matching with background reader thread.
    """

    MCP_PROTOCOL_VERSION = "2024-11-05"

    def __init__(self, server_manager: MCPServerManager):
        """
        Initialize MCP client.

        Args:
            server_manager: MCPServerManager instance with running server
        """
        if not server_manager.is_healthy():
            raise MCPError("MCP server is not running")

        self._server_manager = server_manager
        self._process = server_manager.get_process()

        if not self._process or not self._process.stdin or not self._process.stdout:
            raise MCPError("MCP server process not properly initialized")

        # Thread synchronization
        self._lock = threading.Lock()
        self._request_id_counter = 0
        self._pending_requests: Dict[int, threading.Event] = {}
        self._responses: Dict[int, Dict] = {}
        self._shutdown = False

        # Start background reader thread
        self._reader_thread = threading.Thread(
            target=self._read_responses,
            daemon=True,
            name="MCP-Reader"
        )
        self._reader_thread.start()

        logger.info("MCP client initialized")

    def initialize(self) -> Dict:
        """
        Perform MCP protocol handshake.

        Returns:
            Dict: Server initialization response

        Raises:
            MCPError: If initialization fails
        """
        logger.info("Initializing MCP protocol...")
        logger.info("This may take 30-60 seconds on first run (downloading npm packages)...")

        params = {
            "protocolVersion": self.MCP_PROTOCOL_VERSION,
            "capabilities": {
                "roots": {"listChanged": False},
                "sampling": {}
            },
            "clientInfo": {
                "name": "factura-dte-chat",
                "version": "1.0.0"
            }
        }

        try:
            # Increased timeout to 120 seconds for first-time npm package download
            response = self._send_request("initialize", params, timeout=120.0)
            logger.info("MCP protocol initialized successfully")
            return response
        except Exception as e:
            raise MCPError(f"Failed to initialize MCP protocol: {str(e)}")

    def list_tools(self) -> List[Dict]:
        """
        List available tools from MCP server.

        Returns:
            List[Dict]: List of tool definitions

        Raises:
            MCPError: If listing tools fails
        """
        try:
            response = self._send_request("tools/list", {}, timeout=5.0)

            if "tools" not in response:
                raise MCPError("Invalid response from tools/list: missing 'tools' field")

            tools = response["tools"]
            logger.info(f"Listed {len(tools)} tools from MCP server")
            return tools

        except Exception as e:
            raise MCPError(f"Failed to list tools: {str(e)}")

    def call_tool(self, name: str, arguments: Dict, timeout: float = 30.0) -> Dict:
        """
        Call a tool on the MCP server.

        Args:
            name: Tool name (e.g., "query")
            arguments: Tool arguments (e.g., {"sql": "SELECT..."})
            timeout: Request timeout in seconds

        Returns:
            Dict: Tool execution result

        Raises:
            MCPError: If tool call fails
            TimeoutError: If request times out
        """
        params = {
            "name": name,
            "arguments": arguments
        }

        try:
            response = self._send_request("tools/call", params, timeout=timeout)

            if "content" not in response:
                raise MCPError(f"Invalid tool response: missing 'content' field")

            # Extract result from content array
            content = response["content"]
            if isinstance(content, list) and len(content) > 0:
                # Return first content item (usually contains the result)
                return content[0]
            else:
                return response

        except TimeoutError:
            raise
        except Exception as e:
            raise MCPError(f"Failed to call tool '{name}': {str(e)}")

    def close(self) -> None:
        """Cleanup and close client."""
        logger.info("Closing MCP client...")
        self._shutdown = True

        # Wait for reader thread to finish (with timeout)
        if self._reader_thread.is_alive():
            self._reader_thread.join(timeout=2.0)

    def _send_request(self, method: str, params: Dict, timeout: float = 30.0) -> Dict:
        """
        Send JSON-RPC request and wait for response.

        Args:
            method: JSON-RPC method name
            params: Method parameters
            timeout: Response timeout in seconds

        Returns:
            Dict: Response result

        Raises:
            MCPError: If request fails
            TimeoutError: If response not received within timeout
            ConnectionError: If server is dead
        """
        # Check server is still alive
        if not self._server_manager.is_healthy():
            raise ConnectionError("MCP server process is not running")

        # Generate request ID
        with self._lock:
            request_id = self._request_id_counter
            self._request_id_counter += 1

        # Prepare request
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params
        }

        # Create event for this request
        event = threading.Event()
        with self._lock:
            self._pending_requests[request_id] = event

        try:
            # Send request
            request_json = json.dumps(request) + "\n"
            logger.debug(f"Sending request: {method} (id={request_id})")

            self._process.stdin.write(request_json)
            self._process.stdin.flush()

            # Wait for response
            if not event.wait(timeout=timeout):
                raise TimeoutError(f"Request {request_id} ({method}) timed out after {timeout}s")

            # Get response
            with self._lock:
                if request_id not in self._responses:
                    raise MCPError(f"Response for request {request_id} not found")

                response = self._responses.pop(request_id)

            # Check for JSON-RPC error
            if "error" in response:
                error = response["error"]
                error_message = error.get("message", "Unknown error")
                error_code = error.get("code", -1)
                raise MCPError(f"JSON-RPC error {error_code}: {error_message}")

            # Return result
            if "result" not in response:
                raise MCPError(f"Invalid response: missing 'result' field")

            return response["result"]

        finally:
            # Cleanup
            with self._lock:
                self._pending_requests.pop(request_id, None)

    def _read_responses(self) -> None:
        """
        Background thread loop to read responses from server stdout.

        Continuously reads JSON-RPC responses and matches them with pending requests.
        """
        logger.info("MCP response reader thread started")

        try:
            while not self._shutdown and self._server_manager.is_healthy():
                try:
                    # Read line from stdout
                    line = self._process.stdout.readline()

                    if not line:
                        # EOF or empty line
                        if not self._server_manager.is_healthy():
                            logger.warning("MCP server process died")
                            break
                        continue

                    line = line.strip()
                    if not line:
                        continue

                    # Parse JSON-RPC response
                    try:
                        response = json.loads(line)
                    except json.JSONDecodeError as e:
                        logger.warning(f"Failed to parse JSON response: {e}\nLine: {line[:100]}")
                        continue

                    # Handle response
                    if "id" in response:
                        # Response to a request
                        request_id = response["id"]

                        with self._lock:
                            # Store response
                            self._responses[request_id] = response

                            # Signal waiting thread
                            if request_id in self._pending_requests:
                                self._pending_requests[request_id].set()
                                logger.debug(f"Received response for request {request_id}")
                            else:
                                logger.warning(f"Received response for unknown request {request_id}")
                    else:
                        # Notification (no id) - currently ignored
                        logger.debug(f"Received notification: {response.get('method', 'unknown')}")

                except Exception as e:
                    if not self._shutdown:
                        logger.error(f"Error reading response: {str(e)}")
                    break

        except Exception as e:
            logger.error(f"Fatal error in reader thread: {str(e)}")
        finally:
            logger.info("MCP response reader thread stopped")

            # Signal all pending requests that we're done
            with self._lock:
                for event in self._pending_requests.values():
                    event.set()

    def __del__(self):
        """Cleanup on deletion."""
        self.close()
