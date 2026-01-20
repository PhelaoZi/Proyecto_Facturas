# Guía de Pruebas: MCP PostgreSQL Integration

## Resumen

Esta guía proporciona instrucciones paso a paso para probar y verificar la integración de MCP (Model Context Protocol) con PostgreSQL para el sistema de facturas DTE.

**Tiempo estimado**: 30-45 minutos
**Prerrequisitos**: PostgreSQL configurado, Node.js instalado

---

## Checklist de Verificación Pre-Instalación

### ✅ Paso 1: Verificar Node.js

```bash
node --version
```

**Resultado esperado**: `v18.0.0` o superior (idealmente v20+)

**Si falla**:
- Descargar e instalar desde: https://nodejs.org/
- Reiniciar terminal después de instalar
- Verificar nuevamente

---

### ✅ Paso 2: Verificar PostgreSQL está corriendo

**Windows (PowerShell como Administrador):**
```powershell
Get-Service -Name postgresql*
```

**Resultado esperado**:
```
Status   Name               DisplayName
------   ----               -----------
Running  postgresql-x64-17  postgresql-x64-17 - PostgreSQL Server 17
```

**Si está detenido**:
```powershell
Start-Service postgresql-x64-17
```

**macOS/Linux:**
```bash
sudo systemctl status postgresql
# o
pg_ctl status -D /usr/local/var/postgres
```

---

### ✅ Paso 3: Verificar base de datos existe

```bash
psql -h localhost -U postgres -l | findstr dte_facturas_chile
```

**Resultado esperado**: Una línea mostrando `dte_facturas_chile`

**Si no existe**:
```bash
cd C:\Users\Usuario\Desktop\Proyecto_Factura_Copia
python setup_database.py
```

---

### ✅ Paso 4: Verificar usuario readonly existe

```bash
set PGPASSWORD=zigurat
psql -h localhost -U postgres -d dte_facturas_chile -c "\du mcp_readonly"
```

**Resultado esperado**:
```
                  List of roles
   Role name   |  Attributes  | Member of
---------------+--------------+-----------
 mcp_readonly  |              | {}
```

**Si no existe**, ejecutar como usuario `postgres`:
```sql
CREATE USER mcp_readonly WITH PASSWORD 'mcp_readonly_2025';
GRANT CONNECT ON DATABASE dte_facturas_chile TO mcp_readonly;
GRANT USAGE ON SCHEMA public TO mcp_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO mcp_readonly;
```

---

### ✅ Paso 5: Probar conexión con usuario readonly

```bash
set PGPASSWORD=mcp_readonly_2025
psql -h localhost -U mcp_readonly -d dte_facturas_chile -c "SELECT COUNT(*) FROM ventas;"
```

**Resultado esperado**: Un número (puede ser 0 si no hay datos aún)

**Si falla con "permission denied"**:
```sql
-- Como usuario postgres
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO mcp_readonly;
```

---

## Configuración de MCP

### ✅ Paso 6: Localizar archivo de configuración

**Windows:**
```
%APPDATA%\Claude\claude_desktop_config.json
```

Ruta completa típica:
```
C:\Users\Usuario\AppData\Roaming\Claude\claude_desktop_config.json
```

**macOS:**
```
~/Library/Application Support/Claude/claude_desktop_config.json
```

**Verificar si existe**:
```bash
# Windows (PowerShell)
Test-Path $env:APPDATA\Claude\claude_desktop_config.json

# macOS/Linux
ls -la ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

---

### ✅ Paso 7: Crear/Editar configuración

**Opción A: Copiar archivo de plantilla**

```bash
cd C:\Users\Usuario\Desktop\Proyecto_Factura_Copia

# Windows (PowerShell)
Copy-Item docs\mcp_config_claude_desktop.json $env:APPDATA\Claude\claude_desktop_config.json
```

**Opción B: Editar manualmente**

1. Abrir archivo en editor de texto (Notepad, VS Code)
2. Si NO existe, crear con contenido del archivo `docs/mcp_config_claude_desktop.json`
3. Si YA existe, agregar la entrada `postgres-dte-facturas` dentro de `mcpServers`

**Ejemplo de archivo final** (si ya tienes otros servidores MCP):
```json
{
  "mcpServers": {
    "storm-mcp-context7": {
      "url": "https://mcp-context7.storm-demo.workers.dev"
    },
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

---

### ✅ Paso 8: Validar JSON

**Opción A: Online**
1. Copiar el contenido del archivo JSON
2. Ir a https://jsonlint.com/
3. Pegar y verificar que dice "Valid JSON"

**Opción B: Comando (si tienes Python)**
```bash
python -m json.tool %APPDATA%\Claude\claude_desktop_config.json
```

**Resultado esperado**: JSON formateado sin errores

---

### ✅ Paso 9: Reiniciar Claude Desktop

**IMPORTANTE**: Debe ser reinicio completo, no solo cerrar ventana

**Windows:**
1. Clic derecho en ícono de Claude en bandeja del sistema
2. Seleccionar "Quit" o "Salir"
3. Esperar 5 segundos
4. Abrir Claude Desktop nuevamente desde el menú Inicio

**macOS:**
1. Cmd+Q o menú Claude → Quit Claude
2. Esperar 5 segundos
3. Abrir Claude Desktop desde Applications

---

### ✅ Paso 10: Verificar MCP está conectado

**En Claude Desktop:**
1. Buscar ícono de herramientas 🔧 en la interfaz
2. Hacer clic en el ícono
3. Debe aparecer: **"postgres-dte-facturas (connected)"**

**Si aparece "disconnected" o error**, ver logs:
- Windows: `%APPDATA%\Claude\logs\`
- macOS: `~/Library/Logs/Claude/`
- Buscar archivos `.log` más recientes
- Buscar líneas con "mcp", "postgres", o "error"

---

## Pruebas Funcionales

### ✅ Test 1: Consulta básica de conteo

**En Claude Desktop, escribir:**
```
¿Cuántas facturas hay en total?
```

**Resultado esperado:**
- Claude responde con un número (ej: "Hay 1,247 facturas en el sistema")
- Puede mostrar el SQL ejecutado: `SELECT COUNT(*) FROM ventas;`

**Validación manual:**
```bash
set PGPASSWORD=mcp_readonly_2025
psql -h localhost -U mcp_readonly -d dte_facturas_chile -c "SELECT COUNT(*) FROM ventas;"
```

Los números deben coincidir.

---

### ✅ Test 2: Consulta básica de clientes

**En Claude Desktop:**
```
¿Cuántos clientes tenemos registrados?
```

**Resultado esperado:**
- Número de clientes únicos
- SQL: `SELECT COUNT(*) FROM clientes;`

---

### ✅ Test 3: Top N con ordenamiento

**En Claude Desktop:**
```
Muéstrame los 5 clientes con mayor facturación
```

**Resultado esperado:**
- Tabla formateada con 5 filas
- Columnas: Nombre del cliente, facturación total
- Ordenado de mayor a menor

**Validación manual:**
```sql
SELECT
    c.razon_social,
    SUM(v.monto_total) as facturacion_total
FROM ventas v
JOIN clientes c ON v.rut_cliente = c.rut_cliente
GROUP BY c.razon_social
ORDER BY facturacion_total DESC
LIMIT 5;
```

---

### ✅ Test 4: Consulta con filtro temporal

**En Claude Desktop:**
```
¿Cuántas facturas se emitieron en enero 2025?
```

**Resultado esperado:**
- Número de facturas en ese mes
- SQL con `WHERE fecha BETWEEN '2025-01-01' AND '2025-01-31'`

---

### ✅ Test 5: Análisis de productos

**En Claude Desktop:**
```
¿Cuál es el producto más vendido?
```

**Resultado esperado:**
- Nombre del producto
- Cantidad total vendida
- SQL con `GROUP BY nombre_producto` y `ORDER BY SUM(cantidad) DESC`

---

### ✅ Test 6: Consulta geográfica

**En Claude Desktop:**
```
Cuántos clientes hay en Santiago
```

**Resultado esperado:**
- Número de clientes
- SQL con `WHERE comuna = 'Santiago'` o similar

---

### ✅ Test 7: Contexto conversacional

**Secuencia de preguntas:**

```
Pregunta 1: ¿Cuántos clientes hay en Santiago?
[Esperar respuesta]

Pregunta 2: ¿Cuál es su facturación promedio?
[Debe usar contexto de "clientes en Santiago"]

Pregunta 3: Muéstrame el top 3
[Debe mostrar top 3 clientes de Santiago]
```

**Resultado esperado:**
- Claude recuerda el contexto de "Santiago"
- No necesitas repetir "en Santiago" en cada pregunta
- Las consultas se filtran correctamente por Santiago

---

### ✅ Test 8: Comparación temporal

**En Claude Desktop:**
```
Compara las ventas de enero 2024 vs enero 2025
```

**Resultado esperado:**
- Dos cifras (una por cada mes)
- Cálculo de diferencia/porcentaje
- SQL con dos SUMs agrupados por mes/año

---

### ✅ Test 9: Análisis complejo

**En Claude Desktop:**
```
Dame un resumen de las ventas del último trimestre: total facturado, número de facturas, ticket promedio, y top 3 productos
```

**Resultado esperado:**
- Claude ejecuta múltiples queries o un query complejo
- Presenta resultados organizados:
  - Total facturado (suma)
  - Número de facturas (conteo)
  - Ticket promedio (total/número)
  - Top 3 productos con cantidades

---

### ✅ Test 10: Error handling

**En Claude Desktop:**
```
Muéstrame las facturas de un cliente que no existe: RUT 11111111-1
```

**Resultado esperado:**
- Claude ejecuta query correctamente
- Responde "No se encontraron facturas para ese RUT" o similar
- No genera error de SQL

---

## Pruebas de la UI Streamlit

### ✅ Test 11: Ejecutar UI de integración

```bash
cd C:\Users\Usuario\Desktop\Proyecto_Factura_Copia
streamlit run docs/mcp_integration_guide.py
```

**Resultado esperado:**
- Navegador abre en http://localhost:8501
- Interfaz carga sin errores
- Tres tabs visibles: "Guía de Configuración", "Ejemplos", "Estado DB"

---

### ✅ Test 12: Tab "Guía de Configuración"

**Acciones:**
1. Leer instrucciones de Paso 1-5
2. Hacer clic en "🧪 Probar Conexión PostgreSQL"
3. Hacer clic en "📋 Descargar Configuración MCP"

**Resultado esperado:**
- Botón de prueba muestra "✅ Conexión exitosa"
- Métricas muestran números correctos (facturas, clientes, productos)
- Descarga genera archivo `claude_desktop_config.json` válido

---

### ✅ Test 13: Tab "Ejemplos"

**Acciones:**
1. Navegar al tab "Ejemplos"
2. Expandir varias preguntas de ejemplo en diferentes categorías
3. Leer las sugerencias

**Resultado esperado:**
- Cada categoría tiene 3-5 ejemplos
- Expandir muestra la pregunta sugerida y explicación
- No hay errores de carga

---

### ✅ Test 14: Tab "Estado DB"

**Acciones:**
1. Navegar al tab "Estado DB"
2. Verificar métricas
3. Expandir "Ver Schema de Tablas"
4. Expandir "Ejecutar Query de Prueba"
5. Seleccionar query: `SELECT COUNT(*) as total FROM ventas;`
6. Hacer clic en "▶️ Ejecutar Query"

**Resultado esperado:**
- Métricas muestran números correctos
- Schema se despliega correctamente
- Query se ejecuta y muestra tabla con resultado
- Si seleccionas query INSERT/UPDATE, muestra error "Solo se permiten queries SELECT"

---

## Pruebas de Documentación

### ✅ Test 15: Verificar archivos creados

```bash
cd C:\Users\Usuario\Desktop\Proyecto_Factura_Copia\docs

# Verificar existencia
dir mcp*.* /b

# Debe listar:
# mcp_config_claude_desktop.json
# mcp_integration_guide.py
# mcp_usage.md
```

---

### ✅ Test 16: Leer documentación completa

**Abrir archivo:**
```
docs/mcp_usage.md
```

**Verificar secciones:**
- [ ] Introducción
- [ ] Configuración Inicial (Paso 1-5)
- [ ] Uso en Claude Desktop
- [ ] Uso en Claude Code CLI
- [ ] Ejemplos por Categoría (6 categorías con múltiples ejemplos cada una)
- [ ] Capacidades del Servidor MCP
- [ ] Troubleshooting (5+ problemas comunes)
- [ ] Mejores Prácticas (6 consejos)
- [ ] Limitaciones
- [ ] FAQ (7+ preguntas)
- [ ] Recursos Adicionales

**Resultado esperado**: Todas las secciones están completas y sin errores de formato

---

### ✅ Test 17: Verificar links en CLAUDE.md

**Abrir archivo:**
```
CLAUDE.md
```

**Buscar sección:** "MCP Configuration" (alrededor de línea 417)

**Verificar:**
- [ ] Sección tiene subsecciones: Quick Start, Interactive Setup Guide, Natural Language Query Examples, MCP Documentation, How It Works, Troubleshooting
- [ ] Links a `docs/mcp_usage.md` funcionan
- [ ] Links a `docs/mcp_integration_guide.py` funcionan
- [ ] Links a `docs/mcp_config_claude_desktop.json` funcionan
- [ ] File Structure section lista los 3 nuevos archivos MCP

---

## Troubleshooting de Problemas Comunes

### Problema 1: "MCP server not found"

**Diagnóstico:**
```bash
# Verificar Node.js
node --version

# Verificar npx funciona
npx --version

# Probar servidor MCP directamente
npx -y @modelcontextprotocol/server-postgres --help
```

**Soluciones:**
1. Reinstalar Node.js si versión < v18
2. Limpiar cache: `npm cache clean --force`
3. Verificar JSON config es válido: https://jsonlint.com/
4. Reiniciar Claude Desktop completamente (Quit, no minimize)

---

### Problema 2: "Connection failed to PostgreSQL"

**Diagnóstico:**
```bash
# Verificar PostgreSQL corriendo
Get-Service postgresql*

# Probar conexión manual
set PGPASSWORD=mcp_readonly_2025
psql -h localhost -U mcp_readonly -d dte_facturas_chile -c "SELECT 1;"
```

**Soluciones:**
1. Iniciar PostgreSQL: `Start-Service postgresql-x64-17`
2. Verificar credenciales en config JSON coinciden con `.env`
3. Recrear usuario readonly si es necesario

---

### Problema 3: "Permission denied" al ejecutar queries

**Diagnóstico:**
```sql
-- Como usuario postgres
\c dte_facturas_chile
\dp  -- Ver permisos de tablas
```

**Solución:**
```sql
-- Como usuario postgres
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO mcp_readonly;
GRANT USAGE ON SCHEMA public TO mcp_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO mcp_readonly;
```

---

### Problema 4: UI Streamlit no carga

**Diagnóstico:**
```bash
# Verificar dependencias
pip list | findstr streamlit
pip list | findstr psycopg2
```

**Solución:**
```bash
cd C:\Users\Usuario\Desktop\Proyecto_Factura_Copia
pip install -r requirements.txt
```

---

### Problema 5: Queries lentos o timeout

**Diagnóstico:**
```sql
-- Como usuario postgres
\c dte_facturas_chile

-- Ver queries activos
SELECT * FROM pg_stat_activity WHERE state = 'active';

-- Ver índices
\di
```

**Solución:**
```sql
-- Como usuario postgres
VACUUM ANALYZE;
REINDEX DATABASE dte_facturas_chile;

-- Verificar índices existen
SELECT tablename, indexname FROM pg_indexes WHERE schemaname = 'public';
```

---

## Checklist de Verificación Final

### Configuración
- [ ] Node.js v18+ instalado
- [ ] PostgreSQL corriendo en puerto 5432
- [ ] Base de datos `dte_facturas_chile` existe
- [ ] Usuario `mcp_readonly` tiene permisos SELECT
- [ ] Archivo `claude_desktop_config.json` configurado correctamente
- [ ] Claude Desktop reiniciado completamente

### Funcionalidad MCP
- [ ] MCP server aparece como "connected" en Claude Desktop
- [ ] Query básico funciona (conteo de facturas)
- [ ] Query con JOIN funciona (clientes + ventas)
- [ ] Query con GROUP BY funciona (agregaciones)
- [ ] Query con filtros temporales funciona
- [ ] Contexto conversacional funciona (múltiples preguntas relacionadas)

### UI Streamlit
- [ ] Aplicación carga sin errores
- [ ] Tab "Guía de Configuración" funcional
- [ ] Tab "Ejemplos" muestra ejemplos interactivos
- [ ] Tab "Estado DB" conecta a PostgreSQL
- [ ] Botón "Probar Conexión" funciona
- [ ] Botón "Ejecutar Query" funciona
- [ ] Descarga de configuración funciona

### Documentación
- [ ] Archivo `docs/mcp_usage.md` creado y completo
- [ ] Archivo `docs/mcp_integration_guide.py` creado y funcional
- [ ] Archivo `docs/mcp_config_claude_desktop.json` creado
- [ ] `CLAUDE.md` actualizado con sección MCP
- [ ] Todos los links internos funcionan

### Pruebas de Regresión
- [ ] App principal (`streamlit run app.py`) sigue funcionando
- [ ] Procesamiento de facturas sigue funcionando
- [ ] Excel sigue generándose correctamente
- [ ] Google Sheets sync (si habilitado) sigue funcionando
- [ ] PostgreSQL insert (si habilitado) sigue funcionando

---

## Métricas de Éxito

### Cobertura de Funcionalidad
- ✅ 100% de queries básicos funcionando (COUNT, SELECT)
- ✅ 100% de queries con JOIN funcionando
- ✅ 100% de queries con agregaciones funcionando
- ✅ 100% de queries con filtros funcionando
- ✅ Contexto conversacional: 80%+ de preguntas de seguimiento interpretadas correctamente

### Performance
- ✅ Queries simples: < 1 segundo
- ✅ Queries con JOIN: < 2 segundos
- ✅ Queries con agregaciones: < 3 segundos
- ✅ Conexión MCP: < 500ms

### Usabilidad
- ✅ Setup completo: < 15 minutos
- ✅ Primera consulta exitosa: < 1 minuto después de config
- ✅ UI Streamlit carga: < 3 segundos
- ✅ Documentación comprensible: No requiere conocimientos de SQL

---

## Próximos Pasos

Una vez completadas todas las pruebas:

1. **Uso regular**: Empieza a hacer preguntas reales en Claude Desktop
2. **Monitoreo**: Observa logs de PostgreSQL para queries inesperados
3. **Optimización**: Si queries son lentos, revisa índices
4. **Feedback**: Documenta preguntas que Claude no entiende bien
5. **Expansión**: Considera agregar vistas materializadas para análisis comunes

---

## Soporte

Si encuentras problemas no cubiertos en esta guía:

1. **Revisar logs**:
   - Claude Desktop: `%APPDATA%\Claude\logs\`
   - PostgreSQL: Ver en pgAdmin o `pg_log`

2. **Consultar documentación**:
   - [docs/mcp_usage.md](mcp_usage.md) - Guía completa
   - [docs/troubleshooting.md](troubleshooting.md) - PostgreSQL issues

3. **Recursos externos**:
   - [MCP Official Docs](https://modelcontextprotocol.io)
   - [PostgreSQL MCP Server](https://github.com/modelcontextprotocol/servers)

---

**Última Actualización**: 2025-01-18
**Versión**: 1.0.0
**Autor**: Sistema de Facturas DTE Chile
