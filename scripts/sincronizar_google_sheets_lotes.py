"""
Script alternativo para sincronizar con Google Sheets en LOTES pequeños.

Google Apps Script tiene límite de 6 minutos de ejecución.
Este script divide los datos en lotes de 100 facturas para evitar timeout.
"""
import os
import sys
import pandas as pd
import requests
from dotenv import load_dotenv
from time import sleep

# Fix Windows encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

load_dotenv()

def sincronizar_por_lotes(batch_size=100):
    """Sincroniza datos a Google Sheets en lotes pequeños."""

    # 1. Cargar datos de Excel
    excel_file = "base_datos_ventas.xlsx"

    if not os.path.exists(excel_file):
        print("[ERROR] No se encuentra base_datos_ventas.xlsx")
        return False

    print("=" * 80)
    print("SINCRONIZACIÓN A GOOGLE SHEETS POR LOTES")
    print("=" * 80)

    print(f"\n[1] Leyendo datos de Excel...")
    df_ventas = pd.read_excel(excel_file, sheet_name="Ventas")
    df_productos = pd.read_excel(excel_file, sheet_name="Productos")
    df_clientes = pd.read_excel(excel_file, sheet_name="Clientes")

    total_ventas = len(df_ventas)
    total_productos = len(df_productos)
    total_clientes = len(df_clientes)

    print(f"    Ventas:    {total_ventas:,}")
    print(f"    Productos: {total_productos:,}")
    print(f"    Clientes:  {total_clientes:,}")

    # 2. Obtener URL de Google Apps Script
    google_url = os.getenv("GOOGLE_APPS_SCRIPT_URL", "")

    if not google_url:
        print("\n[ERROR] URL de Google Apps Script no configurada en .env")
        print("        Agrega: GOOGLE_APPS_SCRIPT_URL=tu_url_aqui")
        return False

    print(f"\n[2] URL configurada: {google_url[:60]}...")

    # 3. Calcular número de lotes
    num_lotes = (total_ventas + batch_size - 1) // batch_size  # Redondeo hacia arriba

    print(f"\n[3] Dividiendo en {num_lotes} lotes de ~{batch_size} facturas")

    # 4. Sincronizar clientes primero (una sola vez)
    print(f"\n[4] Sincronizando {total_clientes} clientes...")

    payload_clientes = {
        "ventas": [],
        "productos": [],
        "clientes": df_clientes.to_dict(orient="records")
    }

    try:
        response = requests.post(google_url, json=payload_clientes, timeout=300)
        if response.status_code == 200 and "Error" not in response.text:
            print("    [OK] Clientes sincronizados")
        else:
            print(f"    [ERROR] Error al sincronizar clientes: {response.text[:100]}")
            return False
    except Exception as e:
        print(f"    [ERROR] Timeout o error de conexión: {e}")
        return False

    # 5. Sincronizar ventas y productos por lotes
    print(f"\n[5] Sincronizando ventas y productos en {num_lotes} lotes...")

    lotes_exitosos = 0
    ventas_sincronizadas = 0
    productos_sincronizados = 0

    for i in range(num_lotes):
        inicio = i * batch_size
        fin = min((i + 1) * batch_size, total_ventas)

        # Extraer lote de ventas
        df_ventas_lote = df_ventas.iloc[inicio:fin]
        folios_lote = set(df_ventas_lote['Folio'])

        # Extraer productos correspondientes a este lote
        df_productos_lote = df_productos[df_productos['Folio'].isin(folios_lote)]

        print(f"\n    Lote {i+1}/{num_lotes}: Facturas {inicio+1}-{fin} ({len(df_ventas_lote)} ventas, {len(df_productos_lote)} productos)")

        payload_lote = {
            "ventas": df_ventas_lote.to_dict(orient="records"),
            "productos": df_productos_lote.to_dict(orient="records"),
            "clientes": []  # Ya se sincronizaron antes
        }

        try:
            response = requests.post(google_url, json=payload_lote, timeout=300)

            if response.status_code == 200 and "Error" not in response.text:
                print(f"        [OK] Lote {i+1} sincronizado")
                lotes_exitosos += 1
                ventas_sincronizadas += len(df_ventas_lote)
                productos_sincronizados += len(df_productos_lote)
            else:
                print(f"        [ERROR] Error en lote {i+1}: {response.text[:100]}")
                # Continuar con el siguiente lote

        except requests.exceptions.Timeout:
            print(f"        [ERROR] Timeout en lote {i+1} (>5 minutos)")
        except Exception as e:
            print(f"        [ERROR] Error en lote {i+1}: {e}")

        # Pausa de 2 segundos entre lotes para no sobrecargar Google
        if i < num_lotes - 1:
            sleep(2)

    # 6. Resumen final
    print("\n" + "=" * 80)
    print("RESUMEN DE SINCRONIZACIÓN")
    print("=" * 80)
    print(f"\nLotes exitosos:        {lotes_exitosos}/{num_lotes}")
    print(f"Ventas sincronizadas:  {ventas_sincronizadas}/{total_ventas}")
    print(f"Productos sincronizados: {productos_sincronizados}/{total_productos}")
    print(f"Clientes sincronizados: {total_clientes}/{total_clientes}")

    if lotes_exitosos == num_lotes:
        print("\n[OK] ¡Sincronización completa exitosa!")
        return True
    else:
        print(f"\n[!] Sincronización parcial: {num_lotes - lotes_exitosos} lotes fallaron")
        return False

if __name__ == "__main__":
    print("\nEste script sincronizará datos a Google Sheets en lotes de 100 facturas.")
    print("Puede tomar varios minutos dependiendo de la cantidad de datos.\n")

    respuesta = input("¿Deseas continuar? (si/no): ")

    if respuesta.lower() in ['si', 'sí', 's', 'yes', 'y']:
        exito = sincronizar_por_lotes(batch_size=100)
        if exito:
            print("\n✓ Sincronización completada.")
        else:
            print("\n✗ Sincronización falló o fue parcial.")
    else:
        print("\nOperación cancelada.")
