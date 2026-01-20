"""
Script para verificar cuántos datos hay en cada sistema de almacenamiento.

Compara:
- Excel (base_datos_ventas.xlsx)
- PostgreSQL (dte_facturas_chile)
- Google Sheets (no se puede verificar directamente, solo se indica última sincronización)
"""
import os
import pandas as pd
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def verificar_excel():
    """Cuenta registros en archivo Excel."""
    excel_file = "base_datos_ventas.xlsx"

    if not os.path.exists(excel_file):
        return {
            "existe": False,
            "ventas": 0,
            "productos": 0,
            "clientes": 0
        }

    try:
        df_ventas = pd.read_excel(excel_file, sheet_name="Ventas")
        df_productos = pd.read_excel(excel_file, sheet_name="Productos")
        df_clientes = pd.read_excel(excel_file, sheet_name="Clientes")

        return {
            "existe": True,
            "ventas": len(df_ventas),
            "productos": len(df_productos),
            "clientes": len(df_clientes)
        }
    except Exception as e:
        return {
            "existe": True,
            "error": str(e),
            "ventas": 0,
            "productos": 0,
            "clientes": 0
        }

def verificar_postgresql():
    """Cuenta registros en PostgreSQL."""
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            database=os.getenv("POSTGRES_DB", "dte_facturas_chile"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD", "zigurat")
        )

        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM ventas;")
        ventas_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM productos;")
        productos_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM clientes;")
        clientes_count = cur.fetchone()[0]

        cur.close()
        conn.close()

        return {
            "conectado": True,
            "ventas": ventas_count,
            "productos": productos_count,
            "clientes": clientes_count
        }
    except Exception as e:
        return {
            "conectado": False,
            "error": str(e),
            "ventas": 0,
            "productos": 0,
            "clientes": 0
        }

def main():
    """Ejecuta verificación completa."""
    print("=" * 70)
    print("VERIFICACIÓN DE DATOS - SISTEMA DE FACTURAS DTE")
    print("=" * 70)

    # Excel
    print("\n[1] EXCEL (base_datos_ventas.xlsx)")
    print("-" * 70)
    excel_data = verificar_excel()

    if not excel_data["existe"]:
        print("  [X] Archivo no existe")
    elif "error" in excel_data:
        print(f"  [!] Error al leer archivo: {excel_data['error']}")
    else:
        print(f"  [OK] Archivo existe y es legible")
        print(f"      - Ventas:    {excel_data['ventas']:,} facturas")
        print(f"      - Productos: {excel_data['productos']:,} items")
        print(f"      - Clientes:  {excel_data['clientes']:,} registros")

    # PostgreSQL
    print("\n[2] POSTGRESQL (dte_facturas_chile)")
    print("-" * 70)
    pg_data = verificar_postgresql()

    if not pg_data["conectado"]:
        print(f"  [X] No se pudo conectar: {pg_data['error']}")
    else:
        print(f"  [OK] Conectado exitosamente")
        print(f"      - Ventas:    {pg_data['ventas']:,} facturas")
        print(f"      - Productos: {pg_data['productos']:,} items")
        print(f"      - Clientes:  {pg_data['clientes']:,} registros")

    # Google Sheets
    print("\n[3] GOOGLE SHEETS")
    print("-" * 70)
    google_url = os.getenv("GOOGLE_APPS_SCRIPT_URL", "")
    if google_url:
        print(f"  [OK] URL configurada: {google_url[:60]}...")
        print(f"      (No se puede verificar cantidad sin sincronización)")
    else:
        print("  [X] URL no configurada en .env")

    # Resumen comparativo
    print("\n" + "=" * 70)
    print("RESUMEN COMPARATIVO")
    print("=" * 70)

    if excel_data["existe"] and pg_data["conectado"]:
        print(f"\n{'Sistema':<15} {'Ventas':<15} {'Productos':<15} {'Clientes':<15}")
        print("-" * 70)
        print(f"{'Excel':<15} {excel_data['ventas']:>10,}     {excel_data['productos']:>10,}     {excel_data['clientes']:>10,}")
        print(f"{'PostgreSQL':<15} {pg_data['ventas']:>10,}     {pg_data['productos']:>10,}     {pg_data['clientes']:>10,}")
        print(f"{'Google Sheets':<15} {'(por verificar)':>10}   {'(por verificar)':>10}   {'(por verificar)':>10}")

        # Diferencias
        diff_ventas = excel_data['ventas'] - pg_data['ventas']
        diff_productos = excel_data['productos'] - pg_data['productos']
        diff_clientes = excel_data['clientes'] - pg_data['clientes']

        print("\n" + "-" * 70)
        print(f"{'Diferencia':<15} {diff_ventas:>10,}     {diff_productos:>10,}     {diff_clientes:>10,}")

        if diff_ventas == 0 and diff_productos == 0 and diff_clientes == 0:
            print("\n[OK] Todos los sistemas están sincronizados")
        else:
            print("\n[!] ADVERTENCIA: Hay diferencias entre sistemas")
            if diff_ventas != 0:
                print(f"    - Excel tiene {abs(diff_ventas)} ventas {'más' if diff_ventas > 0 else 'menos'} que PostgreSQL")
            if diff_productos != 0:
                print(f"    - Excel tiene {abs(diff_productos)} productos {'más' if diff_productos > 0 else 'menos'} que PostgreSQL")
            if diff_clientes != 0:
                print(f"    - Excel tiene {abs(diff_clientes)} clientes {'más' if diff_clientes > 0 else 'menos'} que PostgreSQL")

    print("\n" + "=" * 70)

if __name__ == "__main__":
    main()
