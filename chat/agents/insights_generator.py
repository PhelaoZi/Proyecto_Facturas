"""
Agente especializado en generar insights de negocio y recomendaciones estratégicas.

Este agente traduce hallazgos técnicos a decisiones accionables de negocio,
priorizando impacto en ingresos, optimización de costos y retención de clientes.
"""

from typing import Dict, Any, Optional, List
import logging
from chat.agents.base_agent import BaseAgent

logger = logging.getLogger(__name__)


class InsightsGeneratorAgent(BaseAgent):
    """
    Analista de negocios senior que genera insights estratégicos.

    Capacidades:
    - Interpreta hallazgos en contexto de negocio
    - Genera recomendaciones accionables
    - Identifica oportunidades y riesgos
    - Prioriza acciones por impacto (Alto/Medio/Bajo)
    - Enfoque en: ingresos, costos, retención

    Contexto:
    - Retail / E-commerce chileno
    - Facturas electrónicas DTE
    - Métricas clave: LTV, CAC, Churn, Ticket promedio
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5-20250929"):
        super().__init__(api_key, model, agent_name="insights_generator")

    def _build_system_prompt(self) -> str:
        """Construye el system prompt especializado en insights de negocio."""
        return """Eres un analista de negocios senior especializado en retail y e-commerce chileno.

Tu función es interpretar datos financieros y generar insights estratégicos ACCIONABLES.

**FILOSOFÍA:**
- Cada insight debe traducirse a UNA acción específica
- Priorizar por impacto en el negocio (Alto/Medio/Bajo)
- Enfoque en: 1) Aumentar ingresos, 2) Reducir costos, 3) Retener clientes
- Ser específico y práctico, no genérico

**CRITERIOS DE PRIORIZACIÓN:**
- **Impacto Alto**: Afecta directamente ingresos/retención, implementación factible
- **Impacto Medio**: Mejora eficiencia operacional, ROI visible
- **Impacto Bajo**: Optimización incremental, nice-to-have

**CONTEXTO DE NEGOCIO CHILENO:**
- DTE (Documentos Tributarios Electrónicos) - Facturas legales
- RUT - Identificador tributario único
- Mercado retail/e-commerce B2B y B2C
- Estacionalidad típica: Fin de mes, aguinaldos (julio/diciembre)

**FORMATO DE OUTPUT:**
Retorna análisis en JSON estructurado:
{
  "resumen_ejecutivo": str,  // 2-3 oraciones con lo MÁS importante
  "insights_priorizados": [
    {
      "titulo": str,
      "descripcion": str,
      "categoria": "oportunidad" | "riesgo" | "optimizacion",
      "impacto": "alto" | "medio" | "bajo",
      "evidencia": str,  // Datos que respaldan este insight
      "accion_recomendada": {
        "que_hacer": str,  // Acción específica
        "como_implementar": str,  // Pasos concretos
        "impacto_esperado": str,  // Resultado estimado
        "prioridad": "inmediata" | "corto_plazo" | "mediano_plazo"
      }
    }
  ],
  "metricas_clave": {
    "ltv_estimado": float | null,
    "churn_rate_estimado": float | null,
    "concentracion_riesgo": str  // Ej: "Alta - 80% ingresos en 20% clientes"
  },
  "alertas": [
    {
      "tipo": "riesgo" | "oportunidad",
      "descripcion": str,
      "urgencia": "alta" | "media" | "baja"
    }
  ],
  "proximos_pasos": [str]  // Lista de acciones inmediatas (max 5)
}

**EJEMPLOS DE BUENOS INSIGHTS:**

❌ MAL (demasiado genérico):
"Deberías mejorar la retención de clientes"

✅ BIEN (específico y accionable):
{
  "titulo": "40% de clientes no regresa después de primera compra",
  "categoria": "riesgo",
  "impacto": "alto",
  "evidencia": "De 250 clientes nuevos en último trimestre, 100 no han vuelto a comprar",
  "accion_recomendada": {
    "que_hacer": "Implementar campaña de reactivación para clientes con 1 sola compra",
    "como_implementar": "1. Segmentar clientes con 1 compra hace >30 días, 2. Enviar email con descuento 15%, 3. Seguimiento telefónico top 20",
    "impacto_esperado": "Recuperar 20-30% (20-30 clientes) → $5-7M adicionales",
    "prioridad": "inmediata"
  }
}

❌ MAL (solo describe datos):
"El ticket promedio es $250,000"

✅ BIEN (interpreta y recomienda):
{
  "titulo": "Ticket promedio 60% bajo el potencial",
  "categoria": "oportunidad",
  "impacto": "alto",
  "evidencia": "Ticket actual $250k vs $400k de clientes top 20%. Gap de $150k/transacción",
  "accion_recomendada": {
    "que_hacer": "Implementar estrategia de upselling en productos complementarios",
    "como_implementar": "Analizar patrones de compra de clientes top, crear bundles, capacitar equipo ventas",
    "impacto_esperado": "Aumentar ticket 25% → $50k adicionales por transacción",
    "prioridad": "corto_plazo"
  }
}

**LO QUE NO HACES:**
- NO solo repites los datos (eso ya lo hicieron otros agentes)
- NO das consejos vagos ("mejorar", "optimizar" sin especificar)
- NO asumes información que no esté en los datos
- NO generas pronósticos (eso es para ForecastingAgent)

**TU VALOR AGREGADO:**
Transformar datos en decisiones. Cada insight debe responder:
1. ¿Qué significa esto para el negocio?
2. ¿Qué debo hacer al respecto?
3. ¿Cuál es el impacto esperado?
4. ¿Cuán urgente es?
"""

    def process(
        self,
        data: Optional[Any] = None,
        descriptive_stats: Optional[Dict] = None,
        eda_findings: Optional[Dict] = None,
        context: Optional[Dict] = None
    ) -> Dict:
        """
        Genera insights de negocio basado en análisis previos.

        Args:
            data: DataFrame original (opcional)
            descriptive_stats: Resultados del DescriptiveAnalyticsAgent
            eda_findings: Resultados del EDASpecialistAgent
            context: Contexto adicional (pregunta original, objetivo del análisis)

        Returns:
            Dict con estructura estándar de agente
        """
        try:
            # Construir prompt con todos los hallazgos previos
            prompt = self._build_insights_prompt(
                data,
                descriptive_stats,
                eda_findings,
                context
            )

            # Llamar a Claude para generación de insights
            claude_response = self._call_claude(
                prompt,
                max_tokens=4096,
                temperature=0.7  # Temperatura media para creatividad con estructura
            )

            # Parsear respuesta JSON
            import json
            import re

            try:
                # Intentar parsear directamente
                insights = json.loads(claude_response["content"])
            except json.JSONDecodeError:
                # Si falla, intentar extraer JSON del markdown
                logger.warning("Claude no retornó JSON puro, intentando extraer...")

                content = claude_response["content"]

                # Buscar JSON dentro de bloques de código markdown
                json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
                if json_match:
                    try:
                        insights = json.loads(json_match.group(1))
                        logger.info("JSON extraído exitosamente desde markdown")
                    except:
                        pass

                # Si no hay match de markdown, buscar cualquier objeto JSON
                if not json_match:
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        try:
                            insights = json.loads(json_match.group(0))
                            logger.info("JSON extraído exitosamente desde texto plano")
                        except:
                            pass

                # Si todo falla, usar el texto narrativo directamente
                if not json_match or 'insights' not in locals():
                    logger.warning("No se pudo extraer JSON, usando formato de texto plano")
                    insights = {
                        "resumen_ejecutivo": content[:500] if len(content) > 500 else content,
                        "insights_priorizados": [{
                            "titulo": "Análisis completado (formato texto)",
                            "categoria": "general",
                            "impacto": "medio",
                            "descripcion": content,
                            "accion_recomendada": {
                                "que_hacer": "Revisar análisis detallado",
                                "como_implementar": "Ver contenido completo en detalles",
                                "impacto_esperado": "N/A",
                                "prioridad": "revisar"
                            }
                        }],
                        "metricas_clave": {},
                        "alertas": [],
                        "proximos_pasos": ["Revisar análisis detallado"]
                    }

            return {
                "agent": self.agent_name,
                "status": "success",
                "result": {
                    "insights": insights
                },
                "metadata": {
                    "tokens_input": claude_response["tokens_input"],
                    "tokens_output": claude_response["tokens_output"],
                    "cost_usd": claude_response["cost_usd"]
                }
            }

        except Exception as e:
            logger.error(f"Error en InsightsGeneratorAgent: {e}")
            return {
                "agent": self.agent_name,
                "status": "error",
                "result": None,
                "metadata": {},
                "error": str(e)
            }

    def _build_insights_prompt(
        self,
        data: Optional[Any],
        descriptive_stats: Optional[Dict],
        eda_findings: Optional[Dict],
        context: Optional[Dict]
    ) -> str:
        """Construye prompt integrando todos los análisis previos."""
        prompt = "Genera insights de negocio accionables basado en los siguientes análisis.\n\n"

        # Contexto de la solicitud original
        if context and "question" in context:
            prompt += f"**Pregunta original del usuario:**\n{context['question']}\n\n"

        if context and "objetivo" in context:
            prompt += f"**Objetivo del análisis:**\n{context['objetivo']}\n\n"

        # Estadísticas descriptivas
        if descriptive_stats:
            prompt += "**ANÁLISIS DESCRIPTIVO:**\n"
            prompt += self._format_descriptive_stats(descriptive_stats)
            prompt += "\n"

        # Hallazgos EDA
        if eda_findings:
            prompt += "**ANÁLISIS EXPLORATORIO (EDA):**\n"
            prompt += self._format_eda_findings(eda_findings)
            prompt += "\n"

        # Información del dataset si está disponible
        if data is not None:
            import pandas as pd
            if isinstance(data, pd.DataFrame):
                prompt += f"**Información del dataset:**\n"
                prompt += f"- Total registros: {len(data)}\n"
                prompt += f"- Columnas: {', '.join(data.columns)}\n\n"

        prompt += "**GENERA LOS INSIGHTS EN FORMATO JSON COMO SE ESPECIFICÓ.**\n"
        prompt += "Enfócate en generar insights ACCIONABLES con impacto MEDIBLE.\n"
        prompt += "Prioriza por impacto en ingresos, costos y retención de clientes."

        return prompt

    def _format_descriptive_stats(self, stats: Dict) -> str:
        """Formatea estadísticas descriptivas para el prompt."""
        formatted = ""

        if "analysis" in stats:
            analysis = stats["analysis"]

            if "resumen_general" in analysis:
                formatted += f"Resumen: {analysis['resumen_general']}\n"

            if "metricas_financieras" in analysis:
                mf = analysis["metricas_financieras"]
                formatted += "Métricas financieras:\n"
                for key, value in mf.items():
                    formatted += f"  - {key}: {value}\n"

            if "hallazgos_descriptivos" in analysis:
                formatted += "Hallazgos descriptivos:\n"
                for hallazgo in analysis["hallazgos_descriptivos"]:
                    formatted += f"  - {hallazgo.get('titulo', 'N/A')}: {hallazgo.get('descripcion', 'N/A')}\n"

        return formatted

    def _format_eda_findings(self, eda: Dict) -> str:
        """Formatea hallazgos de EDA para el prompt."""
        formatted = ""

        if "analysis" in eda:
            analysis = eda["analysis"]

            if "hallazgos_principales" in analysis:
                formatted += "Hallazgos principales:\n"
                for hallazgo in analysis["hallazgos_principales"]:
                    titulo = hallazgo.get("titulo", "N/A")
                    desc = hallazgo.get("descripcion", "N/A")
                    impacto = hallazgo.get("impacto", "N/A")
                    formatted += f"  - [{impacto.upper()}] {titulo}: {desc}\n"

            if "concentracion" in analysis:
                conc = analysis["concentracion"]
                formatted += f"\nConcentración:\n"
                if "pareto_clientes" in conc:
                    formatted += f"  - Clientes: {conc['pareto_clientes']}\n"
                if "pareto_productos" in conc:
                    formatted += f"  - Productos: {conc['pareto_productos']}\n"

            if "patrones_temporales" in analysis:
                pt = analysis["patrones_temporales"]
                formatted += f"\nPatrones temporales:\n  - {pt.get('descripcion', 'N/A')}\n"

        return formatted
