# Troubleshooting - Sistema de Facturas DTE Chile con PostgreSQL

Guía de solución de problemas comunes al usar PostgreSQL y MCP en el sistema de facturas.

---

## Tabla de Contenidos

1. [Problemas de Conexión](#problemas-de-conexión)
2. [Errores de Instalación](#errores-de-instalación)
3. [Problemas de Deduplicación](#problemas-de-deduplicación)
4. [Errores de MCP](#errores-de-mcp)
5. [Problemas de Rendimiento](#problemas-de-rendimiento)
6. [Errores de Streamlit](#errores-de-streamlit)

---

## Problemas de Conexión

### Error: "No se pudo conectar a PostgreSQL"

**Síntomas:**
```
✗ ERROR: No se pudo conectar a PostgreSQL: could not connect to server
```

**Causas y Soluciones:**

#### 1. PostgreSQL no está corriendo

**Verificar estado (Windows):**
```bash
# Como administrador
sc query postgresql-x64-16
```

**Iniciar servicio:**
```bash
net start postgresql-x64-16
```

**Configurar inicio automático:**
1. Win + R → `services.msc`
2. Buscar "postgresql-x64-16"
3. Click derecho → Propiedades
4. Tipo de inicio: Automático

#### 2. Puerto incorrecto

**Verificar puerto configurado:**
```bash
psql -h localhost -U postgres -c "SHOW port;"
```

**Cambiar puerto en app:**
- Sidebar → PostgreSQL → Puerto: 5432 (o el puerto correcto)

#### 3. Firewall bloqueando conexión

**Windows Firewall:**
1. Panel de Control → Firewall → Configuración avanzada
2. Reglas de entrada → Nueva regla
3. Puerto TCP 5432 → Permitir conexión

#### 4. Credenciales incorrectas

**Probar credenciales manualmente:**
```bash
psql -h localhost -U postgres -d dte_facturas_chile
```

Si falla, resetear password:
```bash
# Como administrador en PowerShell
psql -U postgres
ALTER USER postgres PASSWORD 'nueva_password';
\q
```

### Error: "FATAL: database 'dte_facturas_chile' does not exist"

**Solución:**
Ejecutar script de setup:
```bash
python setup_database.py
```

Si ya existe pero no puedes conectarte:
```sql
-- Verificar que existe
SELECT datname FROM pg_database WHERE datname = 'dte_facturas_chile';

-- Si no existe, crearla
CREATE DATABASE dte_facturas_chile;
```

### Error: "FATAL: password authentication failed for user"

**Soluciones:**

1. **Verificar archivo .env:**
   ```env
   POSTGRES_PASSWORD=tu_password_correcta_aqui
   ```

2. **Editar pg_hba.conf** (si es problema de autenticación):
   - Ubicación: `C:\Program Files\PostgreSQL\16\data\pg_hba.conf`
   - Cambiar `peer` por `md5` en todas las líneas
   - Reiniciar PostgreSQL

3. **Resetear password del usuario:**
   ```bash
   # Conectar como postgres sin password (si es posible)
   psql -U postgres
   ALTER USER postgres PASSWORD 'nueva_password';
   \q
   ```

---

## Errores de Instalación

### Error: "pip install psycopg2-binary" falla

**Síntomas:**
```
error: Microsoft Visual C++ 14.0 or greater is required
```

**Soluciones:**

#### Opción 1: Usar binario precompilado (recomendado)
```bash
pip install psycopg2-binary --no-cache-dir
```

#### Opción 2: Instalar Build Tools
1. Descargar: https://visualstudio.microsoft.com/visual-cpp-build-tools/
2. Instalar "Desktop development with C++"
3. Reintentar: `pip install psycopg2-binary`

#### Opción 3: Wheel precompilado
```bash
# Buscar wheel apropiado en https://www.lfd.uci.edu/~gohlke/pythonlibs/#psycopg
# Descargar para tu versión de Python
pip install psycopg2‑2.9.9‑cp311‑cp311‑win_amd64.whl
```

### Error: "python-dotenv" no se instala

**Solución:**
```bash
# Actualizar pip primero
python -m pip install --upgrade pip

# Reintentar instalación
pip install python-dotenv
```

### Error: "Module 'database' not found"

**Síntomas:**
```python
ModuleNotFoundError: No module named 'database'
```

**Soluciones:**

1. **Verificar estructura de directorios:**
   ```
   Proyecto_Factura_Copia/
   ├── database/
   │   ├── __init__.py  ← Debe existir
   │   └── db_manager.py
   └── app.py
   ```

2. **Ejecutar desde directorio raíz:**
   ```bash
   cd C:\Users\Usuario\Desktop\Proyecto_Factura_Copia
   streamlit run app.py
   ```

3. **Verificar imports en app.py:**
   ```python
   import sys
   sys.path.insert(0, os.path.dirname(__file__))
   from database.db_manager import PostgreSQLManager
   ```

---

## Problemas de Deduplicación

### Error: "Facturas duplicadas no se detectan"

**Síntomas:**
- Misma factura se inserta múltiples veces
- COUNT(*) aumenta incorrectamente

**Causas y Soluciones:**

#### 1. Folio como string en lugar de int

**Verificar tipo de dato:**
```sql
SELECT pg_typeof(folio) FROM ventas LIMIT 1;
-- Debe ser: integer
```

**Si es varchar, corregir:**
```sql
ALTER TABLE ventas ALTER COLUMN folio TYPE INTEGER USING folio::integer;
```

#### 2. Cache de sesión en Streamlit

**Limpiar session_state:**
- Botón "C" en sidebar de Streamlit (Clear cache)
- O reiniciar app: Ctrl+C y `streamlit run app.py`

#### 3. Verificar lógica de skip

**Test manual:**
```sql
-- Insertar folio 12345
INSERT INTO ventas (folio, fecha, rut_cliente, monto_total)
VALUES (12345, '2025-01-15', 'TEST-001', 100000);

-- Verificar
SELECT COUNT(*) FROM ventas WHERE folio = 12345;
-- Debe ser: 1

-- Reintentar insert (debe fallar por PK)
INSERT INTO ventas (folio, fecha, rut_cliente, monto_total)
VALUES (12345, '2025-01-15', 'TEST-001', 100000);
-- ERROR: duplicate key value violates unique constraint "ventas_pkey"
```

### Error: "Cliente se duplica en lugar de actualizarse"

**Síntomas:**
- Mismo RUT aparece múltiples veces en tabla clientes

**Verificar constraint:**
```sql
SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'clientes' AND constraint_type = 'PRIMARY KEY';
```

**Si falta PRIMARY KEY:**
```sql
-- Eliminar duplicados primero
DELETE FROM clientes a USING clientes b
WHERE a.rut_cliente = b.rut_cliente AND a.created_at < b.created_at;

-- Agregar PRIMARY KEY
ALTER TABLE clientes ADD PRIMARY KEY (rut_cliente);
```

### Error: Foreign Key violation

**Síntomas:**
```
ERROR: insert or update on table "ventas" violates foreign key constraint "fk_ventas_cliente"
DETAIL: Key (rut_cliente)=(12345678-9) is not present in table "clientes".
```

**Solución:**
Asegurarse que clientes se insertan ANTES que ventas:

```python
# En db_manager.py (línea 234)
# PASO 1: Guardar Clientes
for _, cliente in df_clientes.iterrows():
    # ... insert cliente ...

# PASO 2: Obtener Folios Existentes
# PASO 3: Guardar Ventas (depende de clientes)
```

**Verificar orden de inserción:**
```sql
-- Ver que todos los RUT en ventas existen en clientes
SELECT v.rut_cliente
FROM ventas v
LEFT JOIN clientes c ON v.rut_cliente = c.rut_cliente
WHERE c.rut_cliente IS NULL;
-- Debe retornar 0 filas
```

---

## Errores de MCP

### Error: MCP server no conecta

**Síntomas:**
- Claude Code no puede ejecutar consultas SQL
- Error: "No MCP servers found"

**Soluciones:**

#### 1. Verificar ubicación del archivo config

**Windows:**
```
C:\Users\Usuario\AppData\Roaming\Claude\claude_desktop_config.json
```

**Verificar que existe:**
```bash
cd %APPDATA%\Claude
dir claude_desktop_config.json
```

#### 2. Verificar formato JSON

**JSON debe ser válido:**
```json
{
  "mcpServers": {
    "postgres-dte-facturas": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-postgres",
        "postgresql://mcp_readonly:mcp_readonly_2025@localhost:5432/dte_facturas_chile"
      ]
    }
  }
}
```

**Validar JSON:**
- Usar https://jsonlint.com/
- No debe haber comas finales
- Comillas dobles, no simples

#### 3. Probar connection string manualmente

```bash
psql postgresql://mcp_readonly:mcp_readonly_2025@localhost:5432/dte_facturas_chile
```

Si falla:
- Verificar que usuario `mcp_readonly` existe
- Verificar password
- Verificar que tiene permisos SELECT

#### 4. Reinstalar MCP server

```bash
# Desinstalar
npm uninstall -g @modelcontextprotocol/server-postgres

# Limpiar cache
npm cache clean --force

# Reinstalar
npm install -g @modelcontextprotocol/server-postgres
```

#### 5. Logs de MCP

**Claude Code muestra logs al iniciar:**
```
MCP Server [postgres-dte-facturas]: Starting...
MCP Server [postgres-dte-facturas]: Connected successfully
```

Si no aparece, revisar:
1. Claude Code CLI actualizado
2. Node.js instalado y en PATH
3. Permisos de ejecución

### Error: "MCP conecta pero no encuentra tablas"

**Solución:**
Otorgar permisos SELECT al usuario read-only:

```sql
-- Conectar como postgres
psql -U postgres -d dte_facturas_chile

-- Otorgar permisos
GRANT CONNECT ON DATABASE dte_facturas_chile TO mcp_readonly;
GRANT USAGE ON SCHEMA public TO mcp_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO mcp_readonly;

-- Para tablas futuras
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO mcp_readonly;

-- Verificar
\du mcp_readonly
```

---

## Problemas de Rendimiento

### PostgreSQL lento al insertar muchos registros

**Síntomas:**
- Carga masiva tarda demasiado
- App se congela durante procesamiento

**Soluciones:**

#### 1. Usar batch inserts

**Verificar en db_manager.py:**
```python
# Cambiar:
for row in df:
    cur.execute("INSERT INTO ...")

# Por:
from psycopg2.extras import execute_batch
execute_batch(cur, "INSERT INTO ...", data_list, page_size=1000)
```

#### 2. Deshabilitar índices temporalmente

```sql
-- Antes de carga masiva
DROP INDEX idx_ventas_fecha;
DROP INDEX idx_ventas_cliente;

-- Ejecutar carga

-- Después de carga
CREATE INDEX idx_ventas_fecha ON ventas(fecha DESC);
CREATE INDEX idx_ventas_cliente ON ventas(rut_cliente);
```

#### 3. Aumentar límites de PostgreSQL

**Editar postgresql.conf:**
```
shared_buffers = 256MB
work_mem = 16MB
maintenance_work_mem = 128MB
```

Reiniciar PostgreSQL después de cambios.

#### 4. Usar transacciones más grandes

**En db_manager.py (línea 227):**
```python
# Commit cada 1000 registros en lugar de por cada uno
if count % 1000 == 0:
    self.conn.commit()
```

### Consultas SQL lentas

**Síntomas:**
- MCP queries tardan > 5 segundos
- Vistas lentas

**Soluciones:**

#### 1. Analizar query plan

```sql
EXPLAIN ANALYZE
SELECT * FROM resumen_ventas_por_cliente
ORDER BY total_facturado DESC
LIMIT 10;
```

Buscar:
- Seq Scan (malo) → necesita índice
- Index Scan (bueno)

#### 2. Crear índices faltantes

```sql
-- Ejemplo: si búsquedas por fecha son lentas
CREATE INDEX idx_ventas_fecha_desc ON ventas(fecha DESC);

-- Si búsquedas de productos por nombre son lentas
CREATE INDEX idx_productos_nombre_trgm ON productos USING gin(nombre_producto gin_trgm_ops);
```

#### 3. Vacuum y Analyze

```sql
-- Actualizar estadísticas
VACUUM ANALYZE;

-- Ver estadísticas de tablas
SELECT
    schemaname,
    tablename,
    last_vacuum,
    last_analyze
FROM pg_stat_user_tables;
```

---

## Errores de Streamlit

### Error: "NameError: name 'create_db_manager_from_config' is not defined"

**Solución:**
Verificar imports en app.py (líneas 9-11):
```python
import sys
sys.path.insert(0, os.path.dirname(__file__))
from database.db_manager import PostgreSQLManager, create_db_manager_from_config
```

### Error: Session state no persiste

**Síntomas:**
- Configuración de PostgreSQL se pierde al hacer click en botones

**Solución:**
Usar `st.session_state` correctamente:

```python
# Guardar config FUERA del expander
if enable_postgresql:
    st.session_state.db_config = {...}
else:
    if 'db_config' in st.session_state:
        del st.session_state.db_config
```

### Error: "TypeError: 'NoneType' object is not iterable"

**Síntomas:**
```python
TypeError: 'NoneType' object is not iterable
  File "app.py", line 246, in save_to_postgresql
    resultado = db.save_to_postgresql(df_ventas, df_productos, df_clientes)
```

**Solución:**
Verificar que db.save_to_postgresql siempre retorna un dict:

```python
# En db_manager.py
if not self.conn:
    return {
        'success': False,
        'error': 'No hay conexión'
    }
```

---

## Comandos Útiles de Diagnóstico

### PostgreSQL

```sql
-- Versión de PostgreSQL
SELECT version();

-- Tamaño de base de datos
SELECT pg_size_pretty(pg_database_size('dte_facturas_chile'));

-- Tablas más grandes
SELECT
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Conexiones activas
SELECT
    pid,
    usename,
    application_name,
    state,
    query
FROM pg_stat_activity
WHERE datname = 'dte_facturas_chile';

-- Locks activos
SELECT * FROM pg_locks WHERE database = (SELECT oid FROM pg_database WHERE datname = 'dte_facturas_chile');
```

### Python

```bash
# Verificar versión de librerías
pip list | findstr psycopg2
pip list | findstr dotenv
pip list | findstr streamlit

# Ver logs detallados
streamlit run app.py --logger.level=debug

# Probar imports
python -c "from database.db_manager import PostgreSQLManager; print('OK')"
```

### Sistema

```bash
# Ver servicios PostgreSQL
sc query postgresql-x64-16

# Ver puertos en uso
netstat -ano | findstr :5432

# Ver procesos Python
tasklist | findstr python
```

---

## Recursos Adicionales

### Logs

- **PostgreSQL:** `C:\Program Files\PostgreSQL\16\data\log\`
- **Streamlit:** Terminal donde ejecutaste `streamlit run app.py`
- **MCP:** Logs de Claude Code CLI

### Herramientas de Debugging

- **pgAdmin 4:** GUI para explorar PostgreSQL
- **DBeaver:** Cliente universal de DB
- **VSCode con extensión PostgreSQL:** Debugging SQL

### Documentación

- [PostgreSQL Error Codes](https://www.postgresql.org/docs/current/errcodes-appendix.html)
- [psycopg2 FAQ](https://www.psycopg.org/docs/faq.html)
- [Streamlit Debugging](https://docs.streamlit.io/library/advanced-features/debugging)

---

## Contacto y Soporte

Si ninguna solución funcionó:

1. **Crear Issue en GitHub** con:
   - Descripción detallada del error
   - Logs completos
   - Versiones de software (Python, PostgreSQL, librerías)
   - Sistema operativo

2. **Información a incluir:**
   ```bash
   # Versiones
   python --version
   psql --version
   pip list

   # Estado PostgreSQL
   sc query postgresql-x64-16

   # Test de conexión
   python database/test_connection.py
   ```

---

**Última actualización:** Enero 2025
