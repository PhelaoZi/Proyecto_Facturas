# Guía de Setup PostgreSQL - Sistema de Facturas DTE Chile

Esta guía te ayudará a configurar PostgreSQL para el sistema de facturas DTE, incluyendo la instalación, configuración inicial y setup del MCP server para consultas en lenguaje natural.

---

## Tabla de Contenidos

1. [Requisitos Previos](#requisitos-previos)
2. [Instalación de PostgreSQL](#instalación-de-postgresql)
3. [Configuración del Proyecto](#configuración-del-proyecto)
4. [Verificación del Setup](#verificación-del-setup)
5. [Configuración de MCP](#configuración-de-mcp)
6. [Próximos Pasos](#próximos-pasos)

---

## Requisitos Previos

### Software Necesario
- **Python 3.8+** con pip
- **PostgreSQL 12+** (se instalará en esta guía)
- **Node.js 16+** y npm (para MCP server)
- **Git Bash** o terminal compatible (Windows)

### Verificar Instalaciones
```bash
# Verificar Python
python --version

# Verificar pip
pip --version

# Verificar Node.js (para MCP)
node --version
npm --version
```

---

## Instalación de PostgreSQL

### Opción 1: Instalador Oficial (Recomendado para Windows)

1. **Descargar PostgreSQL:**
   - Visita: https://www.postgresql.org/download/windows/
   - Descarga el instalador EDB para Windows
   - Versión recomendada: PostgreSQL 16.x

2. **Ejecutar Instalador:**
   - Doble clic en el archivo `.exe` descargado
   - Instalación típica: `C:\Program Files\PostgreSQL\16\`

3. **Configuración Durante Instalación:**
   - **Password del usuario `postgres`:** Elige una contraseña segura y guárdala (la necesitarás después)
   - **Puerto:** 5432 (por defecto, déjalo así)
   - **Locale:** Spanish, Chile (o el que prefieras)
   - **Componentes:** Instalar todos (Server, pgAdmin, Command Line Tools, Stack Builder)

4. **Verificar Instalación:**
   ```bash
   # Abrir Command Prompt o PowerShell
   psql --version
   ```

   Si no reconoce el comando, agrega PostgreSQL al PATH:
   - Buscar "Variables de entorno" en Windows
   - Agregar a Path: `C:\Program Files\PostgreSQL\16\bin`

### Opción 2: Docker (Alternativa)

```bash
# Descargar imagen PostgreSQL
docker pull postgres:16

# Ejecutar contenedor
docker run --name postgres-facturas -e POSTGRES_PASSWORD=tu_password -p 5432:5432 -d postgres:16

# Verificar que está corriendo
docker ps
```

### Configurar Acceso Remoto (Opcional)

Si necesitas acceder desde otras máquinas:

1. Editar `postgresql.conf`:
   ```
   listen_addresses = '*'
   ```

2. Editar `pg_hba.conf`:
   ```
   host    all             all             0.0.0.0/0            md5
   ```

3. Reiniciar PostgreSQL:
   ```bash
   # Windows (como administrador)
   net stop postgresql-x64-16
   net start postgresql-x64-16
   ```

---

## Configuración del Proyecto

### Paso 1: Instalar Dependencias Python

```bash
# Navegar al directorio del proyecto
cd C:\Users\Usuario\Desktop\Proyecto_Factura_Copia

# Instalar dependencias
pip install -r requirements.txt
```

Esto instalará:
- `psycopg2-binary` - Driver PostgreSQL para Python
- `python-dotenv` - Manejo de variables de entorno
- `streamlit`, `pandas`, `openpyxl`, `requests` (existentes)

### Paso 2: Ejecutar Script de Setup

El script interactivo creará la base de datos y ejecutará el schema completo:

```bash
python setup_database.py
```

**Qué hace este script:**
1. Solicita credenciales del usuario administrador (usualmente `postgres`)
2. Prueba la conexión a PostgreSQL
3. Crea la base de datos `dte_facturas_chile`
4. Ejecuta `database/init_db.sql`:
   - Crea tablas: `clientes`, `ventas`, `productos`
   - Crea índices para optimizar consultas
   - Crea vistas: `resumen_ventas_por_cliente`, `productos_mas_vendidos`, etc.
   - Crea usuario read-only `mcp_readonly` para MCP
5. Verifica que todo se creó correctamente
6. Opcionalmente genera archivo `.env` con credenciales

**Ejemplo de ejecución:**
```
===================================================================
  Credenciales de Administrador PostgreSQL
===================================================================

Ingrese las credenciales del usuario administrador (usualmente 'postgres'):
  Host [localhost]: localhost
  Puerto [5432]: 5432
  Usuario admin [postgres]: postgres
  Contraseña: ********

[Paso 1] Probando conexión a PostgreSQL...
✓ Conexión exitosa a PostgreSQL

[Paso 2] Creando base de datos 'dte_facturas_chile'...
✓ Base de datos 'dte_facturas_chile' creada exitosamente

[Paso 3] Ejecutando schema desde 'database/init_db.sql'...
✓ Schema ejecutado exitosamente

[Paso 4] Verificando schema creado...
  Tablas creadas (3):
    - clientes
    - productos
    - ventas

  Vistas creadas (4):
    - productos_mas_vendidos
    - resumen_ventas_por_cliente
    - ventas_mensuales
    - ventas_por_comuna

  Usuario read-only: mcp_readonly ✓
✓ Verificación completada

[Paso 5] Generando archivo .env...
  ¿Desea guardar las credenciales en .env? (s/N): s
✓ Archivo .env creado en: C:\Users\Usuario\Desktop\Proyecto_Factura_Copia\.env

===================================================================
  Configuración Completada
===================================================================
```

### Paso 3: Verificar Archivo .env

El archivo `.env` debe contener (si optaste por crearlo):

```env
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=dte_facturas_chile
POSTGRES_USER=postgres
POSTGRES_PASSWORD=tu_password_aqui
POSTGRES_MCP_USER=mcp_readonly
POSTGRES_MCP_PASSWORD=mcp_readonly_2025
```

**Seguridad:** Este archivo está excluido de Git en `.gitignore`. No lo subas a ningún repositorio.

---

## Verificación del Setup

### Test 1: Conexión Básica

```bash
python database/test_connection.py
```

Debe mostrar:
```
===================================================================
  Test de Conexión PostgreSQL - Sistema de Facturas DTE
===================================================================

Conectando a: dte_facturas_chile@localhost:5432
Usuario: postgres

[TEST] Test de Conexión
✓ Conexión exitosa: PostgreSQL 16.x...

[TEST] Verificación de Tablas
✓ Tabla 'clientes' existe
✓ Tabla 'ventas' existe
✓ Tabla 'productos' existe

  Vistas encontradas (4):
    - productos_mas_vendidos
    - resumen_ventas_por_cliente
    - ventas_mensuales
    - ventas_por_comuna

===================================================================
  Test EXITOSO: PostgreSQL configurado correctamente
===================================================================
```

### Test 2: Lógica de Deduplicación

```bash
python database/test_deduplication.py
```

Ejecuta 6 tests automatizados que verifican:
- Inserción de clientes nuevos
- Actualización de clientes existentes (UPSERT)
- Inserción de ventas nuevas
- Skip de ventas duplicadas
- Productos solo de folios nuevos
- Batch con datos mezclados

Debe mostrar:
```
===================================================================
  TODOS LOS TESTS PASARON - Lógica de deduplicación correcta
===================================================================
```

### Test 3: Conectar con psql (CLI)

```bash
psql -h localhost -U postgres -d dte_facturas_chile
```

Ejecutar consulta de prueba:
```sql
SELECT COUNT(*) FROM clientes;
SELECT COUNT(*) FROM ventas;
SELECT COUNT(*) FROM productos;
\dt  -- Listar tablas
\dv  -- Listar vistas
\q   -- Salir
```

### Test 4: Conectar con pgAdmin (GUI)

1. Abrir pgAdmin 4 (instalado con PostgreSQL)
2. Crear nueva conexión:
   - Name: `Facturas DTE Chile`
   - Host: `localhost`
   - Port: `5432`
   - Database: `dte_facturas_chile`
   - Username: `postgres`
   - Password: `tu_password`
3. Explorar schema `public` → Tables
4. Ejecutar consultas en Query Tool

---

## Configuración de MCP

El MCP (Model Context Protocol) permite hacer consultas SQL en lenguaje natural mediante Claude Code CLI.

### Paso 1: Instalar MCP Server PostgreSQL

```bash
# Opción 1: Global (recomendado)
npm install -g @modelcontextprotocol/server-postgres

# Opción 2: npx automático (no requiere instalación)
# Se configura directamente en el JSON
```

### Paso 2: Configurar Claude CLI

Editar o crear el archivo de configuración de Claude:

**Ubicación:**
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Path completo: `C:\Users\Usuario\AppData\Roaming\Claude\claude_desktop_config.json`

**Contenido:**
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

**Notas:**
- Usuario `mcp_readonly` tiene permisos solo de **lectura** (SELECT)
- No puede modificar, insertar o eliminar datos (seguridad)
- Connection string format: `postgresql://USER:PASSWORD@HOST:PORT/DATABASE`

### Paso 3: Reiniciar Claude Code CLI

```bash
# Cerrar cualquier sesión activa de Claude Code
# Abrir nueva terminal y ejecutar Claude Code
```

### Paso 4: Probar MCP

En Claude Code CLI, prueba estas consultas en lenguaje natural:

```
Usuario: Conectar a la base de datos de facturas
Claude: [Se conecta automáticamente al MCP server postgres-dte-facturas]

Usuario: ¿Cuántas facturas hay en total?
Claude: [Ejecuta: SELECT COUNT(*) FROM ventas;]

Usuario: Muéstrame los 5 clientes con mayor facturación
Claude: [Ejecuta query apropiada y muestra resultados]

Usuario: ¿Cuál es el producto más vendido?
Claude: [Consulta vista productos_mas_vendidos]
```

### Troubleshooting MCP

**Problema:** Claude no puede conectarse al MCP server

**Solución:**
1. Verificar que el archivo JSON esté en la ubicación correcta
2. Verificar que el JSON esté bien formado (usar JSONLint.com)
3. Verificar credenciales: `psql -h localhost -U mcp_readonly -d dte_facturas_chile`
4. Revisar logs de Claude CLI
5. Reiniciar completamente Claude Code

**Problema:** MCP conecta pero no encuentra tablas

**Solución:**
1. Verificar que el usuario `mcp_readonly` existe:
   ```sql
   SELECT usename FROM pg_user WHERE usename = 'mcp_readonly';
   ```
2. Otorgar permisos si falta:
   ```sql
   GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
   ```

---

## Próximos Pasos

### Configurar Streamlit App

1. **Ejecutar aplicación:**
   ```bash
   streamlit run app.py
   ```

2. **En el sidebar:**
   - Activar checkbox "Habilitar PostgreSQL"
   - Expandir "Credenciales PostgreSQL"
   - Ingresar credenciales (ya cargadas desde .env)
   - Click "Probar Conexión" → debe mostrar ✓

3. **Procesar facturas:**
   - Subir archivos XML
   - Click "Procesar Facturas"
   - Ver métricas de Excel + PostgreSQL

### Explorar Consultas SQL

- [consultas_sql_ejemplos.md](consultas_sql_ejemplos.md) - 30+ ejemplos de queries útiles

### Resolver Problemas

- [troubleshooting.md](troubleshooting.md) - Solución a problemas comunes

---

## Recursos Adicionales

### Documentación Oficial
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [psycopg2 Documentation](https://www.psycopg.org/docs/)
- [MCP Protocol](https://modelcontextprotocol.io/)

### Herramientas Útiles
- **pgAdmin 4:** GUI para administrar PostgreSQL (instalado con PostgreSQL)
- **DBeaver:** Cliente universal de base de datos (alternativa)
- **TablePlus:** Cliente moderno (versión gratuita disponible)

### Backup y Restauración

**Crear backup:**
```bash
pg_dump -h localhost -U postgres -d dte_facturas_chile -F c -b -v -f backup_facturas.backup
```

**Restaurar backup:**
```bash
pg_restore -h localhost -U postgres -d dte_facturas_chile -v backup_facturas.backup
```

### Monitoreo

**Tamaño de base de datos:**
```sql
SELECT
    pg_size_pretty(pg_database_size('dte_facturas_chile')) AS db_size;
```

**Tamaño de tablas:**
```sql
SELECT
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

---

**Última actualización:** Enero 2025

**Soporte:**
- Issues: https://github.com/tu_usuario/proyecto_facturas/issues
- Documentación: [../CLAUDE.md](../CLAUDE.md)
