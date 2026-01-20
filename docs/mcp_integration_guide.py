import streamlit as st
import json
import os
from pathlib import Path

# Intentar importar el db_manager si está disponible
try:
    import sys
    sys.path.append(str(Path(__file__).parent.parent))
    from database.db_manager import PostgreSQLManager
    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False

st.set_page_config(
    page_title="Guía MCP - Facturas DTE",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 Consultas con Claude vía MCP")

st.info("""
**Model Context Protocol (MCP)** permite consultar la base de datos PostgreSQL de facturas DTE
usando lenguaje natural en español directamente desde Claude Desktop o Claude Code CLI.
""")

# Tab 1: Configuración
tab1, tab2, tab3 = st.tabs(["📖 Guía de Configuración", "💬 Ejemplos", "🔧 Estado DB"])

with tab1:
    st.header("Configuración MCP para Claude Desktop")

    st.markdown("""
    ### Paso 1: Verificar PostgreSQL está corriendo

    Antes de configurar MCP, asegúrate de que:
    - ✅ PostgreSQL está instalado y corriendo
    - ✅ Base de datos `dte_facturas_chile` existe
    - ✅ Usuario `mcp_readonly` existe con permisos SELECT
    - ✅ Puerto 5432 está abierto
    """)

    # Botón para verificar conexión
    if DB_AVAILABLE:
        if st.button("🧪 Probar Conexión PostgreSQL"):
            try:
                db = PostgreSQLManager(
                    host='localhost',
                    port=5432,
                    database='dte_facturas_chile',
                    user='mcp_readonly',
                    password='mcp_readonly_2025'
                )
                stats = db.get_stats()
                db.close()

                st.success("✅ Conexión exitosa a PostgreSQL")

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Facturas", f"{stats.get('ventas', 0):,}")
                with col2:
                    st.metric("Clientes", f"{stats.get('clientes', 0):,}")
                with col3:
                    st.metric("Productos", f"{stats.get('productos', 0):,}")

            except Exception as e:
                st.error(f"❌ Error al conectar: {e}")
                st.warning("Verifica que PostgreSQL esté corriendo y las credenciales sean correctas")
    else:
        st.warning("⚠️ Módulo database.db_manager no disponible. Instala dependencias con `pip install -r requirements.txt`")

    st.markdown("""
    ### Paso 2: Verificar Node.js está instalado

    El servidor MCP de PostgreSQL requiere Node.js (v18 o superior).

    ```bash
    # Verificar versión de Node.js
    node --version
    ```

    Si no está instalado, descárgalo desde: https://nodejs.org/
    """)

    st.markdown("""
    ### Paso 3: Configurar MCP Server en Claude Desktop

    **Ubicación del archivo de configuración**:
    """)

    # Detectar sistema operativo
    if os.name == 'nt':  # Windows
        config_path = os.path.expandvars(r"%APPDATA%\Claude\claude_desktop_config.json")
        st.code(config_path, language="text")
    else:  # macOS/Linux
        config_path = os.path.expanduser("~/Library/Application Support/Claude/claude_desktop_config.json")
        st.code(config_path, language="text")

    st.markdown("""
    **Pasos**:
    1. Abre el archivo `claude_desktop_config.json` en un editor de texto
    2. Si el archivo no existe, créalo con el contenido de abajo
    3. Si ya existe, agrega la configuración de `postgres-dte-facturas` dentro de `mcpServers`
    """)

    # Cargar configuración desde archivo
    config_file_path = Path(__file__).parent / "mcp_config_claude_desktop.json"
    if config_file_path.exists():
        with open(config_file_path, 'r', encoding='utf-8') as f:
            config_content = f.read()
    else:
        config_content = json.dumps({
            "mcpServers": {
                "postgres-dte-facturas": {
                    "command": "npx",
                    "args": [
                        "-y",
                        "@modelcontextprotocol/server-postgres",
                        "postgresql://mcp_readonly:mcp_readonly_2025@localhost:5432/dte_facturas_chile"
                    ],
                    "env": {
                        "PGHOST": "localhost",
                        "PGPORT": "5432",
                        "PGDATABASE": "dte_facturas_chile",
                        "PGUSER": "mcp_readonly",
                        "PGPASSWORD": "mcp_readonly_2025"
                    }
                }
            }
        }, indent=2)

    st.code(config_content, language="json")

    # Botón para copiar configuración
    st.download_button(
        label="📋 Descargar Configuración MCP",
        data=config_content,
        file_name="claude_desktop_config.json",
        mime="application/json",
        help="Descarga este archivo y cópialo a la ubicación indicada arriba"
    )

    st.warning("""
    **⚠️ Importante**: Si ya tienes otros servidores MCP configurados (como `storm-mcp-context7`),
    asegúrate de mantenerlos y solo agregar la nueva entrada `postgres-dte-facturas` dentro de `mcpServers`.
    """)

    st.markdown("""
    ### Paso 4: Reiniciar Claude Desktop

    1. **Cerrar completamente** Claude Desktop (no solo minimizar)
       - Windows: Clic derecho en la bandeja del sistema → Salir
       - macOS: Cmd+Q
    2. **Abrir nuevamente** Claude Desktop
    3. **Verificar** que el servidor MCP está activo:
       - Busca el ícono de herramientas 🔧 en la interfaz
       - Debería mostrar "postgres-dte-facturas (connected)"

    ### Paso 5: ¡Listo para usar!

    Ahora puedes hacer preguntas en lenguaje natural a Claude Desktop o Claude Code CLI:

    ```
    ¿Cuántas facturas hay en total?
    Muéstrame los 5 clientes con mayor facturación
    ¿Cuál es el producto más vendido?
    ```
    """)

with tab2:
    st.header("💬 Ejemplos de Preguntas")

    st.markdown("""
    Una vez configurado MCP, puedes hacer estas preguntas directamente en Claude Desktop o Claude Code CLI.
    Claude ejecutará automáticamente las consultas SQL necesarias.
    """)

    # Función helper para mostrar ejemplos
    def show_example(emoji, title, questions):
        st.markdown(f"### {emoji} {title}")
        for i, q in enumerate(questions):
            with st.expander(f"{emoji} {q}"):
                st.markdown(f"""
                **Pregunta sugerida**:
                ```
                {q}
                ```

                Claude analizará tu pregunta, generará la consulta SQL apropiada,
                la ejecutará en PostgreSQL y te mostrará los resultados formateados.
                """)

    show_example("📊", "Consultas Básicas", [
        "¿Cuántas facturas hay en total?",
        "¿Cuántos clientes tenemos registrados?",
        "¿Cuál es el monto total facturado?",
        "Muéstrame las últimas 10 facturas",
        "¿Cuántos productos únicos vendemos?"
    ])

    show_example("👥", "Análisis de Clientes", [
        "Top 10 clientes por facturación total",
        "Clientes de Santiago",
        "Clientes que compraron en enero 2025",
        "¿Qué cliente tiene la factura más alta?",
        "Clientes que no han comprado en 3 meses"
    ])

    show_example("📦", "Análisis de Productos", [
        "¿Cuál es el producto más vendido?",
        "Top 5 productos por ingresos",
        "Productos vendidos en diciembre 2024",
        "Precio promedio por producto",
        "Productos que solo se vendieron una vez"
    ])

    show_example("📅", "Análisis Temporal", [
        "Ventas por mes del último año",
        "¿Cuál fue el mejor mes de ventas?",
        "Comparar ventas de enero 2024 vs enero 2025",
        "Facturas emitidas hoy",
        "Tendencia de ventas de los últimos 6 meses"
    ])

    show_example("💰", "Análisis Financiero", [
        "Facturación total por mes",
        "Monto promedio por factura",
        "Facturas mayores a $500,000 CLP",
        "IVA recaudado por mes",
        "Total de impuestos adicionales"
    ])

    show_example("🗺️", "Análisis Geográfico", [
        "Ventas por comuna",
        "¿En qué comuna vendemos más?",
        "Top 3 comunas por número de clientes",
        "Facturación promedio por comuna",
        "Distribución de clientes por región"
    ])

    st.markdown("""
    ---
    ### 💡 Consejos para mejores resultados

    1. **Sé específico**: En lugar de "dame datos", pregunta "¿Cuántas facturas hay en enero 2025?"
    2. **Usa contexto**: Claude recuerda la conversación, así que puedes hacer preguntas de seguimiento
    3. **Pide explicaciones**: Agrega "explica cómo lo calculaste" para ver el SQL generado
    4. **Formatos de fecha**: Usa YYYY-MM-DD (ej: 2025-01-15) para fechas específicas
    """)

with tab3:
    st.header("🔧 Estado de la Base de Datos")

    if not DB_AVAILABLE:
        st.error("""
        ❌ No se puede conectar al módulo database.db_manager

        **Solución**:
        1. Asegúrate de que estás en el directorio del proyecto
        2. Instala las dependencias: `pip install -r requirements.txt`
        3. Verifica que PostgreSQL está corriendo
        """)
    else:
        try:
            db = PostgreSQLManager(
                host='localhost',
                port=5432,
                database='dte_facturas_chile',
                user='mcp_readonly',
                password='mcp_readonly_2025'
            )

            stats = db.get_stats()
            db.close()

            st.success("✅ Base de datos PostgreSQL operativa")

            # Métricas principales
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Total Facturas", f"{stats.get('ventas', 0):,}")

            with col2:
                st.metric("Total Clientes", f"{stats.get('clientes', 0):,}")

            with col3:
                st.metric("Total Productos", f"{stats.get('productos', 0):,}")

            # Información de conexión
            st.markdown("### 🔌 Información de Conexión")

            conn_info = {
                "Host": "localhost",
                "Puerto": "5432",
                "Base de Datos": "dte_facturas_chile",
                "Usuario MCP": "mcp_readonly",
                "Permisos": "Solo lectura (SELECT)"
            }

            for key, value in conn_info.items():
                st.text(f"{key}: {value}")

            # Mostrar schema
            with st.expander("📊 Ver Schema de Tablas"):
                st.markdown("""
                ### Tabla: clientes
                - `rut_cliente` (PK): RUT del cliente (VARCHAR)
                - `razon_social`: Nombre del cliente
                - `direccion`: Dirección
                - `comuna`: Comuna
                - `created_at`, `updated_at`: Timestamps

                ### Tabla: ventas
                - `folio` (PK): Número de factura (INTEGER)
                - `fecha`: Fecha de emisión (DATE)
                - `rut_cliente` (FK): Cliente → clientes
                - `monto_neto`: Monto neto (NUMERIC)
                - `iva`: IVA (NUMERIC)
                - `impuesto_adicional`: Impuestos adicionales (NUMERIC)
                - `monto_total`: Total facturado (NUMERIC)
                - `razon_social_receptor`: Nombre del receptor

                ### Tabla: productos
                - `id` (PK): ID del producto (SERIAL)
                - `folio` (FK): Factura asociada → ventas
                - `nombre_producto`: Nombre (TEXT)
                - `cantidad`: Cantidad (NUMERIC)
                - `precio_unitario`: Precio unitario (NUMERIC)
                - `total_linea`: Total línea (NUMERIC)

                ### Vistas Materializadas
                - `resumen_ventas_por_cliente`: Resumen agregado por cliente
                - `productos_mas_vendidos`: Top productos por cantidad y revenue
                - `ventas_mensuales`: Ventas agrupadas por mes
                - `ventas_por_comuna`: Ventas agrupadas por comuna
                """)

            # Test queries
            with st.expander("🧪 Ejecutar Query de Prueba"):
                st.markdown("Prueba ejecutar una consulta SQL directamente:")

                test_query = st.selectbox(
                    "Selecciona una query de prueba:",
                    [
                        "SELECT COUNT(*) as total FROM ventas;",
                        "SELECT COUNT(*) as total FROM clientes;",
                        "SELECT COUNT(*) as total FROM productos;",
                        "SELECT * FROM ventas ORDER BY fecha DESC LIMIT 5;",
                        "SELECT * FROM resumen_ventas_por_cliente LIMIT 10;"
                    ]
                )

                if st.button("▶️ Ejecutar Query"):
                    try:
                        db = PostgreSQLManager(
                            host='localhost',
                            port=5432,
                            database='dte_facturas_chile',
                            user='mcp_readonly',
                            password='mcp_readonly_2025'
                        )

                        # Ejecutar query (solo SELECT permitido)
                        if test_query.strip().upper().startswith('SELECT'):
                            import psycopg2
                            cursor = db.conn.cursor()
                            cursor.execute(test_query)
                            results = cursor.fetchall()
                            columns = [desc[0] for desc in cursor.description]

                            st.success(f"✅ Query ejecutado. Resultados: {len(results)} filas")

                            # Mostrar resultados en tabla
                            if results:
                                import pandas as pd
                                df = pd.DataFrame(results, columns=columns)
                                st.dataframe(df)
                            else:
                                st.info("No se encontraron resultados")

                            cursor.close()
                        else:
                            st.error("❌ Solo se permiten queries SELECT")

                        db.close()

                    except Exception as e:
                        st.error(f"❌ Error al ejecutar query: {e}")

        except Exception as e:
            st.error(f"❌ Error conectando a PostgreSQL: {e}")
            st.markdown("""
            **Posibles soluciones**:
            1. Verifica que PostgreSQL esté corriendo
            2. Verifica las credenciales en el archivo `.env`
            3. Verifica que el puerto 5432 esté abierto
            4. Ejecuta `python setup_database.py` para recrear la BD si es necesario
            """)

# Sidebar con links útiles
st.sidebar.title("📚 Recursos")
st.sidebar.markdown("""
### Documentación
- [CLAUDE.md](../CLAUDE.md) - Documentación del proyecto
- [CLAUDE_MCP.md](../CLAUDE_MCP.md) - Guía completa MCP
- [consultas_sql_ejemplos.md](./consultas_sql_ejemplos.md) - 30+ queries SQL

### Herramientas
- [Claude Desktop](https://claude.ai/download)
- [Model Context Protocol](https://modelcontextprotocol.io)
- [PostgreSQL MCP Server](https://github.com/modelcontextprotocol/servers)

### Configuración Actual
- **DB**: dte_facturas_chile
- **Usuario**: mcp_readonly (solo lectura)
- **Puerto**: 5432
- **Host**: localhost
""")

st.sidebar.info("""
💡 **Tip**: Una vez configurado MCP, puedes hacer preguntas en lenguaje natural directamente en Claude Desktop o Claude Code CLI.

Esta interfaz Streamlit es solo una guía - no es necesaria para usar MCP.
""")

st.sidebar.markdown("---")
st.sidebar.markdown("""
### 🚀 Inicio Rápido

1. Verifica estado en tab "Estado DB" ✅
2. Descarga configuración en tab "Guía" 📋
3. Pega en `claude_desktop_config.json` 📝
4. Reinicia Claude Desktop 🔄
5. ¡Haz preguntas! 💬
""")
