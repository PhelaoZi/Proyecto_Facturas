"""Script de prueba para el sistema de chat con IA."""

import os
import sys
from dotenv import load_dotenv

# Configurar codificación UTF-8 para Windows
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Cargar variables de entorno
load_dotenv()

print("=" * 60)
print("TEST DEL SISTEMA DE CHAT CON IA")
print("=" * 60)

# Test 1: Verificar Node.js
print("\n[1/6] Verificando Node.js...")
import subprocess
try:
    result = subprocess.run(['node', '--version'], capture_output=True, text=True)
    if result.returncode == 0:
        print(f"[OK] Node.js instalado: {result.stdout.strip()}")
    else:
        print("[ERROR] Node.js no encontrado")
        sys.exit(1)
except FileNotFoundError:
    print("[ERROR] Node.js no esta instalado. Descarga de: https://nodejs.org/")
    sys.exit(1)

# Test 2: Verificar paquete anthropic
print("\n[2/6] Verificando paquete anthropic...")
try:
    import anthropic
    print(f"[OK] Paquete anthropic instalado (version {anthropic.__version__})")
except ImportError:
    print("[ERROR] Paquete anthropic no instalado. Ejecuta: pip install anthropic>=0.40.0")
    sys.exit(1)

# Test 3: Verificar configuración PostgreSQL
print("\n[3/6] Verificando configuracion PostgreSQL...")
pg_host = os.getenv("POSTGRES_HOST")
pg_port = os.getenv("POSTGRES_PORT")
pg_db = os.getenv("POSTGRES_DB")
pg_user = os.getenv("POSTGRES_MCP_USER")
pg_password = os.getenv("POSTGRES_MCP_PASSWORD")

if all([pg_host, pg_port, pg_db, pg_user, pg_password]):
    print(f"[OK] Configuracion PostgreSQL encontrada:")
    print(f"   - Host: {pg_host}")
    print(f"   - Puerto: {pg_port}")
    print(f"   - Base de datos: {pg_db}")
    print(f"   - Usuario MCP: {pg_user}")
else:
    print("[ERROR] Falta configuracion PostgreSQL en .env")
    sys.exit(1)

# Test 4: Verificar conexión PostgreSQL
print("\n[4/5] Probando conexión PostgreSQL...")
try:
    from database.db_manager import PostgreSQLManager

    db_config = {
        'host': pg_host,
        'port': int(pg_port),
        'database': pg_db,
        'user': pg_user,
        'password': pg_password
    }

    db_manager = PostgreSQLManager(db_config)
    conn = db_manager.get_connection()
    cur = conn.cursor()

    # Contar registros
    cur.execute("SELECT COUNT(*) FROM ventas;")
    ventas_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM clientes;")
    clientes_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM productos;")
    productos_count = cur.fetchone()[0]

    cur.close()
    db_manager.close()

    print(f"[OK] Conexión PostgreSQL exitosa:")
    print(f"   - Facturas: {ventas_count}")
    print(f"   - Clientes: {clientes_count}")
    print(f"   - Productos: {productos_count}")

    if ventas_count == 0:
        print("\n[AVISO]  ADVERTENCIA: No hay facturas en la base de datos.")
        print("   Procesa al menos un XML en la app antes de usar el chat.")

except Exception as e:
    print(f"[ERROR] Error de conexión PostgreSQL: {str(e)}")
    sys.exit(1)

# Test 5: Verificar módulo de chat
print("\n[5/5] Verificando módulo de chat...")
try:
    from chat.mcp_server_manager import MCPServerManager
    from chat.mcp_client import MCPClient
    from chat.chat_handler import initialize_claude_client, build_system_prompt

    print("[OK] Módulos de chat importados correctamente:")
    print("   - MCPServerManager")
    print("   - MCPClient")
    print("   - chat_handler (initialize_claude_client, build_system_prompt)")
except ImportError as e:
    print(f"[ERROR] Error al importar módulos de chat: {str(e)}")
    sys.exit(1)

# Test 6: Verificar API key (opcional)
print("\n[6/6] Verificando API key de Anthropic...")
api_key = os.getenv("ANTHROPIC_API_KEY")

if api_key and api_key != "sk-ant-api03-tu_api_key_aqui":
    print(f"[OK] API key encontrada: {api_key[:20]}...{api_key[-10:]}")

    # Intentar validar API key
    print("   Probando API key...")
    try:
        client = anthropic.Anthropic(api_key=api_key)
        # Hacer una llamada mínima para verificar
        response = client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=10,
            messages=[{"role": "user", "content": "Hola"}]
        )
        print("[OK] API key válida y funcional")
    except anthropic.AuthenticationError:
        print("[ERROR] API key inválida")
    except Exception as e:
        print(f"[AVISO]  No se pudo verificar API key: {str(e)}")
else:
    print("[AVISO]  API key no configurada en .env")
    print("   Deberás ingresarla manualmente en la app de Streamlit")

# Resumen final
print("\n" + "=" * 60)
print("RESUMEN DEL TEST")
print("=" * 60)
print("\n[OK] Todos los componentes están listos para usar el chat con IA")
print("\nPara iniciar la aplicación, ejecuta:")
print("   streamlit run app.py")
print("\nLuego:")
print("1. En el sidebar, activa 'Habilitar PostgreSQL'")
print("2. Activa 'Habilitar Chat con IA'")
print("3. Ingresa tu API key de Anthropic (si no está en .env)")
print("4. Ve al tab '🤖 Consultar con IA'")
print("5. ¡Haz tu primera pregunta!")
print("\nEjemplos de preguntas:")
print("  - ¿Cuántas facturas hay en total?")
print("  - ¿Cuál es el cliente con mayor facturación?")
print("  - Muéstrame todos los productos vendidos")
print("=" * 60)
