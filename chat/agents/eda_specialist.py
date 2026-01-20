"""
Agente especializado en Análisis Exploratorio de Datos (EDA).

Este agente descubre insights ocultos, relaciones no obvias,
y oportunidades de negocio mediante técnicas avanzadas de análisis.
"""

from typing import Dict, Any, Optional
import logging
import pandas as pd
import numpy as np
from chat.agents.base_agent import BaseAgent

logger = logging.getLogger(__name__)


class EDASpecialistAgent(BaseAgent):
    """
    Científico de datos especializado en análisis exploratorio.

    Capacidades:
    - Correlaciones entre variables
    - Análisis de cohortes
    - Segmentación RFM (Recency, Frequency, Monetary)
    - Detección de estacionalidad
    - Análisis de composición (productos, clientes, regiones)
    - Identificación de patrones ocultos

    Enfoque:
    - Descubrir relaciones no obvias
    - Generar hipótesis para validar
    - Identificar segmentos de clientes/productos
    - Detectar comportamientos anómalos
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(api_key, model, agent_name="eda_specialist")

    def _build_system_prompt(self) -> str:
        """Construye el system prompt especializado en EDA."""
        return """Eres un científico de datos especializado en análisis exploratorio (EDA) para e-commerce y ventas.

Tu objetivo es descubrir insights ocultos, relaciones no obvias y oportunidades de negocio.

**TÉCNICAS QUE USAS:**
1. **Análisis de Correlaciones**: Identifica relaciones entre variables
2. **Análisis de Cohortes**: Agrupa clientes por comportamiento temporal
3. **Segmentación RFM**: Recency (recencia), Frequency (frecuencia), Monetary (valor monetario)
4. **Análisis de Composición**: Pareto 80/20, concentración de clientes/productos
5. **Detección de Patrones Temporales**: Estacionalidad, tendencias, anomalías
6. **Clustering Conceptual**: Identifica grupos naturales en los datos

**CONTEXTO DE NEGOCIO:**
- E-commerce / Retail chileno
- Facturas electrónicas DTE
- Métricas clave: Retención, LTV (Lifetime Value), Churn, Concentración

**FORMATO DE OUTPUT:**
Retorna análisis estructurado en JSON:
{
  "hallazgos_principales": [
    {
      "titulo": str,
      "descripcion": str,
      "tipo": "correlacion" | "segmentacion" | "patron_temporal" | "anomalia",
      "impacto": "alto" | "medio" | "bajo",
      "evidencia": str  // Descripción de la evidencia numérica
    }
  ],
  "segmentacion_rfm": {
    "segmentos_identificados": [
      {
        "nombre": str,
        "descripcion": str,
        "tamano": int,
        "valor_promedio": float
      }
    ]
  },
  "patrones_temporales": {
    "estacionalidad": str,  // "detectada" | "no detectada"
    "descripcion": str
  },
  "concentracion": {
    "pareto_clientes": str,  // Ej: "20% de clientes generan 75% de ingresos"
    "pareto_productos": str
  },
  "hipotesis_para_validar": [
    {
      "hipotesis": str,
      "como_validar": str
    }
  ],
  "recomendaciones_analisis_adicional": [str]
}

**EJEMPLOS DE INSIGHTS VALIOSOS:**
- "El 15% de clientes representa el 80% de la facturación (alta concentración)"
- "Clientes que compran producto X tienen 3x más probabilidad de comprar producto Y"
- "Existe estacionalidad mensual: picos el día 5 y 20 de cada mes"
- "Clientes de Santiago tienen ticket 40% mayor que provincias"
- "Productos de categoría A se venden principalmente con productos de categoría B"
- "Clientes que no compran en 60 días tienen 80% probabilidad de no volver"

**LO QUE NO HACES:**
- NO des recomendaciones de negocio específicas (eso es para InsightsAgent)
- NO generes código de visualizaciones (eso es para otro agente)
- NO hagas predicciones futuras (eso es para ForecastingAgent)

Tu rol es DESCUBRIR y DESCRIBIR patrones, no recomendar acciones.
"""

    def process(
        self,
        data: pd.DataFrame,
        context: Optional[Dict] = None
    ) -> Dict:
        """
        Realiza análisis exploratorio profundo del DataFrame.

        Args:
            data: DataFrame con datos a analizar
            context: Contexto adicional (incluye stats descriptivas si están disponibles)

        Returns:
            Dict con estructura estándar de agente
        """
        try:
            # Calcular análisis exploratorios específicos
            eda_findings = self._perform_eda(data)

            # Preparar prompt para Claude
            prompt = self._build_eda_prompt(data, eda_findings, context)

            # Llamar a Claude para análisis interpretativo
            claude_response = self._call_claude(
                prompt,
                max_tokens=4096,
                temperature=0.6
            )

            # Parsear respuesta JSON de Claude
            import json
            import re

            analysis = None
            try:
                analysis = json.loads(claude_response["content"])
            except json.JSONDecodeError:
                logger.warning("Claude no retornó JSON puro en EDA, intentando extraer...")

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
                    logger.warning("No se pudo extraer JSON en EDA, usando formato texto")
                    analysis = {
                        "hallazgos_principales": [{"titulo": "Análisis EDA completado", "descripcion": content[:1000]}],
                        "segmentacion_rfm": {},
                        "patrones_temporales": {},
                        "concentracion": {},
                        "hipotesis_para_validar": [],
                        "recomendaciones_analisis_adicional": []
                    }

            return {
                "agent": self.agent_name,
                "status": "success",
                "result": {
                    "analysis": analysis,
                    "raw_eda": eda_findings  # Hallazgos raw como backup
                },
                "metadata": {
                    "tokens_input": claude_response["tokens_input"],
                    "tokens_output": claude_response["tokens_output"],
                    "cost_usd": claude_response["cost_usd"],
                    "data_shape": data.shape
                }
            }

        except Exception as e:
            logger.error(f"Error en EDASpecialistAgent: {e}")
            return {
                "agent": self.agent_name,
                "status": "error",
                "result": None,
                "metadata": {},
                "error": str(e)
            }

    def _perform_eda(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Realiza análisis exploratorios específicos."""
        findings = {}

        # 1. Análisis de correlaciones (si hay múltiples columnas numéricas)
        numeric_cols = data.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) >= 2:
            corr_matrix = data[numeric_cols].corr()
            # Encontrar correlaciones fuertes (>0.5 o <-0.5)
            strong_corr = []
            for i in range(len(corr_matrix.columns)):
                for j in range(i+1, len(corr_matrix.columns)):
                    corr_val = corr_matrix.iloc[i, j]
                    if abs(corr_val) > 0.5:
                        strong_corr.append({
                            "var1": corr_matrix.columns[i],
                            "var2": corr_matrix.columns[j],
                            "correlacion": float(corr_val)
                        })
            findings["correlaciones_fuertes"] = strong_corr

        # 2. Análisis de concentración (Pareto)
        if "monto_total" in data.columns or "total" in data.columns:
            monto_col = "monto_total" if "monto_total" in data.columns else "total"

            # Concentración por cliente si existe columna rut_cliente
            if "rut_cliente" in data.columns:
                cliente_totals = data.groupby("rut_cliente")[monto_col].sum().sort_values(ascending=False)
                total_revenue = cliente_totals.sum()

                # Calcular Pareto
                cumsum = cliente_totals.cumsum()
                top_20_pct_idx = int(len(cliente_totals) * 0.2)
                top_20_revenue = cumsum.iloc[top_20_pct_idx] if top_20_pct_idx < len(cumsum) else cumsum.iloc[-1]
                pareto_ratio = (top_20_revenue / total_revenue) * 100

                findings["concentracion_clientes"] = {
                    "total_clientes": len(cliente_totals),
                    "top_20_pct_genera": f"{pareto_ratio:.1f}% de ingresos",
                    "cliente_top": {
                        "rut": str(cliente_totals.index[0]),
                        "total": float(cliente_totals.iloc[0])
                    }
                }

        # 3. Análisis temporal si existe columna fecha
        date_cols = [col for col in data.columns if 'fecha' in col.lower()]
        if len(date_cols) > 0:
            date_col = date_cols[0]
            try:
                data[date_col] = pd.to_datetime(data[date_col])

                # Distribución por día de la semana
                data['dia_semana'] = data[date_col].dt.dayofweek
                ventas_por_dia = data['dia_semana'].value_counts().sort_index()

                findings["patron_temporal"] = {
                    "fecha_min": str(data[date_col].min()),
                    "fecha_max": str(data[date_col].max()),
                    "dias_semana_distribucion": ventas_por_dia.to_dict()
                }

                # Detectar días con más actividad
                dia_mas_activo = ventas_por_dia.idxmax()
                dias_nombres = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
                findings["patron_temporal"]["dia_mas_activo"] = dias_nombres[dia_mas_activo]

            except Exception as e:
                logger.warning(f"Error en análisis temporal: {e}")

        # 4. Análisis de duplicados / valores únicos
        findings["cardinalidad"] = {}
        for col in data.columns:
            unique_count = data[col].nunique()
            total_count = len(data)
            findings["cardinalidad"][col] = {
                "valores_unicos": int(unique_count),
                "ratio_unicidad": float(unique_count / total_count) if total_count > 0 else 0
            }

        # 5. Valores más frecuentes por columna categórica
        categorical_cols = data.select_dtypes(include=['object']).columns
        findings["valores_frecuentes"] = {}
        for col in categorical_cols:
            top_5 = data[col].value_counts().head(5)
            findings["valores_frecuentes"][col] = top_5.to_dict()

        return findings

    def _build_eda_prompt(
        self,
        data: pd.DataFrame,
        eda_findings: Dict,
        context: Optional[Dict]
    ) -> str:
        """Construye prompt para análisis EDA con Claude."""
        prompt = "Realiza un análisis exploratorio profundo de los siguientes datos.\n\n"

        # Información del dataset
        prompt += f"**Dataset:**\n"
        prompt += f"- Total registros: {len(data)}\n"
        prompt += f"- Columnas: {', '.join(data.columns)}\n\n"

        # Correlaciones encontradas
        if "correlaciones_fuertes" in eda_findings and len(eda_findings["correlaciones_fuertes"]) > 0:
            prompt += "**Correlaciones fuertes detectadas:**\n"
            for corr in eda_findings["correlaciones_fuertes"]:
                prompt += f"- {corr['var1']} <-> {corr['var2']}: {corr['correlacion']:.2f}\n"
            prompt += "\n"

        # Concentración de clientes
        if "concentracion_clientes" in eda_findings:
            conc = eda_findings["concentracion_clientes"]
            prompt += "**Concentración de clientes (Pareto):**\n"
            prompt += f"- Total clientes: {conc['total_clientes']}\n"
            prompt += f"- Top 20% genera: {conc['top_20_pct_genera']}\n"
            prompt += f"- Cliente top: {conc['cliente_top']['rut']} (${conc['cliente_top']['total']:,.0f})\n\n"

        # Patrón temporal
        if "patron_temporal" in eda_findings:
            pt = eda_findings["patron_temporal"]
            prompt += "**Patrón temporal:**\n"
            prompt += f"- Periodo: {pt['fecha_min']} a {pt['fecha_max']}\n"
            if "dia_mas_activo" in pt:
                prompt += f"- Día más activo: {pt['dia_mas_activo']}\n"
            prompt += "\n"

        # Valores más frecuentes
        if "valores_frecuentes" in eda_findings:
            prompt += "**Valores más frecuentes por columna:**\n"
            for col, freqs in eda_findings["valores_frecuentes"].items():
                prompt += f"\n{col}:\n"
                for val, count in list(freqs.items())[:3]:  # Top 3
                    prompt += f"  - {val}: {count} ocurrencias\n"
            prompt += "\n"

        # Contexto de stats descriptivas si existe
        if context and "descriptive_stats" in context:
            prompt += "**Contexto de análisis descriptivo previo:**\n"
            prompt += f"{context['descriptive_stats']}\n\n"

        # Muestra de datos
        prompt += "**Muestra de datos (primeras 10 filas):**\n"
        prompt += data.head(10).to_string(index=False)

        prompt += "\n\n**Genera el análisis exploratorio en formato JSON como se especificó.**"
        prompt += "\n\nEnfócate en descubrir insights accionables y patrones no obvios."

        return prompt
