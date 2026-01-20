#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Verificacion rapida del sistema de chat con IA."""

import sys

print("=" * 60)
print("VERIFICACION DEL SISTEMA")
print("=" * 60)

# 1. Node.js
print("\n[1/4] Node.js...")
import subprocess
result = subprocess.run(['node', '--version'], capture_output=True, text=True)
print(f"   OK: {result.stdout.strip()}")

# 2. Anthropic
print("\n[2/4] Paquete anthropic...")
import anthropic
print(f"   OK: Version {anthropic.__version__}")

# 3. Modulos de chat
print("\n[3/4] Modulos de chat...")
from chat.mcp_server_manager import MCPServerManager
from chat.mcp_client import MCPClient
from chat.chat_handler import initialize_claude_client
print("   OK: Todos los modulos importados")

# 4. PostgreSQL
print("\n[4/4] PostgreSQL...")
import os
from dotenv import load_dotenv
load_dotenv()

# Verificar que las variables existan
pg_host = os.getenv("POSTGRES_HOST")
pg_db = os.getenv("POSTGRES_DB")
api_key = os.getenv("ANTHROPIC_API_KEY", "")

if pg_host and pg_db:
    print(f"   OK: Configuracion encontrada ({pg_host}/{pg_db})")
else:
    print("   ERROR: Falta configuracion en .env")
    sys.exit(1)

# Contar registros
import psycopg2
try:
    conn = psycopg2.connect(
        host=os.getenv("POSTGRES_HOST"),
        port=int(os.getenv("POSTGRES_PORT", 5432)),
        database=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD")
    )
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM ventas;")
    ventas = cur.fetchone()[0]
    cur.close()
    conn.close()
    print(f"   OK: {ventas} facturas en la base de datos")
except Exception as e:
    print(f"   ERROR: {str(e)}")
    sys.exit(1)

print("\n" + "=" * 60)
print("RESULTADO: SISTEMA LISTO")
print("=" * 60)

# Instrucciones finales
print("\n>>> SIGUIENTE PASO:")
print("    streamlit run app.py")
print("\n>>> CONFIGURACION NECESARIA:")
if not api_key or api_key == "sk-ant-api03-tu_api_key_aqui":
    print("    [!] NECESITAS CONFIGURAR TU API KEY DE ANTHROPIC")
    print("        1. Ve a: https://console.anthropic.com/")
    print("        2. Crea/copia tu API key")
    print("        3. En la app Streamlit, sidebar > Claude API > pega tu key")
else:
    print("    [OK] API key encontrada en .env")

print("\n>>> EN LA APP:")
print("    1. Sidebar > Habilitar PostgreSQL > Probar Conexion")
print("    2. Sidebar > Habilitar Chat con IA > Probar API Key")
print("    3. Tab 2: 'Consultar con IA'")
print("    4. Espera 'Servidor MCP iniciado'")
print("    5. Haz tu primera pregunta!")
print("\n" + "=" * 60)
