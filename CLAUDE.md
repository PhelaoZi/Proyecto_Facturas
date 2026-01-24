# CLAUDE.md - Procesador de Facturas DTE (SII Chile)

> **For Claude Code**: This file provides essential context about the Chilean tax invoice processing application. Read this first to understand the architecture, data model, and key technical patterns before making changes.

---

## Project Overview

**Streamlit-based ETL application** for processing Chilean electronic tax documents (DTEs) from the SII (Servicio de Impuestos Internos). The app extracts structured data from XML files, implements deduplication logic, and persists to local Excel with optional Google Sheets synchronization.

**Target users**: Chilean businesses processing electronic invoices locally (no cloud deployment).

**Technology stack**: Streamlit + Pandas + openpyxl + XML parsing + optional Google Apps Script integration.

---

## Quick Start Commands

### Installation and Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run app.py
```

### Testing
```bash
# Run unit tests for XML parsing
python test_parsing.py

# Probar sistema multi-agente
python scripts/test_multi_agent_system.py

# Probar integración MCP
python scripts/tests/test_mcp_detallado.py

# Validar configuración completa del sistema
python verificar_sistema.py
```

### Processing Invoices
**Single/Multiple uploads**: Use the file uploader in the Streamlit UI to upload `.xml` files, then click "Procesar Facturas".

**Bulk processing**: Configure the folder path in the sidebar, then click "📂 Procesar Carpeta Completa" to recursively scan and process all XML files.

---

## Architecture & Data Flow

### Multi-Layer Architecture

```
[UI Layer (Streamlit)]
  - Tab 0: Procesar Facturas (XML → DataFrames)
  - Tab 1: Visualizar Datos (Dashboard)
  - Tab 2: Chat Inteligente (NUEVO - Consultas en lenguaje natural)
  - Tab 3: Análisis Multi-Agente (NUEVO - Workflows predefinidos)
  - Tab 4: Informes Generados (NUEVO - Reportes Markdown/PDF)
        ↓
[Chat System Layer] (NUEVO)
  - Chat Handler → Claude API (via Anthropic SDK)
  - MCP Client → MCP Server (npx @modelcontextprotocol/server-postgres)
  - AgentCoordinator → 4 Agentes especializados
  - WorkflowEngine → Workflows predefinidos
  - ReportGenerator → Markdown/PDF
        ↓
[Business Logic]
  - parse_dte_xml()              → Extracts data from SII XML
  - save_to_excel()              → Implements deduplication + persistence
  - save_to_postgresql_wrapper() → PostgreSQL persistence (ACTUALIZADO)
  - sync_to_google_sheets()      → Optional remote sync
        ↓
[Persistence Layer]
  - base_datos_ventas.xlsx (3 normalized sheets)
  - PostgreSQL (dte_facturas_chile) - 3 tables + 4 materialized views
  - Google Sheets (optional via webhook)
```

### Data Model (Relational Design)

Three normalized tables with referential integrity:

#### 1. VENTAS (Sales Header)
- **Primary Key**: `Folio` (invoice number, unique)
- **Foreign Key**: `RUT_Cliente` → references CLIENTES
- **Columns**: Fecha, Monto_Neto, IVA, Impuesto_Adicional, Monto_Total, Razon_Social_Receptor
- **Deduplication**: Skip entire invoice if Folio exists

#### 2. PRODUCTOS (Product Line Items)
- **Composite Key**: Folio + implicit line number
- **Foreign Key**: `Folio` → references VENTAS
- **Columns**: Nombre_Producto, Cantidad, Precio_Unitario, Total_Linea
- **Deduplication**: Only add if parent Folio is new

#### 3. CLIENTES (Client Master)
- **Primary Key**: `RUT_Cliente` (Chilean tax ID)
- **Columns**: Razon_Social, Direccion, Comuna
- **Deduplication**: Update address/commune if RUT exists (UPSERT behavior)

**Relationship**: 1 VENTA → N PRODUCTOS, N VENTAS → 1 CLIENTE

---

## XML Parsing Implementation (app.py:27-113)

### SII DTE Namespace Handling
Chilean DTE XML uses namespace: `http://www.sii.cl/SiiDte`

The parser searches for `<DTE>` elements with and without namespace:
```python
dtes = root.findall(".//{http://www.sii.cl/SiiDte}DTE")
if not dtes:
    dtes = root.findall(".//DTE")  # Fallback for non-namespaced
```

### XML Structure Expected
```
<SetDTE> or root
  └─ <DTE> (multiple)
      └─ <Documento>
          ├─ <Encabezado>
          │   ├─ <IdDoc> (Folio, FchEmis)
          │   ├─ <Emisor>
          │   ├─ <Receptor> (RUTRecep, RznSocRecep, DirRecep, CmnaRecep)
          │   └─ <Totales> (MntNeto, IVA, MntTotal, ImptoReten)
          └─ <Detalle> (multiple line items)
              ├─ <NmbItem>
              ├─ <QtyItem>
              ├─ <PrcItem>
              └─ <MontoItem>
```

### Encoding & Malformed XML Fixes

**Encoding detection** (app.py:29-33):
```python
# Attempts UTF-8 first, falls back to Latin-1
try:
    file_contents = file_contents.decode('utf-8')
except UnicodeDecodeError:
    file_contents = file_contents.decode('latin-1', errors='replace')
```

**Ampersand fixing** (app.py:36-38):
```python
# Common issue in real-world SII DTEs: unescaped '&' in company names
file_contents = re.sub(r'&(?!(amp|lt|gt|apos|quot);)', '&amp;', file_contents)
```

### Impuesto Adicional Calculation
Not a direct tag—must sum all `<MontoImp>` within `<ImptoReten>` elements (app.py:76-79):
```python
imp_adicional = 0
imptos_reten = totales.findall("ImptoReten")
for imp in imptos_reten:
    imp_adicional += float(imp.findtext("MontoImp") or 0)
```

---

## Deduplication Strategy (app.py:116-161)

### Folio-Based Deduplication (Ventas & Productos)
```python
existing_folios = set(df_ventas_old["Folio"])
df_ventas_to_add = df_ventas_new[~df_ventas_new["Folio"].isin(existing_folios)]
df_productos_to_add = df_productos_new[~df_productos_new["Folio"].isin(existing_folios)]
```

**Logic**:
- If invoice Folio already exists → skip entire invoice (header + all products)
- If Folio is new → append to both Ventas and Productos tables
- **Counts reported**: `processed_count` (new), `skipped_count` (duplicates)

### RUT-Based Updates (Clientes)
```python
df_clientes_combined = pd.concat([df_clientes_old, df_clientes_new], ignore_index=True)
df_clientes_updated = df_clientes_combined.drop_duplicates(subset=["RUT_Cliente"], keep="last")
```

**Logic**:
- UPSERT behavior: if RUT exists, keep the most recent record (from new data)
- This ensures addresses/communes are updated if client info changes
- **No skipped count for clients** (always merged)

### Excel Persistence Pattern
1. Load existing Excel file if it exists (`openpyxl` engine, mode `'a'` for reading sheets)
2. Apply deduplication filters
3. Concatenate old + new dataframes
4. Overwrite entire file with 3 sheets (`mode='w'`): Ventas, Productos, Clientes

---

## Google Sheets Integration (app.py:163-192)

### Configuration
- **URL input**: User pastes Google Apps Script "Web App" deployment URL in sidebar (type `password` to hide)
- **Access requirement**: Script must be deployed with access set to "Anyone" (not just domain)

### Payload Structure
JSON with three arrays (records-oriented DataFrames):
```python
payload = {
    "ventas": df_ventas.to_dict(orient="records"),
    "productos": df_productos.to_dict(orient="records"),
    "clientes": df_clientes.to_dict(orient="records")
}
```

### Error Handling
- **404**: Invalid URL (common mistake: using script editor URL instead of `/exec` deployment URL)
- **401/403**: Access not configured as "Anyone" in Apps Script settings
- **Timeout**: 120 seconds (configurable, large historical uploads can take 1-2 minutes)
- **Response validation**: Checks if response text contains "Error" string from script

### Sync Triggers
1. **After processing new invoices**: Button to sync only the new batch
2. **Manual full sync**: Button to upload entire local Excel database when no new invoices added

---

## Testing Approach

### Unit Tests (test_parsing.py)
**Purpose**: Validate XML parsing logic independently from Streamlit UI.

**Test file location**: Hardcoded path at line 73:
```python
xml_path = r"c:\Users\Usuario\Desktop\Proyecto_Facturas\facturas.xml"
```
**To adapt**: Change path to your sample DTE XML file before running.

**Test validates**:
- DTE count detection
- DataFrame structure (columns match expected schema)
- Record counts (ventas, productos, unique clients)
- Prints head() of each table for manual inspection

**Run with**: `python test_parsing.py`

---

## Important Constraints & Context

### Chilean Tax System Specifics
- **SII**: Servicio de Impuestos Internos (Chilean IRS)
- **DTE**: Documento Tributario Electrónico (legally valid e-invoice)
- **RUT**: Rol Único Tributario (unique taxpayer ID, format: 12345678-9)
- **Folio**: Sequential invoice number assigned by SII, guaranteed unique per issuer

### Localization
- **Language**: All UI text, variable names, and comments in Spanish
- **Currency**: Chilean Pesos (CLP, no decimals for currency formatting)
- **Date format**: YYYY-MM-DD (ISO 8601, as provided by SII XML)

### Deployment Model
- **Local-only**: No cloud hosting, runs on user's Windows machine
- **No Git repository**: Flat file structure, Excel-based persistence
- **Single-user**: No concurrent access considerations
- **Offline-capable**: Google Sheets sync is optional, app works fully offline

### Performance Notes
- **Bulk processing**: Can handle 1000+ XML files (app.py:286-332)
- **Progress indicator**: Updates every 10 files to avoid UI lag
- **Memory efficiency**: Processes files sequentially, not loading all into memory at once
- **Session state**: Uses `st.session_state` to persist results across Streamlit reruns

### Chat System Specifics (NUEVO)
- **Claude API**: Uses Sonnet 4.5 (model ID: `claude-sonnet-4-5-20250929`)
- **MCP Protocol**: Anthropic's Model Context Protocol for tool use
- **Costs**: ~$0.003 per 1K input tokens, ~$0.015 per 1K output tokens (Sonnet 4.5 pricing)
- **Limits & Safety**:
  - SQL queries limited to 1000 rows (configurable safety limit)
  - Read-only user (`mcp_readonly`) - no INSERT/UPDATE/DELETE/DROP
  - Timeout: 30 seconds per SQL query execution
  - MCP server restart automático en caso de failure
- **Offline Requirements**: Requires internet connection for Claude API calls (MCP server runs locally)
- **Languages**: UI and prompts in Spanish, SQL queries in English, results formatted in Spanish
- **Multi-Agent Execution**: Sequential execution (not parallel) to maintain context between agents

---

## Key Files Reference

| File | Lines | Purpose |
|------|-------|---------|
| `app.py` | **1046** | Main application (UI + 5 tabs + business logic + persistence) |
| `chat/chat_handler.py` | 475 | Chat orchestration (user ↔ Claude API ↔ MCP) |
| `chat/agents/coordinator.py` | 451 | Multi-agent coordinator and workflow execution |
| `chat/mcp_client.py` | 309 | MCP JSON-RPC 2.0 client |
| `chat/agents/eda_specialist.py` | 356 | Exploratory data analysis agent |
| `chat/agents/insights_generator.py` | 347 | Insights and recommendations agent |
| `chat/reports/report_generator.py` | 338 | Report generation (Markdown/PDF/HTML) |
| `chat/orchestration/memory_manager.py` | 332 | Conversational memory management |
| `chat/reports/markdown_formatter.py` | 324 | Markdown formatting utilities |
| `chat/agents/descriptive_analytics.py` | 321 | Descriptive statistics agent |
| `chat/orchestration/workflow_engine.py` | 307 | Predefined workflow execution engine |
| `chat/agents/sql_specialist.py` | 290 | SQL query generation agent (SELECT-only) |
| `chat/orchestration/response_aggregator.py` | 278 | Multi-agent result aggregation |
| `chat/mcp_server_manager.py` | 246 | MCP server lifecycle management |
| `chat/agents/base_agent.py` | 181 | Abstract base class for all agents |
| `database/db_manager.py` | 433 | PostgreSQL connection and operations |
| `setup_database.py` | 423 | Interactive database setup script |
| `docs/mcp_integration_guide.py` | 438 | Interactive MCP setup UI (Streamlit) |
| `scripts/test_multi_agent_system.py` | 314 | Multi-agent system validation tests |
| `test_parsing.py` | 96 | Unit tests for XML parsing |
| `requirements.txt` | 7 | Dependencies (streamlit, pandas, openpyxl, requests, psycopg2, dotenv, anthropic) |
| `base_datos_ventas.xlsx` | Dynamic | Local Excel database (3 sheets) |
| `CLAUDE.md` | ~1400 | This file - Complete project documentation |

---

## Common Development Tasks

### Adding a new field to Ventas table
1. Update extraction in `parse_dte_xml()` (lines 83-92)
2. Update DataFrame columns in deduplication logic `save_to_excel()` (lines 127-128 for empty DataFrame creation)
3. No schema migration needed (Excel is schema-less, just add column)

### Handling new DTE document types
- Current implementation is document-type agnostic (parses any DTE)
- To filter specific types: Check `<IdDoc><TipoDTE>` (33=Factura Electrónica, 34=Factura Exenta, etc.)

### Debugging parsing failures
- Enable debug mode by adding `print(ET.tostring(root))` after line 41
- Check for namespace mismatches in XML structure
- Verify encoding with `chardet` library if UTF-8/Latin-1 both fail

### Modifying deduplication logic
- **Folio uniqueness**: Lines 135-140 in `save_to_excel()`
- **RUT updates**: Lines 145-149 in `save_to_excel()`
- **To change PK logic**: Modify DataFrame filtering conditions

### Adding a new agent to the Chat System
1. Create agent class in `chat/agents/` inheriting from `BaseAgent`
2. Implement `get_system_prompt()` method with specialized prompt
3. Implement `execute(question, context)` method with agent logic
4. Register agent in `AgentCoordinator.__init__()` method
5. Add to workflow sequence in coordinator if needed

**Example**:
```python
from chat.agents.base_agent import BaseAgent

class NewSpecializedAgent(BaseAgent):
    def __init__(self, api_key, model):
        super().__init__(api_key, model, agent_name="new_specialized")

    def get_system_prompt(self) -> str:
        return "You are a specialized agent for [specific task]..."

    def execute(self, question: str, context: Dict) -> Dict:
        # Agent-specific logic
        result = self._call_claude_api(question, context)
        return {"result": result, "metadata": {...}}
```

### Adding a new workflow to Workflow Engine
1. Define workflow in `WorkflowEngine.WORKFLOWS` dict with metadata
2. Implement `execute_{workflow_name}()` method in WorkflowEngine
3. Specify required parameters (nombre, tipo, validación)
4. Add estimated time and output type
5. Add to UI dropdown in `app.py` Tab 3 (líneas ~760-800)

**Example**:
```python
# In workflow_engine.py
WORKFLOWS = {
    "my_new_workflow": {
        "name": "Mi Nuevo Workflow",
        "description": "Descripción del workflow",
        "estimated_time": "1-2 minutos",
        "requires_params": True,
        "params": ["param1", "param2"],
        "output_type": "analysis"
    }
}

def execute_my_new_workflow(self, params: Dict) -> Dict:
    # Workflow logic using coordinator
    result = self.coordinator.analyze_question(
        question=f"Analizar {params['param1']}",
        workflow_type="exploratory"
    )
    return result
```

### Debugging chat system issues
- **Check MCP server logs**: `st.session_state.mcp_server.get_logs()` in Streamlit
- **Enable debug mode**: Set logging level to DEBUG in chat_handler.py
- **Verify API key**: Test connection with simple prompt in Tab 2
- **Inspect system prompt**: Print output of `build_system_prompt()` function
- **Check SQL queries**: Expand "Detalles Técnicos" tab in Tab 3 results
- **Monitor tokens**: Review metadata in response to avoid exceeding limits
- **MCP connection**: Restart MCP server button in Tab 2 if connection fails

---

## Chat System Architecture (NEW)

### Overview

Sistema de chat conversacional que permite consultas en lenguaje natural sobre las facturas DTE. Integra Claude API con PostgreSQL vía Model Context Protocol (MCP) para análisis inteligente de datos.

**Key Features:**
- ✅ Consultas en español sobre base de datos PostgreSQL
- ✅ 6 agentes especializados con coordinación inteligente
- ✅ Workflows predefinidos (client_deep_dive, sales_analysis, product_performance, etc)
- ✅ Generación automática de reportes (Markdown/PDF)
- ✅ Historial conversacional con memoria contextual
- ✅ Métricas de costo y uso de API en tiempo real

### Architecture Diagram

```
[User Input] → [Chat Handler] → [Claude API (Sonnet 4.5)]
                     ↓                      ↓
             [System Prompt]         [Tool Calls]
             (DB Schema context)           ↓
                                   [MCP Client (JSON-RPC 2.0)]
                                           ↓
                                   [MCP Server] ← npx (subprocess)
                                           ↓
                                   [PostgreSQL] ← mcp_readonly user
                                           ↓
                                   [Results] → Formatted DataFrames
```

### Core Components

#### chat/chat_handler.py (475 líneas)
**Purpose**: Orquesta la conversación entre usuario, Claude API, y MCP

**Main Functions**:
- `initialize_claude_client(api_key)` - Inicializa cliente Anthropic
- `get_database_schema_context(db_config)` - Extrae schema PostgreSQL para system prompt
- `build_system_prompt(schema_context)` - Construye prompt con contexto completo de BD
- `handle_chat_message(user_message, history, mcp_client, ...)` - Procesa mensaje del usuario
- `format_sql_results_for_display(sql, results)` - Formatea resultados SQL como pandas DataFrame

**Features**:
- Conversación multi-turno con historial persistente
- Detección automática de tool calls (`query_postgres`)
- Ejecución de SQL vía MCP con validación
- Formateo de resultados en español
- Manejo de errores robusto con retry logic

**Integration Pattern**: Claude API + MCP tools + Streamlit session state

#### chat/mcp_client.py (309 líneas)
**Purpose**: Cliente JSON-RPC 2.0 para comunicación con servidor MCP

**Protocol**: Model Context Protocol (MCP) - Anthropic standard
**Transport**: stdio (stdin/stdout with subprocess communication)

**Main Methods**:
- `initialize()` - Handshake inicial con servidor MCP
- `list_tools()` - Lista herramientas disponibles (query_postgres, list_tables, get_schema, etc)
- `call_tool(tool_name, arguments)` - Ejecuta herramienta (SQL SELECT only)
- `_send_request(method, params)` - Envía request JSON-RPC 2.0
- `_read_loop()` - Background thread para procesar respuestas asíncronas

**Thread Safety**: Uses `threading.Lock` para sincronización de request/response matching

**Error Handling**: Timeouts, connection failures, malformed responses

#### chat/mcp_server_manager.py (246 líneas)
**Purpose**: Gestiona ciclo de vida completo del servidor MCP

**Responsibilities**:
- Inicia servidor MCP vía `npx @modelcontextprotocol/server-postgres`
- Health checks periódicos (ping every 30s)
- Reinicio automático en caso de crash
- Logging detallado para debugging
- Limpieza de procesos hijos en shutdown

**Configuration**:
```python
command = ["npx", "-y", "@modelcontextprotocol/server-postgres"]
env = {
    "PGHOST": "localhost",
    "PGPORT": "5432",
    "PGDATABASE": "dte_facturas_chile",
    "PGUSER": "mcp_readonly",
    "PGPASSWORD": "mcp_readonly_2025"
}
```

**Process Management**: Subprocess with stdin/stdout piping, graceful termination

### Agent System

#### chat/agents/base_agent.py (181 líneas)
**Purpose**: Clase base abstracta para todos los agentes especializados

**Responsibilities**:
- Define interfaz común (`execute(question, context)` method)
- Maneja comunicación con Claude API
- Implementa system prompts especializados por agente
- Gestiona tokens y costos (input/output tracking)
- Error handling estándar con logging

**Design Pattern**: Template Method - Subclasses implement `get_system_prompt()` and `execute()`

**Usage**:
```python
class MyAgent(BaseAgent):
    def get_system_prompt(self) -> str:
        return "You are a specialized agent for..."

    def execute(self, question: str, context: Dict) -> Dict:
        # Agent-specific logic
        return {"result": "...", "metadata": {...}}
```

#### chat/agents/sql_specialist.py (290 líneas)
**Purpose**: Genera queries SQL SELECT-only optimizadas para PostgreSQL

**Capabilities**:
- Traduce preguntas en español a SQL correcto
- Conoce schema completo de facturas DTE (3 tables + 4 views)
- Usa índices y vistas materializadas para performance
- Implementa LIMIT 1000 por seguridad (evita queries masivas)
- Formato de fechas YYYY-MM-DD (ISO 8601)
- Agregaciones complejas (SUM, AVG, COUNT, GROUP BY, HAVING)

**System Prompt Highlights**:
```
- Solo queries SELECT (no INSERT/UPDATE/DELETE/DROP)
- Usa nombres de columnas en minúsculas (folio, rut_cliente, monto_total, etc)
- Vistas disponibles:
  - resumen_ventas_por_cliente (client sales summary)
  - productos_mas_vendidos (top products)
  - ventas_mensuales (monthly aggregation)
  - ventas_por_comuna (geographic sales)
- Maneja RUT format: '12345678-9' (string con guión)
- Montos en CLP (Chilean Pesos, sin decimales)
```

**Output**: SQL query string + estimated row count

#### chat/agents/descriptive_analytics.py (321 líneas)
**Purpose**: Genera estadísticas descriptivas completas de datos extraídos

**Capabilities**:
- Media, mediana, desviación estándar
- Percentiles (25, 50, 75, 95, 99)
- Distribución de frecuencias (histograms)
- Identificación de outliers (IQR method)
- Métricas financieras específicas (facturación total, ticket promedio, LTV)

**Output Format**: Tablas markdown con estadísticas + interpretación en español

**Techniques**: Pandas descriptive stats + custom financial metrics

#### chat/agents/eda_specialist.py (356 líneas)
**Purpose**: Exploratory Data Analysis especializado en facturas DTE

**Capabilities**:
- Correlaciones entre variables numéricas (Pearson, Spearman)
- Distribuciones (normal, sesgada, bimodal)
- Detección de anomalías (Z-score, Isolation Forest conceptual)
- Análisis de tendencias temporales (time series patterns)
- Segmentación de clientes/productos (clustering conceptual)

**Techniques**:
- Análisis de varianza (ANOVA)
- Chi-cuadrado para variables categóricas
- Clustering k-means conceptual
- Seasonal decomposition for time series

**Output**: Hallazgos de patrones + visualizaciones descriptivas (como texto)

#### chat/agents/insights_generator.py (347 líneas)
**Purpose**: Transforma análisis técnico en insights accionables de negocio

**Capabilities**:
- Identifica oportunidades de negocio concretas
- Genera recomendaciones específicas y priorizadas
- Calcula impacto estimado en CLP
- Detecta riesgos y alertas tempranas
- Propone plan de acción con pasos específicos

**Output Sections**:
1. **Hallazgos Clave** (3-5 bullets con contexto)
2. **Recomendaciones Accionables** (priorizadas por impacto: high/medium/low)
3. **Impacto Estimado** (cálculos financieros en CLP)
4. **Próximos Pasos** (plan de acción secuencial)
5. **Riesgos y Consideraciones** (alertas)

**Business Focus**: ROI, crecimiento de ventas, optimización de inventario, retención de clientes

#### chat/agents/coordinator.py (451 líneas)
**Purpose**: Orquestador principal del sistema multi-agente

**Responsibilities**:
- Inicializa todos los agentes especializados (SQL, Analytics, EDA, Insights)
- Ejecuta workflows predefinidos con secuencia lógica
- Pasa contexto entre agentes (sequential chaining con memory)
- Gestiona memoria compartida entre agentes
- Maneja errores y recuperación automática
- Agrega resultados finales en formato estructurado

**Workflows Supported**:
1. **exploratory** - Análisis exploratorio completo (4 agentes)
2. **descriptive** - Solo análisis descriptivo (2 agentes)
3. **quick** - SQL + insights básicos (2 agentes, <1 min)

**Execution Flow (exploratory workflow)**:
```
1. SQL Specialist → Extrae datos relevantes
   ↓ (pasa SQL + resultados como DataFrames)
2. Descriptive Analytics → Calcula estadísticas descriptivas
   ↓ (pasa stats + distribuciones)
3. EDA Specialist → Descubre patrones ocultos y correlaciones
   ↓ (pasa findings + anomalías)
4. Insights Generator → Genera recomendaciones accionables
   ↓
[Resultados agregados + metadata (tokens, cost, execution time)]
```

**Memory Management**: Shared context dict para pasar información entre agentes

### Orchestration Layer

#### chat/orchestration/memory_manager.py (332 líneas)
**Purpose**: Gestiona contexto conversacional y memoria compartida entre agentes

**Features**:
- Historial de conversación (user/assistant turns con timestamps)
- Memoria a corto plazo (últimos 10 mensajes - sliding window)
- Memoria a largo plazo (summary de sesión completa)
- Contexto compartido entre agentes (key-value store)
- Window de contexto ajustable (configurable por workflow)

**Methods**:
- `add_conversation_turn(role, content)` - Agregar mensaje al historial
- `get_recent_context(n=10)` - Obtener últimos N mensajes
- `get_shared_context(key)` - Obtener contexto compartido entre agentes
- `set_shared_context(key, value)` - Guardar contexto para agentes
- `clear_short_term()` - Limpiar memoria reciente (mantiene long-term)
- `get_session_summary()` - Resumen de sesión completa

**Storage**: In-memory (Streamlit session_state) + optional persistence to JSON

#### chat/orchestration/workflow_engine.py (307 líneas)
**Purpose**: Define y ejecuta workflows predefinidos de análisis automático

**Available Workflows**:

1. **monthly_report**
   - **Descripción**: Informe mensual ejecutivo (mes actual vs mes anterior)
   - **Tiempo estimado**: 2-3 minutos
   - **Parámetros**: ninguno (auto-detecta mes actual)
   - **Output**: Report completo con métricas, comparativas, recomendaciones

2. **client_deep_dive**
   - **Descripción**: Análisis profundo de cliente específico por RUT
   - **Tiempo estimado**: 1-2 minutos
   - **Parámetros**: `rut_cliente` (formato: 12345678-9)
   - **Output**: Historial de compras, patrones, LTV, recomendaciones

3. **product_performance**
   - **Descripción**: Evaluación completa de productos (top/bottom, rentabilidad, tendencias)
   - **Tiempo estimado**: 2-3 minutos
   - **Parámetros**: ninguno
   - **Output**: Top/bottom products, recommendations de inventario y pricing

4. **sales_analysis**
   - **Descripción**: Análisis de ventas por período específico
   - **Tiempo estimado**: 1-2 minutos
   - **Parámetros**: `fecha_inicio`, `fecha_fin` (formato: YYYY-MM-DD)
   - **Output**: Comparativa de períodos, tendencias, alertas

5. **top_customers**
   - **Descripción**: Análisis de mejores clientes y patrones de compra
   - **Tiempo estimado**: 1-2 minutos
   - **Parámetros**: ninguno (auto top 20)
   - **Output**: Client ranking, segmentación, oportunidades de upsell

**Execution Example**:
```python
workflow_engine = WorkflowEngine(coordinator)
result = workflow_engine.execute_workflow(
    workflow_name="client_deep_dive",
    params={"rut_cliente": "12345678-9"}
)
# result contiene: summary, metrics, insights, recommendations, sql_queries, metadata
```

#### chat/orchestration/response_aggregator.py (278 líneas)
**Purpose**: Agrega resultados de múltiples agentes en formato estándar estructurado

**Output Structure**:
```python
{
    "summary": "Resumen ejecutivo en 2-3 párrafos (español)",
    "metrics": {
        "total_sales": 1500000,
        "client_count": 45,
        "average_ticket": 33333,
        "top_product": "Producto X",
        # ... más métricas relevantes
    },
    "insights": [
        {
            "title": "Crecimiento en Santiago",
            "description": "Las ventas en Santiago crecieron 25% vs mes anterior",
            "priority": "high",
            "category": "growth"
        },
        # ... más insights
    ],
    "recommendations": [
        {
            "action": "Enfocar marketing en clientes de Santiago",
            "impact": "high",  # high/medium/low
            "effort": "medium",  # high/medium/low
            "estimated_revenue_impact_clp": 500000
        },
        # ... más recomendaciones
    ],
    "sql_queries": ["SELECT ...", "SELECT ...", ...],
    "metadata": {
        "tokens_used": {"input": 5000, "output": 1500, "total": 6500},
        "cost_usd": 0.035,
        "execution_time_seconds": 12.4,
        "agents_executed": ["sql_specialist", "descriptive_analytics", "insights_generator"],
        "workflow_type": "exploratory"
    }
}
```

**Features**:
- Deduplicación de métricas redundantes
- Priorización automática de recomendaciones
- Cálculo de costos y tokens agregados
- Validación de estructura de salida

### Report Generation

#### chat/reports/report_generator.py (338 líneas)
**Purpose**: Genera reportes profesionales en múltiples formatos

**Supported Formats**:
- **Markdown** (.md) - Formato nativo, siempre disponible
- **PDF** (via pandoc) - Requiere pandoc instalado (opcional)
- **HTML** (via markdown2) - Para visualización web

**Report Sections**:
1. **Header** - Título, fecha de generación, metadata del análisis
2. **Resumen Ejecutivo** - Summary de alto nivel (2-3 párrafos)
3. **Métricas Principales** - Tabla de KPIs con formato
4. **Hallazgos Clave** - Lista numerada de insights con emojis contextuales
5. **Recomendaciones** - Acciones priorizadas (high/medium/low) con impacto estimado
6. **Detalles Técnicos** - SQL queries ejecutados, metodología, limitaciones
7. **Footer** - "Generated by Multi-Agent System v2.0", timestamp

**Usage**:
```python
report_gen = ReportGenerator()
pdf_path = report_gen.generate_report(
    analysis_result=result,  # Output de AgentCoordinator
    format="pdf",            # "markdown", "pdf", o "html"
    output_dir="reports/"    # Directorio de salida
)
# Returns: "reports/informe_client_deep_dive_20250121_143022.pdf"
```

**Naming Convention**: `informe_{workflow}_{YYYYMMDD}_{HHMMSS}.{ext}`

**Dependencies**: pandoc (optional, only for PDF generation)

#### chat/reports/markdown_formatter.py (324 líneas)
**Purpose**: Formatea resultados a markdown limpio y profesional

**Features**:
- Tabla de contenidos automática con links internos
- Formato de tablas pandas → markdown con alineación
- Código SQL con syntax highlighting (```sql blocks)
- Emojis contextuales (✅ ⚠️ 📊 💰 🔍 📈 📉)
- Estilos consistentes (headers, bullets, numeración)
- Escape de caracteres especiales

**Methods**:
- `format_summary(text)` - Formatea resumen ejecutivo
- `format_metrics_table(metrics)` - Convierte dict de métricas a tabla markdown
- `format_insights(insights)` - Lista de insights con emojis y prioridad
- `format_sql_code(sql)` - Code block SQL con indentación
- `add_toc(sections)` - Genera tabla de contenidos automática
- `format_recommendations(recs)` - Tabla de recomendaciones priorizadas

**Output Style**: GitHub-flavored Markdown compatible

---

## Chat System Usage

### Using Chat Interface (Tab 2: Chat Inteligente)

#### Prerequisites
1. PostgreSQL habilitado y conectado (verificar en sidebar)
2. Claude API key configurada en sidebar (obtener de https://console.anthropic.com/)
3. Node.js instalado (v18+) para MCP server (descargar de https://nodejs.org/)

#### Workflow Completo
1. **Inicialización automática** (primera vez que abres Tab 2):
   - Sistema inicia servidor MCP via `npx` (puede tardar 10-30s la primera vez)
   - MCP client se conecta al servidor
   - Schema de base de datos se carga en memoria
   - System prompt se construye con contexto completo

2. **Chat interactivo**:
   - Escribe pregunta en lenguaje natural (español) en el input box
   - Claude analiza la pregunta y determina si necesita ejecutar SQL
   - Si necesita datos: Claude genera SQL query y la ejecuta vía MCP
   - Resultados se muestran como pandas DataFrame (formateado, ordenado)
   - Claude genera respuesta en español con análisis e interpretación

3. **Métricas de uso** (expandible en cada respuesta):
   - Tokens de entrada (input tokens)
   - Tokens de salida (output tokens)
   - Costo estimado en USD (calculado según pricing de Sonnet 4.5)
   - SQL queries ejecutadas (expandible para ver el SQL completo)

#### Example Questions (Preguntas de ejemplo)

**Consultas básicas**:
```
- "¿Cuántas facturas hay en total?"
- "¿Cuántos clientes únicos tenemos?"
- "¿Cuál es el monto total facturado?"
- "Muéstrame las últimas 10 facturas"
```

**Análisis de clientes**:
```
- "Muéstrame los 10 clientes con mayor facturación"
- "¿Qué clientes están en Santiago?"
- "Top 10 clientes por número de compras"
- "Clientes que compraron más de $500,000 en enero"
```

**Análisis de productos**:
```
- "¿Cuál es el producto más vendido?"
- "Top 5 productos por ingresos totales"
- "Productos que se vendieron solo una vez"
- "¿Qué productos tienen precio unitario mayor a $50,000?"
```

**Análisis temporal**:
```
- "Dame las ventas mayores a $500,000 en enero 2025"
- "Comparar ventas de enero 2024 vs enero 2025"
- "¿Cuál fue el mejor mes de ventas del 2024?"
- "Ventas por semana del último mes"
```

**Análisis geográfico**:
```
- "Ventas totales por comuna"
- "¿En qué comunas facturamos más?"
- "Clientes de Providencia que compraron en diciembre"
```

**Consultas complejas**:
```
- "Clientes que no han comprado en los últimos 3 meses"
- "Productos con mayor margen (diferencia entre precio y costo promedio)"
- "Facturas con impuesto adicional mayor a $10,000"
```

#### Tips de Uso
- **Sé específico**: "Ventas de enero 2025" mejor que "ventas del último mes"
- **Usa filtros**: Agrega rangos de fecha o límites para consultas rápidas
- **Pregunta en español**: El sistema entiende español nativo
- **Explora progresivamente**: Empieza con consultas simples, luego profundiza

#### Troubleshooting Chat
- **"MCP server timeout"**: Reiniciar servidor MCP (botón en la interfaz)
- **"Invalid API key"**: Verificar API key en sidebar, debe empezar con `sk-ant-`
- **Queries lentas**: Agregar filtros de fecha o límite (ej: "últimos 3 meses", "top 10")
- **Error de SQL**: Claude puede regenerar query si explicas qué buscabas

### Using Multi-Agent Analysis (Tab 3: Análisis Multi-Agente)

#### Available Workflows

**1. Exploratory Analysis (Análisis Exploratorio)**
- **Descripción**: Ejecuta los 4 agentes secuencialmente para análisis completo
- **Flujo**: SQL → Stats → Patterns → Insights
- **Tiempo**: 2-3 minutos
- **Ideal para**: Explorar datos sin pregunta específica, descubrir patterns ocultos
- **Parámetros**: Ninguno (analiza toda la base de datos)

**2. Client Deep Dive (Análisis Profundo de Cliente)**
- **Descripción**: Análisis detallado de un cliente específico por RUT
- **Requiere**: RUT del cliente (formato: 12345678-9)
- **Tiempo**: 1-2 minutos
- **Output**: Historial de compras, frecuencia, ticket promedio, LTV, recomendaciones
- **Ideal para**: Preparar reuniones con clientes, estrategias de retención

**3. Sales Analysis (Análisis de Ventas por Período)**
- **Descripción**: Análisis comparativo de ventas en período específico
- **Requiere**: Fecha inicio y fin (YYYY-MM-DD)
- **Tiempo**: 1-2 minutos
- **Output**: Comparativa vs períodos anteriores, tendencias, alertas
- **Ideal para**: Reportes mensuales, análisis de campañas

**4. Product Insights (Insights de Productos)**
- **Descripción**: Evaluación completa de productos (top/bottom, rentabilidad)
- **Tiempo**: 2-3 minutos
- **Output**: Ranking de productos, recomendaciones de inventario y pricing
- **Ideal para**: Optimizar catálogo, decisiones de inventario

#### Execution Steps (Cómo ejecutar)
1. Seleccionar workflow en el dropdown
2. Ingresar parámetros requeridos si aplica (RUT, fechas)
3. Click en "Ejecutar Análisis" (botón verde)
4. Esperar ejecución (progreso se muestra en real-time)
5. Resultados se muestran en 5 sub-tabs:
   - **Resumen Ejecutivo** - Overview de alto nivel (2-3 párrafos)
   - **Métricas Principales** - Tabla de KPIs numéricos
   - **Hallazgos Clave** - Insights específicos con contexto
   - **Recomendaciones** - Acciones priorizadas (high/medium/low impact)
   - **Detalles Técnicos** - SQL ejecutado, tokens usados, costo, tiempo

#### Interpreting Results

**Resumen Ejecutivo**:
- Leer primero para contexto general
- Identifica los 3 hallazgos más importantes

**Métricas Principales**:
- KPIs numéricos en tabla
- Comparar con períodos anteriores si disponible
- Identificar métricas fuera de rango esperado

**Hallazgos Clave**:
- Patterns descubiertos por EDA agent
- Anomalías y outliers
- Correlaciones interesantes

**Recomendaciones**:
- Priorizadas por impacto (high/medium/low)
- Cada recomendación tiene impacto estimado en CLP
- Implementar recomendaciones high impact primero

**Detalles Técnicos**:
- Ver SQL para entender qué datos se consultaron
- Tokens y costo para optimizar futuros análisis
- Tiempo de ejecución para planificar

### Generating Reports (Tab 4: Informes Generados)

#### Workflow
1. Ejecutar análisis en Tab 3 (cualquier workflow)
2. Ir a Tab 4: "Informes Generados"
3. Seleccionar análisis del historial (dropdown muestra últimos 10)
4. Elegir formato:
   - **Markdown**: Siempre disponible, editable
   - **PDF**: Requiere pandoc instalado (https://pandoc.org/)
   - **HTML**: Para compartir por web
5. Click en "Generar Reporte"
6. Descargar archivo generado (botón de descarga aparece)

#### Report Structure
- **Portada**: Título, fecha, tipo de análisis
- **Resumen Ejecutivo**: Overview en 2-3 párrafos
- **Métricas**: Tabla de KPIs con formato
- **Hallazgos**: Lista numerada con emojis
- **Recomendaciones**: Tabla priorizadacon impacto estimado
- **Metodología**: SQL queries, agentes usados, limitaciones
- **Footer**: "Generated by Multi-Agent System v2.0" + timestamp

#### Report Storage
- **Directorio**: `reports/` (se crea automáticamente)
- **Naming**: `informe_{workflow}_{YYYYMMDD}_{HHMMSS}.{ext}`
- **Ejemplo**: `informe_client_deep_dive_20250121_143022.pdf`

#### Sharing Reports
- Markdown: Editable en cualquier editor, versionable en Git
- PDF: Listo para presentaciones, emails, impresión
- HTML: Compartir por link, embeddable en sitios web

---

## PostgreSQL Integration (NEW)

### Overview

The system now supports **triple persistencia** (Excel + Google Sheets + PostgreSQL), enabling powerful SQL queries and MCP integration for natural language database access.

**Key Features:**
- ✅ **Non-destructive**: Excel and Google Sheets continue working normally
- ✅ **Optional**: PostgreSQL can be disabled in sidebar (app works without it)
- ✅ **Deduplication consistency**: Same logic as Excel (Folio-based for ventas, RUT-based UPSERT for clientes)
- ✅ **MCP integration**: Query database in natural language via Claude Code CLI
- ✅ **Read-only MCP user**: Safe queries without data modification risk

### Architecture

```
[Parse DTE XML] → 3 DataFrames
      ↓
      ├─→ [save_to_excel()]          → base_datos_ventas.xlsx
      ├─→ [sync_to_google_sheets()]  → Google Sheets (optional)
      └─→ [save_to_postgresql()]     → PostgreSQL (optional)
              ↓
         [PostgreSQL]
          ├─ clientes (PK: rut_cliente, UPSERT)
          ├─ ventas (PK: folio, skip duplicates)
          └─ productos (FK: folio, cascade delete)
              ↓
         [MCP Server] ← Read-only connection
              ↓
    [Claude Code CLI] ← Natural language queries
```

### Database Schema

#### Table: clientes
- **PK**: `rut_cliente` (VARCHAR, format: 12345678-9)
- **Columns**: razon_social, direccion, comuna, created_at, updated_at
- **Deduplication**: UPSERT (updates direccion/comuna if RUT exists)
- **Indexes**: GIN on razon_social, B-tree on comuna

#### Table: ventas
- **PK**: `folio` (INTEGER)
- **FK**: `rut_cliente` → clientes (ON DELETE RESTRICT)
- **Columns**: fecha, monto_neto, iva, impuesto_adicional, monto_total, razon_social_receptor
- **Deduplication**: Skip if folio exists (no duplicates)
- **Indexes**: DESC on fecha, B-tree on rut_cliente, monto_total
- **Constraints**: Positive amounts, monto_total >= monto_neto

#### Table: productos
- **PK**: `id` (SERIAL)
- **FK**: `folio` → ventas (ON DELETE CASCADE)
- **Columns**: nombre_producto, cantidad, precio_unitario, total_linea
- **Deduplication**: Only insert if folio is new in ventas
- **Indexes**: B-tree on folio, GIN on nombre_producto
- **Constraint**: Unique (folio, nombre_producto, cantidad, precio_unitario)

#### Views (Materialized)
- `resumen_ventas_por_cliente` - Client sales summary with totals
- `productos_mas_vendidos` - Top products by quantity and revenue
- `ventas_mensuales` - Monthly sales aggregation
- `ventas_por_comuna` - Geographic sales by commune

### Setup Instructions

#### 1. Install PostgreSQL
```bash
# Download: https://www.postgresql.org/download/windows/
# Install with default settings, set password for 'postgres' user
```

#### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
# Installs: psycopg2-binary, python-dotenv
```

#### 3. Run Database Setup
```bash
python setup_database.py
```
This script:
- Creates database `dte_facturas_chile`
- Executes `database/init_db.sql` (schema DDL)
- Creates read-only user `mcp_readonly` for MCP
- Optionally generates `.env` file with credentials

#### 4. Configure in Streamlit
- Sidebar → "Habilitar PostgreSQL" checkbox
- Expand "Credenciales PostgreSQL"
- Enter credentials (auto-loaded from `.env` if exists)
- Click "Probar Conexión" to verify

### Deduplication Logic

**Replica Excel behavior exactly:**

#### Clientes: UPSERT by RUT
```python
# In db_manager.py (lines 238-255)
cur.execute("""
    INSERT INTO clientes (rut_cliente, razon_social, direccion, comuna)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (rut_cliente)
    DO UPDATE SET
        razon_social = EXCLUDED.razon_social,
        direccion = EXCLUDED.direccion,
        comuna = EXCLUDED.comuna,
        updated_at = CURRENT_TIMESTAMP
    RETURNING (xmax = 0) AS inserted;
""")
```

#### Ventas: Skip Duplicates
```python
# In db_manager.py (lines 260-274)
# Get existing folios first
cur.execute("SELECT folio FROM ventas;")
folios_existentes = set(row[0] for row in cur.fetchall())

# Skip if folio exists
if folio in folios_existentes:
    resultado['ventas_duplicadas'] += 1
    continue
```

#### Productos: Only New Folios
```python
# In db_manager.py (lines 320-334)
# Only insert products from newly inserted ventas
if folio not in folios_nuevos_insertados:
    continue
```

### MCP Configuration

**Purpose:** Query database in natural language via Claude Desktop or Claude Code CLI

**Key Features:**
- ✅ Consultas en español a PostgreSQL
- ✅ Zero código adicional (usa servidor MCP oficial)
- ✅ Read-only seguro (usuario mcp_readonly)
- ✅ Contexto conversacional
- ✅ Análisis automático de datos

#### Quick Start

1. **Verify Node.js is installed** (v18+):
```bash
node --version
```

2. **Configure MCP Server:**

Edit or create `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS):

```json
{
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
}
```

**Tip:** Use the pre-configured file at `docs/mcp_config_claude_desktop.json` as reference.

3. **Restart Claude Desktop** (Quit completely, then reopen)

4. **Verify connection:** Look for 🔧 icon showing "postgres-dte-facturas (connected)"

#### Interactive Setup Guide

Run the Streamlit UI for step-by-step configuration help:
```bash
streamlit run docs/mcp_integration_guide.py
```

This provides:
- ✅ Visual configuration guide
- ✅ Connection testing
- ✅ Database statistics
- ✅ Downloadable config file
- ✅ 50+ example questions
- ✅ Live SQL query testing

#### Natural Language Query Examples

Once MCP is configured, you can ask in Claude Desktop or Claude Code CLI:

**Basic Queries:**
- "¿Cuántas facturas hay en total?"
- "¿Cuántos clientes tenemos?"
- "¿Cuál es el monto total facturado?"

**Client Analysis:**
- "Muéstrame los 5 clientes con mayor facturación"
- "Clientes de Santiago"
- "Top 10 clientes por número de compras"

**Product Analysis:**
- "¿Cuál es el producto más vendido?"
- "Top 5 productos por ingresos"
- "Productos vendidos solo una vez"

**Temporal Analysis:**
- "Dame las ventas mayores a $500,000 en enero 2025"
- "Comparar ventas enero 2024 vs enero 2025"
- "¿Cuál fue el mejor mes de ventas?"

**Geographic Analysis:**
- "Ventas por comuna"
- "Clientes que no han comprado en 3 meses"
- "Facturación promedio por región"

Claude will translate to SQL and execute automatically with formatted results.

#### MCP Documentation

**Comprehensive guides:**
- **[docs/mcp_usage.md](docs/mcp_usage.md)** - Complete usage guide (400+ lines)
  - Configuration step-by-step
  - 50+ example questions by category
  - Troubleshooting guide
  - FAQ (costs, security, offline usage)
  - Best practices

- **[docs/mcp_integration_guide.py](docs/mcp_integration_guide.py)** - Interactive Streamlit UI (300+ lines)
  - Tab 1: Configuration guide with downloadable config
  - Tab 2: 50+ interactive example questions
  - Tab 3: Live database status and testing

- **[docs/mcp_config_claude_desktop.json](docs/mcp_config_claude_desktop.json)** - Ready-to-use config template

#### How It Works

```
[User Question in Spanish]
        ↓
[Claude Desktop/CLI] ← Uses MCP protocol
        ↓
[MCP Server PostgreSQL] ← Runs via npx locally
        ↓
[PostgreSQL DB] ← Read-only user (mcp_readonly)
        ↓
[Results] → Formatted by Claude in Spanish
```

**Security:**
- User `mcp_readonly` has SELECT-only permissions
- All processing is local (PostgreSQL never leaves localhost)
- Only natural language queries and results sent to Claude API
- No credentials in code (stored in local config)

#### Troubleshooting

**MCP server not found:**
- Verify Node.js installed: `node --version`
- Check JSON syntax in config file (use https://jsonlint.com/)
- Restart Claude Desktop completely (Quit, not minimize)

**Connection failed:**
- Verify PostgreSQL running: `Get-Service postgresql*` (Windows)
- Test connection: `psql -h localhost -U mcp_readonly -d dte_facturas_chile`
- Check credentials match `.env` file

**Permission denied:**
```sql
-- Run as postgres user
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
```

See **[docs/mcp_usage.md#troubleshooting](docs/mcp_usage.md#troubleshooting)** for detailed solutions.

### File Structure

```
Proyecto_Facturas/
├── chat/                             (NUEVO - Sistema multi-agente, 13 archivos, 211 KB)
│   ├── __init__.py
│   ├── chat_handler.py               (475 líneas) - Orquestación principal user ↔ Claude ↔ MCP
│   ├── mcp_client.py                 (309 líneas) - Cliente MCP JSON-RPC 2.0
│   ├── mcp_server_manager.py         (246 líneas) - Gestión del ciclo de vida MCP server
│   │
│   ├── agents/                       (6 agentes especializados)
│   │   ├── __init__.py
│   │   ├── base_agent.py             (181 líneas) - Clase base abstracta
│   │   ├── coordinator.py            (451 líneas) - Orquestador principal multi-agente
│   │   ├── sql_specialist.py         (290 líneas) - Generación de queries SQL
│   │   ├── descriptive_analytics.py  (321 líneas) - Estadísticas descriptivas
│   │   ├── eda_specialist.py         (356 líneas) - Exploratory Data Analysis
│   │   └── insights_generator.py     (347 líneas) - Insights accionables de negocio
│   │
│   ├── orchestration/                (Motor de workflows y memoria)
│   │   ├── __init__.py
│   │   ├── memory_manager.py         (332 líneas) - Memoria conversacional
│   │   ├── workflow_engine.py        (307 líneas) - Workflows predefinidos
│   │   └── response_aggregator.py    (278 líneas) - Agregación de resultados
│   │
│   └── reports/                      (Generación de reportes)
│       ├── __init__.py
│       ├── report_generator.py       (338 líneas) - Generación Markdown/PDF/HTML
│       └── markdown_formatter.py     (324 líneas) - Formato markdown profesional
│
├── database/                         (68 KB)
│   ├── __init__.py                   # Package marker
│   ├── init_db.sql                   # Schema DDL (~350 lines)
│   ├── db_manager.py                 # PostgreSQLManager class (433 líneas)
│   ├── test_connection.py            # Connection test script (279 líneas)
│   └── test_deduplication.py         # Deduplication logic tests (493 líneas)
│
├── docs/                             (1.4 MB - documentación expandida)
│   ├── mcp_integration_guide.py      # MCP Streamlit UI interactiva (438 líneas) [NEW]
│   ├── mcp_usage.md                  # MCP comprehensive guide (22 KB) [NEW]
│   ├── setup_postgresql.md           # Setup guide (12 KB)
│   ├── troubleshooting.md            # Common issues & solutions (15 KB)
│   ├── mcp_testing_guide.md          # MCP testing guide (18 KB) [NEW]
│   ├── consultas_sql_ejemplos.md     # 30+ useful SQL queries (13 KB)
│   ├── mcp_config_claude_desktop.json # MCP config template [NEW]
│   └── archive/                      # Documentación histórica
│       └── mcp_reference/            # 30+ archivos de referencia
│
├── scripts/                          (118 KB - utilidades expandidas)
│   ├── test_multi_agent_system.py    (314 líneas) - Validación sistema multi-agente [NEW]
│   ├── test_analisis_2024_vs_2025.py (176 líneas) - Análisis comparativo [NEW]
│   ├── verificar_datos.py            (166 líneas) - Verificación de integridad [NEW]
│   ├── comparar_folios.py            # Comparación Excel ↔ PostgreSQL [NEW]
│   ├── sincronizar_google_sheets_lotes.py # Sincronización por lotes
│   │
│   ├── limpieza/                     (NUEVO subdirectorio - 5 scripts)
│   │   ├── limpiar_duplicados_excel.py # Limpia duplicados en Excel
│   │   ├── limpiar_postgresql.py     # Limpieza manual PostgreSQL
│   │   ├── limpiar_postgresql_auto.py # Auto-limpieza PostgreSQL
│   │   └── sincronizar_google_sheets_lotes_auto.py # Auto-sync
│   │
│   └── tests/                        (8 archivos de prueba)
│       ├── test_parsing.py           # Tests de XML parsing
│       ├── test_simple.py            # Tests básicos
│       ├── test_chat_system.py       # Tests del chat system [NEW]
│       ├── test_mcp_detallado.py     # Tests detallados MCP [NEW]
│       ├── test_mcp_start.py         # Test inicio MCP [NEW]
│       ├── preparar_mcp.py           # Script preparación MCP [NEW]
│       ├── preparar_mcp.bat          # Batch para Windows [NEW]
│       └── consultar_datos.py        # Consultas de prueba [NEW]
│
├── .claude/                          (NUEVO - Claude Code integration)
│   └── plans/                        # Planes de implementación
│
├── app.py                            (1046 líneas) - Main application (5 tabs, integración completa)
├── setup_database.py                 (423 líneas) - Interactive DB setup script
├── verificar_sistema.py              (NUEVO) - System validation script completo
├── requirements.txt                  (7 líneas) - Dependencies actualizadas
├── .env                              # Credentials (gitignored)
├── .env.example                      (33 líneas) - Template con variables de Claude API
├── .gitignore                        # Updated to exclude .env, __pycache__, etc
├── CLAUDE.md                         (~1400 líneas) - This file
└── base_datos_ventas.xlsx            # Local Excel database (dynamic)
```

### Testing

#### PostgreSQL Tests

**Test 1: Connection**
```bash
python database/test_connection.py
```
Validates: Connection, tables, views, record counts, schema integrity

**Test 2: Deduplication**
```bash
python database/test_deduplication.py
```
Runs 6 automated tests:
- Insert new cliente
- Update existing cliente (UPSERT behavior)
- Insert new venta
- Skip duplicate venta (folio exists)
- Products only from new folios
- Batch processing with mixed data

**Test 3: SQL Queries (Manual)**
```bash
psql -h localhost -U postgres -d dte_facturas_chile
```
```sql
SELECT COUNT(*) FROM ventas;
SELECT * FROM resumen_ventas_por_cliente LIMIT 10;
\dt  -- List tables
\dv  -- List views
```

#### Chat System Tests (NUEVO)

**Test 4: Multi-Agent System**
```bash
python scripts/test_multi_agent_system.py
```
Validates:
- All agents can be imported successfully
- AgentCoordinator initialization
- Agent execution with mock data
- Workflow engine functionality
- Memory manager operations
- Response aggregator structure

**Test 5: MCP Integration**
```bash
python scripts/tests/test_mcp_detallado.py
```
Validates:
- MCP server starts correctly via npx
- JSON-RPC 2.0 communication working
- Tool calls (query_postgres, list_tables, get_schema)
- SQL execution via MCP with real database
- Response parsing and DataFrame formatting
- Error handling for malformed queries

**Test 6: Chat Handler**
```bash
python scripts/tests/test_chat_system.py
```
Validates:
- Claude API connection with valid API key
- System prompt generation with schema context
- Chat message handling and processing
- SQL result formatting and display
- Error handling for various edge cases
- Token counting and cost calculation

**Test 7: System Validation (Comprehensive)**
```bash
python verificar_sistema.py
```
Comprehensive system check:
- Python dependencies installed (requirements.txt)
- PostgreSQL accessible and responsive
- Node.js available (v18+) for MCP
- API key valid and not expired
- Database contains data (not empty)
- MCP server can start successfully
- All critical files present
- Configuration files valid (.env, etc)

**Output**: Detailed report with ✅/❌ for each check + recommendations

### UI Integration (app.py)

**6 modification points:**

1. **Imports** (lines 6-14): db_manager, dotenv
2. **Sidebar config** (lines 31-74): PostgreSQL credentials, test connection button
3. **Wrapper function** (lines 215-262): `save_to_postgresql_wrapper()` with error handling
4. **Processing integration** (lines 322-326): Call after `save_to_excel()`
5. **UI metrics** (lines 349-365): Show PostgreSQL insert/update counts
6. **Bulk load integration** (lines 444-448): Same as processing

**User flow:**
1. Enable PostgreSQL in sidebar
2. Enter credentials (or load from `.env`)
3. Test connection → ✓ Success
4. Upload XMLs → Process
5. View metrics: Excel + PostgreSQL counts
6. Query via MCP in Claude CLI

### Performance Notes

- **Batch inserts**: Use `execute_batch()` for > 1000 records
- **Indexes**: All critical columns indexed (fecha, rut_cliente, folio, nombre_producto)
- **Transactions**: ACID compliance with automatic rollback on error
- **Connection pooling**: Single connection per request (sufficient for local use)

### Security

- **User `mcp_readonly`**: SELECT only (no INSERT/UPDATE/DELETE)
- **Password in `.env`**: Excluded from Git via `.gitignore`
- **Foreign key constraints**: Prevent orphaned records
- **CHECK constraints**: Validate RUT format, positive amounts

### Backup & Recovery

**Create backup:**
```bash
pg_dump -h localhost -U postgres -d dte_facturas_chile -F c -b -v -f backup.backup
```

**Restore backup:**
```bash
pg_restore -h localhost -U postgres -d dte_facturas_chile -v backup.backup
```

### Common Issues

See [docs/troubleshooting.md](docs/troubleshooting.md) for detailed solutions:
- Connection errors (PostgreSQL not running, wrong credentials)
- Foreign key violations (clientes must exist before ventas)
- MCP server not found (config file location, JSON format)
- Slow queries (missing indexes, need VACUUM ANALYZE)

### Documentation

**PostgreSQL:**
- **SQL Examples**: [docs/consultas_sql_ejemplos.md](docs/consultas_sql_ejemplos.md) - 30+ useful queries
- **Setup Guide**: [docs/setup_postgresql.md](docs/setup_postgresql.md) - Installation & configuration
- **Troubleshooting**: [docs/troubleshooting.md](docs/troubleshooting.md) - Common problems & fixes

**MCP (Model Context Protocol):**
- **Usage Guide**: [docs/mcp_usage.md](docs/mcp_usage.md) - Comprehensive guide with 50+ examples, troubleshooting, FAQ
- **Interactive UI**: [docs/mcp_integration_guide.py](docs/mcp_integration_guide.py) - Streamlit app for setup and testing
- **Config Template**: [docs/mcp_config_claude_desktop.json](docs/mcp_config_claude_desktop.json) - Ready-to-use configuration

---

## Troubleshooting

### XML Processing Issues

#### "Error al parsear XML"
- **Causa**: Malformed XML structure or unexpected namespace
- **Fix**: Check XML structure with XML validator, verify `<SetDTE>` wrapper exists

#### Duplicate invoices not being detected
- **Causa**: Folio data type mismatch (string vs int)
- **Fix**: Verify Folio is converted to int at parsing (line 68) and consistently used

#### Excel file corruption
- **Causa**: Process interrupted mid-write
- **Fix**: Delete `base_datos_ventas.xlsx`, reprocess source XMLs (deduplication will recreate)

### Google Sheets Sync Issues

#### Google Sheets sync fails with 404
- **Causa**: Using wrong URL (script editor URL instead of deployment URL)
- **Fix**: Redeploy Apps Script → "Deploy" → "New Deployment" → Copy "Web App URL" ending in `/exec`

### Chat System Issues (NUEVO)

#### Chat system not initializing
- **Causa**: Node.js no instalado o MCP server no responde
- **Fix**:
  - Instalar Node.js desde https://nodejs.org/ (v18 o superior)
  - Verificar instalación: `node --version`
  - Reiniciar Streamlit app completamente
  - Verificar que PostgreSQL esté accesible
  - Check logs en Tab 2 para más detalles

#### "Invalid API Key" error
- **Causa**: Claude API key incorrecta, expirada, o mal formateada
- **Fix**:
  - Obtener API key válida de https://console.anthropic.com/
  - Copiar key completa (empieza con `sk-ant-api03-`)
  - Pegar en sidebar sin espacios adicionales
  - Click "Validar API Key" para verificar
  - Verificar que cuenta tenga créditos disponibles

#### MCP timeout errors
- **Causa**: PostgreSQL lento, query compleja, o servidor MCP no responde
- **Fix**:
  - Simplificar pregunta (usar filtros de fecha: "últimos 3 meses")
  - Agregar límites explícitos (ej: "top 10 clientes")
  - Verificar índices en PostgreSQL: `\di` en psql
  - Reiniciar servidor MCP (botón en Tab 2)
  - Aumentar timeout en `mcp_client.py` (default: 30s)
  - Verificar PostgreSQL no esté bajo carga alta

#### Agent execution fails
- **Causa**: Error en agent logic, contexto insuficiente, o límite de tokens excedido
- **Fix**:
  - Revisar logs en Tab 3 → "Detalles Técnicos"
  - Verificar que base de datos tenga datos suficientes
  - Simplificar workflow (usar "quick" en vez de "exploratory")
  - Check tokens usage en metadata (límite Sonnet 4.5: 200K tokens)
  - Verificar que pregunta esté en español y sea clara
  - Probar con pregunta más simple primero

#### Report generation fails
- **Causa**: Pandoc no instalado (para PDF), análisis vacío, o permisos de escritura
- **Fix**:
  - **Para Markdown**: No requiere dependencias adicionales
  - **Para PDF**: Instalar pandoc desde https://pandoc.org/
  - Verificar que análisis tenga resultados no vacíos
  - Check permisos de escritura en directorio `reports/`
  - Crear directorio `reports/` manualmente si no existe
  - Verificar espacio en disco disponible

#### "Connection refused" al iniciar MCP
- **Causa**: Puerto 5432 (PostgreSQL) no accesible o PostgreSQL no está corriendo
- **Fix**:
  - Verificar PostgreSQL corriendo: `Get-Service postgresql*` (Windows) o `systemctl status postgresql` (Linux)
  - Iniciar PostgreSQL si está detenido
  - Verificar que puerto 5432 esté abierto (firewall)
  - Test manual: `psql -h localhost -U mcp_readonly -d dte_facturas_chile`
  - Verificar credenciales en `.env` coincidan con PostgreSQL

#### High API costs / token usage
- **Causa**: Queries muy amplias generan contexto grande, múltiples iteraciones
- **Fix**:
  - Usar workflows específicos en vez de "exploratory" para consultas simples
  - Agregar filtros temporales (ej: "último mes" en vez de "todas las ventas")
  - Limitar scope de análisis (ej: "top 10" en vez de "todos")
  - Revisar metadata → tokens_used para identificar queries costosas
  - Usar Tab 2 (Chat) para consultas puntuales en vez de workflows completos

---

**Last Updated**: January 2025 - Multi-Agent Chat System v2.0
**Maintained By**: Claude Code (auto-generated documentation)
**Version**: 2.0 - Includes Chat System, Multi-Agent Analysis, Report Generation
**Major Changes**:
- Added complete Chat System with Claude API integration
- 6 specialized agents (SQL, Analytics, EDA, Insights, Coordinator, Base)
- Orchestration layer (Memory, Workflows, Aggregator)
- Report generation (Markdown/PDF/HTML)
- MCP Client/Server integration for natural language queries
- 5 Streamlit tabs (Procesar, Visualizar, Chat, Análisis Multi-Agente, Informes)
- 42 Python files (~3,500+ lines total)
- Documentation expanded from 715 to ~1400 lines
