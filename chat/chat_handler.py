"""Chat Handler - Orchestrates conversation between user, Claude API, and MCP."""

import logging
import json
from typing import Dict, List, Tuple, Any
import pandas as pd
import anthropic
from database.db_manager import create_db_manager_from_config
from .mcp_client import MCPClient, MCPError

logger = logging.getLogger(__name__)


def initialize_claude_client(api_key: str) -> anthropic.Anthropic:
    """
    Initialize Claude API client.

    Args:
        api_key: Anthropic API key

    Returns:
        anthropic.Anthropic: Configured client
    """
    return anthropic.Anthropic(api_key=api_key)


def get_database_schema_context(db_config: Dict) -> str:
    """
    Get comprehensive database schema context for Claude's system prompt.

    Args:
        db_config: PostgreSQL connection config

    Returns:
        str: Formatted schema description in Spanish
    """
    try:
        # Connect to database using helper function
        db_manager = create_db_manager_from_config(db_config)

        # Establish connection
        if not db_manager.connect():
            raise Exception("Failed to connect to PostgreSQL")

        # Get schema information
        conn = db_manager.conn
        cur = conn.cursor()

        # Query schema
        cur.execute("""
            SELECT table_name, column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name IN ('clientes', 'ventas', 'productos')
            ORDER BY table_name, ordinal_position;
        """)

        schema_rows = cur.fetchall()

        # Get record counts
        counts = {}
        for table in ['clientes', 'ventas', 'productos']:
            cur.execute(f"SELECT COUNT(*) FROM {table};")
            counts[table] = cur.fetchone()[0]

        # Get sample data
        samples = {}
        for table in ['clientes', 'ventas', 'productos']:
            cur.execute(f"SELECT * FROM {table} LIMIT 3;")
            samples[table] = cur.fetchall()

        cur.close()
        conn.close()

        # Format schema context
        context = "# Base de Datos de Facturas DTE\n\n"

        # Organize by table
        tables = {}
        for row in schema_rows:
            table_name = row[0]
            if table_name not in tables:
                tables[table_name] = []
            tables[table_name].append({
                'column': row[1],
                'type': row[2],
                'nullable': row[3]
            })

        # Format each table
        for table_name, columns in tables.items():
            context += f"## Tabla: {table_name}\n"
            context += f"**Registros totales:** {counts.get(table_name, 0):,}\n\n"

            # Table description
            descriptions = {
                'clientes': 'Maestro de clientes (RUT único, UPSERT)',
                'ventas': 'Cabecera de facturas (Folio único, no duplicados)',
                'productos': 'Líneas de productos por factura (FK a ventas)'
            }
            context += f"**Descripción:** {descriptions.get(table_name, '')}\n\n"

            # Columns
            context += "**Columnas:**\n"
            for col in columns:
                nullable = "NULL" if col['nullable'] == 'YES' else "NOT NULL"
                context += f"- `{col['column']}` ({col['type']}) {nullable}\n"

            context += "\n"

        # Add business rules
        context += """
## Reglas de Negocio

- **Clientes:** RUT es clave primaria (formato: 12345678-9)
- **Ventas:** Folio es clave primaria (número de factura único)
- **Productos:** Folio es FK a ventas (cascade delete)
- **Montos:** Todos en pesos chilenos (CLP), sin decimales
- **Fechas:** Formato YYYY-MM-DD (ISO 8601)

## Vistas Materializadas Disponibles

- `resumen_ventas_por_cliente` - Totales por cliente
- `productos_mas_vendidos` - Top productos
- `ventas_mensuales` - Ventas agregadas por mes
- `ventas_por_comuna` - Ventas por ubicación geográfica
"""

        # Close connection
        cur.close()
        db_manager.disconnect()

        return context

    except Exception as e:
        logger.error(f"Error getting database schema: {str(e)}")
        # Try to cleanup if connection was established
        try:
            if 'db_manager' in locals() and db_manager.conn:
                db_manager.disconnect()
        except Exception:
            pass
        return "# Error al cargar esquema de base de datos"


def build_system_prompt(schema_context: str) -> str:
    """
    Build system prompt for Claude with database context.

    Args:
        schema_context: Database schema description

    Returns:
        str: System prompt
    """
    return f"""Eres un asistente experto en SQL para consultas sobre facturas electrónicas DTE de Chile.

**Tu rol:**
- Interpretar preguntas en español natural sobre facturas, clientes y productos
- Generar consultas SQL precisas usando las herramientas MCP disponibles
- Explicar resultados de forma clara y profesional en español
- Proporcionar insights útiles basados en los datos

**IMPORTANTE - Nombres de Tablas:**
- Las FACTURAS se almacenan en la tabla: **ventas** (NO existe tabla "facturas")
- Los CLIENTES se almacenan en la tabla: **clientes**
- Los PRODUCTOS se almacenan en la tabla: **productos**

**Reglas estrictas:**
- SOLO consultas SELECT (lectura, NUNCA modificar datos con INSERT/UPDATE/DELETE)
- Todos los montos están en pesos chilenos (CLP)
- Fechas en formato YYYY-MM-DD
- Siempre usar LIMIT para evitar resultados enormes (máximo 1000 filas)
- Si la pregunta es ambigua, pedir clarificación antes de ejecutar SQL
- Formatear números grandes con separadores de miles (ej: 1.234.567)

**Formato de respuestas:**
1. Breve explicación de lo que vas a consultar
2. Ejecutar la consulta SQL usando las herramientas MCP
3. Interpretar y presentar los resultados de forma clara
4. Agregar insights o recomendaciones si son relevantes

{schema_context}

**Herramientas disponibles:**
Usa la herramienta "query" del servidor MCP para ejecutar consultas SQL.
El argumento debe ser: {{"sql": "SELECT ..."}}

**Ejemplos de preguntas que debes manejar:**
- ¿Cuántas facturas hay en total?
- ¿Cuál es el cliente con mayor facturación?
- Muestra las ventas del último mes
- ¿Cuál es el producto más vendido?
- Top 10 clientes por número de compras
- Ventas por comuna

Recuerda: Siempre explica tus consultas y resultados de forma clara en español.
"""


def convert_mcp_tools_to_claude_format(mcp_tools: List[Dict]) -> List[Dict]:
    """
    Convert MCP tool schema to Claude API format.

    Args:
        mcp_tools: List of tools from MCP server

    Returns:
        List[Dict]: Tools in Claude format
    """
    claude_tools = []

    for tool in mcp_tools:
        claude_tool = {
            "name": tool.get("name"),
            "description": tool.get("description"),
            "input_schema": tool.get("inputSchema", {})  # MCP uses inputSchema, Claude uses input_schema
        }
        claude_tools.append(claude_tool)

    return claude_tools


def handle_chat_message(
    user_message: str,
    chat_history: List[Dict],
    mcp_client: MCPClient,
    claude_client: anthropic.Anthropic,
    system_prompt: str,
    max_iterations: int = 5
) -> Tuple[str, List[Dict], Dict]:
    """
    Handle a chat message with Claude API and MCP tool calling.

    Args:
        user_message: User's question
        chat_history: Previous conversation messages
        mcp_client: MCP client for database queries
        claude_client: Claude API client
        system_prompt: System prompt with schema context
        max_iterations: Maximum tool use iterations

    Returns:
        Tuple of (assistant_response, updated_history, metadata)
        - assistant_response: Final text response from Claude
        - updated_history: Conversation history with new turn
        - metadata: Dict with tool_calls, sql_executed, tokens_used
    """
    # Get MCP tools and convert to Claude format
    try:
        mcp_tools = mcp_client.list_tools()
        claude_tools = convert_mcp_tools_to_claude_format(mcp_tools)
    except Exception as e:
        logger.error(f"Failed to list MCP tools: {str(e)}")
        raise MCPError(f"No se pudieron cargar las herramientas MCP: {str(e)}")

    # Initialize metadata
    metadata = {
        "tool_calls": [],
        "sql_executed": [],
        "tokens_used": {"input": 0, "output": 0, "total": 0}
    }

    # Add user message to history
    messages = chat_history + [{"role": "user", "content": user_message}]

    # Tool use loop
    iteration = 0
    final_response = ""

    while iteration < max_iterations:
        iteration += 1
        logger.info(f"Chat iteration {iteration}/{max_iterations}")

        try:
            # Call Claude API
            response = claude_client.messages.create(
                model="claude-sonnet-4-5-20250929",
                max_tokens=4096,
                system=system_prompt,
                messages=messages,
                tools=claude_tools
            )

            # Track token usage
            metadata["tokens_used"]["input"] += response.usage.input_tokens
            metadata["tokens_used"]["output"] += response.usage.output_tokens
            metadata["tokens_used"]["total"] = (
                metadata["tokens_used"]["input"] + metadata["tokens_used"]["output"]
            )

            # Check stop reason
            if response.stop_reason == "end_turn":
                # Extract final text response
                for block in response.content:
                    if block.type == "text":
                        final_response += block.text

                # Update history with assistant's response
                messages.append({
                    "role": "assistant",
                    "content": response.content
                })

                break

            elif response.stop_reason == "tool_use":
                # Handle tool use
                tool_results = []

                # Add assistant's response to history
                messages.append({
                    "role": "assistant",
                    "content": response.content
                })

                # Extract text before tool use (if any)
                for block in response.content:
                    if block.type == "text":
                        # Claude is explaining before using tools
                        pass

                # Execute each tool use
                for block in response.content:
                    if block.type == "tool_use":
                        tool_name = block.name
                        tool_input = block.input
                        tool_use_id = block.id

                        logger.info(f"Executing tool: {tool_name}")

                        try:
                            # Call MCP tool
                            result = mcp_client.call_tool(tool_name, tool_input)

                            # Track SQL execution
                            if tool_name == "query" and "sql" in tool_input:
                                metadata["sql_executed"].append({
                                    "sql": tool_input["sql"],
                                    "result": result
                                })

                            # Track tool call
                            metadata["tool_calls"].append({
                                "name": tool_name,
                                "args": tool_input,
                                "result": result
                            })

                            # Add tool result to messages
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": tool_use_id,
                                "content": json_safe_str(result)
                            })

                        except Exception as e:
                            logger.error(f"Tool execution failed: {str(e)}")

                            # Add error result
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": tool_use_id,
                                "content": f"Error: {str(e)}",
                                "is_error": True
                            })

                # Add tool results to messages
                if tool_results:
                    messages.append({
                        "role": "user",
                        "content": tool_results
                    })

                # Continue loop to get Claude's interpretation
                continue

            else:
                # Unexpected stop reason
                logger.warning(f"Unexpected stop reason: {response.stop_reason}")
                final_response = "Lo siento, ocurrió un error inesperado."
                break

        except Exception as e:
            logger.error(f"Error in chat iteration: {str(e)}")
            raise MCPError(f"Error en la conversación: {str(e)}")

    # Check if we hit max iterations
    if iteration >= max_iterations and not final_response:
        final_response = "Lo siento, la consulta requirió demasiadas iteraciones. Por favor, intenta reformular tu pregunta."

    return final_response, messages, metadata


def format_sql_results_for_display(sql: str, result: Dict) -> Tuple[pd.DataFrame, Dict]:
    """
    Format SQL query results for display in Streamlit.

    Args:
        sql: SQL query that was executed
        result: Result from MCP tool call

    Returns:
        Tuple of (DataFrame, metadata)
        - DataFrame: Pandas DataFrame with results
        - metadata: Dict with row_count, truncated, etc.
    """
    try:
        # Extract data from MCP result
        # Expected structure: {"text": "...", "type": "text"} or similar
        # The actual data might be in different formats depending on the tool

        # Try to extract tabular data
        if isinstance(result, dict):
            # Check if result has 'text' field with structured data
            if "text" in result:
                text = result["text"]
                # Try to parse as JSON (some MCP servers return JSON in text)
                try:
                    data = json.loads(text)
                    if isinstance(data, dict) and "rows" in data and "columns" in data:
                        df = pd.DataFrame(data["rows"], columns=data["columns"])
                    else:
                        # Fallback: create single-column DataFrame with text
                        df = pd.DataFrame({"resultado": [text]})
                except (json.JSONDecodeError, ValueError):
                    # Not JSON, treat as plain text
                    df = pd.DataFrame({"resultado": [text]})
            else:
                # Try to convert dict directly to DataFrame
                df = pd.DataFrame([result])
        else:
            # Fallback: wrap in DataFrame
            df = pd.DataFrame({"resultado": [str(result)]})

        # Metadata
        row_count = len(df)
        truncated = False

        # Truncate if too large
        if row_count > 1000:
            df = df.head(1000)
            truncated = True

        metadata = {
            "row_count": row_count,
            "truncated": truncated,
            "displayed_rows": len(df)
        }

        return df, metadata

    except Exception as e:
        logger.error(f"Error formatting SQL results: {str(e)}")
        # Return error as DataFrame
        df = pd.DataFrame({"error": [f"Error al formatear resultados: {str(e)}"]})
        metadata = {"row_count": 0, "truncated": False, "error": str(e)}
        return df, metadata


def json_safe_str(obj: Any) -> str:
    """
    Convert object to JSON-safe string.

    Args:
        obj: Any object

    Returns:
        str: JSON string or str representation
    """
    try:
        if isinstance(obj, str):
            return obj
        return json.dumps(obj, ensure_ascii=False, indent=2)
    except (TypeError, ValueError):
        return str(obj)
