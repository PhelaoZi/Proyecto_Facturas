#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test rapido del inicio del servidor MCP."""

import sys
import os
from dotenv import load_dotenv

# Cargar .env
load_dotenv()

print("=" * 60)
print("TEST DE INICIO DEL SERVIDOR MCP")
print("=" * 60)

# Importar el manager
from chat.mcp_server_manager import MCPServerManager

# Obtener credenciales de .env
pg_host = os.getenv("POSTGRES_HOST", "localhost")
pg_port = int(os.getenv("POSTGRES_PORT", 5432))
pg_db = os.getenv("POSTGRES_DB", "dte_facturas_chile")
pg_user = os.getenv("POSTGRES_MCP_USER", "mcp_readonly")
pg_password = os.getenv("POSTGRES_MCP_PASSWORD", "mcp_readonly_2025")

print(f"\nUsando credenciales:")
print(f"  Host: {pg_host}")
print(f"  Puerto: {pg_port}")
print(f"  Base de datos: {pg_db}")
print(f"  Usuario: {pg_user}")

print("\n[1/3] Creando MCPServerManager...")
server = MCPServerManager(
    pg_host=pg_host,
    pg_port=pg_port,
    pg_database=pg_db,
    pg_user=pg_user,
    pg_password=pg_password,
    startup_timeout=15.0  # 15 segundos de timeout
)
print("  OK: Manager creado")

print("\n[2/3] Iniciando servidor MCP (esto puede tardar 10-15 segundos)...")
print("  Descargando @modelcontextprotocol/server-postgres si es necesario...")

success = server.start()

if success:
    print("\n  [EXITO] Servidor MCP iniciado correctamente!")
    print(f"  Proceso saludable: {server.is_healthy()}")

    print("\n[3/3] Deteniendo servidor...")
    server.stop()
    print("  OK: Servidor detenido")

    print("\n" + "=" * 60)
    print("RESULTADO: EL SERVIDOR MCP FUNCIONA CORRECTAMENTE")
    print("=" * 60)
    print("\nAhora puedes usar el chat en Streamlit sin problemas.")
    print("Ve a: Tab 2 > Consultar con IA")
else:
    print("\n  [ERROR] No se pudo iniciar el servidor MCP")
    print("\n" + "=" * 60)
    print("PROBLEMA DETECTADO")
    print("=" * 60)
    print("\nPosibles causas:")
    print("1. Node.js no esta en PATH")
    print("2. npx no puede descargar el paquete (verifica internet)")
    print("3. PostgreSQL no acepta la conexion")
    print("\nRevisa los logs arriba para mas detalles.")
    sys.exit(1)
