#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Prepara el servidor MCP descargando paquetes npm."""

import os
import sys
import time
from dotenv import load_dotenv

# Cargar .env
load_dotenv()

print("=" * 70)
print("PREPARACION DEL SERVIDOR MCP")
print("=" * 70)

# Importar módulos
try:
    from chat.mcp_server_manager import MCPServerManager
except ImportError as e:
    print(f"\n[ERROR] No se pudo importar MCPServerManager: {e}")
    print("\nAsegurate de estar en el directorio correcto:")
    print("  cd C:\\Users\\Usuario\\Desktop\\Proyecto_Factura_Copia")
    sys.exit(1)

# Obtener credenciales
pg_host = os.getenv("POSTGRES_HOST", "localhost")
pg_port = int(os.getenv("POSTGRES_PORT", 5432))
pg_db = os.getenv("POSTGRES_DB", "dte_facturas_chile")
pg_user = os.getenv("POSTGRES_MCP_USER", "mcp_readonly")
pg_password = os.getenv("POSTGRES_MCP_PASSWORD", "mcp_readonly_2025")

print(f"\n[CONFIG] PostgreSQL: {pg_user}@{pg_host}:{pg_port}/{pg_db}")

# Crear servidor
print("\n[1/3] Creando MCPServerManager...")
server = MCPServerManager(
    pg_host=pg_host,
    pg_port=pg_port,
    pg_database=pg_db,
    pg_user=pg_user,
    pg_password=pg_password,
    startup_timeout=20.0
)
print("  OK: Manager creado")

# Iniciar servidor (esto descargara paquetes npm)
print("\n[2/3] Iniciando servidor MCP...")
print("  > Descargando @modelcontextprotocol/server-postgres si es necesario...")
print("  > Esto puede tardar 30-60 segundos la primera vez...")

start_time = time.time()
success = server.start()
elapsed = time.time() - start_time

if not success:
    print(f"\n  [ERROR] No se pudo iniciar el servidor (tardo {elapsed:.1f}s)")
    print("\n[POSIBLES CAUSAS]")
    print("  1. Node.js no esta instalado o no esta en PATH")
    print("  2. No hay conexion a internet (npm no puede descargar paquetes)")
    print("  3. PostgreSQL no esta accesible")
    sys.exit(1)

print(f"  OK: Servidor iniciado en {elapsed:.1f} segundos")
print(f"  OK: Proceso saludable: {server.is_healthy()}")

# Detener servidor
print("\n[3/3] Deteniendo servidor...")
server.stop()
time.sleep(1)
print("  OK: Servidor detenido")

print("\n" + "=" * 70)
print("COMPLETADO EXITOSAMENTE")
print("=" * 70)
print("\nEl paquete MCP esta ahora en cache de npm.")
print("La proxima vez que uses el chat en Streamlit,")
print("el servidor deberia iniciar en 5-15 segundos.")
print("\n[SIGUIENTE PASO]")
print("  1. Ve a la app de Streamlit en el navegador")
print("  2. Recarga la pagina (Ctrl+R o F5)")
print("  3. Ve al Tab 2: 'Consultar con IA'")
print("  4. Espera a que el servidor inicie")
print("  5. Haz tu primera pregunta!")
print("\n" + "=" * 70)
