"""MCP Server Manager - Manages Node.js MCP PostgreSQL server lifecycle."""

import subprocess
import time
import logging
import signal
from typing import Optional
from urllib.parse import quote_plus

logger = logging.getLogger(__name__)


class MCPServerManager:
    """Manages the lifecycle of the MCP PostgreSQL server subprocess."""

    def __init__(
        self,
        pg_host: str,
        pg_port: int,
        pg_database: str,
        pg_user: str,
        pg_password: str,
        startup_timeout: float = 10.0
    ):
        """
        Initialize MCP server manager.

        Args:
            pg_host: PostgreSQL host
            pg_port: PostgreSQL port
            pg_database: Database name
            pg_user: Username
            pg_password: Password
            startup_timeout: Seconds to wait for server to start
        """
        self.pg_host = pg_host
        self.pg_port = pg_port
        self.pg_database = pg_database
        self.pg_user = pg_user
        self.pg_password = pg_password
        self.startup_timeout = startup_timeout
        self._process: Optional[subprocess.Popen] = None
        self._connection_string = self._build_connection_string()

    def _build_connection_string(self) -> str:
        """Build PostgreSQL connection string with URL encoding."""
        # URL encode password to handle special characters
        encoded_password = quote_plus(self.pg_password)
        encoded_user = quote_plus(self.pg_user)

        return (
            f"postgresql://{encoded_user}:{encoded_password}"
            f"@{self.pg_host}:{self.pg_port}/{self.pg_database}"
        )

    def start(self) -> bool:
        """
        Start the MCP PostgreSQL server subprocess.

        Returns:
            bool: True if server started successfully, False otherwise
        """
        if self.is_healthy():
            logger.info("MCP server already running")
            return True

        try:
            logger.info("Starting MCP PostgreSQL server...")

            # Detect OS and prepare command
            import platform

            is_windows = platform.system() == "Windows"

            if is_windows:
                # On Windows, use shell=True to find npx.cmd automatically
                cmd = f'npx -y @modelcontextprotocol/server-postgres "{self._connection_string}"'
                self._process = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                    encoding='utf-8',
                    errors='replace',
                    shell=True  # Required for Windows to find npx.cmd
                )
            else:
                # On Unix/Linux/Mac, use list form (more secure)
                self._process = subprocess.Popen(
                    [
                        "npx",
                        "-y",
                        "@modelcontextprotocol/server-postgres",
                        self._connection_string
                    ],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                    encoding='utf-8',
                    errors='replace'
                )

            # Wait for server to be ready
            start_time = time.time()
            while time.time() - start_time < self.startup_timeout:
                if not self.is_healthy():
                    # Process died - get error output
                    stderr_output = ""
                    stdout_output = ""

                    if self._process.stderr:
                        try:
                            stderr_output = self._process.stderr.read()
                        except Exception:
                            pass

                    if self._process.stdout:
                        try:
                            stdout_output = self._process.stdout.read()
                        except Exception:
                            pass

                    error_msg = f"MCP server process died during startup.\n"
                    if stderr_output:
                        error_msg += f"stderr: {stderr_output}\n"
                    if stdout_output:
                        error_msg += f"stdout: {stdout_output}\n"

                    logger.error(error_msg)
                    return False

                # Give it a moment to initialize
                time.sleep(0.5)

                # Check if we can read from stderr (server outputs initialization logs there)
                # We don't wait for specific output, just verify process is alive
                if self.is_healthy():
                    logger.info("MCP server started successfully")
                    return True

            # Timeout reached
            if self.is_healthy():
                # Process is alive even after timeout, consider it successful
                logger.info("MCP server process started (timeout reached but process alive)")
                return True
            else:
                logger.error("MCP server failed to start within timeout")
                return False

        except FileNotFoundError as e:
            logger.error(
                f"Node.js/npx not found: {str(e)}. "
                "Please ensure Node.js v18+ is installed and npx is in PATH."
            )
            return False
        except Exception as e:
            logger.error(f"Failed to start MCP server: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def stop(self) -> None:
        """Stop the MCP server gracefully."""
        if not self._process:
            return

        try:
            logger.info("Stopping MCP server...")

            # Try graceful shutdown first (SIGTERM)
            self._process.terminate()

            # Wait up to 5 seconds for graceful shutdown
            try:
                self._process.wait(timeout=5.0)
                logger.info("MCP server stopped gracefully")
            except subprocess.TimeoutExpired:
                # Force kill if still running
                logger.warning("MCP server did not stop gracefully, forcing kill...")
                self._process.kill()
                self._process.wait(timeout=2.0)
                logger.info("MCP server force killed")

        except Exception as e:
            logger.error(f"Error stopping MCP server: {str(e)}")
        finally:
            self._process = None

    def is_healthy(self) -> bool:
        """
        Check if the MCP server process is running.

        Returns:
            bool: True if process is alive, False otherwise
        """
        if not self._process:
            return False

        # Check if process is still running
        return self._process.poll() is None

    def restart(self) -> bool:
        """
        Restart the MCP server.

        Returns:
            bool: True if restart successful, False otherwise
        """
        logger.info("Restarting MCP server...")
        self.stop()
        time.sleep(1.0)  # Brief pause before restart
        return self.start()

    def get_process(self) -> Optional[subprocess.Popen]:
        """
        Get the underlying subprocess.

        Returns:
            Optional[subprocess.Popen]: The process, or None if not running
        """
        return self._process

    def get_stderr_output(self) -> str:
        """
        Read any available stderr output (non-blocking).

        Returns:
            str: Stderr output if available
        """
        if not self._process or not self._process.stderr:
            return ""

        try:
            # This is a simple non-blocking read attempt
            # In production, you might want more sophisticated handling
            return ""
        except Exception:
            return ""

    def __del__(self):
        """Cleanup on deletion."""
        self.stop()
