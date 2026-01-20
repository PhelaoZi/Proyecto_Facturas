"""
Gestor de memoria compartida para el sistema multi-agente.

Mantiene contexto conversacional, cachea resultados de consultas SQL,
y almacena resultados de análisis para reutilización entre agentes.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging
import hashlib
import pandas as pd

logger = logging.getLogger(__name__)


class MemoryManager:
    """
    Gestiona memoria compartida y cache para agentes.

    Funcionalidades:
    - Historial conversacional (últimos N turnos)
    - Cache de resultados SQL (evita re-consultas)
    - Almacenamiento de análisis previos
    - Contexto compartido entre agentes
    - Limpieza automática de memoria antigua
    """

    def __init__(
        self,
        max_conversation_history: int = 10,
        sql_cache_ttl_seconds: int = 300,  # 5 minutos
        max_analysis_cache: int = 20
    ):
        """
        Inicializa el gestor de memoria.

        Args:
            max_conversation_history: Número máximo de turnos conversacionales a mantener
            sql_cache_ttl_seconds: Tiempo de vida del cache SQL en segundos
            max_analysis_cache: Número máximo de análisis a cachear
        """
        self.max_conversation_history = max_conversation_history
        self.sql_cache_ttl = timedelta(seconds=sql_cache_ttl_seconds)
        self.max_analysis_cache = max_analysis_cache

        # Almacenamiento
        self.conversation_history: List[Dict] = []
        self.sql_cache: Dict[str, Dict] = {}  # {sql_hash: {data, timestamp}}
        self.analysis_cache: Dict[str, Dict] = {}  # {analysis_id: {result, timestamp, agent}}
        self.shared_context: Dict[str, Any] = {}  # Contexto global compartido

        logger.info("MemoryManager inicializado")

    def add_conversation_turn(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict] = None
    ) -> None:
        """
        Agrega un turno a la conversación.

        Args:
            role: "user" o "assistant"
            content: Contenido del mensaje
            metadata: Metadatos adicionales (tokens, costo, agente, etc.)
        """
        turn = {
            "role": role,
            "content": content,
            "timestamp": datetime.now(),
            "metadata": metadata or {}
        }

        self.conversation_history.append(turn)

        # Limitar tamaño del historial
        if len(self.conversation_history) > self.max_conversation_history:
            self.conversation_history.pop(0)

        logger.debug(f"Turno conversacional agregado: {role}")

    def get_conversation_history(
        self,
        last_n: Optional[int] = None,
        role_filter: Optional[str] = None
    ) -> List[Dict]:
        """
        Obtiene historial conversacional.

        Args:
            last_n: Número de últimos turnos a retornar (None = todos)
            role_filter: Filtrar por rol ("user" o "assistant")

        Returns:
            Lista de turnos conversacionales
        """
        history = self.conversation_history

        if role_filter:
            history = [turn for turn in history if turn["role"] == role_filter]

        if last_n:
            history = history[-last_n:]

        return history

    def cache_sql_result(
        self,
        sql: str,
        data: pd.DataFrame,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Cachea resultado de consulta SQL.

        Args:
            sql: Query SQL ejecutado
            data: DataFrame resultado
            metadata: Metadatos adicionales (tiempo ejecución, filas, etc.)

        Returns:
            str: Hash del SQL cacheado
        """
        sql_hash = self._hash_sql(sql)

        self.sql_cache[sql_hash] = {
            "sql": sql,
            "data": data.copy(),  # Copiar para evitar modificaciones externas
            "timestamp": datetime.now(),
            "metadata": metadata or {}
        }

        logger.debug(f"SQL cacheado: {sql_hash}")
        return sql_hash

    def get_cached_sql_result(self, sql: str) -> Optional[pd.DataFrame]:
        """
        Obtiene resultado SQL cacheado si existe y es válido.

        Args:
            sql: Query SQL a buscar

        Returns:
            DataFrame si está en cache y es válido, None si no
        """
        sql_hash = self._hash_sql(sql)

        if sql_hash not in self.sql_cache:
            return None

        cached = self.sql_cache[sql_hash]

        # Verificar si el cache expiró
        if datetime.now() - cached["timestamp"] > self.sql_cache_ttl:
            logger.debug(f"Cache SQL expirado: {sql_hash}")
            del self.sql_cache[sql_hash]
            return None

        logger.debug(f"Cache SQL hit: {sql_hash}")
        return cached["data"].copy()

    def store_analysis(
        self,
        analysis_id: str,
        agent_name: str,
        result: Dict,
        metadata: Optional[Dict] = None
    ) -> None:
        """
        Almacena resultado de análisis de un agente.

        Args:
            analysis_id: Identificador único del análisis (ej: "descriptive_2025-01-18")
            agent_name: Nombre del agente que generó el análisis
            result: Resultado del análisis
            metadata: Metadatos adicionales
        """
        self.analysis_cache[analysis_id] = {
            "agent": agent_name,
            "result": result,
            "timestamp": datetime.now(),
            "metadata": metadata or {}
        }

        # Limitar tamaño del cache
        if len(self.analysis_cache) > self.max_analysis_cache:
            # Eliminar el análisis más antiguo
            oldest_id = min(self.analysis_cache.keys(), key=lambda k: self.analysis_cache[k]["timestamp"])
            del self.analysis_cache[oldest_id]
            logger.debug(f"Análisis eliminado por límite de cache: {oldest_id}")

        logger.debug(f"Análisis almacenado: {analysis_id} by {agent_name}")

    def get_analysis(self, analysis_id: str) -> Optional[Dict]:
        """
        Obtiene análisis almacenado por ID.

        Args:
            analysis_id: ID del análisis

        Returns:
            Dict con el análisis completo o None si no existe
        """
        return self.analysis_cache.get(analysis_id)

    def get_latest_analysis_by_agent(self, agent_name: str) -> Optional[Dict]:
        """
        Obtiene el análisis más reciente de un agente específico.

        Args:
            agent_name: Nombre del agente

        Returns:
            Dict con el análisis más reciente o None
        """
        agent_analyses = [
            (aid, analysis) for aid, analysis in self.analysis_cache.items()
            if analysis["agent"] == agent_name
        ]

        if not agent_analyses:
            return None

        # Ordenar por timestamp y retornar el más reciente
        latest = max(agent_analyses, key=lambda x: x[1]["timestamp"])
        return latest[1]

    def set_shared_context(self, key: str, value: Any) -> None:
        """
        Establece valor en contexto compartido global.

        Args:
            key: Clave del contexto
            value: Valor a almacenar
        """
        self.shared_context[key] = value
        logger.debug(f"Contexto compartido actualizado: {key}")

    def get_shared_context(self, key: str, default: Any = None) -> Any:
        """
        Obtiene valor del contexto compartido.

        Args:
            key: Clave del contexto
            default: Valor por defecto si la clave no existe

        Returns:
            Valor almacenado o default
        """
        return self.shared_context.get(key, default)

    def clear_all(self) -> None:
        """Limpia toda la memoria (conversación, cache, análisis)."""
        self.conversation_history.clear()
        self.sql_cache.clear()
        self.analysis_cache.clear()
        self.shared_context.clear()
        logger.info("Memoria completamente limpiada")

    def clear_expired_caches(self) -> int:
        """
        Limpia caches expirados (SQL principalmente).

        Returns:
            int: Número de entradas eliminadas
        """
        removed_count = 0
        current_time = datetime.now()

        # Limpiar SQL cache expirado
        expired_sql = [
            sql_hash for sql_hash, cached in self.sql_cache.items()
            if current_time - cached["timestamp"] > self.sql_cache_ttl
        ]

        for sql_hash in expired_sql:
            del self.sql_cache[sql_hash]
            removed_count += 1

        if removed_count > 0:
            logger.info(f"Caches expirados eliminados: {removed_count}")

        return removed_count

    def get_memory_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas del estado de la memoria.

        Returns:
            Dict con estadísticas de uso de memoria
        """
        return {
            "conversation_turns": len(self.conversation_history),
            "sql_cached_queries": len(self.sql_cache),
            "stored_analyses": len(self.analysis_cache),
            "shared_context_keys": len(self.shared_context),
            "oldest_sql_cache": (
                min((c["timestamp"] for c in self.sql_cache.values()))
                if self.sql_cache else None
            ),
            "newest_sql_cache": (
                max((c["timestamp"] for c in self.sql_cache.values()))
                if self.sql_cache else None
            )
        }

    def _hash_sql(self, sql: str) -> str:
        """
        Genera hash único para un SQL query.

        Args:
            sql: Query SQL

        Returns:
            str: Hash SHA256 del SQL normalizado
        """
        # Normalizar SQL (lowercase, sin espacios extra)
        normalized_sql = " ".join(sql.lower().split())

        # Generar hash
        return hashlib.sha256(normalized_sql.encode()).hexdigest()[:16]

    def __repr__(self) -> str:
        stats = self.get_memory_stats()
        return (
            f"<MemoryManager "
            f"conversations={stats['conversation_turns']} "
            f"sql_cache={stats['sql_cached_queries']} "
            f"analyses={stats['stored_analyses']}>"
        )
