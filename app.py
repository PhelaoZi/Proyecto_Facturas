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

# Importar módulo de chat con Claude API
import anthropic
import atexit
from chat.mcp_server_manager import MCPServerManager
from chat.mcp_client import MCPClient
from chat.chat_handler import (
    initialize_claude_client,
    get_database_schema_context,
    build_system_prompt,
    handle_chat_message,
    format_sql_results_for_display
)

# Importar sistema multi-agente
from chat.agents.coordinator import AgentCoordinator
from chat.orchestration.workflow_engine import WorkflowEngine
from chat.orchestration.response_aggregator import ResponseAggregator
from chat.reports.report_generator import ReportGenerator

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

# Cargar URL de Google Sheets desde .env (si existe)
google_script_url_default = os.getenv("GOOGLE_APPS_SCRIPT_URL", "")
google_script_url = st.sidebar.text_input(
    "URL Apps Script Google Sheets",
    value=google_script_url_default,
    type="password",
    help="Pega aquí la URL de tu Web App de Google Apps Script (o configúrala permanentemente en .env)"
)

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

# --- CONFIGURACIÓN CLAUDE AI ---
st.sidebar.markdown("---")
st.sidebar.header("🤖 Claude AI")

enable_chat = st.sidebar.checkbox("Habilitar Chat con IA", value=False, key="enable_chat", help="Consultar base de datos en lenguaje natural con Claude API")

if enable_chat:
    # Validar que PostgreSQL esté habilitado
    if not enable_postgresql:
        st.sidebar.warning("⚠️ Chat requiere PostgreSQL habilitado")
        enable_chat = False
    else:
        with st.sidebar.expander("⚙️ Configuración Claude API", expanded=False):
            st.markdown("*Necesitas una API key de Anthropic ([obtener aquí](https://console.anthropic.com/))*")

            api_key = st.text_input(
                "API Key de Anthropic",
                value=os.getenv("ANTHROPIC_API_KEY", ""),
                type="password",
                key="claude_api_key_input"
            )

            if api_key:
                st.session_state.claude_api_key = api_key

                if st.button("🔌 Probar API Key", key="test_api_key"):
                    try:
                        with st.spinner("Validando..."):
                            client = initialize_claude_client(api_key)
                            response = client.messages.create(
                                model="claude-sonnet-4-5-20250929",
                                max_tokens=10,
                                messages=[{"role": "user", "content": "ping"}]
                            )
                        st.success("✓ API key válida")
                    except Exception as e:
                        st.error(f"✗ Error: {str(e)}")
            else:
                st.info("💡 Puedes guardar tu API key en `.env` como `ANTHROPIC_API_KEY=sk-ant-...`")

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
        with st.spinner(f"Sincronizando con Google Sheets ({len(df_ventas)} facturas, {len(df_productos)} productos)... Esto puede tardar 5-10 minutos."):
            response = requests.post(google_script_url, json=payload, timeout=600)  # 10 minutos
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
    except requests.exceptions.Timeout:
        st.error(f"""
        ⏱️ **Timeout después de 10 minutos**

        La sincronización tomó demasiado tiempo. Posibles causas:
        - **Demasiados datos** ({len(df_ventas)} facturas, {len(df_productos)} productos)
        - Google Apps Script tiene límite de 6 minutos de ejecución

        **Soluciones:**
        1. **Sincronizar por lotes más pequeños** (recomendado)
        2. Aumentar límite en Google Apps Script (requiere cuenta de pago)
        3. Usar solo Excel y PostgreSQL (Google Sheets es opcional)
        """)
        return False
    except Exception as e:
        st.error(f"Error de conexión: {e}")
        return False

# --- INICIALIZACIÓN DE ESTADO ---
if 'dfs' not in st.session_state:
    st.session_state.dfs = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'schema_context' not in st.session_state:
    st.session_state.schema_context = None

# --- TABS PRINCIPALES ---
tab1, tab2, tab3, tab4 = st.tabs([
    "📄 Procesar Facturas",
    "🤖 Consultar con IA",
    "📊 Análisis Automático",
    "📝 Informes Generados"
])

with tab1:
    # --- INTERFAZ UI PROCESAMIENTO ---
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

with tab2:
    st.header("🤖 Consultar Base de Datos con IA")

    # --- VALIDACIONES PREVIAS ---
    if not enable_chat:
        st.info("👈 Habilita el chat en la barra lateral para comenzar")

        st.markdown("### 📚 Ejemplos de preguntas que podrás hacer:")
        st.markdown("""
        - ¿Cuántas facturas hay en total?
        - ¿Cuál es el cliente con mayor facturación?
        - Muestra las ventas del último mes
        - ¿Cuál es el producto más vendido?
        - Dame las facturas mayores a $500,000
        - Top 10 clientes por número de compras
        - Ventas por comuna
        """)
        st.stop()

    if 'claude_api_key' not in st.session_state:
        st.warning("⚠️ Configura tu API key de Claude en la barra lateral")
        st.stop()

    if 'db_config' not in st.session_state:
        st.error("❌ PostgreSQL debe estar configurado y habilitado")
        st.stop()

    # --- INICIALIZACIÓN LAZY DE MCP ---
    if 'mcp_server' not in st.session_state:
        st.info("⏳ Iniciando servidor MCP PostgreSQL (puede tardar 30-60 segundos la primera vez)...")

        with st.spinner("🚀 Descargando paquetes npm e iniciando servidor..."):
            try:
                server_manager = MCPServerManager(
                    pg_host=st.session_state.db_config['host'],
                    pg_port=st.session_state.db_config['port'],
                    pg_database=st.session_state.db_config['database'],
                    pg_user=st.session_state.db_config['user'],
                    pg_password=st.session_state.db_config['password']
                )

                if not server_manager.start():
                    st.error("❌ No se pudo iniciar el servidor MCP. Verifica que Node.js esté instalado.")
                    st.markdown("[Descargar Node.js](https://nodejs.org/)")
                    st.stop()

                mcp_client = MCPClient(server_manager)
                mcp_client.initialize()

                st.session_state.mcp_server = server_manager
                st.session_state.mcp_client = mcp_client

                st.success("✓ Servidor MCP iniciado correctamente")
            except Exception as e:
                st.error(f"❌ Error al iniciar MCP: {str(e)}")
                if "timed out" in str(e).lower():
                    st.warning("💡 El servidor tardó demasiado en responder. Esto puede pasar la primera vez.")
                    st.markdown("**Soluciones:**")
                    st.markdown("- Verifica tu conexión a internet (npm descarga paquetes)")
                    st.markdown("- Recarga la página y vuelve a intentar")
                    st.markdown("- Verifica que PostgreSQL esté accesible")
                st.stop()

    # --- CARGAR SCHEMA CONTEXT (solo una vez) ---
    if st.session_state.schema_context is None:
        with st.spinner("📊 Cargando esquema de base de datos..."):
            try:
                st.session_state.schema_context = get_database_schema_context(st.session_state.db_config)
            except Exception as e:
                st.error(f"❌ Error al cargar esquema: {str(e)}")
                st.stop()

    # --- DISPLAY CHAT HISTORY ---
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            # Mostrar resultados SQL si existen
            if message.get("sql_results"):
                for idx, result in enumerate(message["sql_results"]):
                    st.dataframe(result["dataframe"], width="stretch")

                    with st.expander(f"📝 Ver SQL #{idx+1}"):
                        st.code(result["sql"], language="sql")

    # --- USER INPUT ---
    if user_input := st.chat_input("Escribe tu pregunta sobre las facturas..."):
        # Agregar mensaje del usuario
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_input
        })

        # Display mensaje del usuario inmediatamente
        with st.chat_message("user"):
            st.markdown(user_input)

        # Procesar con Claude
        with st.chat_message("assistant"):
            with st.spinner("🤔 Analizando..."):
                try:
                    # Llamar al handler
                    response, updated_history, metadata = handle_chat_message(
                        user_message=user_input,
                        chat_history=st.session_state.chat_history[:-1],  # Sin el último mensaje del usuario
                        mcp_client=st.session_state.mcp_client,
                        claude_client=initialize_claude_client(st.session_state.claude_api_key),
                        system_prompt=build_system_prompt(st.session_state.schema_context),
                        max_iterations=5
                    )

                    # Mostrar respuesta
                    st.markdown(response)

                    # Procesar y mostrar resultados SQL
                    sql_results = []
                    for idx, sql_info in enumerate(metadata.get("sql_executed", [])):
                        try:
                            df, meta = format_sql_results_for_display(
                                sql_info["sql"],
                                sql_info["result"]
                            )

                            st.dataframe(df, width="stretch")
                            sql_results.append({
                                "sql": sql_info["sql"],
                                "dataframe": df
                            })

                            with st.expander(f"📝 Ver SQL #{idx+1}"):
                                st.code(sql_info["sql"], language="sql")
                        except Exception as e:
                            st.error(f"Error al formatear resultados: {str(e)}")

                    # Agregar respuesta al historial
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": response,
                        "sql_results": sql_results
                    })

                    # Mostrar métricas de uso (colapsado)
                    with st.expander("📊 Métricas de uso (API)"):
                        tokens = metadata.get("tokens_used", {})
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Tokens de entrada", tokens.get("input", 0))
                        col2.metric("Tokens de salida", tokens.get("output", 0))
                        col3.metric("Total", tokens.get("total", 0))

                        # Costo aproximado (Claude Sonnet 4.5)
                        cost_input = tokens.get("input", 0) * 0.003 / 1000  # $3 por millón
                        cost_output = tokens.get("output", 0) * 0.015 / 1000  # $15 por millón
                        st.caption(f"Costo estimado: ${cost_input + cost_output:.4f} USD")

                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": f"Lo siento, ocurrió un error: {str(e)}"
                    })

    # --- BOTONES DE UTILIDAD ---
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        if st.button("🗑️ Limpiar conversación", key="clear_chat"):
            st.session_state.chat_history = []
            st.rerun()

    with col2:
        if st.button("🔄 Reiniciar servidor MCP", key="restart_mcp"):
            if 'mcp_server' in st.session_state:
                st.session_state.mcp_server.restart()
                st.success("Servidor reiniciado")

with tab3:
    st.header("📊 Análisis Automático Multi-Agente")

    # --- VALIDACIONES PREVIAS ---
    if not enable_chat:
        st.info("👈 Habilita el Chat con IA en la barra lateral para usar análisis automático")
        st.markdown("### ¿Qué es el Análisis Automático?")
        st.markdown("""
        El sistema multi-agente ejecuta **workflows predefinidos** que combinan múltiples agentes
        especializados para proporcionar análisis financiero profundo:

        - **SQL Specialist**: Extrae datos precisos de PostgreSQL
        - **Descriptive Analytics**: Genera estadísticas descriptivas
        - **EDA Specialist**: Descubre patrones ocultos y correlaciones
        - **Insights Generator**: Traduce datos a decisiones de negocio accionables

        **Workflows disponibles:**
        - 📅 Informe Mensual Ejecutivo
        - 👤 Análisis de Cliente Específico
        - 📦 Evaluación de Productos
        - 📈 Análisis de Ventas por Período
        - 🏆 Top Clientes
        """)
        st.stop()

    if 'claude_api_key' not in st.session_state or 'db_config' not in st.session_state:
        st.warning("⚠️ Configura Claude API y PostgreSQL en la barra lateral")
        st.stop()

    # --- INICIALIZACIÓN DE COORDINADOR ---
    if 'coordinator' not in st.session_state:
        with st.spinner("🚀 Inicializando sistema multi-agente..."):
            try:
                # Asegurar que MCP esté iniciado
                if 'mcp_client' not in st.session_state:
                    st.error("❌ MCP no está iniciado. Ve al Tab 2 primero para inicializarlo.")
                    st.stop()

                coordinator = AgentCoordinator(
                    api_key=st.session_state.claude_api_key,
                    mcp_client=st.session_state.mcp_client
                )

                workflow_engine = WorkflowEngine(coordinator)
                aggregator = ResponseAggregator()
                report_generator = ReportGenerator()

                st.session_state.coordinator = coordinator
                st.session_state.workflow_engine = workflow_engine
                st.session_state.aggregator = aggregator
                st.session_state.report_generator = report_generator

                st.success("✓ Sistema multi-agente inicializado")
            except Exception as e:
                st.error(f"❌ Error al inicializar: {str(e)}")
                st.stop()

    # --- SELECTOR DE WORKFLOW ---
    st.markdown("### Selecciona un análisis predefinido")

    workflows = st.session_state.workflow_engine.list_workflows()

    workflow_options = {
        "exploratory": "🔬 Análisis Exploratorio Completo (personalizado)",
        "monthly_report": "📅 Informe Mensual Ejecutivo",
        "client_deep_dive": "👤 Análisis de Cliente Específico",
        "product_performance": "📦 Evaluación de Productos",
        "sales_analysis": "📈 Análisis de Ventas por Período",
        "top_customers": "🏆 Top Clientes"
    }

    selected_workflow = st.selectbox(
        "Tipo de análisis",
        options=list(workflow_options.keys()),
        format_func=lambda x: workflow_options[x]
    )

    # Mostrar descripción del workflow
    if selected_workflow != "exploratory":
        workflow_info = workflows.get(selected_workflow, {})
        st.info(f"**Descripción:** {workflow_info.get('description', 'N/A')}")
        st.caption(f"⏱️ Tiempo estimado: {workflow_info.get('estimated_time', 'N/A')}")

    # --- PARÁMETROS ESPECÍFICOS ---
    params = {}

    if selected_workflow == "exploratory":
        question = st.text_area(
            "¿Qué quieres analizar?",
            placeholder="Ej: Análisis completo de ventas del último trimestre",
            height=100
        )
        params["question"] = question
    elif selected_workflow == "client_deep_dive":
        rut_cliente = st.text_input(
            "RUT del Cliente",
            placeholder="12345678-9"
        )
        params["rut_cliente"] = rut_cliente
    elif selected_workflow == "sales_analysis":
        col1, col2 = st.columns(2)
        with col1:
            fecha_inicio = st.date_input("Fecha inicio")
        with col2:
            fecha_fin = st.date_input("Fecha fin")
        params["fecha_inicio"] = str(fecha_inicio)
        params["fecha_fin"] = str(fecha_fin)

    # --- BOTÓN DE EJECUCIÓN ---
    if st.button("🚀 Ejecutar Análisis", type="primary", key="run_analysis"):
        # Validar parámetros
        if selected_workflow == "exploratory" and not params.get("question"):
            st.error("Por favor ingresa una pregunta")
            st.stop()
        elif selected_workflow == "client_deep_dive" and not params.get("rut_cliente"):
            st.error("Por favor ingresa el RUT del cliente")
            st.stop()

        with st.spinner("🧠 Ejecutando análisis multi-agente... Esto puede tardar 1-3 minutos."):
            try:
                # Ejecutar workflow
                if selected_workflow == "exploratory":
                    result = st.session_state.coordinator.analyze_question(
                        params["question"],
                        workflow_type="exploratory"
                    )
                else:
                    result = st.session_state.workflow_engine.execute_workflow(
                        selected_workflow,
                        params if selected_workflow in ["client_deep_dive", "sales_analysis"] else None
                    )

                # Agregar resultado (convertir estructura de workflow a estructura de análisis)
                if selected_workflow != "exploratory" and "analysis" in result:
                    aggregated = st.session_state.aggregator.aggregate_exploratory_analysis(result["analysis"])
                else:
                    aggregated = st.session_state.aggregator.aggregate_exploratory_analysis(result)

                # Guardar en session_state para Tab 4
                if 'analysis_results' not in st.session_state:
                    st.session_state.analysis_results = []

                st.session_state.analysis_results.append({
                    "timestamp": datetime.now(),
                    "workflow": selected_workflow,
                    "aggregated": aggregated,
                    "raw_result": result
                })

                st.success("✓ Análisis completado exitosamente")

                # --- MOSTRAR RESULTADOS ---
                if aggregated.get("type") == "error":
                    st.error(f"❌ Error: {aggregated.get('error')}")
                else:
                    # Tabs para diferentes secciones
                    result_tabs = st.tabs([
                        "📋 Resumen",
                        "📊 Métricas",
                        "🔍 Hallazgos",
                        "💡 Recomendaciones",
                        "🔧 Detalles"
                    ])

                    sections = aggregated.get("sections", {})

                    with result_tabs[0]:
                        st.markdown("## Resumen Ejecutivo")
                        if "executive_summary" in sections:
                            exec_summary = sections["executive_summary"]
                            st.markdown(exec_summary.get("content", "N/A"))

                            if "priority_insights" in exec_summary and exec_summary["priority_insights"]:
                                st.markdown("### Insights Clave")
                                for insight in exec_summary["priority_insights"][:3]:
                                    impacto = insight.get("impacto", "medio")
                                    impacto_emoji = {"alto": "🔴", "medio": "🟡", "bajo": "🟢"}.get(impacto, "⚪")
                                    st.markdown(f"{impacto_emoji} **{insight.get('titulo', 'N/A')}**")
                                    st.markdown(f"> {insight.get('descripcion', 'N/A')}")

                    with result_tabs[1]:
                        st.markdown("## Métricas Principales")
                        if "key_metrics" in sections:
                            metrics = sections["key_metrics"]
                            if "financial_metrics" in metrics:
                                st.markdown("### Métricas Financieras")
                                fm = metrics["financial_metrics"]
                                for key, value in fm.items():
                                    st.metric(key.replace("_", " ").title(), f"{value:,.2f}" if isinstance(value, float) else value)

                    with result_tabs[2]:
                        st.markdown("## Hallazgos Clave")
                        if "key_findings" in sections:
                            findings = sections["key_findings"]
                            if "findings" in findings and findings["findings"]:
                                for finding in findings["findings"]:
                                    with st.expander(f"🔹 {finding.get('titulo', 'N/A')}"):
                                        st.markdown(finding.get('descripcion', 'N/A'))

                    with result_tabs[3]:
                        st.markdown("## Recomendaciones")
                        if "recommendations" in sections:
                            recs = sections["recommendations"]
                            if "actions" in recs and recs["actions"]:
                                for rec in recs["actions"]:
                                    priority = rec.get("priority", "mediano_plazo")
                                    priority_emoji = {
                                        "inmediata": "🔴",
                                        "corto_plazo": "🟡",
                                        "mediano_plazo": "🟢"
                                    }.get(priority, "⚪")
                                    st.markdown(f"{priority_emoji} **{rec.get('insight_title', 'N/A')}**")
                                    st.markdown(f"**Acción:** {rec.get('action', 'N/A')}")

                    with result_tabs[4]:
                        st.markdown("## Detalles Técnicos")
                        if "technical_details" in sections:
                            tech = sections["technical_details"]
                            if "sql_query" in tech:
                                st.markdown("### SQL Ejecutado")
                                st.code(tech["sql_query"], language="sql")

                        # Métricas de costo
                        meta = aggregated.get("metadata", {})
                        if meta:
                            st.markdown("### Métricas de Uso")
                            col1, col2, col3 = st.columns(3)
                            col1.metric("Costo", f"${meta.get('total_cost_usd', 0):.4f} USD")
                            col2.metric("Tokens", f"{meta.get('total_tokens', 0):,}")
                            if meta.get("data_shape"):
                                col3.metric("Datos analizados", f"{meta['data_shape'][0]:,} filas")

            except Exception as e:
                st.error(f"❌ Error durante el análisis: {str(e)}")
                import traceback
                with st.expander("Ver detalles del error"):
                    st.code(traceback.format_exc())

with tab4:
    st.header("📝 Informes Generados")

    if 'analysis_results' not in st.session_state or len(st.session_state.analysis_results) == 0:
        st.info("No hay informes generados aún. Ve al Tab 3 para ejecutar análisis.")
        st.stop()

    st.markdown(f"**Total de análisis guardados:** {len(st.session_state.analysis_results)}")

    # Selector de análisis
    analysis_options = {}
    for idx, analysis in enumerate(reversed(st.session_state.analysis_results)):
        timestamp = analysis["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
        workflow = analysis["workflow"]
        analysis_options[idx] = f"{timestamp} - {workflow_options.get(workflow, workflow)}"

    selected_idx = st.selectbox(
        "Selecciona un análisis",
        options=list(analysis_options.keys()),
        format_func=lambda x: analysis_options[x]
    )

    selected_analysis = list(reversed(st.session_state.analysis_results))[selected_idx]

    # Generar informe
    report_type = st.radio(
        "Tipo de informe",
        options=["executive", "full"],
        format_func=lambda x: "📋 Resumen Ejecutivo" if x == "executive" else "📄 Informe Completo",
        horizontal=True
    )

    if st.button("📝 Generar Informe", key="generate_report"):
        with st.spinner("Generando informe..."):
            try:
                aggregated = selected_analysis["aggregated"]

                if report_type == "executive":
                    report_md = st.session_state.report_generator.generate_executive_report(aggregated)
                else:
                    report_md = st.session_state.report_generator.generate_full_report(aggregated)

                # Mostrar informe
                st.markdown("---")
                st.markdown(report_md)

                # Botón de descarga
                st.download_button(
                    label="💾 Descargar Informe (Markdown)",
                    data=report_md,
                    file_name=f"informe_{selected_analysis['workflow']}_{selected_analysis['timestamp'].strftime('%Y%m%d_%H%M%S')}.md",
                    mime="text/markdown"
                )

            except Exception as e:
                st.error(f"❌ Error al generar informe: {str(e)}")

    # Botón para limpiar historial
    st.markdown("---")
    if st.button("🗑️ Limpiar Historial de Análisis"):
        st.session_state.analysis_results = []
        st.rerun()

# --- CLEANUP ON EXIT ---
def cleanup_mcp():
    """Detener servidor MCP cuando se cierra la app."""
    if 'mcp_server' in st.session_state:
        try:
            st.session_state.mcp_server.stop()
        except Exception:
            pass

atexit.register(cleanup_mcp)
