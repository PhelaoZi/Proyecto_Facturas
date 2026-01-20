"""
Formateador de Markdown para informes profesionales.

Proporciona funciones de utilidad para formatear diferentes
tipos de contenido en Markdown estructurado y legible.
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class MarkdownFormatter:
    """
    Utilidades de formateo Markdown para informes.

    Funciones disponibles:
    - Encabezados y secciones
    - Tablas
    - Listas
    - Bloques de código
    - Métricas y estadísticas
    - Insights y recomendaciones
    """

    def format_header(
        self,
        title: str,
        subtitle: str,
        timestamp: str
    ) -> str:
        """Formatea encabezado del informe."""
        header = f"# {title}\n\n"
        header += f"**{subtitle}**\n\n"
        header += f"*Generado: {timestamp}*\n\n"
        header += "---\n\n"
        return header

    def format_section(
        self,
        title: str,
        content: str,
        level: int = 2,
        anchor: str = None
    ) -> str:
        """
        Formatea una sección con título.

        Args:
            title: Título de la sección
            content: Contenido de la sección
            level: Nivel de encabezado (1-6)
            anchor: ID de ancla para enlaces

        Returns:
            str: Sección formateada
        """
        hashes = "#" * level
        section = f"\n{hashes} {title}\n\n"

        if anchor:
            section = f'\n<a name="{anchor}"></a>\n{section}'

        if content:
            section += f"{content}\n\n"

        return section

    def format_insight(self, insight: Dict[str, Any]) -> str:
        """Formatea un insight."""
        impacto = insight.get("impacto", "medio")
        impacto_emoji = {"alto": "🔴", "medio": "🟡", "bajo": "🟢"}.get(impacto, "⚪")

        categoria = insight.get("categoria", "N/A")
        categoria_emoji = {
            "oportunidad": "🎯",
            "riesgo": "⚠️",
            "optimizacion": "⚙️",
            "patron": "📈",
            "anomalia": "🚨",
            "tendencia": "📊"
        }.get(categoria, "💡")

        formatted = f"{impacto_emoji} {categoria_emoji} **{insight.get('titulo', 'Sin título')}**\n\n"
        formatted += f"> {insight.get('descripcion', 'Sin descripción')}\n\n"

        if "evidencia" in insight:
            formatted += f"*Evidencia:* {insight['evidencia']}\n\n"

        return formatted

    def format_recommendation(self, rec: Dict[str, Any]) -> str:
        """Formatea una recomendación."""
        priority = rec.get("priority", "mediano_plazo")
        priority_emoji = {
            "inmediata": "🔴",
            "corto_plazo": "🟡",
            "mediano_plazo": "🟢"
        }.get(priority, "⚪")

        formatted = f"{priority_emoji} **{rec.get('insight_title', 'Recomendación')}**\n\n"
        formatted += f"**Acción:** {rec.get('action', 'N/A')}\n\n"

        if "how" in rec and rec["how"]:
            formatted += f"**Cómo implementar:**\n{rec['how']}\n\n"

        if "expected_impact" in rec and rec["expected_impact"]:
            formatted += f"**Impacto esperado:** {rec['expected_impact']}\n\n"

        formatted += "---\n\n"

        return formatted

    def format_finding(self, finding: Dict[str, Any]) -> str:
        """Formatea un hallazgo de EDA."""
        tipo = finding.get("tipo", "N/A")
        impacto = finding.get("impacto", "medio")

        tipo_emoji = {
            "correlacion": "🔗",
            "segmentacion": "📊",
            "patron_temporal": "📅",
            "anomalia": "🚨"
        }.get(tipo, "🔍")

        impacto_badge = f"[{impacto.upper()}]"

        formatted = f"{tipo_emoji} **{finding.get('titulo', 'Hallazgo')}** {impacto_badge}\n\n"
        formatted += f"{finding.get('descripcion', 'Sin descripción')}\n\n"

        if "evidencia" in finding:
            formatted += f"*Evidencia:* {finding['evidencia']}\n\n"

        return formatted

    def format_metrics_table(self, metrics: Dict[str, Any]) -> str:
        """Formatea métricas en tabla."""
        if not metrics:
            return "*No hay métricas disponibles*\n\n"

        table = "| Métrica | Valor |\n"
        table += "|---------|-------|\n"

        for key, value in metrics.items():
            # Formatear nombre de métrica (convertir snake_case a Title Case)
            metric_name = key.replace("_", " ").title()

            # Formatear valor
            if isinstance(value, float):
                if value > 1000:
                    formatted_value = f"{value:,.2f}"
                else:
                    formatted_value = f"{value:.4f}"
            elif isinstance(value, int):
                formatted_value = f"{value:,}"
            else:
                formatted_value = str(value)

            table += f"| {metric_name} | {formatted_value} |\n"

        table += "\n"
        return table

    def format_statistics(self, stats: Dict[str, Any]) -> str:
        """Formatea estadísticas descriptivas."""
        if not stats:
            return "*No hay estadísticas disponibles*\n\n"

        formatted = ""

        # Orden preferido de estadísticas
        stat_order = [
            "media", "mediana", "desviacion_estandar",
            "minimo", "maximo", "percentil_25", "percentil_75"
        ]

        for stat_name in stat_order:
            if stat_name in stats:
                value = stats[stat_name]
                display_name = stat_name.replace("_", " ").title()

                if isinstance(value, float):
                    formatted_value = f"{value:,.2f}"
                else:
                    formatted_value = f"{value:,}"

                formatted += f"- **{display_name}:** {formatted_value}\n"

        formatted += "\n"
        return formatted

    def format_data_table(self, data: List[Dict], max_rows: int = 10) -> str:
        """
        Formatea lista de dicts como tabla Markdown.

        Args:
            data: Lista de diccionarios con datos
            max_rows: Máximo de filas a mostrar

        Returns:
            str: Tabla en formato Markdown
        """
        if not data or len(data) == 0:
            return "*No hay datos disponibles*\n\n"

        # Limitar filas
        data = data[:max_rows]

        # Obtener columnas
        columns = list(data[0].keys())

        # Crear encabezado
        table = "| " + " | ".join(columns) + " |\n"
        table += "|" + "|".join(["---" for _ in columns]) + "|\n"

        # Agregar filas
        for row in data:
            values = []
            for col in columns:
                value = row.get(col, "")

                # Formatear valores
                if isinstance(value, float):
                    values.append(f"{value:,.2f}")
                elif isinstance(value, int):
                    values.append(f"{value:,}")
                else:
                    values.append(str(value))

            table += "| " + " | ".join(values) + " |\n"

        table += "\n"

        if len(data) < max_rows:
            table += f"*Mostrando todas las {len(data)} filas*\n\n"
        else:
            table += f"*Mostrando las primeras {max_rows} filas*\n\n"

        return table

    def format_metadata(self, metadata: Dict[str, Any]) -> str:
        """Formatea metadata del análisis."""
        formatted = "\n## 📋 Metadata del Análisis\n\n"

        if "total_cost_usd" in metadata:
            formatted += f"- **Costo total:** ${metadata['total_cost_usd']:.4f} USD\n"

        if "total_tokens" in metadata:
            formatted += f"- **Tokens utilizados:** {metadata['total_tokens']:,}\n"

        if "data_shape" in metadata and metadata["data_shape"]:
            shape = metadata["data_shape"]
            formatted += f"- **Datos analizados:** {shape[0]:,} filas × {shape[1]} columnas\n"

        formatted += "\n"
        return formatted

    def format_error_report(self, error: str, context: str = None) -> str:
        """Formatea informe de error."""
        report = "# ❌ Error en Análisis\n\n"

        if context:
            report += f"**Contexto:** {context}\n\n"

        report += f"**Error:** {error}\n\n"
        report += "---\n\n"
        report += "Por favor, revisa los parámetros y vuelve a intentar.\n"

        return report

    def format_list(self, items: List[str], ordered: bool = False) -> str:
        """
        Formatea lista en Markdown.

        Args:
            items: Lista de items
            ordered: Si es lista ordenada (numerada)

        Returns:
            str: Lista formateada
        """
        if not items:
            return ""

        formatted = ""
        for i, item in enumerate(items, 1):
            if ordered:
                formatted += f"{i}. {item}\n"
            else:
                formatted += f"- {item}\n"

        formatted += "\n"
        return formatted

    def format_code_block(self, code: str, language: str = "") -> str:
        """Formatea bloque de código."""
        return f"```{language}\n{code}\n```\n\n"

    def format_quote(self, text: str) -> str:
        """Formatea texto como cita."""
        lines = text.split("\n")
        quoted = "\n".join([f"> {line}" for line in lines])
        return f"{quoted}\n\n"

    def format_alert(self, text: str, alert_type: str = "info") -> str:
        """
        Formatea alerta/callout.

        Args:
            text: Texto de la alerta
            alert_type: Tipo de alerta (info, warning, danger, success)

        Returns:
            str: Alerta formateada
        """
        emoji = {
            "info": "ℹ️",
            "warning": "⚠️",
            "danger": "🚨",
            "success": "✅"
        }.get(alert_type, "📢")

        return f"{emoji} **{alert_type.upper()}:** {text}\n\n"
