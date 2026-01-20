"""
Módulo de orquestación para el sistema multi-agente.

Este módulo contiene componentes que gestionan el flujo de trabajo,
memoria compartida, y agregación de respuestas entre agentes.

Componentes:
- WorkflowEngine: Motor de workflows predefinidos
- MemoryManager: Gestión de contexto compartido entre agentes
- ResponseAggregator: Combina y estructura respuestas de múltiples agentes

IMPORTANTE: Importa directamente desde los módulos:
    from chat.orchestration.workflow_engine import WorkflowEngine
    etc.
"""

# No hacer importaciones automáticas para evitar ciclos

__all__ = [
    'WorkflowEngine',
    'MemoryManager',
    'ResponseAggregator',
]
