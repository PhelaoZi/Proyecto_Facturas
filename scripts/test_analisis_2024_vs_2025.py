"""
Script de prueba para comparar ventas 2024 vs 2025.
Ejecuta el análisis directamente sin Streamlit para ver errores.
"""
import os
import sys
from dotenv import load_dotenv
import psycopg2

# Fix Windows encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

load_dotenv()

def analisis_sql_directo():
    """Análisis simple con SQL directo para comparar 2024 vs 2025."""

    print("=" * 80)
    print("ANALISIS DE VENTAS: 2024 vs 2025")
    print("=" * 80)

    try:
        conn = psycopg2.connect(
            host=os.getenv('POSTGRES_HOST', 'localhost'),
            port=os.getenv('POSTGRES_PORT', '5432'),
            database=os.getenv('POSTGRES_DB', 'dte_facturas_chile'),
            user=os.getenv('POSTGRES_USER', 'postgres'),
            password=os.getenv('POSTGRES_PASSWORD', 'zigurat')
        )

        cur = conn.cursor()

        # Consulta comparativa
        query = """
        SELECT
            EXTRACT(YEAR FROM fecha) as año,
            COUNT(*) as num_facturas,
            SUM(monto_total) as facturacion_total,
            AVG(monto_total) as ticket_promedio,
            MIN(fecha) as fecha_primera_factura,
            MAX(fecha) as fecha_ultima_factura
        FROM ventas
        WHERE EXTRACT(YEAR FROM fecha) IN (2024, 2025)
        GROUP BY EXTRACT(YEAR FROM fecha)
        ORDER BY año;
        """

        cur.execute(query)
        resultados = cur.fetchall()

        if not resultados:
            print("\n[!] No hay datos de ventas para 2024 o 2025")
            return

        print("\n" + "=" * 80)
        print("RESUMEN POR AÑO")
        print("=" * 80)

        datos = {}
        for row in resultados:
            año = int(row[0])
            datos[año] = {
                'num_facturas': int(row[1]),
                'facturacion_total': float(row[2]),
                'ticket_promedio': float(row[3]),
                'fecha_primera': str(row[4]),
                'fecha_ultima': str(row[5])
            }

            print(f"\n### AÑO {año}")
            print(f"  Numero de facturas:     {datos[año]['num_facturas']:,}")
            print(f"  Facturacion total:      ${datos[año]['facturacion_total']:,.0f}")
            print(f"  Ticket promedio:        ${datos[año]['ticket_promedio']:,.0f}")
            print(f"  Periodo:                {datos[año]['fecha_primera']} a {datos[año]['fecha_ultima']}")

        # Comparación 2024 vs 2025
        if 2024 in datos and 2025 in datos:
            print("\n" + "=" * 80)
            print("COMPARACION 2024 vs 2025")
            print("=" * 80)

            diff_facturas = datos[2025]['num_facturas'] - datos[2024]['num_facturas']
            diff_facturacion = datos[2025]['facturacion_total'] - datos[2024]['facturacion_total']
            diff_ticket = datos[2025]['ticket_promedio'] - datos[2024]['ticket_promedio']

            pct_facturas = (diff_facturas / datos[2024]['num_facturas']) * 100 if datos[2024]['num_facturas'] > 0 else 0
            pct_facturacion = (diff_facturacion / datos[2024]['facturacion_total']) * 100 if datos[2024]['facturacion_total'] > 0 else 0
            pct_ticket = (diff_ticket / datos[2024]['ticket_promedio']) * 100 if datos[2024]['ticket_promedio'] > 0 else 0

            print(f"\nNumero de facturas:")
            print(f"  2024: {datos[2024]['num_facturas']:,}")
            print(f"  2025: {datos[2025]['num_facturas']:,}")
            print(f"  Diferencia: {diff_facturas:+,} ({pct_facturas:+.1f}%)")

            print(f"\nFacturacion total:")
            print(f"  2024: ${datos[2024]['facturacion_total']:,.0f}")
            print(f"  2025: ${datos[2025]['facturacion_total']:,.0f}")
            print(f"  Diferencia: ${diff_facturacion:+,.0f} ({pct_facturacion:+.1f}%)")

            print(f"\nTicket promedio:")
            print(f"  2024: ${datos[2024]['ticket_promedio']:,.0f}")
            print(f"  2025: ${datos[2025]['ticket_promedio']:,.0f}")
            print(f"  Diferencia: ${diff_ticket:+,.0f} ({pct_ticket:+.1f}%)")

            # Insights
            print("\n" + "=" * 80)
            print("INSIGHTS CLAVE")
            print("=" * 80)

            if diff_facturacion > 0:
                print(f"\n[+] Crecimiento de ${diff_facturacion:,.0f} ({pct_facturacion:+.1f}%) en 2025 vs 2024")
            else:
                print(f"\n[-] Caida de ${abs(diff_facturacion):,.0f} ({pct_facturacion:.1f}%) en 2025 vs 2024")

            if diff_facturas > 0:
                print(f"[+] Incremento de {diff_facturas:,} facturas ({pct_facturas:+.1f}%)")
            else:
                print(f"[-] Reduccion de {abs(diff_facturas):,} facturas ({pct_facturas:.1f}%)")

            if diff_ticket > 0:
                print(f"[+] Ticket promedio aumento ${diff_ticket:,.0f} ({pct_ticket:+.1f}%)")
            else:
                print(f"[-] Ticket promedio disminuyo ${abs(diff_ticket):,.0f} ({pct_ticket:.1f}%)")

        elif 2024 in datos:
            print("\n[!] Solo hay datos de 2024. No se puede comparar con 2025.")
        elif 2025 in datos:
            print("\n[!] Solo hay datos de 2025. No se puede comparar con 2024.")

        # Top 5 productos 2025
        if 2025 in datos:
            print("\n" + "=" * 80)
            print("TOP 5 PRODUCTOS MAS VENDIDOS - 2025")
            print("=" * 80)

            query_top_productos = """
            SELECT
                p.nombre_producto,
                SUM(p.cantidad) as cantidad_total,
                SUM(p.total_linea) as ingreso_total
            FROM productos p
            INNER JOIN ventas v ON p.folio = v.folio
            WHERE EXTRACT(YEAR FROM v.fecha) = 2025
            GROUP BY p.nombre_producto
            ORDER BY ingreso_total DESC
            LIMIT 5;
            """

            cur.execute(query_top_productos)
            productos = cur.fetchall()

            print(f"\n{'Producto':<40} {'Cantidad':>10} {'Ingresos':>15}")
            print("-" * 80)
            for prod in productos:
                nombre = prod[0][:38] if prod[0] else "N/A"
                cantidad = int(prod[1])
                ingresos = float(prod[2])
                print(f"{nombre:<40} {cantidad:>10,} ${ingresos:>14,.0f}")

        cur.close()
        conn.close()

        print("\n" + "=" * 80)
        print("[OK] Analisis completado")
        print("=" * 80)

    except Exception as e:
        print(f"\n[ERROR] Error al ejecutar analisis: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    analisis_sql_directo()
