#!/usr/bin/env python3
"""
Script rápido para consultar datos en PostgreSQL
Uso: python consultar_datos.py
"""

import psycopg2
from dotenv import load_dotenv
import os

# Cargar credenciales desde .env
load_dotenv()

def main():
    print("=" * 60)
    print("  Consulta de Datos - Sistema de Facturas DTE")
    print("=" * 60)

    try:
        # Conectar a PostgreSQL
        conn = psycopg2.connect(
            host=os.getenv('POSTGRES_HOST', 'localhost'),
            port=os.getenv('POSTGRES_PORT', '5432'),
            database=os.getenv('POSTGRES_DB', 'dte_facturas_chile'),
            user=os.getenv('POSTGRES_USER', 'postgres'),
            password=os.getenv('POSTGRES_PASSWORD')
        )
        cur = conn.cursor()

        print("\n✓ Conexión exitosa a PostgreSQL\n")

        # Contar ventas
        cur.execute("SELECT COUNT(*) FROM ventas;")
        total_ventas = cur.fetchone()[0]
        print(f"📊 Total de Ventas (Facturas): {total_ventas}")

        # Contar productos
        cur.execute("SELECT COUNT(*) FROM productos;")
        total_productos = cur.fetchone()[0]
        print(f"📦 Total de Productos (Líneas): {total_productos}")

        # Contar clientes
        cur.execute("SELECT COUNT(*) FROM clientes;")
        total_clientes = cur.fetchone()[0]
        print(f"👥 Total de Clientes: {total_clientes}")

        # Estadísticas adicionales
        print("\n" + "=" * 60)
        print("  Estadísticas Adicionales")
        print("=" * 60)

        # Total facturado
        cur.execute("SELECT COALESCE(SUM(monto_total), 0) FROM ventas;")
        total_facturado = cur.fetchone()[0]
        print(f"\n💰 Total Facturado: ${total_facturado:,.0f} CLP")

        # Promedio por factura
        if total_ventas > 0:
            promedio = total_facturado / total_ventas
            print(f"📈 Promedio por Factura: ${promedio:,.0f} CLP")

        # Cliente con mayor facturación
        cur.execute("""
            SELECT
                c.razon_social,
                SUM(v.monto_total) as total
            FROM clientes c
            JOIN ventas v ON c.rut_cliente = v.rut_cliente
            GROUP BY c.razon_social
            ORDER BY total DESC
            LIMIT 1;
        """)
        result = cur.fetchone()
        if result:
            print(f"\n🏆 Cliente con Mayor Facturación:")
            print(f"   {result[0]}: ${result[1]:,.0f} CLP")

        # Producto más vendido
        cur.execute("""
            SELECT
                nombre_producto,
                SUM(cantidad) as total_cantidad,
                SUM(total_linea) as total_monto
            FROM productos
            GROUP BY nombre_producto
            ORDER BY total_monto DESC
            LIMIT 1;
        """)
        result = cur.fetchone()
        if result:
            print(f"\n⭐ Producto Más Vendido:")
            print(f"   {result[0]}")
            print(f"   Cantidad: {result[1]:,.0f}")
            print(f"   Monto: ${result[2]:,.0f} CLP")

        # Últimas 5 facturas
        print("\n" + "=" * 60)
        print("  Últimas 5 Facturas")
        print("=" * 60)
        cur.execute("""
            SELECT
                folio,
                fecha,
                razon_social_receptor,
                monto_total
            FROM ventas
            ORDER BY fecha DESC, folio DESC
            LIMIT 5;
        """)
        facturas = cur.fetchall()
        if facturas:
            print(f"\n{'Folio':<10} {'Fecha':<12} {'Cliente':<30} {'Monto':>15}")
            print("-" * 70)
            for f in facturas:
                print(f"{f[0]:<10} {str(f[1]):<12} {f[2][:28]:<30} ${f[3]:>13,.0f}")

        cur.close()
        conn.close()

        print("\n" + "=" * 60)
        print("  Consulta completada exitosamente")
        print("=" * 60 + "\n")

    except Exception as e:
        print(f"\n✗ ERROR: {e}\n")

if __name__ == "__main__":
    main()
