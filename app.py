import streamlit as st
import pandas as pd
import xml.etree.ElementTree as ET
import os
from datetime import datetime
from dotenv import load_dotenv

# Importar módulo de PostgreSQL
import sys
sys.path.insert(0, os.path.dirname(__file__))
from database.db_manager import PostgreSQLManager, create_db_manager_from_config

# Cargar variables de entorno (.env)
load_dotenv()

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(page_title="Procesador de Facturas DTE", layout="wide")

st.title("📄 Procesador de Facturas DTE (SII Chile)")
st.markdown("Sube tus archivos XML de facturas para extraer datos y guardarlos en Excel.")

# --- CONSTANTES ---
EXCEL_FILE = "base_datos_ventas.xlsx"
import requests
import glob

# --- SIDEBAR CONFIG ---
st.sidebar.title("Configuración")
google_script_url = st.sidebar.text_input("URL Apps Script Google Sheets", type="password", help="Pega aquí la URL de tu Web App de Google Apps Script")

# --- CONFIGURACIÓN POSTGRESQL ---
st.sidebar.markdown("---")
st.sidebar.header("🐘 PostgreSQL")

enable_postgresql = st.sidebar.checkbox("Habilitar PostgreSQL", value=False, help="Activar persistencia adicional en PostgreSQL (mantiene Excel + Sheets)")

if enable_postgresql:
    with st.sidebar.expander("⚙️ Credenciales PostgreSQL", expanded=False):
        st.markdown("*Configura la conexión a tu base de datos PostgreSQL*")

        # Intentar cargar desde .env como valores por defecto
        pg_host = st.text_input("Host", value=os.getenv("POSTGRES_HOST", "localhost"), key="pg_host")
        pg_port = st.number_input("Puerto", value=int(os.getenv("POSTGRES_PORT", "5432")), min_value=1, max_value=65535, key="pg_port")
        pg_database = st.text_input("Base de datos", value=os.getenv("POSTGRES_DB", "dte_facturas_chile"), key="pg_database")
        pg_user = st.text_input("Usuario", value=os.getenv("POSTGRES_USER", "postgres"), key="pg_user")
        pg_password = st.text_input("Contraseña", value=os.getenv("POSTGRES_PASSWORD", ""), type="password", key="pg_password")

        # Guardar configuración en session_state
        st.session_state.db_config = {
            'host': pg_host,
            'port': pg_port,
            'database': pg_database,
            'user': pg_user,
            'password': pg_password
        }

        # Botón para probar conexión
        if st.button("🔌 Probar Conexión"):
            try:
                db = create_db_manager_from_config(st.session_state.db_config)
                success, message = db.test_connection()
                if success:
                    st.success(f"✓ {message}")
                    db.disconnect()
                else:
                    st.error(f"✗ {message}")
            except Exception as e:
                st.error(f"✗ Error al conectar: {e}")
else:
    # Limpiar configuración si se desactiva
    if 'db_config' in st.session_state:
        del st.session_state.db_config

st.sidebar.markdown("---")
st.sidebar.header("Carga Masiva Histórica")
bulk_folder = st.sidebar.text_input("Ruta de carpeta con XMLs", help="Copia y pega la ruta de la carpeta donde tienes tus facturas antiguas")

# --- LÓGICA DE PARSING ---
def parse_dte_xml(file_contents):
    """Parsea el contenido de un archivo XML DTE y extrae tablas de ventas, productos y clientes."""
    if isinstance(file_contents, bytes):
        try:
            file_contents = file_contents.decode('utf-8')
        except UnicodeDecodeError:
            file_contents = file_contents.decode('latin-1', errors='replace')
    
    # Pre-procesamiento para manejar ampersands no escapados (común en DTEs mal formados)
    import re
    # Reemplazar & que no son parte de una entidad XML válida
    file_contents = re.sub(r'&(?!(amp|lt|gt|apos|quot);)', '&amp;', file_contents)
    
    try:
        root = ET.fromstring(file_contents)
    except ET.ParseError as e:
        st.error(f"Error al parsear XML: {e}")
        return None, None, None

    # El tag raíz puede variar si es un archivo individual o un set
    # Buscamos todos los tags <DTE>
    dtes = root.findall(".//{http://www.sii.cl/SiiDte}DTE")
    if not dtes:
        dtes = root.findall(".//DTE")

    ventas_list = []
    productos_list = []
    clientes_list = []

    for dte in dtes:
        documento = dte.find(".//Documento")
        if documento is None:
            continue
            
        encabezado = documento.find("Encabezado")
        id_doc = encabezado.find("IdDoc")
        emisor = encabezado.find("Emisor")
        receptor = encabezado.find("Receptor")
        totales = encabezado.find("Totales")

        # A) Tabla ventas_cabecera
        folio = int(id_doc.findtext("Folio"))
        fecha = id_doc.findtext("FchEmis")
        rut_cliente = receptor.findtext("RUTRecep")
        rzn_soc_recep = receptor.findtext("RznSocRecep")
        mnt_neto = float(totales.findtext("MntNeto") or 0)
        iva = float(totales.findtext("IVA") or 0)
        
        # Impuesto Adicional (Suma de MontoImp en ImptoReten)
        imp_adicional = 0
        imptos_reten = totales.findall("ImptoReten")
        for imp in imptos_reten:
            imp_adicional += float(imp.findtext("MontoImp") or 0)
            
        mnt_total = float(totales.findtext("MntTotal") or 0)

        ventas_list.append({
            "Folio": folio,
            "Fecha": fecha,
            "RUT_Cliente": rut_cliente,
            "Razon_Social_Receptor": rzn_soc_recep,
            "Monto_Neto": mnt_neto,
            "IVA": iva,
            "Impuesto_Adicional": imp_adicional,
            "Monto_Total": mnt_total
        })

        # B) Tabla detalle_productos
        detalles = documento.findall("Detalle")
        for det in detalles:
            productos_list.append({
                "Folio": folio,
                "Nombre_Producto": det.findtext("NmbItem"),
                "Cantidad": float(det.findtext("QtyItem") or 0),
                "Precio_Unitario": float(det.findtext("PrcItem") or 0),
                "Total_Linea": float(det.findtext("MontoItem") or 0)
            })

        # C) Tabla clientes
        clientes_list.append({
            "RUT_Cliente": rut_cliente,
            "Razon_Social": rzn_soc_recep,
            "Direccion": receptor.findtext("DirRecep"),
            "Comuna": receptor.findtext("CmnaRecep")
        })

    return pd.DataFrame(ventas_list), pd.DataFrame(productos_list), pd.DataFrame(clientes_list)

# --- LÓGICA DE PERSISTENCIA ---
def save_to_excel(df_ventas_new, df_productos_new, df_clientes_new):
    """Guarda los DataFrames en un Excel con lógica de deduplicación y actualización."""
    if os.path.exists(EXCEL_FILE):
        with pd.ExcelWriter(EXCEL_FILE, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
            # Cargar existentes
            try:
                df_ventas_old = pd.read_excel(EXCEL_FILE, sheet_name="Ventas")
                df_productos_old = pd.read_excel(EXCEL_FILE, sheet_name="Productos")
                df_clientes_old = pd.read_excel(EXCEL_FILE, sheet_name="Clientes")
            except Exception:
                # Si las hojas no existen por alguna razón
                df_ventas_old = pd.DataFrame(columns=df_ventas_new.columns)
                df_productos_old = pd.DataFrame(columns=df_productos_new.columns)
                df_clientes_old = pd.DataFrame(columns=df_clientes_new.columns)
    else:
        df_ventas_old = pd.DataFrame(columns=df_ventas_new.columns)
        df_productos_old = pd.DataFrame(columns=df_productos_new.columns)
        df_clientes_old = pd.DataFrame(columns=df_clientes_new.columns)

    # Deduplicación Ventas y Productos (por Folio)
    existing_folios = set(df_ventas_old["Folio"])
    
    # Filtrar nuevos que no estén en existentes
    df_ventas_to_add = df_ventas_new[~df_ventas_new["Folio"].isin(existing_folios)]
    df_productos_to_add = df_productos_new[~df_productos_new["Folio"].isin(existing_folios)]
    
    skipped_count = len(df_ventas_new) - len(df_ventas_to_add)
    processed_count = len(df_ventas_to_add)

    # Actualización Clientes (por RUT_Cliente)
    # Combinamos old y new, dejamos el más reciente (new) y eliminamos duplicados por RUT
    df_clientes_combined = pd.concat([df_clientes_old, df_clientes_new], ignore_index=True)
    # Al concatenar, si hay duplicados, el drop_duplicates mantendrá el último (que es el nuevo)
    df_clientes_updated = df_clientes_combined.drop_duplicates(subset=["RUT_Cliente"], keep="last")

    # Concatenar Ventas y Productos
    df_ventas_final = pd.concat([df_ventas_old, df_ventas_to_add], ignore_index=True)
    df_productos_final = pd.concat([df_productos_old, df_productos_to_add], ignore_index=True)

    # Guardar todo
    with pd.ExcelWriter(EXCEL_FILE, engine="openpyxl") as writer:
        df_ventas_final.to_excel(writer, sheet_name="Ventas", index=False)
        df_productos_final.to_excel(writer, sheet_name="Productos", index=False)
        df_clientes_updated.to_excel(writer, sheet_name="Clientes", index=False)

    return processed_count, skipped_count, df_ventas_to_add

def save_to_postgresql_wrapper(df_ventas, df_productos, df_clientes):
    """
    Guarda datos en PostgreSQL con manejo de errores UI-friendly.

    Lógica de deduplicación (replica Excel):
    - Clientes: UPSERT por RUT (actualiza si existe)
    - Ventas: Skip duplicados por Folio (no inserta si existe)
    - Productos: Solo inserta si Folio es nuevo

    Returns:
        Dict con resultado o None si falla
    """
    # Verificar que PostgreSQL esté habilitado
    if 'db_config' not in st.session_state:
        return {
            'success': False,
            'error': 'PostgreSQL no está habilitado en la configuración'
        }

    try:
        # Crear gestor de base de datos
        db = create_db_manager_from_config(st.session_state.db_config)

        # Conectar
        if not db.connect():
            return {
                'success': False,
                'error': 'No se pudo conectar a PostgreSQL (verificar credenciales)'
            }

        # Guardar datos
        resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)

        # Desconectar
        db.disconnect()

        return resultado

    except KeyError as e:
        return {
            'success': False,
            'error': f'Configuración incompleta: falta {e}'
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'Error inesperado: {e}'
        }

def sync_to_google_sheets(df_ventas, df_productos, df_clientes):
    """Envía los datos procesados a Google Sheets via Apps Script."""
    if not google_script_url:
        st.error("Por favor, configura la URL de Apps Script en la barra lateral.")
        return False

    payload = {
        "ventas": df_ventas.to_dict(orient="records"),
        "productos": df_productos.to_dict(orient="records"),
        "clientes": df_clientes.to_dict(orient="records")
    }

    try:
        with st.spinner("Sincronizando con Google Sheets (esto puede tardar unos minutos)..."):
            response = requests.post(google_script_url, json=payload, timeout=120)
            if response.status_code == 200:
                if "Error" in response.text:
                    st.error(f"El Script de Google respondió con un error: {response.text}")
                    return False
                st.success("¡Sincronización con Google Sheets exitosa!")
                return True
            elif response.status_code == 404:
                st.error("Error 404: La URL de Google Apps Script no es válida. Revisa que sea la URL de 'Implementación' (terminada en /exec).")
                return False
            else:
                st.error(f"Error {response.status_code}: Google rechazó la conexión. Verifica que el acceso esté configurado como 'Cualquiera' (Anyone).")
                return False
    except Exception as e:
        st.error(f"Error de conexión: {e}")
        return False

# --- INICIALIZACIÓN DE ESTADO ---
if 'dfs' not in st.session_state:
    st.session_state.dfs = None

# --- INTERFAZ UI ---
uploaded_files = st.file_uploader("Sube tus archivos XML", type=["xml"], accept_multiple_files=True)

if st.button("Procesar Facturas") and uploaded_files:
    all_ventas = []
    all_productos = []
    all_clientes = []
    
    for uploaded_file in uploaded_files:
        content = uploaded_file.read()
        v, p, c = parse_dte_xml(content)
        if v is not None:
            all_ventas.append(v)
            all_productos.append(p)
            all_clientes.append(c)
    
    if all_ventas:
        df_ventas_all = pd.concat(all_ventas, ignore_index=True)
        df_productos_all = pd.concat(all_productos, ignore_index=True)
        df_clientes_all = pd.concat(all_clientes, ignore_index=True)
        
        proc, skip, added_ventas = save_to_excel(df_ventas_all, df_productos_all, df_clientes_all)

        # Guardar en PostgreSQL (si está habilitado)
        pg_result = None
        if 'db_config' in st.session_state:
            with st.spinner("💾 Guardando en PostgreSQL..."):
                pg_result = save_to_postgresql_wrapper(df_ventas_all, df_productos_all, df_clientes_all)

        # Guardar en estado para que persista tras clics en otros botones
        st.session_state.dfs = {
            "ventas_all": df_ventas_all,
            "productos_all": df_productos_all,
            "clientes_all": df_clientes_all,
            "added_ventas": added_ventas,
            "proc": proc,
            "skip": skip,
            "pg_result": pg_result
        }
        st.success("¡Procesamiento completado!")
    else:
        st.warning("No se pudo extraer información de los archivos subidos.")

# Mostrar resultados y opciones de sincronización si hay datos en memoria
if st.session_state.dfs:
    data = st.session_state.dfs
    col1, col2 = st.columns(2)
    col1.metric("📊 Facturas procesadas con éxito", data["proc"])
    col2.metric("🔄 Facturas duplicadas omitidas", data["skip"])

    # Métricas de PostgreSQL (si está habilitado)
    if data.get("pg_result") is not None:
        pg_result = data["pg_result"]
        st.markdown("### 🐘 PostgreSQL")

        if pg_result['success']:
            pg_col1, pg_col2, pg_col3, pg_col4 = st.columns(4)
            pg_col1.metric("Clientes insertados", pg_result.get('clientes_insertados', 0))
            pg_col2.metric("Clientes actualizados", pg_result.get('clientes_actualizados', 0))
            pg_col3.metric("Ventas insertadas", pg_result.get('ventas_insertadas', 0))
            pg_col4.metric("Productos insertados", pg_result.get('productos_insertados', 0))

            if pg_result.get('ventas_duplicadas', 0) > 0:
                st.info(f"ℹ️ {pg_result['ventas_duplicadas']} ventas duplicadas omitidas en PostgreSQL (consistencia con Excel)")
        else:
            st.warning(f"⚠️ PostgreSQL: {pg_result.get('error', 'Error desconocido')}")
            st.info("Los datos se guardaron correctamente en Excel. PostgreSQL es opcional.")

    if not data["added_ventas"].empty:
        st.subheader("Últimas 5 ventas agregadas")
        st.dataframe(data["added_ventas"].tail(5))
        
        if st.button("🚀 Sincronizar estas nuevas ventas con Google Sheets"):
            sync_to_google_sheets(data["ventas_all"], data["productos_all"], data["clientes_all"])
    else:
        st.info("No se agregaron nuevas facturas (todas estaban duplicadas).")
        
        if st.button("🔄 Sincronizar base de datos completa con Google Sheets"):
            if os.path.exists(EXCEL_FILE):
                df_v = pd.read_excel(EXCEL_FILE, sheet_name="Ventas")
                df_p = pd.read_excel(EXCEL_FILE, sheet_name="Productos")
                df_c = pd.read_excel(EXCEL_FILE, sheet_name="Clientes")
                sync_to_google_sheets(df_v, df_p, df_c)
            else:
                st.warning("No hay datos locales para sincronizar.")

elif not uploaded_files:
    st.info("Por favor, sube al menos un archivo XML.")
    
    
    if os.path.exists(EXCEL_FILE):
        if st.button("🔄 Sincronizar base de datos actual con Google Sheets"):
            df_v = pd.read_excel(EXCEL_FILE, sheet_name="Ventas")
            df_p = pd.read_excel(EXCEL_FILE, sheet_name="Productos")
            df_c = pd.read_excel(EXCEL_FILE, sheet_name="Clientes")
            sync_to_google_sheets(df_v, df_p, df_c)

# --- LÓGICA DE CARGA MASIVA ---
if bulk_folder:
    if st.sidebar.button("📂 Procesar Carpeta Completa"):
        if not os.path.isdir(bulk_folder):
            st.sidebar.error("La ruta no existe o no es una carpeta válida.")
        else:
            xml_files = glob.glob(os.path.join(bulk_folder, "**", "*.xml"), recursive=True)
            if not xml_files:
                st.sidebar.warning("No se encontraron archivos XML en esa carpeta.")
            else:
                st.info(f"Se encontraron {len(xml_files)} archivos XML. Procesando... (esto puede tardar)")
                
                bulk_ventas = []
                bulk_productos = []
                bulk_clientes = []
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                for i, xml_file in enumerate(xml_files):
                     # Actualizar barra cada 5% para no afectar rendimiento
                    if i % 10 == 0:
                        progress = int((i / len(xml_files)) * 100)
                        progress_bar.progress(progress)
                        status_text.text(f"Procesando archivo {i+1} de {len(xml_files)}: {os.path.basename(xml_file)}")
                    
                    try:
                        with open(xml_file, 'r', encoding='utf-8', errors='replace') as f:
                            content = f.read()
                        v, p, c = parse_dte_xml(content)
                        if v is not None:
                            bulk_ventas.append(v)
                            bulk_productos.append(p)
                            bulk_clientes.append(c)
                    except Exception as e:
                        print(f"Error procesando {xml_file}: {e}")

                progress_bar.progress(100)
                status_text.text("¡Procesamiento de archivos completado!")
                
                if bulk_ventas:
                    df_ventas_all = pd.concat(bulk_ventas, ignore_index=True)
                    df_productos_all = pd.concat(bulk_productos, ignore_index=True)
                    df_clientes_all = pd.concat(bulk_clientes, ignore_index=True)
                    
                    st.write("Guardando en Excel...")
                    proc, skip, added_ventas = save_to_excel(df_ventas_all, df_productos_all, df_clientes_all)

                    # Guardar en PostgreSQL (si está habilitado)
                    pg_result = None
                    if 'db_config' in st.session_state:
                        st.write("💾 Guardando en PostgreSQL...")
                        pg_result = save_to_postgresql_wrapper(df_ventas_all, df_productos_all, df_clientes_all)

                    st.success(f"Carga Masiva Completada: {proc} nuevas facturas, {skip} duplicadas ignoradas.")

                    # Guardar en sesión
                    st.session_state.dfs = {
                        "ventas_all": df_ventas_all,
                        "productos_all": df_productos_all,
                        "clientes_all": df_clientes_all,
                        "added_ventas": added_ventas,
                        "proc": proc,
                        "skip": skip,
                        "pg_result": pg_result
                    }
                    st.balloons() # ¡Celebración!
                else:
                    st.warning("No se pudieron extraer datos válidos de los archivos encontrados.")
