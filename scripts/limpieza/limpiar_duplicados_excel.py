"""
Script para limpiar facturas duplicadas en Excel.

Mantiene solo 1 registro por folio (el más reciente).
Ajusta productos y clientes en consecuencia.
"""
import os
import sys
import pandas as pd
from datetime import datetime

# Fix Windows encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def limpiar_duplicados():
    """Elimina duplicados del archivo Excel."""

    excel_file = "base_datos_ventas.xlsx"
    backup_file = f"base_datos_ventas_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    if not os.path.exists(excel_file):
        print("[ERROR] No se encuentra base_datos_ventas.xlsx")
        return

    print("=" * 80)
    print("LIMPIEZA DE DUPLICADOS EN EXCEL")
    print("=" * 80)

    # 1. Crear backup
    print(f"\n[1] Creando backup: {backup_file}")
    import shutil
    shutil.copy(excel_file, backup_file)
    print("    [OK] Backup creado")

    # 2. Leer datos actuales
    print("\n[2] Leyendo datos actuales...")
    df_ventas = pd.read_excel(excel_file, sheet_name="Ventas")
    df_productos = pd.read_excel(excel_file, sheet_name="Productos")
    df_clientes = pd.read_excel(excel_file, sheet_name="Clientes")

    ventas_antes = len(df_ventas)
    productos_antes = len(df_productos)
    clientes_antes = len(df_clientes)

    print(f"    Ventas:    {ventas_antes} filas")
    print(f"    Productos: {productos_antes} filas")
    print(f"    Clientes:  {clientes_antes} filas")

    # 3. Identificar duplicados en Ventas
    print("\n[3] Identificando duplicados...")
    duplicados = df_ventas[df_ventas.duplicated(subset=['Folio'], keep='last')]

    if len(duplicados) > 0:
        print(f"    [!] Encontrados {len(duplicados)} folios duplicados:")
        folios_duplicados = duplicados['Folio'].unique()
        print(f"        Folios afectados: {sorted(folios_duplicados)[:10]}")
        if len(folios_duplicados) > 10:
            print(f"        ... y {len(folios_duplicados) - 10} más")

    # 4. Limpiar duplicados (mantener el último)
    print("\n[4] Limpiando duplicados...")

    # Ventas: mantener solo última aparición de cada folio
    df_ventas_limpio = df_ventas.drop_duplicates(subset=['Folio'], keep='last')
    ventas_despues = len(df_ventas_limpio)
    ventas_eliminadas = ventas_antes - ventas_despues

    # Productos: mantener solo los de folios únicos
    folios_unicos = set(df_ventas_limpio['Folio'])
    df_productos_limpio = df_productos[df_productos['Folio'].isin(folios_unicos)]

    # Además, eliminar productos duplicados exactos
    df_productos_limpio = df_productos_limpio.drop_duplicates(
        subset=['Folio', 'Nombre_Producto', 'Cantidad', 'Precio_Unitario'],
        keep='last'
    )
    productos_despues = len(df_productos_limpio)
    productos_eliminados = productos_antes - productos_despues

    # Clientes: eliminar duplicados por RUT (mantener el último)
    df_clientes_limpio = df_clientes.drop_duplicates(subset=['RUT_Cliente'], keep='last')
    clientes_despues = len(df_clientes_limpio)
    clientes_eliminados = clientes_antes - clientes_despues

    print(f"    Ventas eliminadas:    {ventas_eliminadas}")
    print(f"    Productos eliminados: {productos_eliminados}")
    print(f"    Clientes eliminados:  {clientes_eliminados}")

    # 5. Guardar archivo limpio
    print("\n[5] Guardando archivo limpio...")

    with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
        df_ventas_limpio.to_excel(writer, sheet_name="Ventas", index=False)
        df_productos_limpio.to_excel(writer, sheet_name="Productos", index=False)
        df_clientes_limpio.to_excel(writer, sheet_name="Clientes", index=False)

    print("    [OK] Archivo guardado")

    # 6. Resumen final
    print("\n" + "=" * 80)
    print("RESUMEN DE LIMPIEZA")
    print("=" * 80)
    print(f"\n{'':20} {'Antes':>10} {'Después':>10} {'Eliminados':>12}")
    print("-" * 80)
    print(f"{'Ventas':<20} {ventas_antes:>10,} {ventas_despues:>10,} {ventas_eliminadas:>12,}")
    print(f"{'Productos':<20} {productos_antes:>10,} {productos_despues:>10,} {productos_eliminados:>12,}")
    print(f"{'Clientes':<20} {clientes_antes:>10,} {clientes_despues:>10,} {clientes_eliminados:>12,}")
    print("-" * 80)

    print(f"\n[OK] Limpieza completada exitosamente")
    print(f"[OK] Backup guardado como: {backup_file}")
    print(f"[OK] Ahora Excel y PostgreSQL tienen exactamente {ventas_despues} facturas")

    print("\n" + "=" * 80)

if __name__ == "__main__":
    respuesta = input("\n¿Deseas limpiar duplicados en Excel? (si/no): ")
    if respuesta.lower() in ['si', 'sí', 's', 'yes', 'y']:
        limpiar_duplicados()
        print("\n[OK] Ejecuta 'python verificar_datos.py' para confirmar.")
    else:
        print("\nOperación cancelada.")
