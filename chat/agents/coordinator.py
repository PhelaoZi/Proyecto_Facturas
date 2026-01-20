"""
Coordinador principal del sistema multi-agente.

Orquesta el flujo de trabajo entre agentes especializados,
gestiona la ejecución secuencial, y combina resultados.
"""

from typing import Dict, Any, Optional, List
import logging
import pandas as pd
from datetime import datetime

from chat.agents.sql_specialist import SQLSpecialistAgent
from chat.agents.descriptive_analytics import DescriptiveAnalyticsAgent
from chat.agents.eda_specialist import EDASpecialistAgent
from chat.agents.insights_generator import InsightsGeneratorAgent
from chat.orchestration.memory_manager import MemoryManager
from chat.mcp_client import MCPClient

logger = logging.getLogger(__name__)


class AgentCoordinator:
    """
    Coordinador que orquesta múltiples agentes para análisis completos.

    Responsabilidades:
    - Inicializar todos los agentes especializados
    - Ejecutar workflows predefinidos
    - Pasar contexto entre agentes
    - Gestionar memoria compartida
    - Manejar errores y recuperación
    - Agregar resultados finales
    """

    def __init__(
        self,
        api_key: str,
        mcp_client: MCPClient,
        model: str = "claude-sonnet-4-5-20250929"
    ):
        """
        Inicializa el coordinador y todos los agentes.

        Args:
            api_key: API key de Anthropic
            mcp_client: Cliente MCP para ejecutar queries SQL
            model: Modelo de Claude a usar para todos los agentes
        """
        self.api_key = api_key
        self.mcp_client = mcp_client
        self.model = model

        # Inicializar agentes especializados
        logger.info("Inicializando agentes especializados...")
        self.sql_agent = SQLSpecialistAgent(api_key, model)
        self.descriptive_agent = DescriptiveAnalyticsAgent(api_key, model)
        self.eda_agent = EDASpecialistAgent(api_key, model)
        self.insights_agent = InsightsGeneratorAgent(api_key, model)

        # Inicializar memoria compartida
        self.memory = MemoryManager()

        logger.info("AgentCoordinator inicializado con 4 agentes")

    def analyze_question(
        self,
        question: str,
        workflow_type: str = "exploratory"
    ) -> Dict[str, Any]:
        """
        Analiza una pregunta del usuario ejecutando el workflow apropiado.

        Args:
            question: Pregunta del usuario en lenguaje natural
            workflow_type: Tipo de workflow a ejecutar
                - "exploratory": Análisis exploratorio completo
                - "descriptive": Solo análisis descriptivo
                - "quick": SQL + insights básicos

        Returns:
            Dict con resultados completos del análisis
        """
        logger.info(f"Iniciando análisis: '{question}' (workflow: {workflow_type})")

        # Agregar pregunta al historial
        self.memory.add_conversation_turn("user", question)

        try:
            if workflow_type == "exploratory":
                result = self.run_exploratory_analysis(question)
            elif workflow_type == "descriptive":
                result = self.run_descriptive_analysis(question)
            elif workflow_type == "quick":
                result = self.run_quick_analysis(question)
            else:
                raise ValueError(f"Workflow type no válido: {workflow_type}")

            # Agregar resultado al historial
            self.memory.add_conversation_turn(
                "assistant",
                f"Análisis completado: {workflow_type}",
                metadata={"workflow": workflow_type}
            )

            return result

        except Exception as e:
            logger.error(f"Error en análisis: {e}")
            return {
                "status": "error",
                "error": str(e),
                "workflow": workflow_type,
                "question": question
            }

    def run_exploratory_analysis(self, question: str) -> Dict[str, Any]:
        """
        Workflow completo: SQL → Descriptivo → EDA → Insights.

        Este es el workflow más completo que ejecuta todos los agentes
        en secuencia para proporcionar análisis profundo.

        Args:
            question: Pregunta del usuario

        Returns:
            Dict con todos los resultados agregados
        """
        logger.info("Ejecutando workflow: Análisis Exploratorio Completo")

        results = {
            "workflow": "exploratory",
            "question": question,
            "timestamp": datetime.now().isoformat(),
            "stages": {},
            "total_cost_usd": 0.0,
            "total_tokens": 0
        }

        # Stage 1: Extracción de datos con SQL
        logger.info("[1/4] Extracción de datos (SQL Agent)")
        sql_result = self.sql_agent.process(question)

        if sql_result["status"] == "error":
            results["status"] = "error"
            results["error"] = f"Error en SQL Agent: {sql_result.get('error')}"
            return results

        results["stages"]["sql"] = sql_result
        results["total_cost_usd"] += sql_result["metadata"].get("cost_usd", 0)
        results["total_tokens"] += (
            sql_result["metadata"].get("tokens_input", 0) +
            sql_result["metadata"].get("tokens_output", 0)
        )

        # Ejecutar SQL via MCP
        sql_query = sql_result["result"]["sql"]
        data = self._execute_sql(sql_query)

        if data is None or len(data) == 0:
            results["status"] = "error"
            results["error"] = "No se obtuvieron datos del SQL"
            return results

        results["data_shape"] = data.shape
        results["data_sample"] = data.head(5).to_dict('records')

        # Cachear resultado SQL
        self.memory.cache_sql_result(sql_query, data)

        # Stage 2: Análisis Descriptivo
        logger.info("[2/4] Análisis descriptivo (Descriptive Agent)")
        descriptive_result = self.descriptive_agent.process(
            data,
            context={"question": question}
        )

        if descriptive_result["status"] == "success":
            results["stages"]["descriptive"] = descriptive_result
            results["total_cost_usd"] += descriptive_result["metadata"].get("cost_usd", 0)
            results["total_tokens"] += (
                descriptive_result["metadata"].get("tokens_input", 0) +
                descriptive_result["metadata"].get("tokens_output", 0)
            )
            # Almacenar en memoria
            self.memory.store_analysis(
                f"descriptive_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "descriptive_analytics",
                descriptive_result["result"]
            )
        else:
            logger.warning("Descriptive Agent falló, continuando sin él")
            results["stages"]["descriptive"] = {"status": "skipped"}

        # Stage 3: Análisis Exploratorio (EDA)
        logger.info("[3/4] Análisis exploratorio (EDA Agent)")
        eda_result = self.eda_agent.process(
            data,
            context={
                "question": question,
                "descriptive_stats": descriptive_result.get("result") if descriptive_result["status"] == "success" else None
            }
        )

        if eda_result["status"] == "success":
            results["stages"]["eda"] = eda_result
            results["total_cost_usd"] += eda_result["metadata"].get("cost_usd", 0)
            results["total_tokens"] += (
                eda_result["metadata"].get("tokens_input", 0) +
                eda_result["metadata"].get("tokens_output", 0)
            )
            # Almacenar en memoria
            self.memory.store_analysis(
                f"eda_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "eda_specialist",
                eda_result["result"]
            )
        else:
            logger.warning("EDA Agent falló, continuando sin él")
            results["stages"]["eda"] = {"status": "skipped"}

        # Stage 4: Generación de Insights
        logger.info("[4/4] Generación de insights (Insights Agent)")
        insights_result = self.insights_agent.process(
            data=data,
            descriptive_stats=descriptive_result.get("result") if descriptive_result["status"] == "success" else None,
            eda_findings=eda_result.get("result") if eda_result["status"] == "success" else None,
            context={"question": question, "objetivo": "análisis exploratorio completo"}
        )

        if insights_result["status"] == "success":
            results["stages"]["insights"] = insights_result
            results["total_cost_usd"] += insights_result["metadata"].get("cost_usd", 0)
            results["total_tokens"] += (
                insights_result["metadata"].get("tokens_input", 0) +
                insights_result["metadata"].get("tokens_output", 0)
            )
            # Almacenar en memoria
            self.memory.store_analysis(
                f"insights_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "insights_generator",
                insights_result["result"]
            )
        else:
            logger.warning("Insights Agent falló")
            results["stages"]["insights"] = {"status": "skipped"}

        results["status"] = "success"
        logger.info(
            f"Análisis exploratorio completado: {results['total_tokens']} tokens, "
            f"${results['total_cost_usd']:.4f} USD"
        )

        return results

    def run_descriptive_analysis(self, question: str) -> Dict[str, Any]:
        """
        Workflow: SQL → Descriptivo → Insights básicos.

        Más rápido que exploratory, enfocado en estadísticas descriptivas.

        Args:
            question: Pregunta del usuario

        Returns:
            Dict con resultados
        """
        logger.info("Ejecutando workflow: Análisis Descriptivo")

        results = {
            "workflow": "descriptive",
            "question": question,
            "timestamp": datetime.now().isoformat(),
            "stages": {},
            "total_cost_usd": 0.0,
            "total_tokens": 0
        }

        # Stage 1: SQL
        sql_result = self.sql_agent.process(question)
        if sql_result["status"] == "error":
            results["status"] = "error"
            results["error"] = f"Error en SQL: {sql_result.get('error')}"
            return results

        results["stages"]["sql"] = sql_result
        results["total_cost_usd"] += sql_result["metadata"].get("cost_usd", 0)

        # Ejecutar SQL
        sql_query = sql_result["result"]["sql"]
        data = self._execute_sql(sql_query)

        if data is None or len(data) == 0:
            results["status"] = "error"
            results["error"] = "No se obtuvieron datos"
            return results

        results["data_shape"] = data.shape

        # Stage 2: Descriptivo
        descriptive_result = self.descriptive_agent.process(data, context={"question": question})
        if descriptive_result["status"] == "success":
            results["stages"]["descriptive"] = descriptive_result
            results["total_cost_usd"] += descriptive_result["metadata"].get("cost_usd", 0)

        # Stage 3: Insights rápidos
        insights_result = self.insights_agent.process(
            data=data,
            descriptive_stats=descriptive_result.get("result"),
            context={"question": question, "objetivo": "insights rápidos"}
        )

        if insights_result["status"] == "success":
            results["stages"]["insights"] = insights_result
            results["total_cost_usd"] += insights_result["metadata"].get("cost_usd", 0)

        results["status"] = "success"
        return results

    def run_quick_analysis(self, question: str) -> Dict[str, Any]:
        """
        Workflow rápido: SQL → Insights directos.

        El más rápido y económico, sin análisis intermedio.

        Args:
            question: Pregunta del usuario

        Returns:
            Dict con resultados
        """
        logger.info("Ejecutando workflow: Análisis Rápido")

        results = {
            "workflow": "quick",
            "question": question,
            "timestamp": datetime.now().isoformat(),
            "stages": {},
            "total_cost_usd": 0.0
        }

        # SQL
        sql_result = self.sql_agent.process(question)
        if sql_result["status"] == "error":
            results["status"] = "error"
            results["error"] = sql_result.get("error")
            return results

        results["stages"]["sql"] = sql_result
        results["total_cost_usd"] += sql_result["metadata"].get("cost_usd", 0)

        # Ejecutar
        data = self._execute_sql(sql_result["result"]["sql"])

        if data is None:
            results["status"] = "error"
            results["error"] = "No se obtuvieron datos"
            return results

        results["data_shape"] = data.shape
        results["data_sample"] = data.head(10).to_dict('records')
        results["status"] = "success"

        return results

    def _execute_sql(self, sql: str) -> Optional[pd.DataFrame]:
        """
        Ejecuta SQL via MCP client y retorna DataFrame.

        Args:
            sql: Query SQL a ejecutar

        Returns:
            DataFrame con resultados o None si falla
        """
        try:
            # Verificar cache primero
            cached_data = self.memory.get_cached_sql_result(sql)
            if cached_data is not None:
                logger.info("Usando resultado SQL cacheado")
                return cached_data

            # Ejecutar via MCP
            logger.debug(f"Ejecutando SQL: {sql[:100]}...")
            result = self.mcp_client.call_tool("query", {"sql": sql})

            # Debug: ver estructura completa del resultado
            logger.debug(f"Resultado MCP estructura: {type(result)}, keys: {result.keys() if isinstance(result, dict) else 'N/A'}")

            import json

            # Parsear resultado MCP a DataFrame
            # Manejar dos formatos posibles:
            # Formato 1: {'content': [{'type': 'text', 'text': '...'}]}
            # Formato 2: {'type': 'text', 'text': '...'}

            content = None
            if result and "content" in result and len(result["content"]) > 0:
                # Formato 1: Envuelto en content array
                content = result["content"][0]
            elif result and "type" in result and result["type"] == "text":
                # Formato 2: Directo
                content = result

            if content and content.get("type") == "text":
                logger.debug(f"Content type: {content.get('type')}")

                text_content = content["text"]
                logger.debug(f"Text content (primeros 200 chars): {text_content[:200]}")

                data_json = json.loads(text_content)

                if isinstance(data_json, list):
                    if len(data_json) > 0:
                        df = pd.DataFrame(data_json)
                        logger.info(f"SQL ejecutado exitosamente: {df.shape[0]} filas, {df.shape[1]} columnas")
                        return df
                    else:
                        logger.warning("SQL retornó lista vacía")
                        return pd.DataFrame()
                elif isinstance(data_json, dict):
                    # Puede venir como dict con metadata
                    if "rows" in data_json:
                        df = pd.DataFrame(data_json["rows"])
                        logger.info(f"SQL ejecutado exitosamente: {df.shape[0]} filas, {df.shape[1]} columnas")
                        return df
                    else:
                        logger.warning(f"Dict no tiene 'rows', keys: {data_json.keys()}")
                        return None
                else:
                    logger.warning(f"data_json no es list ni dict, es: {type(data_json)}")
                    return None

            logger.warning(f"Resultado MCP no tiene formato esperado. Resultado completo: {str(result)[:500]}")
            return None

        except Exception as e:
            logger.error(f"Error ejecutando SQL: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return None

    def get_memory_stats(self) -> Dict:
        """Obtiene estadísticas del estado de la memoria."""
        return self.memory.get_memory_stats()

    def clear_memory(self) -> None:
        """Limpia toda la memoria compartida."""
        self.memory.clear_all()
        logger.info("Memoria del coordinador limpiada")
