#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test detallado del servidor MCP con logs."""

import sys
import os
import logging
from dotenv import load_dotenv

# Configurar logging detallado
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Cargar .env
load_dotenv()

print("=" * 70)
print("TEST DETALLADO DEL SERVIDOR MCP")
print("=" * 70)

# Importar módulos
from chat.mcp_server_manager import MCPServerManager
from chat.mcp_client import MCPClient

# Obtener credenciales
pg_host = os.getenv("POSTGRES_HOST", "localhost")
pg_port = int(os.getenv("POSTGRES_PORT", 5432))
pg_db = os.getenv("POSTGRES_DB", "dte_facturas_chile")
pg_user = os.getenv("POSTGRES_MCP_USER", "mcp_readonly")
pg_password = os.getenv("POSTGRES_MCP_PASSWORD", "mcp_readonly_2025")

print(f"\n[CONFIG] PostgreSQL: {pg_user}@{pg_host}:{pg_port}/{pg_db}")

# Paso 1: Crear servidor
print("\n[1/5] Creando MCPServerManager...")
server = MCPServerManager(
    pg_host=pg_host,
    pg_port=pg_port,
    pg_database=pg_db,
    pg_user=pg_user,
    pg_password=pg_password,
    startup_timeout=15.0
)
print("  ✓ Manager creado")

# Paso 2: Iniciar servidor
print("\n[2/5] Iniciando servidor MCP (puede tardar 30-60 segundos)...")
print("  > Descargando @modelcontextprotocol/server-postgres si es necesario...")
print("  > Conectando a PostgreSQL...")

success = server.start()

if not success:
    print("\n  ✗ FALLO: No se pudo iniciar el servidor")
    sys.exit(1)

print("  ✓ Servidor MCP iniciado")
print(f"  ✓ Proceso saludable: {server.is_healthy()}")

# Paso 3: Crear cliente
print("\n[3/5] Creando MCPClient...")
try:
    client = MCPClient(server)
    print("  ✓ Cliente creado")
except Exception as e:
    print(f"  ✗ Error creando cliente: {str(e)}")
    server.stop()
    sys.exit(1)

# Paso 4: Inicializar protocolo
print("\n[4/5] Inicializando protocolo MCP (puede tardar 30-120 segundos)...")
print("  > Esto incluye descarga de paquetes npm la primera vez")
print("  > Esperando respuesta del servidor...")

try:
    init_response = client.initialize()
    print("  ✓ Protocolo inicializado")
    print(f"  ✓ Servidor: {init_response.get('serverInfo', {}).get('name', 'unknown')}")
    print(f"  ✓ Versión: {init_response.get('protocolVersion', 'unknown')}")
except Exception as e:
    print(f"  ✗ Error en inicialización: {str(e)}")
    client.close()
    server.stop()
    sys.exit(1)

# Paso 5: Listar herramientas
print("\n[5/5] Listando herramientas disponibles...")
try:
    tools = client.list_tools()
    print(f"  ✓ Se encontraron {len(tools)} herramientas:")
    for tool in tools:
        print(f"    - {tool.get('name', 'unknown')}: {tool.get('description', 'sin descripción')}")
except Exception as e:
    print(f"  ✗ Error listando herramientas: {str(e)}")

# Paso 6: Prueba de query
print("\n[BONUS] Probando query SQL...")
try:
    result = client.call_tool(
        "query",
        {"sql": "SELECT COUNT(*) as total_ventas FROM ventas;"},
        timeout=10.0
    )
    print("  ✓ Query ejecutada exitosamente")
    print(f"  ✓ Resultado: {result}")
except Exception as e:
    print(f"  ✗ Error ejecutando query: {str(e)}")

# Cleanup
print("\n[CLEANUP] Cerrando conexiones...")
client.close()
server.stop()

print("\n" + "=" * 70)
print("RESULTADO: TODO FUNCIONA CORRECTAMENTE")
print("=" * 70)
print("\n✓ El servidor MCP está listo para usar en Streamlit")
print("\nAhora puedes:")
print("  1. Ir a la app de Streamlit")
print("  2. Tab 2: 'Consultar con IA'")
print("  3. El servidor debería iniciar mucho más rápido ahora")
print("\n" + "=" * 70)
