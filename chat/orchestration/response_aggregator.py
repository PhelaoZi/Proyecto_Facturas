"""
Agregador de respuestas de múltiples agentes.

Combina y estructura resultados de diferentes agentes
en un formato coherente y presentable para el usuario.
"""

from typing import Dict, Any, List, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class ResponseAggregator:
    """
    Agrega y estructura respuestas de múltiples agentes.

    Funcionalidades:
    - Combinar resultados de workflow multi-agente
    - Estructurar para presentación en UI
    - Generar resúmenes ejecutivos
    - Priorizar hallazgos más importantes
    - Formatear para diferentes outputs (UI, PDF, JSON)
    """

    def __init__(self):
        logger.info("ResponseAggregator inicializado")

    def aggregate_exploratory_analysis(self, workflow_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Agrega resultados de un análisis exploratorio completo.

        Args:
            workflow_result: Resultado del workflow exploratorio

        Returns:
            Dict estructurado para presentación
        """
        if workflow_result.get("status") == "error":
            return {
                "type": "error",
                "error": workflow_result.get("error"),
                "question": workflow_result.get("question")
            }

        aggregated = {
            "type": "exploratory_analysis",
            "question": workflow_result.get("question"),
            "timestamp": workflow_result.get("timestamp"),
            "summary": self._generate_summary(workflow_result),
            "sections": {},
            "metadata": {
                "total_cost_usd": workflow_result.get("total_cost_usd", 0),
                "total_tokens": workflow_result.get("total_tokens", 0),
                "data_shape": workflow_result.get("data_shape")
            }
        }

        stages = workflow_result.get("stages", {})

        # Sección 1: Resumen Ejecutivo (de Insights)
        if "insights" in stages and stages["insights"].get("status") == "success":
            insights = stages["insights"]["result"]["insights"]
            aggregated["sections"]["executive_summary"] = {
                "title": "Resumen Ejecutivo",
                "content": insights.get("resumen_ejecutivo", "N/A"),
                "priority_insights": self._extract_priority_insights(insights)
            }

        # Sección 2: Métricas Principales (de Descriptivo)
        if "descriptive" in stages and stages["descriptive"].get("status") == "success":
            descriptive = stages["descriptive"]["result"]["analysis"]
            aggregated["sections"]["key_metrics"] = {
                "title": "Métricas Principales",
                "statistics": descriptive.get("estadisticas_principales", {}),
                "financial_metrics": descriptive.get("metricas_financieras", {})
            }

        # Sección 3: Hallazgos Principales (de EDA)
        if "eda" in stages and stages["eda"].get("status") == "success":
            eda = stages["eda"]["result"]["analysis"]
            aggregated["sections"]["key_findings"] = {
                "title": "Hallazgos Clave",
                "findings": eda.get("hallazgos_principales", []),
                "patterns": eda.get("patrones_temporales", {}),
                "concentration": eda.get("concentracion", {})
            }

        # Sección 4: Recomendaciones (de Insights)
        if "insights" in stages and stages["insights"].get("status") == "success":
            insights = stages["insights"]["result"]["insights"]
            aggregated["sections"]["recommendations"] = {
                "title": "Recomendaciones",
                "actions": self._extract_recommendations(insights),
                "alerts": insights.get("alertas", []),
                "next_steps": insights.get("proximos_pasos", [])
            }

        # Sección 5: Detalles Técnicos
        aggregated["sections"]["technical_details"] = {
            "title": "Detalles Técnicos",
            "sql_query": stages.get("sql", {}).get("result", {}).get("sql", "N/A"),
            "tables_used": stages.get("sql", {}).get("result", {}).get("tables_used", []),
            "data_sample": workflow_result.get("data_sample", [])
        }

        return aggregated

    def aggregate_workflow_result(
        self,
        workflow_name: str,
        workflow_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Agrega resultado de cualquier workflow.

        Args:
            workflow_name: Nombre del workflow ejecutado
            workflow_result: Resultado del workflow

        Returns:
            Dict estructurado para presentación
        """
        if workflow_result.get("status") == "error":
            return {
                "type": "error",
                "workflow": workflow_name,
                "error": workflow_result.get("error")
            }

        if workflow_name == "monthly_report":
            return self._aggregate_monthly_report(workflow_result)
        elif workflow_name in ["client_deep_dive", "product_performance", "top_customers", "sales_analysis"]:
            # Estos workflows usan análisis exploratorio interno
            return self.aggregate_exploratory_analysis(workflow_result.get("analysis", {}))
        else:
            # Formato genérico
            return {
                "type": "workflow_result",
                "workflow": workflow_name,
                "result": workflow_result
            }

    def _aggregate_monthly_report(self, workflow_result: Dict[str, Any]) -> Dict[str, Any]:
        """Agrega resultado de informe mensual."""
        return {
            "type": "monthly_report",
            "current_month": self.aggregate_exploratory_analysis(workflow_result.get("current_month", {})),
            "previous_month": self.aggregate_exploratory_analysis(workflow_result.get("previous_month", {})),
            "comparison": workflow_result.get("comparison", {})
        }

    def _generate_summary(self, workflow_result: Dict[str, Any]) -> str:
        """Genera resumen de una línea del análisis."""
        stages = workflow_result.get("stages", {})

        if "insights" in stages and stages["insights"].get("status") == "success":
            insights = stages["insights"]["result"]["insights"]
            return insights.get("resumen_ejecutivo", "Análisis completado")

        return "Análisis completado exitosamente"

    def _extract_priority_insights(self, insights: Dict[str, Any]) -> List[Dict]:
        """Extrae insights priorizados."""
        all_insights = insights.get("insights_priorizados", [])

        # Filtrar solo impacto alto
        high_impact = [i for i in all_insights if i.get("impacto") == "alto"]

        # Si no hay de alto impacto, tomar todos y ordenar
        if not high_impact:
            high_impact = sorted(
                all_insights,
                key=lambda x: {"alto": 3, "medio": 2, "bajo": 1}.get(x.get("impacto", "bajo"), 0),
                reverse=True
            )

        # Retornar top 5
        return high_impact[:5]

    def _extract_recommendations(self, insights: Dict[str, Any]) -> List[Dict]:
        """Extrae recomendaciones de insights."""
        all_insights = insights.get("insights_priorizados", [])

        recommendations = []
        for insight in all_insights:
            if "accion_recomendada" in insight:
                rec = insight["accion_recomendada"]
                recommendations.append({
                    "insight_title": insight.get("titulo"),
                    "action": rec.get("que_hacer"),
                    "how": rec.get("como_implementar"),
                    "expected_impact": rec.get("impacto_esperado"),
                    "priority": rec.get("prioridad"),
                    "category": insight.get("categoria")
                })

        # Ordenar por prioridad
        priority_order = {"inmediata": 1, "corto_plazo": 2, "mediano_plazo": 3}
        recommendations.sort(key=lambda x: priority_order.get(x.get("priority", "mediano_plazo"), 3))

        return recommendations

    def format_for_streamlit(self, aggregated_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Formatea resultado agregado para presentación en Streamlit.

        Args:
            aggregated_result: Resultado agregado

        Returns:
            Dict con estructura optimizada para Streamlit
        """
        if aggregated_result.get("type") == "error":
            return {
                "status": "error",
                "message": aggregated_result.get("error"),
                "display_type": "error"
            }

        # Formato para análisis exploratorio
        if aggregated_result.get("type") == "exploratory_analysis":
            return {
                "status": "success",
                "display_type": "analysis",
                "tabs": [
                    {
                        "name": "📋 Resumen",
                        "content": aggregated_result["sections"].get("executive_summary", {})
                    },
                    {
                        "name": "📊 Métricas",
                        "content": aggregated_result["sections"].get("key_metrics", {})
                    },
                    {
                        "name": "🔍 Hallazgos",
                        "content": aggregated_result["sections"].get("key_findings", {})
                    },
                    {
                        "name": "💡 Recomendaciones",
                        "content": aggregated_result["sections"].get("recommendations", {})
                    },
                    {
                        "name": "🔧 Detalles",
                        "content": aggregated_result["sections"].get("technical_details", {})
                    }
                ],
                "metadata": aggregated_result.get("metadata", {})
            }

        # Formato genérico
        return {
            "status": "success",
            "display_type": "generic",
            "content": aggregated_result
        }

    def export_to_dict(self, aggregated_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Exporta resultado agregado a dict limpio para JSON/PDF.

        Args:
            aggregated_result: Resultado agregado

        Returns:
            Dict serializable
        """
        # Limpiar timestamps y objetos no serializables
        import json

        try:
            # Intentar serializar para validar
            json_str = json.dumps(aggregated_result, default=str, ensure_ascii=False)
            return json.loads(json_str)
        except Exception as e:
            logger.error(f"Error exportando a dict: {e}")
            return {"error": "No se pudo serializar el resultado"}
