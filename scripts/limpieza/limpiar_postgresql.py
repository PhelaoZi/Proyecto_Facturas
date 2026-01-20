"""
Script para limpiar completamente la base de datos PostgreSQL.
CUIDADO: Esto eliminará TODOS los datos (ventas, productos, clientes).

Uso:
    python limpiar_postgresql.py
"""
import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

def limpiar_database():
    """Elimina todos los datos de las tablas."""
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            database=os.getenv("POSTGRES_DB", "dte_facturas_chile"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD", "zigurat")
        )

        cur = conn.cursor()

        print("Limpiando base de datos PostgreSQL...")

        # Orden importante: productos primero (tiene FK a ventas), luego ventas, luego clientes
        cur.execute("DELETE FROM productos;")
        productos_eliminados = cur.rowcount
        print(f"  - Productos eliminados: {productos_eliminados}")

        cur.execute("DELETE FROM ventas;")
        ventas_eliminadas = cur.rowcount
        print(f"  - Ventas eliminadas: {ventas_eliminadas}")

        cur.execute("DELETE FROM clientes;")
        clientes_eliminados = cur.rowcount
        print(f"  - Clientes eliminados: {clientes_eliminados}")

        # Resetear secuencias
        cur.execute("ALTER SEQUENCE productos_id_seq RESTART WITH 1;")
        print("  - Secuencia de productos reseteada")

        conn.commit()
        print("\n[OK] Base de datos limpiada exitosamente")
        print("\nAhora puedes recargar tus XMLs desde la app.")

        cur.close()
        conn.close()

    except Exception as e:
        print(f"\n[ERROR] Error al limpiar base de datos: {e}")
        return False

    return True

if __name__ == "__main__":
    respuesta = input("¿Estás seguro de eliminar TODOS los datos de PostgreSQL? (si/no): ")
    if respuesta.lower() in ["si", "sí", "s", "yes"]:
        limpiar_database()
    else:
        print("Operación cancelada.")
