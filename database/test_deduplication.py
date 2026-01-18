#!/usr/bin/env python3
"""
Test de Lógica de Deduplicación - Sistema de Facturas DTE Chile
================================================================

Script para probar la lógica de deduplicación de clientes, ventas y productos.

Tests:
- Clientes: UPSERT por RUT (actualiza dirección si existe)
- Ventas: Skip duplicados por Folio (no inserta si existe)
- Productos: Solo inserta si Folio es nuevo en ventas

Uso:
    python database/test_deduplication.py

Requisitos:
- PostgreSQL corriendo con base de datos dte_facturas_chile
- Credenciales en .env o argumentos CLI
"""

import sys
import os
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

# Agregar directorio padre al path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database.db_manager import PostgreSQLManager


def print_header(title):
    """Imprime un encabezado decorado."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_test(test_name):
    """Imprime nombre del test."""
    print(f"\n[TEST] {test_name}")


def print_success(message):
    """Imprime mensaje de éxito."""
    print(f"  ✓ {message}")


def print_error(message):
    """Imprime mensaje de error."""
    print(f"  ✗ FALLO: {message}")


def print_info(message):
    """Imprime información."""
    print(f"  → {message}")


def load_credentials():
    """Carga credenciales desde .env."""
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')

    if not os.path.exists(env_path):
        print_error("Archivo .env no encontrado. Ejecutar setup_database.py primero.")
        sys.exit(1)

    load_dotenv(env_path)

    return {
        'host': os.getenv('POSTGRES_HOST', 'localhost'),
        'port': int(os.getenv('POSTGRES_PORT', 5432)),
        'database': os.getenv('POSTGRES_DB', 'dte_facturas_chile'),
        'user': os.getenv('POSTGRES_USER', 'postgres'),
        'password': os.getenv('POSTGRES_PASSWORD', '')
    }


def clean_test_data(db: PostgreSQLManager):
    """Limpia datos de prueba previos."""
    print_info("Limpiando datos de prueba previos...")

    try:
        if not db.conn:
            db.connect()

        cur = db.conn.cursor()

        # Eliminar datos de prueba (folios 9999X)
        cur.execute("DELETE FROM productos WHERE folio BETWEEN 99990 AND 99999;")
        cur.execute("DELETE FROM ventas WHERE folio BETWEEN 99990 AND 99999;")
        cur.execute("DELETE FROM clientes WHERE rut_cliente LIKE 'TEST-%';")

        db.conn.commit()
        cur.close()

        print_success("Datos de prueba previos eliminados")
    except Exception as e:
        print_error(f"Error al limpiar datos: {e}")
        db.conn.rollback()


def test_cliente_insert_new(db: PostgreSQLManager) -> bool:
    """Test 1: Insertar cliente nuevo."""
    print_test("Test 1: Insertar Cliente Nuevo")

    df_clientes = pd.DataFrame([{
        'RUT_Cliente': 'TEST-001',
        'Razon_Social': 'Cliente Test 1',
        'Direccion': 'Av. Test 123',
        'Comuna': 'Santiago'
    }])

    df_ventas = pd.DataFrame()
    df_productos = pd.DataFrame()

    resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)

    if resultado['success'] and resultado['clientes_insertados'] == 1:
        print_success(f"Cliente nuevo insertado correctamente")
        return True
    else:
        print_error(f"No se insertó el cliente: {resultado.get('error', 'desconocido')}")
        return False


def test_cliente_update_existing(db: PostgreSQLManager) -> bool:
    """Test 2: Actualizar cliente existente (UPSERT)."""
    print_test("Test 2: Actualizar Cliente Existente (UPSERT)")

    # Insertar cliente con dirección diferente
    df_clientes = pd.DataFrame([{
        'RUT_Cliente': 'TEST-001',
        'Razon_Social': 'Cliente Test 1 Actualizado',
        'Direccion': 'Av. Nueva 456',
        'Comuna': 'Providencia'
    }])

    df_ventas = pd.DataFrame()
    df_productos = pd.DataFrame()

    resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)

    if resultado['success'] and resultado['clientes_actualizados'] == 1:
        print_success(f"Cliente actualizado correctamente (UPSERT)")

        # Verificar que se actualizó
        cur = db.conn.cursor()
        cur.execute("SELECT direccion, comuna FROM clientes WHERE rut_cliente = 'TEST-001';")
        direccion, comuna = cur.fetchone()
        cur.close()

        if direccion == 'Av. Nueva 456' and comuna == 'Providencia':
            print_success(f"Dirección y comuna actualizadas: {direccion}, {comuna}")
            return True
        else:
            print_error(f"Dirección no actualizada correctamente")
            return False
    else:
        print_error(f"No se actualizó el cliente: {resultado.get('error', 'desconocido')}")
        return False


def test_venta_insert_new(db: PostgreSQLManager) -> bool:
    """Test 3: Insertar venta nueva."""
    print_test("Test 3: Insertar Venta Nueva")

    # Primero crear cliente para FK
    df_clientes = pd.DataFrame([{
        'RUT_Cliente': 'TEST-002',
        'Razon_Social': 'Cliente Test 2',
        'Direccion': 'Calle Test 789',
        'Comuna': 'Las Condes'
    }])

    df_ventas = pd.DataFrame([{
        'Folio': 99991,
        'Fecha': '2025-01-15',
        'RUT_Cliente': 'TEST-002',
        'Razon_Social_Receptor': 'Cliente Test 2',
        'Monto_Neto': 100000,
        'IVA': 19000,
        'Impuesto_Adicional': 0,
        'Monto_Total': 119000
    }])

    df_productos = pd.DataFrame([{
        'Folio': 99991,
        'Nombre_Producto': 'Producto Test A',
        'Cantidad': 2,
        'Precio_Unitario': 50000,
        'Total_Linea': 100000
    }])

    resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)

    if resultado['success'] and resultado['ventas_insertadas'] == 1:
        print_success(f"Venta nueva insertada correctamente")
        if resultado['productos_insertados'] == 1:
            print_success(f"Producto de venta insertado correctamente")
            return True
        else:
            print_error(f"Producto no insertado")
            return False
    else:
        print_error(f"No se insertó la venta: {resultado.get('error', 'desconocido')}")
        return False


def test_venta_skip_duplicate(db: PostgreSQLManager) -> bool:
    """Test 4: Skip venta duplicada (mismo Folio)."""
    print_test("Test 4: Skip Venta Duplicada (mismo Folio)")

    # Intentar insertar venta con mismo folio
    df_clientes = pd.DataFrame()

    df_ventas = pd.DataFrame([{
        'Folio': 99991,  # Mismo folio que test anterior
        'Fecha': '2025-01-16',
        'RUT_Cliente': 'TEST-002',
        'Razon_Social_Receptor': 'Cliente Test 2',
        'Monto_Neto': 200000,
        'IVA': 38000,
        'Impuesto_Adicional': 0,
        'Monto_Total': 238000
    }])

    df_productos = pd.DataFrame([{
        'Folio': 99991,
        'Nombre_Producto': 'Producto Test B',
        'Cantidad': 3,
        'Precio_Unitario': 66666,
        'Total_Linea': 200000
    }])

    resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)

    if resultado['success'] and resultado['ventas_duplicadas'] == 1:
        print_success(f"Venta duplicada omitida correctamente")

        # Verificar que NO se insertó producto nuevo
        if resultado['productos_insertados'] == 0:
            print_success(f"Producto de venta duplicada NO insertado (correcto)")

            # Verificar que el monto original no cambió
            cur = db.conn.cursor()
            cur.execute("SELECT monto_total FROM ventas WHERE folio = 99991;")
            monto = cur.fetchone()[0]
            cur.close()

            if float(monto) == 119000:
                print_success(f"Monto original preservado: ${monto:,.0f}")
                return True
            else:
                print_error(f"Monto cambió incorrectamente a ${monto:,.0f}")
                return False
        else:
            print_error(f"Producto de venta duplicada insertado (incorrecto)")
            return False
    else:
        print_error(f"Venta duplicada no detectada correctamente")
        return False


def test_producto_only_new_folio(db: PostgreSQLManager) -> bool:
    """Test 5: Productos solo de folios nuevos."""
    print_test("Test 5: Productos Solo de Folios Nuevos")

    # Insertar venta nueva con 2 productos
    df_clientes = pd.DataFrame()

    df_ventas = pd.DataFrame([{
        'Folio': 99992,
        'Fecha': '2025-01-17',
        'RUT_Cliente': 'TEST-002',
        'Razon_Social_Receptor': 'Cliente Test 2',
        'Monto_Neto': 300000,
        'IVA': 57000,
        'Impuesto_Adicional': 0,
        'Monto_Total': 357000
    }])

    df_productos = pd.DataFrame([
        {
            'Folio': 99992,
            'Nombre_Producto': 'Producto Test C',
            'Cantidad': 1,
            'Precio_Unitario': 100000,
            'Total_Linea': 100000
        },
        {
            'Folio': 99992,
            'Nombre_Producto': 'Producto Test D',
            'Cantidad': 2,
            'Precio_Unitario': 100000,
            'Total_Linea': 200000
        }
    ])

    resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)

    if resultado['success'] and resultado['ventas_insertadas'] == 1:
        print_success(f"Venta nueva insertada")

        if resultado['productos_insertados'] == 2:
            print_success(f"2 productos insertados correctamente")

            # Verificar cantidad de productos en DB
            cur = db.conn.cursor()
            cur.execute("SELECT COUNT(*) FROM productos WHERE folio = 99992;")
            count = cur.fetchone()[0]
            cur.close()

            if count == 2:
                print_success(f"Verificado: 2 productos en base de datos")
                return True
            else:
                print_error(f"Cantidad incorrecta de productos: {count}")
                return False
        else:
            print_error(f"Solo {resultado['productos_insertados']} productos insertados")
            return False
    else:
        print_error(f"No se insertó la venta")
        return False


def test_batch_mixed_data(db: PostgreSQLManager) -> bool:
    """Test 6: Batch con datos mezclados (nuevos + duplicados)."""
    print_test("Test 6: Batch con Datos Mezclados (nuevos + duplicados)")

    df_clientes = pd.DataFrame([
        {
            'RUT_Cliente': 'TEST-003',
            'Razon_Social': 'Cliente Test 3',
            'Direccion': 'Av. Batch 100',
            'Comuna': 'Vitacura'
        },
        {
            'RUT_Cliente': 'TEST-001',  # Ya existe, debería actualizarse
            'Razon_Social': 'Cliente Test 1 Final',
            'Direccion': 'Av. Final 999',
            'Comuna': 'Santiago Centro'
        }
    ])

    df_ventas = pd.DataFrame([
        {
            'Folio': 99993,  # Nuevo
            'Fecha': '2025-01-18',
            'RUT_Cliente': 'TEST-003',
            'Razon_Social_Receptor': 'Cliente Test 3',
            'Monto_Neto': 50000,
            'IVA': 9500,
            'Impuesto_Adicional': 0,
            'Monto_Total': 59500
        },
        {
            'Folio': 99991,  # Duplicado, debería omitirse
            'Fecha': '2025-01-18',
            'RUT_Cliente': 'TEST-002',
            'Razon_Social_Receptor': 'Cliente Test 2',
            'Monto_Neto': 999999,
            'IVA': 189999,
            'Impuesto_Adicional': 0,
            'Monto_Total': 1189998
        },
        {
            'Folio': 99994,  # Nuevo
            'Fecha': '2025-01-18',
            'RUT_Cliente': 'TEST-003',
            'Razon_Social_Receptor': 'Cliente Test 3',
            'Monto_Neto': 75000,
            'IVA': 14250,
            'Impuesto_Adicional': 0,
            'Monto_Total': 89250
        }
    ])

    df_productos = pd.DataFrame([
        {'Folio': 99993, 'Nombre_Producto': 'Producto E', 'Cantidad': 1, 'Precio_Unitario': 50000, 'Total_Linea': 50000},
        {'Folio': 99991, 'Nombre_Producto': 'No debe insertarse', 'Cantidad': 1, 'Precio_Unitario': 999999, 'Total_Linea': 999999},
        {'Folio': 99994, 'Nombre_Producto': 'Producto F', 'Cantidad': 1, 'Precio_Unitario': 75000, 'Total_Linea': 75000}
    ])

    resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)

    success = True

    # Verificar clientes
    if resultado['clientes_insertados'] == 1 and resultado['clientes_actualizados'] == 1:
        print_success(f"Clientes: 1 insertado, 1 actualizado (correcto)")
    else:
        print_error(f"Clientes incorrectos: {resultado['clientes_insertados']} ins, {resultado['clientes_actualizados']} act")
        success = False

    # Verificar ventas
    if resultado['ventas_insertadas'] == 2 and resultado['ventas_duplicadas'] == 1:
        print_success(f"Ventas: 2 insertadas, 1 duplicada omitida (correcto)")
    else:
        print_error(f"Ventas incorrectas: {resultado['ventas_insertadas']} ins, {resultado['ventas_duplicadas']} dup")
        success = False

    # Verificar productos
    if resultado['productos_insertados'] == 2:
        print_success(f"Productos: 2 insertados (solo de folios nuevos)")
    else:
        print_error(f"Productos incorrectos: {resultado['productos_insertados']} insertados")
        success = False

    return success


def main():
    """Función principal del test."""
    print_header("Test de Lógica de Deduplicación - PostgreSQL")

    # Cargar credenciales
    creds = load_credentials()

    # Crear gestor de base de datos
    db = PostgreSQLManager(
        host=creds['host'],
        port=creds['port'],
        database=creds['database'],
        user=creds['user'],
        password=creds['password']
    )

    # Conectar
    if not db.connect():
        print_error("No se pudo conectar a PostgreSQL")
        sys.exit(1)

    print_success(f"Conectado a {creds['database']}@{creds['host']}")

    # Limpiar datos de prueba previos
    clean_test_data(db)

    # Ejecutar tests
    results = []

    results.append(("Insertar Cliente Nuevo", test_cliente_insert_new(db)))
    results.append(("Actualizar Cliente Existente", test_cliente_update_existing(db)))
    results.append(("Insertar Venta Nueva", test_venta_insert_new(db)))
    results.append(("Skip Venta Duplicada", test_venta_skip_duplicate(db)))
    results.append(("Productos Solo Folios Nuevos", test_producto_only_new_folio(db)))
    results.append(("Batch Datos Mezclados", test_batch_mixed_data(db)))

    # Limpiar datos de prueba
    clean_test_data(db)

    # Desconectar
    db.disconnect()

    # Resumen
    print_header("Resumen de Tests")

    passed = sum(1 for _, result in results if result)
    failed = sum(1 for _, result in results if not result)

    print(f"\n  Tests ejecutados: {len(results)}")
    print(f"  Tests exitosos:   {passed} ✓")
    print(f"  Tests fallidos:   {failed} ✗")

    print("\n  Detalle:")
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"    [{status}] {test_name}")

    if failed == 0:
        print("\n" + "=" * 70)
        print("  TODOS LOS TESTS PASARON - Lógica de deduplicación correcta")
        print("=" * 70 + "\n")
        sys.exit(0)
    else:
        print("\n" + "=" * 70)
        print(f"  {failed} TESTS FALLARON - Revisar lógica de deduplicación")
        print("=" * 70 + "\n")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrumpido por el usuario.")
        sys.exit(1)
    except Exception as e:
        print_error(f"Error inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
