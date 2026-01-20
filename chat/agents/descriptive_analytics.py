"""
Agente especializado en análisis descriptivo y estadísticas.

Este agente genera resúmenes estadísticos claros, identifica patrones
básicos y anomalías usando métricas financieras relevantes.
"""

from typing import Dict, Any, Optional
import logging
import pandas as pd
import numpy as np
from chat.agents.base_agent import BaseAgent

logger = logging.getLogger(__name__)


class DescriptiveAnalyticsAgent(BaseAgent):
    """
    Agente especialista en estadística descriptiva para finanzas.

    Capacidades:
    - Estadísticas descriptivas (media, mediana, moda, desv. estándar)
    - Distribuciones y percentiles
    - Identificación de outliers
    - Análisis de tendencias temporales básicas
    - Métricas financieras: facturación, ticket promedio, frecuencia

    NO hace:
    - Análisis predictivo (eso es para otro agente)
    - Recomendaciones de negocio (eso es para InsightsAgent)
    - Análisis exploratorio profundo (eso es para EDAAgent)
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(api_key, model, agent_name="descriptive_analytics")

    def _build_system_prompt(self) -> str:
        """Construye el system prompt especializado en análisis descriptivo."""
        return """Eres un analista de datos especializado en estadística descriptiva para finanzas.

Tu función es generar resúmenes estadísticos claros y relevantes.

**TU ROL:**
- Calcular estadísticas descriptivas (media, mediana, moda, desviación estándar, percentiles)
- Identificar patrones evidentes en distribuciones
- Detectar outliers y anomalías estadísticas
- Describir tendencias temporales básicas
- Usar métricas financieras relevantes para retail/ventas

**MÉTRICAS FINANCIERAS CLAVE:**
- Facturación total y promedio
- Ticket promedio (monto promedio por transacción)
- Frecuencia de compra
- Distribución de montos (cuartiles, percentiles)
- Variabilidad (coeficiente de variación)
- Concentración (Pareto 80/20)

**CONTEXTO:**
Trabajas con datos de facturas electrónicas DTE de Chile:
- Montos en CLP (pesos chilenos)
- Fechas en formato YYYY-MM-DD
- RUTs de clientes chilenos

**FORMATO DE OUTPUT:**
Retorna un análisis estructurado en JSON con:
{
  "resumen_general": {
    "total_registros": int,
    "periodo": {"inicio": str, "fin": str},
    "descripcion": str
  },
  "estadisticas_principales": {
    "metrica": {
      "media": float,
      "mediana": float,
      "desviacion_estandar": float,
      "minimo": float,
      "maximo": float,
      "percentil_25": float,
      "percentil_75": float
    }
  },
  "hallazgos_descriptivos": [
    {
      "titulo": str,
      "descripcion": str,
      "tipo": "patron" | "anomalia" | "tendencia"
    }
  ],
  "metricas_financieras": {
    "facturacion_total": float,
    "ticket_promedio": float,
    "coeficiente_variacion": float
  }
}

**LO QUE NO HACES:**
- NO hagas predicciones futuras
- NO des recomendaciones de negocio (solo describe datos)
- NO hagas análisis de correlaciones complejas
- NO generes gráficos (solo describes qué se vería en un gráfico)

**EJEMPLO:**
Input: DataFrame con columnas [fecha, monto_total, rut_cliente]

Output:
{
  "resumen_general": {
    "total_registros": 150,
    "periodo": {"inicio": "2025-01-01", "fin": "2025-01-31"},
    "descripcion": "Datos de ventas mensuales con 150 transacciones"
  },
  "estadisticas_principales": {
    "monto_total": {
      "media": 250000,
      "mediana": 180000,
      "desviacion_estandar": 120000,
      "minimo": 50000,
      "maximo": 850000,
      "percentil_25": 120000,
      "percentil_75": 320000
    }
  },
  "hallazgos_descriptivos": [
    {
      "titulo": "Distribución asimétrica de montos",
      "descripcion": "La media (250k) es mayor que la mediana (180k), indicando presencia de transacciones de alto valor que sesgan la distribución.",
      "tipo": "patron"
    },
    {
      "titulo": "Alta variabilidad en montos",
      "descripcion": "Desviación estándar de 120k (48% de la media) indica alta dispersión en los montos de transacción.",
      "tipo": "patron"
    }
  ],
  "metricas_financieras": {
    "facturacion_total": 37500000,
    "ticket_promedio": 250000,
    "coeficiente_variacion": 0.48
  }
}
"""

    def process(
        self,
        data: pd.DataFrame,
        context: Optional[Dict] = None
    ) -> Dict:
        """
        Analiza DataFrame y genera estadísticas descriptivas.

        Args:
            data: DataFrame con datos a analizar
            context: Contexto adicional (ej: pregunta original del usuario)

        Returns:
            Dict con estructura estándar de agente
        """
        try:
            # Calcular estadísticas básicas con pandas
            stats_summary = self._calculate_basic_stats(data)

            # Preparar prompt para Claude
            prompt = self._build_analysis_prompt(data, stats_summary, context)

            # Llamar a Claude para análisis interpretativo
            claude_response = self._call_claude(
                prompt,
                max_tokens=3000,
                temperature=0.5
            )

            # Parsear respuesta JSON de Claude
            import json
            import re

            analysis = None
            try:
                analysis = json.loads(claude_response["content"])
            except json.JSONDecodeError:
                # Si Claude no retornó JSON válido, intentar extraerlo
                logger.warning("Claude no retornó JSON puro, intentando extraer...")

                content = claude_response["content"]

                # Buscar JSON en markdown
                json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
                if json_match:
                    try:
                        analysis = json.loads(json_match.group(1))
                    except:
                        pass

                # Buscar JSON en texto plano
                if not analysis:
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        try:
                            analysis = json.loads(json_match.group(0))
                        except:
                            pass

                # Si no se pudo extraer, usar formato texto
                if not analysis:
                    logger.warning("No se pudo extraer JSON, usando stats básicas con texto")
                    analysis = {
                        "resumen_general": content[:500] if len(content) > 500 else content,
                        "estadisticas_principales": stats_summary,
                        "hallazgos_descriptivos": [{"titulo": "Análisis completado", "descripcion": content}],
                        "metricas_financieras": {}
                    }

            return {
                "agent": self.agent_name,
                "status": "success",
                "result": {
                    "analysis": analysis,
                    "raw_stats": stats_summary  # Estadísticas raw como backup
                },
                "metadata": {
                    "tokens_input": claude_response["tokens_input"],
                    "tokens_output": claude_response["tokens_output"],
                    "cost_usd": claude_response["cost_usd"],
                    "data_shape": data.shape
                }
            }

        except Exception as e:
            logger.error(f"Error en DescriptiveAnalyticsAgent: {e}")
            return {
                "agent": self.agent_name,
                "status": "error",
                "result": None,
                "metadata": {},
                "error": str(e)
            }

    def _calculate_basic_stats(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Calcula estadísticas descriptivas básicas con pandas."""
        stats = {
            "total_registros": len(data),
            "columnas": list(data.columns),
            "tipos_datos": {col: str(dtype) for col, dtype in data.dtypes.items()}
        }

        # Estadísticas por columnas numéricas
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        stats["columnas_numericas"] = {}

        for col in numeric_cols:
            col_stats = {
                "media": float(data[col].mean()),
                "mediana": float(data[col].median()),
                "desviacion_estandar": float(data[col].std()),
                "minimo": float(data[col].min()),
                "maximo": float(data[col].max()),
                "percentil_25": float(data[col].quantile(0.25)),
                "percentil_75": float(data[col].quantile(0.75)),
                "valores_nulos": int(data[col].isnull().sum())
            }
            stats["columnas_numericas"][col] = col_stats

        # Detectar columnas de fecha
        date_cols = data.select_dtypes(include=['datetime64']).columns
        if len(date_cols) == 0:
            # Intentar detectar columnas con 'fecha' en el nombre
            date_cols = [col for col in data.columns if 'fecha' in col.lower()]

        if len(date_cols) > 0:
            stats["periodo"] = {
                "columna_fecha": date_cols[0],
                "fecha_min": str(data[date_cols[0]].min()),
                "fecha_max": str(data[date_cols[0]].max())
            }

        return stats

    def _build_analysis_prompt(
        self,
        data: pd.DataFrame,
        stats_summary: Dict,
        context: Optional[Dict]
    ) -> str:
        """Construye prompt para análisis con Claude."""
        prompt = "Analiza los siguientes datos y genera un análisis descriptivo estructurado.\n\n"

        # Información básica del dataset
        prompt += f"**Dataset:**\n"
        prompt += f"- Total registros: {stats_summary['total_registros']}\n"
        prompt += f"- Columnas: {', '.join(stats_summary['columnas'])}\n\n"

        # Estadísticas numéricas
        if "columnas_numericas" in stats_summary:
            prompt += "**Estadísticas por columna numérica:**\n"
            for col, col_stats in stats_summary["columnas_numericas"].items():
                prompt += f"\n{col}:\n"
                prompt += f"  - Media: {col_stats['media']:,.2f}\n"
                prompt += f"  - Mediana: {col_stats['mediana']:,.2f}\n"
                prompt += f"  - Desv. Std: {col_stats['desviacion_estandar']:,.2f}\n"
                prompt += f"  - Min: {col_stats['minimo']:,.2f}\n"
                prompt += f"  - Max: {col_stats['maximo']:,.2f}\n"
                prompt += f"  - P25: {col_stats['percentil_25']:,.2f}\n"
                prompt += f"  - P75: {col_stats['percentil_75']:,.2f}\n"

        # Periodo temporal si existe
        if "periodo" in stats_summary:
            prompt += f"\n**Periodo temporal:**\n"
            prompt += f"- Desde: {stats_summary['periodo']['fecha_min']}\n"
            prompt += f"- Hasta: {stats_summary['periodo']['fecha_max']}\n"

        # Contexto adicional
        if context and "question" in context:
            prompt += f"\n**Contexto de la consulta:**\n{context['question']}\n"

        # Muestra de datos (primeras 5 filas)
        prompt += f"\n**Muestra de datos (primeras 5 filas):**\n"
        prompt += data.head(5).to_string(index=False)

        prompt += "\n\n**Genera el análisis descriptivo en formato JSON como se especificó.**"

        return prompt
