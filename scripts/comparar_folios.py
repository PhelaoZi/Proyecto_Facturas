"""
Script para identificar exactamente qué facturas faltan en PostgreSQL.

Compara los folios en Excel vs PostgreSQL y muestra:
- Qué folios están en Excel pero NO en PostgreSQL
- Fechas y montos de las facturas faltantes
"""
import os
import sys
import pandas as pd
import psycopg2
from dotenv import load_dotenv

# Fix Windows encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

load_dotenv()

def comparar_folios():
    """Compara folios entre Excel y PostgreSQL."""

    # 1. Leer folios de Excel
    excel_file = "base_datos_ventas.xlsx"

    if not os.path.exists(excel_file):
        print("[ERROR] No se encuentra base_datos_ventas.xlsx")
        return

    df_ventas_excel = pd.read_excel(excel_file, sheet_name="Ventas")
    total_filas_excel = len(df_ventas_excel)
    folios_excel = set(df_ventas_excel['Folio'].astype(int))
    folios_unicos_excel = len(folios_excel)

    print(f"[1] Excel tiene: {total_filas_excel} filas totales, {folios_unicos_excel} folios únicos")

    if total_filas_excel != folios_unicos_excel:
        duplicados = total_filas_excel - folios_unicos_excel
        print(f"    [!] ADVERTENCIA: Hay {duplicados} folios duplicados en Excel")

    # 2. Leer folios de PostgreSQL
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            database=os.getenv("POSTGRES_DB", "dte_facturas_chile"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD", "zigurat")
        )

        cur = conn.cursor()
        cur.execute("SELECT folio FROM ventas ORDER BY folio;")
        folios_pg = set(row[0] for row in cur.fetchall())

        cur.close()
        conn.close()

        print(f"[2] PostgreSQL tiene: {len(folios_pg)} facturas\n")

    except Exception as e:
        print(f"[ERROR] No se pudo conectar a PostgreSQL: {e}")
        return

    # 3. Calcular diferencias
    folios_faltantes = folios_excel - folios_pg
    folios_extra_pg = folios_pg - folios_excel

    print("=" * 80)
    print("ANÁLISIS DE DIFERENCIAS")
    print("=" * 80)

    if len(folios_faltantes) == 0 and len(folios_extra_pg) == 0:
        print("\n✓ ¡PERFECTO! Ambos sistemas están sincronizados.")
        print(f"  Ambos tienen las mismas {len(folios_excel)} facturas.\n")
        return

    # Facturas que faltan en PostgreSQL
    if len(folios_faltantes) > 0:
        print(f"\n[!] FALTAN EN POSTGRESQL: {len(folios_faltantes)} facturas")
        print("-" * 80)

        # Obtener detalles de las facturas faltantes
        df_faltantes = df_ventas_excel[df_ventas_excel['Folio'].astype(int).isin(folios_faltantes)].copy()
        df_faltantes = df_faltantes.sort_values('Folio')

        print(f"\n{'Folio':<10} {'Fecha':<12} {'RUT Cliente':<15} {'Monto Total':>15}")
        print("-" * 80)

        for _, row in df_faltantes.iterrows():
            folio = int(row['Folio'])
            fecha = str(row['Fecha'])[:10] if pd.notna(row['Fecha']) else "N/A"
            rut = str(row['RUT_Cliente'])[:12] if pd.notna(row['RUT_Cliente']) else "N/A"
            monto = float(row['Monto_Total']) if pd.notna(row['Monto_Total']) else 0

            print(f"{folio:<10} {fecha:<12} {rut:<15} ${monto:>14,.0f}")

        # Estadísticas de facturas faltantes
        monto_total_faltante = df_faltantes['Monto_Total'].sum()
        print("-" * 80)
        print(f"{'TOTAL FALTANTE:':<40} ${monto_total_faltante:>14,.0f}")
        print(f"{'Fecha más antigua:':<40} {df_faltantes['Fecha'].min()}")
        print(f"{'Fecha más reciente:':<40} {df_faltantes['Fecha'].max()}")

        # Guardar lista a CSV para referencia
        output_file = "facturas_faltantes_postgresql.csv"
        df_faltantes.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n✓ Lista completa guardada en: {output_file}")

    # Facturas extra en PostgreSQL (no deberían existir)
    if len(folios_extra_pg) > 0:
        print(f"\n[!] ADVERTENCIA: {len(folios_extra_pg)} facturas en PostgreSQL NO están en Excel")
        print("-" * 80)
        print("Folios:", sorted(list(folios_extra_pg))[:20])
        if len(folios_extra_pg) > 20:
            print(f"... y {len(folios_extra_pg) - 20} más")
        print("\nEsto no debería pasar. Considera limpiar PostgreSQL y recargar.")

    print("\n" + "=" * 80)

if __name__ == "__main__":
    comparar_folios()
