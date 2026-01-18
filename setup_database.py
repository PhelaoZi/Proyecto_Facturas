#!/usr/bin/env python3
"""
Setup Database Script - Sistema de Facturas DTE Chile
======================================================
Script interactivo para crear e inicializar la base de datos PostgreSQL.

Funciones:
- Crear base de datos dte_facturas_chile
- Ejecutar schema completo (init_db.sql)
- Verificar tablas, índices y vistas
- Crear usuario read-only para MCP
- Generar archivo .env con credenciales

Uso:
    python setup_database.py

Requisitos:
- PostgreSQL instalado y corriendo
- Usuario con permisos de superusuario (postgres)
- pip install psycopg2-binary
"""

import os
import sys
import getpass
import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT


def print_header(title):
    """Imprime un encabezado decorado."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_step(step_num, description):
    """Imprime el número y descripción del paso actual."""
    print(f"\n[Paso {step_num}] {description}")


def print_success(message):
    """Imprime mensaje de éxito."""
    print(f"✓ {message}")


def print_error(message):
    """Imprime mensaje de error."""
    print(f"✗ ERROR: {message}")


def print_warning(message):
    """Imprime mensaje de advertencia."""
    print(f"⚠ ADVERTENCIA: {message}")


def get_admin_credentials():
    """Solicita credenciales de administrador PostgreSQL."""
    print_header("Credenciales de Administrador PostgreSQL")
    print("\nIngrese las credenciales del usuario administrador (usualmente 'postgres'):")

    host = input("  Host [localhost]: ").strip() or "localhost"
    port = input("  Puerto [5432]: ").strip() or "5432"
    admin_user = input("  Usuario admin [postgres]: ").strip() or "postgres"
    admin_password = getpass.getpass("  Contraseña: ")

    return {
        'host': host,
        'port': port,
        'user': admin_user,
        'password': admin_password
    }


def test_connection(creds):
    """Prueba la conexión a PostgreSQL con las credenciales proporcionadas."""
    print_step(1, "Probando conexión a PostgreSQL...")

    try:
        conn = psycopg2.connect(
            host=creds['host'],
            port=creds['port'],
            user=creds['user'],
            password=creds['password'],
            database='postgres'  # Conectar a la base de datos por defecto
        )
        conn.close()
        print_success("Conexión exitosa a PostgreSQL")
        return True
    except psycopg2.OperationalError as e:
        print_error(f"No se pudo conectar a PostgreSQL: {e}")
        return False


def database_exists(creds, db_name):
    """Verifica si la base de datos ya existe."""
    try:
        conn = psycopg2.connect(
            host=creds['host'],
            port=creds['port'],
            user=creds['user'],
            password=creds['password'],
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()

        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        exists = cur.fetchone() is not None

        cur.close()
        conn.close()

        return exists
    except Exception as e:
        print_error(f"Error al verificar existencia de base de datos: {e}")
        return False


def create_database(creds, db_name):
    """Crea la base de datos si no existe."""
    print_step(2, f"Creando base de datos '{db_name}'...")

    if database_exists(creds, db_name):
        print_warning(f"La base de datos '{db_name}' ya existe")
        overwrite = input("  ¿Desea eliminarla y recrearla? (s/N): ").strip().lower()

        if overwrite == 's':
            try:
                conn = psycopg2.connect(
                    host=creds['host'],
                    port=creds['port'],
                    user=creds['user'],
                    password=creds['password'],
                    database='postgres'
                )
                conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
                cur = conn.cursor()

                # Terminar conexiones activas
                cur.execute(f"""
                    SELECT pg_terminate_backend(pg_stat_activity.pid)
                    FROM pg_stat_activity
                    WHERE pg_stat_activity.datname = '{db_name}'
                    AND pid <> pg_backend_pid();
                """)

                # Eliminar base de datos
                cur.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(
                    sql.Identifier(db_name)
                ))

                cur.close()
                conn.close()
                print_success(f"Base de datos '{db_name}' eliminada")
            except Exception as e:
                print_error(f"Error al eliminar base de datos: {e}")
                return False
        else:
            print("  Continuando con la base de datos existente...")
            return True

    # Crear nueva base de datos
    try:
        conn = psycopg2.connect(
            host=creds['host'],
            port=creds['port'],
            user=creds['user'],
            password=creds['password'],
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()

        cur.execute(sql.SQL("CREATE DATABASE {}").format(
            sql.Identifier(db_name)
        ))

        cur.close()
        conn.close()

        print_success(f"Base de datos '{db_name}' creada exitosamente")
        return True
    except Exception as e:
        print_error(f"Error al crear base de datos: {e}")
        return False


def execute_sql_file(creds, db_name, sql_file_path):
    """Ejecuta un archivo SQL completo."""
    print_step(3, f"Ejecutando schema desde '{sql_file_path}'...")

    if not os.path.exists(sql_file_path):
        print_error(f"Archivo SQL no encontrado: {sql_file_path}")
        return False

    try:
        # Leer archivo SQL
        with open(sql_file_path, 'r', encoding='utf-8') as f:
            sql_script = f.read()

        # Conectar a la base de datos objetivo
        conn = psycopg2.connect(
            host=creds['host'],
            port=creds['port'],
            user=creds['user'],
            password=creds['password'],
            database=db_name
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()

        # Ejecutar script
        cur.execute(sql_script)

        cur.close()
        conn.close()

        print_success("Schema ejecutado exitosamente")
        return True
    except Exception as e:
        print_error(f"Error al ejecutar SQL: {e}")
        return False


def verify_schema(creds, db_name):
    """Verifica que el schema se haya creado correctamente."""
    print_step(4, "Verificando schema creado...")

    try:
        conn = psycopg2.connect(
            host=creds['host'],
            port=creds['port'],
            user=creds['user'],
            password=creds['password'],
            database=db_name
        )
        cur = conn.cursor()

        # Verificar tablas
        cur.execute("""
            SELECT tablename FROM pg_tables
            WHERE schemaname = 'public'
            ORDER BY tablename;
        """)
        tables = cur.fetchall()
        print(f"\n  Tablas creadas ({len(tables)}):")
        for table in tables:
            print(f"    - {table[0]}")

        # Verificar vistas
        cur.execute("""
            SELECT viewname FROM pg_views
            WHERE schemaname = 'public'
            ORDER BY viewname;
        """)
        views = cur.fetchall()
        print(f"\n  Vistas creadas ({len(views)}):")
        for view in views:
            print(f"    - {view[0]}")

        # Verificar usuario read-only
        cur.execute("SELECT 1 FROM pg_user WHERE usename = 'mcp_readonly'")
        readonly_user_exists = cur.fetchone() is not None
        if readonly_user_exists:
            print(f"\n  Usuario read-only: mcp_readonly ✓")
        else:
            print_warning("Usuario mcp_readonly no encontrado")

        cur.close()
        conn.close()

        print_success("Verificación completada")
        return True
    except Exception as e:
        print_error(f"Error al verificar schema: {e}")
        return False


def generate_env_file(creds, db_name):
    """Genera archivo .env con credenciales."""
    print_step(5, "Generando archivo .env...")

    save_env = input("\n  ¿Desea guardar las credenciales en .env? (s/N): ").strip().lower()

    if save_env != 's':
        print("  Archivo .env no generado")
        return

    env_content = f"""# Configuración PostgreSQL para Sistema de Facturas DTE Chile
# Generado por setup_database.py

# Credenciales de administrador (para app.py)
POSTGRES_HOST={creds['host']}
POSTGRES_PORT={creds['port']}
POSTGRES_DB={db_name}
POSTGRES_USER={creds['user']}
POSTGRES_PASSWORD={creds['password']}

# Usuario read-only para MCP (Model Context Protocol)
POSTGRES_MCP_USER=mcp_readonly
POSTGRES_MCP_PASSWORD=mcp_readonly_2025

# Connection string completo para MCP
# Usar en claude_desktop_config.json:
# postgresql://mcp_readonly:mcp_readonly_2025@{creds['host']}:{creds['port']}/{db_name}
"""

    env_file_path = os.path.join(os.path.dirname(__file__), '.env')

    try:
        with open(env_file_path, 'w', encoding='utf-8') as f:
            f.write(env_content)

        print_success(f"Archivo .env creado en: {env_file_path}")
        print_warning("IMPORTANTE: No subir .env a control de versiones (agregar a .gitignore)")
    except Exception as e:
        print_error(f"Error al crear archivo .env: {e}")


def print_next_steps(creds, db_name):
    """Imprime los siguientes pasos para el usuario."""
    print_header("Configuración Completada")

    print("""
✓ Base de datos PostgreSQL configurada exitosamente

Próximos pasos:

1. Instalar dependencias Python:
   pip install -r requirements.txt

2. Ejecutar la aplicación Streamlit:
   streamlit run app.py

3. Configurar PostgreSQL en la aplicación:
   - Abrir sidebar en Streamlit
   - Habilitar checkbox "Habilitar PostgreSQL"
   - Ingresar credenciales (ya guardadas en .env si eligió esa opción)
   - Probar conexión

4. Configurar MCP para consultas SQL en lenguaje natural:
   - Editar: %APPDATA%\\Claude\\claude_desktop_config.json
   - Agregar configuración de servidor PostgreSQL
   - Connection string:
""")

    print(f"     postgresql://mcp_readonly:mcp_readonly_2025@{creds['host']}:{creds['port']}/{db_name}")

    print("""
5. Consultas de ejemplo con MCP:
   - "¿Cuántas facturas hay en total?"
   - "Muestra los 5 clientes con mayor facturación"
   - "¿Cuál es el producto más vendido?"

Para más información, consultar:
- docs/setup_postgresql.md
- docs/consultas_sql_ejemplos.md
- docs/troubleshooting.md
""")


def main():
    """Función principal del script de setup."""
    print_header("Setup Database - Sistema de Facturas DTE Chile")

    print("""
Este script configurará la base de datos PostgreSQL para el sistema de facturas.

Requisitos:
- PostgreSQL instalado y corriendo
- Usuario con permisos de superusuario (usualmente 'postgres')
- Contraseña del usuario administrador
""")

    input("\nPresione Enter para continuar...")

    # Obtener credenciales
    creds = get_admin_credentials()

    # Probar conexión
    if not test_connection(creds):
        print("\nNo se pudo conectar a PostgreSQL. Verifique las credenciales.")
        sys.exit(1)

    # Crear base de datos
    db_name = 'dte_facturas_chile'
    if not create_database(creds, db_name):
        print("\nNo se pudo crear la base de datos.")
        sys.exit(1)

    # Ejecutar schema SQL
    sql_file_path = os.path.join(os.path.dirname(__file__), 'database', 'init_db.sql')
    if not execute_sql_file(creds, db_name, sql_file_path):
        print("\nNo se pudo ejecutar el schema SQL.")
        sys.exit(1)

    # Verificar schema
    if not verify_schema(creds, db_name):
        print("\nNo se pudo verificar el schema.")
        sys.exit(1)

    # Generar archivo .env
    generate_env_file(creds, db_name)

    # Imprimir siguientes pasos
    print_next_steps(creds, db_name)

    print("\n" + "=" * 70)
    print("  Setup completado exitosamente")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSetup interrumpido por el usuario.")
        sys.exit(1)
    except Exception as e:
        print_error(f"Error inesperado: {e}")
        sys.exit(1)
