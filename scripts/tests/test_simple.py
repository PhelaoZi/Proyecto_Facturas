"""Script de prueba simple del sistema de chat."""

import os
import sys
import io

# Configurar encoding UTF-8 para Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 60)
print("PRUEBA RAPIDA DEL SISTEMA")
print("=" * 60)

# Test 1: Node.js
print("\n[1/5] Node.js...")
import subprocess
result = subprocess.run(['node', '--version'], capture_output=True, text=True)
print(f"   {result.stdout.strip()}")

# Test 2: Paquete anthropic
print("\n[2/5] Paquete anthropic...")
try:
    import anthropic
    print(f"   Version: {anthropic.__version__}")
except ImportError:
    print("   [ERROR] No instalado")
    sys.exit(1)

# Test 3: Configuracion .env
print("\n[3/5] Archivo .env...")
from dotenv import load_dotenv
load_dotenv()

pg_host = os.getenv("POSTGRES_HOST")
pg_db = os.getenv("POSTGRES_DB")
api_key = os.getenv("ANTHROPIC_API_KEY", "")

print(f"   PostgreSQL: {pg_host}/{pg_db}")
print(f"   API Key: {'Configurada' if api_key and api_key != 'sk-ant-api03-tu_api_key_aqui' else 'No configurada'}")

# Test 4: PostgreSQL
print("\n[4/5] Base de datos PostgreSQL...")
try:
    from database.db_manager import PostgreSQLManager

    db_config = {
        'host': os.getenv("POSTGRES_HOST"),
        'port': int(os.getenv("POSTGRES_PORT", 5432)),
        'database': os.getenv("POSTGRES_DB"),
        'user': os.getenv("POSTGRES_MCP_USER"),
        'password': os.getenv("POSTGRES_MCP_PASSWORD")
    }

    db = PostgreSQLManager(db_config)
    conn = db.get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM ventas;")
    ventas = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM clientes;")
    clientes = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM productos;")
    productos = cur.fetchone()[0]

    print(f"   Facturas: {ventas} | Clientes: {clientes} | Productos: {productos}")

    cur.close()
    db.close()

except Exception as e:
    print(f"   [ERROR] {str(e)}")
    sys.exit(1)

# Test 5: Modulos de chat
print("\n[5/5] Modulos de chat...")
try:
    from chat.mcp_server_manager import MCPServerManager
    from chat.mcp_client import MCPClient
    from chat.chat_handler import initialize_claude_client
    print("   Todos los modulos importados correctamente")
except Exception as e:
    print(f"   [ERROR] {str(e)}")
    sys.exit(1)

print("\n" + "=" * 60)
print("RESULTADO: Sistema listo para usar")
print("=" * 60)
print("\nPara iniciar la aplicacion:")
print("   streamlit run app.py")
print("\nConfiguracion necesaria en la app:")
print("   1. Sidebar > Habilitar PostgreSQL")
print("   2. Sidebar > Habilitar Chat con IA")
print("   3. Sidebar > Ingresar API Key de Anthropic")
print("   4. Ir al tab: Consultar con IA")
print("\nEjemplos de preguntas:")
print("   - Cuantas facturas hay en total?")
print("   - Cual es el cliente con mayor facturacion?")
print("   - Muestrame todos los productos")
print("=" * 60)
