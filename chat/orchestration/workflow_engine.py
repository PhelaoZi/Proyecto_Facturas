"""
Motor de workflows predefinidos para análisis automáticos.

Define y ejecuta flujos de trabajo predefinidos comunes
que combinan múltiples agentes para tareas específicas.
"""

from typing import Dict, Any, Optional
import logging
from datetime import datetime
from chat.agents.coordinator import AgentCoordinator

logger = logging.getLogger(__name__)


class WorkflowEngine:
    """
    Motor que ejecuta workflows predefinidos de análisis.

    Workflows disponibles:
    - monthly_report: Informe mensual ejecutivo
    - client_deep_dive: Análisis profundo de un cliente específico
    - product_performance: Evaluación de productos
    - sales_analysis: Análisis de ventas por período
    - top_customers: Análisis de mejores clientes
    """

    # Definición de workflows disponibles
    WORKFLOWS = {
        "monthly_report": {
            "name": "Informe Mensual Ejecutivo",
            "description": "Análisis completo del mes actual vs mes anterior",
            "estimated_time": "2-3 minutos",
            "requires_params": False,
            "output_type": "report"
        },
        "client_deep_dive": {
            "name": "Análisis Profundo de Cliente",
            "description": "Análisis detallado de comportamiento de un cliente específico",
            "estimated_time": "1-2 minutos",
            "requires_params": True,
            "params": ["rut_cliente"],
            "output_type": "analysis"
        },
        "product_performance": {
            "name": "Evaluación de Productos",
            "description": "Top/Bottom productos, tendencias, oportunidades",
            "estimated_time": "2-3 minutos",
            "requires_params": False,
            "output_type": "analysis"
        },
        "sales_analysis": {
            "name": "Análisis de Ventas por Período",
            "description": "Análisis de ventas en período específico",
            "estimated_time": "1-2 minutos",
            "requires_params": True,
            "params": ["fecha_inicio", "fecha_fin"],
            "output_type": "analysis"
        },
        "top_customers": {
            "name": "Top Clientes",
            "description": "Análisis de mejores clientes y patrones de compra",
            "estimated_time": "1-2 minutos",
            "requires_params": False,
            "output_type": "analysis"
        }
    }

    def __init__(self, coordinator: AgentCoordinator):
        """
        Inicializa el workflow engine.

        Args:
            coordinator: Instancia de AgentCoordinator
        """
        self.coordinator = coordinator
        logger.info("WorkflowEngine inicializado")

    def list_workflows(self) -> Dict[str, Dict]:
        """
        Lista todos los workflows disponibles.

        Returns:
            Dict con información de cada workflow
        """
        return self.WORKFLOWS.copy()

    def execute_workflow(
        self,
        workflow_name: str,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Ejecuta un workflow predefinido.

        Args:
            workflow_name: Nombre del workflow a ejecutar
            params: Parámetros requeridos por el workflow

        Returns:
            Dict con resultados del workflow
        """
        if workflow_name not in self.WORKFLOWS:
            return {
                "status": "error",
                "error": f"Workflow '{workflow_name}' no existe",
                "available_workflows": list(self.WORKFLOWS.keys())
            }

        workflow_info = self.WORKFLOWS[workflow_name]

        # Validar parámetros requeridos
        if workflow_info.get("requires_params", False):
            required_params = workflow_info.get("params", [])
            if not params or not all(p in params for p in required_params):
                return {
                    "status": "error",
                    "error": f"Parámetros faltantes. Requeridos: {required_params}",
                    "provided": list(params.keys()) if params else []
                }

        logger.info(f"Ejecutando workflow: {workflow_name}")

        # Ejecutar workflow específico
        try:
            if workflow_name == "monthly_report":
                result = self._monthly_report_workflow()
            elif workflow_name == "client_deep_dive":
                result = self._client_deep_dive_workflow(params["rut_cliente"])
            elif workflow_name == "product_performance":
                result = self._product_performance_workflow()
            elif workflow_name == "sales_analysis":
                result = self._sales_analysis_workflow(params["fecha_inicio"], params["fecha_fin"])
            elif workflow_name == "top_customers":
                result = self._top_customers_workflow()
            else:
                result = {
                    "status": "error",
                    "error": f"Workflow '{workflow_name}' no implementado aún"
                }

            result["workflow_name"] = workflow_name
            result["workflow_info"] = workflow_info
            result["execution_timestamp"] = datetime.now().isoformat()

            return result

        except Exception as e:
            logger.error(f"Error ejecutando workflow '{workflow_name}': {e}")
            return {
                "status": "error",
                "error": str(e),
                "workflow_name": workflow_name
            }

    def _monthly_report_workflow(self) -> Dict[str, Any]:
        """
        Workflow: Informe mensual ejecutivo.

        Genera un informe comparativo del mes actual vs mes anterior.
        """
        logger.info("Workflow: Informe Mensual Ejecutivo")

        # Análisis del mes actual
        current_month_question = "Análisis completo de ventas del mes actual"
        current_month_result = self.coordinator.run_exploratory_analysis(current_month_question)

        # Análisis del mes anterior
        previous_month_question = "Análisis completo de ventas del mes anterior"
        previous_month_result = self.coordinator.run_exploratory_analysis(previous_month_question)

        # Combinar resultados
        return {
            "status": "success",
            "workflow_type": "monthly_report",
            "current_month": current_month_result,
            "previous_month": previous_month_result,
            "comparison": self._generate_comparison(current_month_result, previous_month_result)
        }

    def _client_deep_dive_workflow(self, rut_cliente: str) -> Dict[str, Any]:
        """
        Workflow: Análisis profundo de cliente específico.

        Args:
            rut_cliente: RUT del cliente a analizar
        """
        logger.info(f"Workflow: Cliente Deep Dive - RUT {rut_cliente}")

        question = f"Análisis completo del cliente con RUT {rut_cliente}: historial de compras, productos favoritos, frecuencia, ticket promedio"

        result = self.coordinator.run_exploratory_analysis(question)

        return {
            "status": "success",
            "workflow_type": "client_deep_dive",
            "rut_cliente": rut_cliente,
            "analysis": result
        }

    def _product_performance_workflow(self) -> Dict[str, Any]:
        """
        Workflow: Evaluación de productos.

        Analiza performance de productos: top vendidos, menos vendidos, tendencias.
        """
        logger.info("Workflow: Product Performance")

        question = "Análisis de productos: top 10 más vendidos, productos de bajo rendimiento, análisis de rentabilidad por producto"

        result = self.coordinator.run_exploratory_analysis(question)

        return {
            "status": "success",
            "workflow_type": "product_performance",
            "analysis": result
        }

    def _sales_analysis_workflow(self, fecha_inicio: str, fecha_fin: str) -> Dict[str, Any]:
        """
        Workflow: Análisis de ventas por período.

        Args:
            fecha_inicio: Fecha inicio (YYYY-MM-DD)
            fecha_fin: Fecha fin (YYYY-MM-DD)
        """
        logger.info(f"Workflow: Sales Analysis - {fecha_inicio} a {fecha_fin}")

        question = f"Análisis de ventas desde {fecha_inicio} hasta {fecha_fin}: total facturado, número de transacciones, ticket promedio, top clientes y productos"

        result = self.coordinator.run_exploratory_analysis(question)

        return {
            "status": "success",
            "workflow_type": "sales_analysis",
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
            "analysis": result
        }

    def _top_customers_workflow(self) -> Dict[str, Any]:
        """
        Workflow: Top clientes.

        Analiza mejores clientes por facturación, frecuencia, y patrones.
        """
        logger.info("Workflow: Top Customers")

        question = "Top 20 clientes por facturación total, análisis de frecuencia de compra, ticket promedio por cliente, patrones de comportamiento"

        result = self.coordinator.run_exploratory_analysis(question)

        return {
            "status": "success",
            "workflow_type": "top_customers",
            "analysis": result
        }

    def _generate_comparison(
        self,
        current: Dict[str, Any],
        previous: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Genera comparación entre dos períodos.

        Args:
            current: Resultados del período actual
            previous: Resultados del período anterior

        Returns:
            Dict con métricas comparativas
        """
        comparison = {
            "status": "generated",
            "metrics": {}
        }

        try:
            # Extraer métricas si están disponibles
            if "stages" in current and "insights" in current["stages"]:
                current_insights = current["stages"]["insights"]
                previous_insights = previous["stages"]["insights"]

                # Aquí se puede hacer comparación más detallada
                comparison["current_summary"] = current_insights.get("result", {})
                comparison["previous_summary"] = previous_insights.get("result", {})

            comparison["notes"] = "Comparación generada automáticamente"

        except Exception as e:
            logger.warning(f"Error generando comparación: {e}")
            comparison["error"] = str(e)

        return comparison

    def get_workflow_info(self, workflow_name: str) -> Optional[Dict]:
        """
        Obtiene información detallada de un workflow.

        Args:
            workflow_name: Nombre del workflow

        Returns:
            Dict con información o None si no existe
        """
        return self.WORKFLOWS.get(workflow_name)
