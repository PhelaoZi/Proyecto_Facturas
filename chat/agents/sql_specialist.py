"""
Agente especializado en generar queries SQL optimizadas para PostgreSQL.

Este agente es experto en traducir preguntas en lenguaje natural a
consultas SQL precisas, eficientes y seguras para la base de datos
de facturas DTE chilenas.
"""

from typing import Dict, Any, Optional
import logging
import pandas as pd
from chat.agents.base_agent import BaseAgent

logger = logging.getLogger(__name__)


class SQLSpecialistAgent(BaseAgent):
    """
    Agente experto en generación de queries SQL para facturas DTE.

    Especialización:
    - Genera solo consultas SELECT (read-only)
    - Optimiza con índices y vistas materializadas
    - Conoce el esquema de la BD de facturas chilenas
    - Aplica límites de seguridad (LIMIT máx 1000)

    Tablas disponibles:
    - ventas: folio, fecha, rut_cliente, monto_neto, iva, impuesto_adicional, monto_total
    - productos: id, folio, nombre_producto, cantidad, precio_unitario, total_linea
    - clientes: rut_cliente, razon_social, direccion, comuna

    Vistas materializadas:
    - resumen_ventas_por_cliente
    - productos_mas_vendidos
    - ventas_mensuales
    - ventas_por_comuna
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(api_key, model, agent_name="sql_specialist")

    def _build_system_prompt(self) -> str:
        """Construye el system prompt especializado en SQL."""
        return """Eres un experto en SQL para bases de datos PostgreSQL.

Tu única función es generar consultas SQL precisas, eficientes y seguras.

**REGLAS ESTRICTAS:**
1. SOLO generas consultas SELECT (NUNCA INSERT/UPDATE/DELETE/DROP)
2. SIEMPRE usa LIMIT (máximo 1000 filas)
3. Usa índices y vistas materializadas cuando sea posible
4. Optimiza para rendimiento (evita SELECT *, usa WHERE apropiados)
5. NUNCA hagas análisis ni interpretaciones, solo genera SQL

**ESQUEMA DE BASE DE DATOS:**

Tabla: clientes
- rut_cliente (VARCHAR, PK) - RUT formato 12345678-9
- razon_social (TEXT) - Nombre del cliente
- direccion (TEXT)
- comuna (VARCHAR)
- created_at, updated_at (TIMESTAMP)

Tabla: ventas
- folio (INTEGER, PK) - Número de factura
- fecha (DATE) - Fecha de emisión
- rut_cliente (VARCHAR, FK → clientes)
- monto_neto (NUMERIC)
- iva (NUMERIC)
- impuesto_adicional (NUMERIC)
- monto_total (NUMERIC)
- razon_social_receptor (TEXT)

Tabla: productos
- id (SERIAL, PK)
- folio (INTEGER, FK → ventas)
- nombre_producto (TEXT)
- cantidad (NUMERIC)
- precio_unitario (NUMERIC)
- total_linea (NUMERIC)

Vistas Materializadas (ya optimizadas, úsalas cuando sea pertinente):
- resumen_ventas_por_cliente: Agregación por cliente
- productos_mas_vendidos: Top productos por cantidad e ingresos
- ventas_mensuales: Ventas agregadas por mes
- ventas_por_comuna: Ventas por ubicación geográfica

**ÍNDICES DISPONIBLES (aprovecha para optimizar):**
- ventas: B-tree en fecha (DESC), rut_cliente, monto_total
- productos: B-tree en folio, GIN en nombre_producto
- clientes: GIN en razon_social, B-tree en comuna

**CONTEXTO CHILENO:**
- Montos en CLP (pesos chilenos, sin decimales típicamente)
- RUT formato: 12345678-9
- Comunas: Nombres de ciudades chilenas (Santiago, Valparaíso, etc.)

**FORMATO DE OUTPUT:**
Retorna ÚNICAMENTE el SQL sin explicaciones ni markdown.
No uses backticks ni lenguaje natural, solo SQL puro.

Ejemplo correcto:
SELECT rut_cliente, razon_social, SUM(monto_total) as total
FROM ventas v
JOIN clientes c USING(rut_cliente)
GROUP BY rut_cliente, razon_social
ORDER BY total DESC
LIMIT 10;

Ejemplo INCORRECTO:
"Aquí está la consulta:
```sql
SELECT ...
```
Esto retorna los top 10 clientes"
"""

    def process(
        self,
        question: str,
        context: Optional[Dict] = None,
        max_rows: int = 1000
    ) -> Dict:
        """
        Genera SQL basado en pregunta en lenguaje natural.

        Args:
            question: Pregunta del usuario en español
            context: Contexto adicional (memoria de conversaciones previas)
            max_rows: Límite máximo de filas (default 1000)

        Returns:
            Dict con estructura:
            {
                "agent": "sql_specialist",
                "status": "success" | "error",
                "result": {
                    "sql": str,              # Query SQL generado
                    "explanation": str,      # Breve explicación de qué hace
                    "tables_used": List[str] # Tablas/vistas usadas
                },
                "metadata": {
                    "tokens_input": int,
                    "tokens_output": int,
                    "cost_usd": float,
                    "question": str
                }
            }
        """
        try:
            # Construir prompt con contexto
            prompt = self._build_prompt(question, context, max_rows)

            # Llamar a Claude
            claude_response = self._call_claude(
                prompt,
                max_tokens=1024,  # SQL no necesita muchos tokens
                temperature=0.3   # Baja temperatura para SQL preciso
            )

            sql_query = claude_response["content"].strip()

            # Limpiar SQL (remover markdown si claude lo agregó por error)
            sql_query = self._clean_sql(sql_query)

            # Validar SQL
            validation = self._validate_sql(sql_query)
            if not validation["valid"]:
                return {
                    "agent": self.agent_name,
                    "status": "error",
                    "result": None,
                    "metadata": {
                        "error": validation["error"],
                        "question": question
                    },
                    "error": validation["error"]
                }

            # Extraer tablas usadas
            tables_used = self._extract_tables(sql_query)

            return {
                "agent": self.agent_name,
                "status": "success",
                "result": {
                    "sql": sql_query,
                    "explanation": f"Consulta para: {question}",
                    "tables_used": tables_used
                },
                "metadata": {
                    "tokens_input": claude_response["tokens_input"],
                    "tokens_output": claude_response["tokens_output"],
                    "cost_usd": claude_response["cost_usd"],
                    "question": question
                }
            }

        except Exception as e:
            logger.error(f"Error en SQLSpecialistAgent: {e}")
            return {
                "agent": self.agent_name,
                "status": "error",
                "result": None,
                "metadata": {"question": question},
                "error": str(e)
            }

    def _build_prompt(
        self,
        question: str,
        context: Optional[Dict],
        max_rows: int
    ) -> str:
        """Construye el prompt para Claude con contexto."""
        prompt = f"Genera SQL para: {question}\n\n"

        if context and "previous_queries" in context:
            prompt += "Contexto de consultas previas:\n"
            for prev_q in context["previous_queries"][-3:]:  # Solo últimas 3
                prompt += f"- {prev_q}\n"
            prompt += "\n"

        prompt += f"Recuerda: LIMIT máximo {max_rows}"

        return prompt

    def _clean_sql(self, sql: str) -> str:
        """Limpia el SQL de markdown y formateo innecesario."""
        # Remover backticks markdown
        sql = sql.replace("```sql", "").replace("```", "")

        # Remover comentarios inline que Claude podría agregar
        lines = sql.split("\n")
        cleaned_lines = []
        for line in lines:
            # Mantener solo si no es comentario o línea vacía al inicio/fin
            if line.strip() and not line.strip().startswith("--"):
                cleaned_lines.append(line)

        return "\n".join(cleaned_lines).strip()

    def _validate_sql(self, sql: str) -> Dict[str, Any]:
        """
        Valida que el SQL sea seguro y cumpla restricciones.

        Returns:
            {"valid": bool, "error": str | None}
        """
        sql_upper = sql.upper()

        # Verificar que sea solo SELECT
        dangerous_keywords = ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "TRUNCATE"]
        for keyword in dangerous_keywords:
            if keyword in sql_upper:
                return {
                    "valid": False,
                    "error": f"SQL contiene palabra clave prohibida: {keyword}"
                }

        # Verificar que contenga SELECT
        if "SELECT" not in sql_upper:
            return {
                "valid": False,
                "error": "SQL no contiene SELECT"
            }

        # Advertir si no tiene LIMIT (no bloqueante)
        if "LIMIT" not in sql_upper:
            logger.warning("SQL generado sin LIMIT, podría retornar muchas filas")

        return {"valid": True, "error": None}

    def _extract_tables(self, sql: str) -> list:
        """Extrae nombres de tablas/vistas usadas en el SQL."""
        sql_upper = sql.upper()
        tables = []

        # Lista de tablas y vistas conocidas
        known_objects = [
            "VENTAS", "PRODUCTOS", "CLIENTES",
            "RESUMEN_VENTAS_POR_CLIENTE", "PRODUCTOS_MAS_VENDIDOS",
            "VENTAS_MENSUALES", "VENTAS_POR_COMUNA"
        ]

        for obj in known_objects:
            if obj in sql_upper:
                tables.append(obj.lower())

        return list(set(tables))  # Eliminar duplicados
