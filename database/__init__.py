"""
Módulo database - Gestión de persistencia PostgreSQL
=====================================================

Este módulo contiene todas las funcionalidades relacionadas con la
persistencia de datos en PostgreSQL para el Sistema de Facturas DTE Chile.

Componentes principales:
- db_manager.py: Clase PostgreSQLManager para gestión de conexiones y operaciones
- init_db.sql: Schema completo de base de datos (tablas, índices, vistas)
- test_connection.py: Tests de conectividad
- test_deduplication.py: Tests de lógica de deduplicación

Uso típico:
    from database.db_manager import PostgreSQLManager

    db = PostgreSQLManager(host='localhost', port=5432, ...)
    if db.connect():
        resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)
        print(resultado)
        db.disconnect()
"""

__version__ = "1.0.0"
__author__ = "Sistema de Facturas DTE Chile"

# Importaciones públicas del módulo
from .db_manager import PostgreSQLManager, create_db_manager_from_config

__all__ = [
    'PostgreSQLManager',
    'create_db_manager_from_config'
]
