"""
Generador de informes profesionales a partir de análisis multi-agente.

Crea reportes estructurados en Markdown con secciones organizadas,
métricas formateadas, y visualizaciones integradas.
"""

from typing import Dict, Any, Optional
import logging
from datetime import datetime
from chat.reports.markdown_formatter import MarkdownFormatter

logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    Genera informes profesionales a partir de resultados de análisis.

    Tipos de informes:
    - Informe ejecutivo (resumen alto nivel)
    - Informe completo (análisis detallado)
    - Informe de workflow específico

    Formatos de salida:
    - Markdown (para mostrar en UI)
    - JSON (para exportar/almacenar)
    """

    def __init__(self):
        self.formatter = MarkdownFormatter()
        logger.info("ReportGenerator inicializado")

    def generate_executive_report(
        self,
        aggregated_result: Dict[str, Any],
        title: Optional[str] = None
    ) -> str:
        """
        Genera informe ejecutivo (resumen).

        Args:
            aggregated_result: Resultado agregado del análisis
            title: Título personalizado (opcional)

        Returns:
            str: Informe en Markdown
        """
        if aggregated_result.get("type") == "error":
            return self.formatter.format_error_report(
                aggregated_result.get("error"),
                aggregated_result.get("question")
            )

        sections = aggregated_result.get("sections", {})
        metadata = aggregated_result.get("metadata", {})

        # Título
        report_title = title or "Informe Ejecutivo de Análisis"
        question = aggregated_result.get("question", "N/A")
        timestamp = aggregated_result.get("timestamp", datetime.now().isoformat())

        report = self.formatter.format_header(report_title, question, timestamp)

        # Resumen Ejecutivo
        if "executive_summary" in sections:
            exec_summary = sections["executive_summary"]
            report += self.formatter.format_section(
                "📋 Resumen Ejecutivo",
                exec_summary.get("content", "N/A")
            )

            # Insights prioritarios
            if "priority_insights" in exec_summary and exec_summary["priority_insights"]:
                report += "\n### Insights Clave\n\n"
                for insight in exec_summary["priority_insights"][:3]:  # Top 3
                    report += self.formatter.format_insight(insight)

        # Métricas Principales
        if "key_metrics" in sections:
            metrics = sections["key_metrics"]
            report += self.formatter.format_section(
                "📊 Métricas Principales",
                ""
            )

            if "financial_metrics" in metrics:
                report += self.formatter.format_metrics_table(metrics["financial_metrics"])

        # Recomendaciones Top
        if "recommendations" in sections:
            recs = sections["recommendations"]
            if "actions" in recs and recs["actions"]:
                report += self.formatter.format_section(
                    "💡 Recomendaciones Prioritarias",
                    ""
                )

                for rec in recs["actions"][:3]:  # Top 3
                    report += self.formatter.format_recommendation(rec)

        # Metadata al final
        report += self.formatter.format_metadata(metadata)

        return report

    def generate_full_report(
        self,
        aggregated_result: Dict[str, Any],
        title: Optional[str] = None,
        include_technical: bool = True
    ) -> str:
        """
        Genera informe completo con todas las secciones.

        Args:
            aggregated_result: Resultado agregado del análisis
            title: Título personalizado
            include_technical: Si incluir sección técnica

        Returns:
            str: Informe completo en Markdown
        """
        if aggregated_result.get("type") == "error":
            return self.formatter.format_error_report(
                aggregated_result.get("error"),
                aggregated_result.get("question")
            )

        sections = aggregated_result.get("sections", {})
        metadata = aggregated_result.get("metadata", {})

        # Título y encabezado
        report_title = title or "Informe Completo de Análisis"
        question = aggregated_result.get("question", "N/A")
        timestamp = aggregated_result.get("timestamp", datetime.now().isoformat())

        report = self.formatter.format_header(report_title, question, timestamp)

        # Tabla de contenidos
        report += "\n## Tabla de Contenidos\n\n"
        report += "1. [Resumen Ejecutivo](#resumen-ejecutivo)\n"
        report += "2. [Métricas Principales](#metricas-principales)\n"
        report += "3. [Hallazgos Clave](#hallazgos-clave)\n"
        report += "4. [Recomendaciones](#recomendaciones)\n"
        if include_technical:
            report += "5. [Detalles Técnicos](#detalles-tecnicos)\n"
        report += "\n---\n\n"

        # 1. Resumen Ejecutivo
        if "executive_summary" in sections:
            exec_summary = sections["executive_summary"]
            report += self.formatter.format_section(
                "📋 Resumen Ejecutivo",
                exec_summary.get("content", "N/A"),
                level=2,
                anchor="resumen-ejecutivo"
            )

            if "priority_insights" in exec_summary and exec_summary["priority_insights"]:
                report += "\n### Insights Clave\n\n"
                for insight in exec_summary["priority_insights"]:
                    report += self.formatter.format_insight(insight)

        # 2. Métricas Principales
        if "key_metrics" in sections:
            metrics = sections["key_metrics"]
            report += self.formatter.format_section(
                "📊 Métricas Principales",
                "",
                level=2,
                anchor="metricas-principales"
            )

            if "statistics" in metrics:
                report += "\n### Estadísticas Descriptivas\n\n"
                # Formatear estadísticas por métrica
                for metric_name, metric_stats in metrics["statistics"].items():
                    report += f"\n**{metric_name}:**\n"
                    report += self.formatter.format_statistics(metric_stats)

            if "financial_metrics" in metrics:
                report += "\n### Métricas Financieras\n\n"
                report += self.formatter.format_metrics_table(metrics["financial_metrics"])

        # 3. Hallazgos Clave
        if "key_findings" in sections:
            findings = sections["key_findings"]
            report += self.formatter.format_section(
                "🔍 Hallazgos Clave",
                "",
                level=2,
                anchor="hallazgos-clave"
            )

            if "findings" in findings and findings["findings"]:
                for finding in findings["findings"]:
                    report += self.formatter.format_finding(finding)

            if "concentration" in findings:
                report += "\n### Análisis de Concentración\n\n"
                conc = findings["concentration"]
                if "pareto_clientes" in conc:
                    report += f"- **Clientes:** {conc['pareto_clientes']}\n"
                if "pareto_productos" in conc:
                    report += f"- **Productos:** {conc['pareto_productos']}\n"
                report += "\n"

        # 4. Recomendaciones
        if "recommendations" in sections:
            recs = sections["recommendations"]
            report += self.formatter.format_section(
                "💡 Recomendaciones",
                "",
                level=2,
                anchor="recomendaciones"
            )

            if "actions" in recs and recs["actions"]:
                # Agrupar por prioridad
                immediate = [r for r in recs["actions"] if r.get("priority") == "inmediata"]
                short_term = [r for r in recs["actions"] if r.get("priority") == "corto_plazo"]
                mid_term = [r for r in recs["actions"] if r.get("priority") == "mediano_plazo"]

                if immediate:
                    report += "\n### 🔴 Prioridad Inmediata\n\n"
                    for rec in immediate:
                        report += self.formatter.format_recommendation(rec)

                if short_term:
                    report += "\n### 🟡 Corto Plazo\n\n"
                    for rec in short_term:
                        report += self.formatter.format_recommendation(rec)

                if mid_term:
                    report += "\n### 🟢 Mediano Plazo\n\n"
                    for rec in mid_term:
                        report += self.formatter.format_recommendation(rec)

            if "alerts" in recs and recs["alerts"]:
                report += "\n### ⚠️ Alertas\n\n"
                for alert in recs["alerts"]:
                    urgency_emoji = {"alta": "🔴", "media": "🟡", "baja": "🟢"}.get(alert.get("urgencia", "baja"), "⚪")
                    report += f"{urgency_emoji} **{alert.get('tipo', 'N/A')}:** {alert.get('descripcion', 'N/A')}\n\n"

            if "next_steps" in recs and recs["next_steps"]:
                report += "\n### 🎯 Próximos Pasos\n\n"
                for i, step in enumerate(recs["next_steps"], 1):
                    report += f"{i}. {step}\n"
                report += "\n"

        # 5. Detalles Técnicos
        if include_technical and "technical_details" in sections:
            tech = sections["technical_details"]
            report += self.formatter.format_section(
                "🔧 Detalles Técnicos",
                "",
                level=2,
                anchor="detalles-tecnicos"
            )

            if "sql_query" in tech:
                report += "\n### Consulta SQL Ejecutada\n\n"
                report += "```sql\n"
                report += tech["sql_query"]
                report += "\n```\n\n"

            if "tables_used" in tech and tech["tables_used"]:
                report += f"**Tablas utilizadas:** {', '.join(tech['tables_used'])}\n\n"

            if "data_sample" in tech and tech["data_sample"]:
                report += "\n### Muestra de Datos\n\n"
                report += self.formatter.format_data_table(tech["data_sample"])

        # Metadata final
        report += "\n---\n\n"
        report += self.formatter.format_metadata(metadata)

        report += "\n\n---\n"
        report += f"\n*Informe generado el {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"
        report += "\n🤖 Generado con **Sistema Multi-Agente de Análisis Financiero**\n"

        return report

    def generate_workflow_report(
        self,
        workflow_name: str,
        workflow_result: Dict[str, Any]
    ) -> str:
        """
        Genera informe específico para un workflow.

        Args:
            workflow_name: Nombre del workflow
            workflow_result: Resultado del workflow

        Returns:
            str: Informe en Markdown
        """
        if workflow_result.get("status") == "error":
            return self.formatter.format_error_report(
                workflow_result.get("error"),
                f"Workflow: {workflow_name}"
            )

        if workflow_name == "monthly_report":
            return self._generate_monthly_report(workflow_result)
        else:
            # Para otros workflows, usar análisis general
            return self.generate_full_report(
                workflow_result.get("analysis", {}),
                title=f"Informe: {workflow_name.replace('_', ' ').title()}"
            )

    def _generate_monthly_report(self, workflow_result: Dict[str, Any]) -> str:
        """Genera informe mensual comparativo."""
        report = self.formatter.format_header(
            "Informe Mensual Ejecutivo",
            "Comparación Mes Actual vs Mes Anterior",
            datetime.now().isoformat()
        )

        report += "\n## 📊 Resumen Comparativo\n\n"

        # Aquí se puede agregar lógica de comparación más detallada
        report += "*Comparación detallada en desarrollo*\n\n"

        report += "---\n\n"
        report += "### Mes Actual\n\n"
        if "current_month" in workflow_result:
            report += self.generate_executive_report(workflow_result["current_month"])

        report += "\n\n---\n\n"
        report += "### Mes Anterior\n\n"
        if "previous_month" in workflow_result:
            report += self.generate_executive_report(workflow_result["previous_month"])

        return report
