#!/usr/bin/env python3
"""
Test de Conexión PostgreSQL - Sistema de Facturas DTE Chile
============================================================

Script para probar la conexión a PostgreSQL y obtener estadísticas.

Uso:
    python database/test_connection.py

O con credenciales personalizadas:
    python database/test_connection.py --host localhost --port 5432 --database dte_facturas_chile --user postgres
"""

import sys
import os
import argparse
import getpass
from dotenv import load_dotenv

# Agregar directorio padre al path para importar módulos
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database.db_manager import PostgreSQLManager


def print_header(title):
    """Imprime un encabezado decorado."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_success(message):
    """Imprime mensaje de éxito."""
    print(f"✓ {message}")


def print_error(message):
    """Imprime mensaje de error."""
    print(f"✗ ERROR: {message}")


def load_credentials_from_env():
    """Carga credenciales desde archivo .env si existe."""
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')

    if os.path.exists(env_path):
        load_dotenv(env_path)
        return {
            'host': os.getenv('POSTGRES_HOST', 'localhost'),
            'port': int(os.getenv('POSTGRES_PORT', 5432)),
            'database': os.getenv('POSTGRES_DB', 'dte_facturas_chile'),
            'user': os.getenv('POSTGRES_USER', 'postgres'),
            'password': os.getenv('POSTGRES_PASSWORD', '')
        }
    return None


def get_credentials_interactive():
    """Solicita credenciales de forma interactiva."""
    print("\nIngrese las credenciales de PostgreSQL:")
    host = input("  Host [localhost]: ").strip() or "localhost"
    port = input("  Puerto [5432]: ").strip() or "5432"
    database = input("  Base de datos [dte_facturas_chile]: ").strip() or "dte_facturas_chile"
    user = input("  Usuario [postgres]: ").strip() or "postgres"
    password = getpass.getpass("  Contraseña: ")

    return {
        'host': host,
        'port': int(port),
        'database': database,
        'user': user,
        'password': password
    }


def test_connection(db: PostgreSQLManager):
    """Prueba la conexión a PostgreSQL."""
    print_header("Test de Conexión")

    success, message = db.test_connection()

    if success:
        print_success(message)
        return True
    else:
        print_error(message)
        return False


def show_statistics(db: PostgreSQLManager):
    """Muestra estadísticas de la base de datos."""
    print_header("Estadísticas de Base de Datos")

    stats = db.get_stats()

    print(f"\n  Clientes registrados:        {stats['clientes']:,}")
    print(f"  Ventas (facturas):           {stats['ventas']:,}")
    print(f"  Productos (líneas detalle):  {stats['productos']:,}")

    if stats['ultima_actualizacion']:
        print(f"  Última actualización:        {stats['ultima_actualizacion']}")
    else:
        print(f"  Última actualización:        No hay datos")


def test_tables(db: PostgreSQLManager):
    """Verifica que las tablas principales existan."""
    print_header("Verificación de Tablas")

    try:
        if not db.conn:
            db.connect()

        cur = db.conn.cursor()

        # Verificar tablas
        cur.execute("""
            SELECT tablename
            FROM pg_tables
            WHERE schemaname = 'public'
            ORDER BY tablename;
        """)
        tables = [row[0] for row in cur.fetchall()]

        expected_tables = ['clientes', 'ventas', 'productos']
        for table in expected_tables:
            if table in tables:
                print_success(f"Tabla '{table}' existe")
            else:
                print_error(f"Tabla '{table}' NO existe")

        # Verificar vistas
        cur.execute("""
            SELECT viewname
            FROM pg_views
            WHERE schemaname = 'public'
            ORDER BY viewname;
        """)
        views = [row[0] for row in cur.fetchall()]

        print(f"\n  Vistas encontradas ({len(views)}):")
        for view in views:
            print(f"    - {view}")

        cur.close()

    except Exception as e:
        print_error(f"Error al verificar tablas: {e}")


def test_sample_query(db: PostgreSQLManager):
    """Ejecuta una consulta de ejemplo."""
    print_header("Consulta de Ejemplo")

    try:
        if not db.conn:
            db.connect()

        cur = db.conn.cursor()

        # Consulta: Top 5 clientes por facturación
        cur.execute("""
            SELECT
                rut_cliente,
                razon_social,
                total_facturas,
                total_facturado
            FROM resumen_ventas_por_cliente
            ORDER BY total_facturado DESC
            LIMIT 5;
        """)

        results = cur.fetchall()

        if results:
            print("\n  Top 5 Clientes por Facturación:")
            print(f"\n  {'RUT':<15} {'Razón Social':<30} {'Facturas':>10} {'Total Facturado':>18}")
            print("  " + "-" * 80)

            for rut, razon_social, facturas, total in results:
                razon_social_truncada = (razon_social[:27] + '...') if len(razon_social) > 30 else razon_social
                print(f"  {rut:<15} {razon_social_truncada:<30} {facturas:>10} ${total:>16,.0f}")
        else:
            print("\n  No hay datos para mostrar (base de datos vacía)")

        cur.close()

    except Exception as e:
        print_error(f"Error al ejecutar consulta: {e}")


def main():
    """Función principal del test."""
    parser = argparse.ArgumentParser(description='Test de conexión a PostgreSQL')
    parser.add_argument('--host', help='Host de PostgreSQL')
    parser.add_argument('--port', type=int, help='Puerto de PostgreSQL')
    parser.add_argument('--database', help='Nombre de la base de datos')
    parser.add_argument('--user', help='Usuario de PostgreSQL')
    parser.add_argument('--interactive', action='store_true',
                       help='Solicitar credenciales interactivamente')

    args = parser.parse_args()

    print_header("Test de Conexión PostgreSQL - Sistema de Facturas DTE")

    # Determinar credenciales
    creds = None

    if args.interactive:
        creds = get_credentials_interactive()
    elif args.host or args.port or args.database or args.user:
        # Usar argumentos CLI
        creds = {
            'host': args.host or 'localhost',
            'port': args.port or 5432,
            'database': args.database or 'dte_facturas_chile',
            'user': args.user or 'postgres',
            'password': getpass.getpass("Contraseña: ")
        }
    else:
        # Intentar cargar desde .env
        creds = load_credentials_from_env()

        if not creds or not creds['password']:
            print("\nNo se encontró archivo .env o está incompleto.")
            print("Opciones:")
            print("  1. Ejecutar setup_database.py para configurar")
            print("  2. Usar --interactive para ingresar credenciales")
            print("  3. Usar flags: --host --port --database --user")
            sys.exit(1)

    # Crear gestor de base de datos
    db = PostgreSQLManager(
        host=creds['host'],
        port=creds['port'],
        database=creds['database'],
        user=creds['user'],
        password=creds['password']
    )

    # Ejecutar tests
    print(f"\nConectando a: {creds['database']}@{creds['host']}:{creds['port']}")
    print(f"Usuario: {creds['user']}")

    # Test 1: Conexión
    if not test_connection(db):
        print("\n" + "=" * 70)
        print("  Test FALLIDO: No se pudo conectar a PostgreSQL")
        print("=" * 70 + "\n")
        sys.exit(1)

    # Test 2: Tablas
    test_tables(db)

    # Test 3: Estadísticas
    show_statistics(db)

    # Test 4: Consulta de ejemplo
    test_sample_query(db)

    # Cerrar conexión
    db.disconnect()

    print("\n" + "=" * 70)
    print("  Test EXITOSO: PostgreSQL configurado correctamente")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrumpido por el usuario.")
        sys.exit(1)
    except Exception as e:
        print_error(f"Error inesperado: {e}")
        sys.exit(1)
