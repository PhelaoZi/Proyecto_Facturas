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
```

### Processing Invoices
**Single/Multiple uploads**: Use the file uploader in the Streamlit UI to upload `.xml` files, then click "Procesar Facturas".

**Bulk processing**: Configure the folder path in the sidebar, then click "📂 Procesar Carpeta Completa" to recursively scan and process all XML files.

---

## Architecture & Data Flow

### Three-Tier ETL Pattern

```
[UI Layer (Streamlit)]
        ↓
[Business Logic]
  - parse_dte_xml()      → Extracts data from SII XML
  - save_to_excel()      → Implements deduplication + persistence
  - sync_to_google_sheets() → Optional remote sync
        ↓
[Persistence Layer]
  - base_datos_ventas.xlsx (3 normalized sheets)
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

---

## Key Files Reference

| File | Lines | Purpose |
|------|-------|---------|
| `app.py` | 332 | Main application (UI + business logic + persistence) |
| `test_parsing.py` | 96 | Unit tests for XML parsing |
| `requirements.txt` | 4 | Dependencies (streamlit, pandas, openpyxl, requests) |
| `base_datos_ventas.xlsx` | Dynamic | Local database (created on first run) |
| `Gemini.md` | 62 | Original project specification |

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
Proyecto_Factura_Copia/
├── database/
│   ├── __init__.py                   # Package marker
│   ├── init_db.sql                   # Schema DDL (~350 lines)
│   ├── db_manager.py                 # PostgreSQLManager class (~300 lines)
│   ├── test_connection.py            # Connection test script
│   └── test_deduplication.py         # Deduplication logic tests
├── docs/
│   ├── consultas_sql_ejemplos.md     # 30+ useful SQL queries
│   ├── setup_postgresql.md           # Setup guide
│   ├── troubleshooting.md            # Common issues & solutions
│   ├── mcp_usage.md                  # MCP comprehensive guide (400+ lines) [NEW]
│   ├── mcp_integration_guide.py      # MCP Streamlit UI (300+ lines) [NEW]
│   └── mcp_config_claude_desktop.json # MCP config template [NEW]
├── app.py                            # Modified (6 integration points)
├── setup_database.py                 # Interactive DB setup script
├── requirements.txt                  # Updated with psycopg2-binary, python-dotenv
├── .env                              # Credentials (gitignored)
├── .env.example                      # Template
└── .gitignore                        # Updated to exclude .env
```

### Testing

#### Test 1: Connection
```bash
python database/test_connection.py
```
Verifies: Connection, tables, views, stats

#### Test 2: Deduplication
```bash
python database/test_deduplication.py
```
Runs 6 automated tests:
- Insert new cliente
- Update existing cliente (UPSERT)
- Insert new venta
- Skip duplicate venta
- Products only from new folios
- Batch with mixed data

#### Test 3: SQL Queries
```bash
psql -h localhost -U postgres -d dte_facturas_chile
```
```sql
SELECT COUNT(*) FROM ventas;
SELECT * FROM resumen_ventas_por_cliente LIMIT 10;
\dt  -- List tables
\dv  -- List views
```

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

### "Error al parsear XML"
- Cause: Malformed XML structure or unexpected namespace
- Fix: Check XML structure with XML validator, verify `<SetDTE>` wrapper exists

### Google Sheets sync fails with 404
- Cause: Using wrong URL (script editor URL instead of deployment URL)
- Fix: Redeploy Apps Script → "Deploy" → "New Deployment" → Copy "Web App URL" ending in `/exec`

### Duplicate invoices not being detected
- Cause: Folio data type mismatch (string vs int)
- Fix: Verify Folio is converted to int at parsing (line 68) and consistently used

### Excel file corruption
- Cause: Process interrupted mid-write
- Fix: Delete `base_datos_ventas.xlsx`, reprocess source XMLs (deduplication will recreate)

---

**Last Updated**: Structure matches app.py as of January 2025
**Maintained By**: Claude Code (auto-generated documentation)
