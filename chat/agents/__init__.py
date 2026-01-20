"""
Módulo de agentes especializados para análisis multi-agente.

Este módulo contiene agentes especializados que trabajan en conjunto
para proporcionar análisis financiero profundo de facturas DTE.

Agentes disponibles:
- BaseAgent: Clase base para todos los agentes
- SQLSpecialistAgent: Experto en generar queries SQL optimizadas
- DescriptiveAnalyticsAgent: Especialista en análisis descriptivo y estadísticas
- EDASpecialistAgent: Experto en análisis exploratorio profundo
- InsightsGeneratorAgent: Analista estratégico que traduce datos a decisiones
- AgentCoordinator: Orquestador principal que gestiona el flujo entre agentes

IMPORTANTE: Para evitar importaciones circulares, importa directamente desde los módulos:
    from chat.agents.coordinator import AgentCoordinator
    from chat.agents.sql_specialist import SQLSpecialistAgent
    etc.
"""

# No hacer importaciones automáticas para evitar ciclos
# Los usuarios deben importar directamente desde los módulos

__all__ = [
    'BaseAgent',
    'SQLSpecialistAgent',
    'DescriptiveAnalyticsAgent',
    'EDASpecialistAgent',
    'InsightsGeneratorAgent',
    'AgentCoordinator',
]
