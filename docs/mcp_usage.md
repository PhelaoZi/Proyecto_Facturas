# Guía de Uso: MCP PostgreSQL para Facturas DTE

## Introducción

Model Context Protocol (MCP) permite consultar la base de datos de facturas DTE usando lenguaje natural en español a través de Claude Desktop o Claude Code CLI.

**Beneficios**:
- ✅ Consultas en lenguaje natural (no necesitas saber SQL)
- ✅ Respuestas instantáneas con datos actualizados
- ✅ Análisis automático de tendencias y patrones
- ✅ Contexto conversacional (Claude recuerda preguntas anteriores)
- ✅ 100% local y seguro (datos nunca salen de tu máquina)

---

## Configuración Inicial

### 1. Verificar Requisitos

✅ **PostgreSQL corriendo**:
```bash
# Windows (PowerShell)
Get-Service -Name postgresql*

# O verificar conexión directa
psql -h localhost -U postgres -d dte_facturas_chile -c "SELECT COUNT(*) FROM ventas;"
```

✅ **Usuario readonly creado**:
- Usuario: `mcp_readonly`
- Password: `mcp_readonly_2025`
- Permisos: Solo SELECT (read-only)

✅ **Node.js instalado** (para npx):
```bash
node --version
# Debe mostrar v18+ o superior
```

Si Node.js no está instalado, descárgalo desde: https://nodejs.org/

---

### 2. Configurar Claude Desktop

#### Paso 2.1: Ubicar archivo de configuración

**Windows**:
```
%APPDATA%\Claude\claude_desktop_config.json
```

Ruta completa típica:
```
C:\Users\Usuario\AppData\Roaming\Claude\claude_desktop_config.json
```

**macOS**:
```
~/Library/Application Support/Claude/claude_desktop_config.json
```

**Linux**:
```
~/.config/Claude/claude_desktop_config.json
```

#### Paso 2.2: Editar el archivo

Abre el archivo con cualquier editor de texto (Notepad, VS Code, etc.).

**Si el archivo NO existe**, créalo con este contenido:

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

**Si el archivo YA existe** (por ejemplo, con otros servidores MCP), agrega solo la entrada `postgres-dte-facturas`:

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

**Importante**: Asegúrate de que el JSON sea válido (comas, llaves correctas).

Puedes usar https://jsonlint.com/ para validar el JSON.

#### Paso 2.3: Guardar el archivo

Guarda el archivo y ciérralo.

---

### 3. Reiniciar Claude Desktop

**Pasos**:
1. **Cerrar completamente** Claude Desktop (no solo minimizar)
   - Windows: Clic derecho en la bandeja del sistema → "Quit"
   - macOS: Cmd+Q o menú Claude → "Quit Claude"
2. **Esperar 5 segundos** para que el proceso termine
3. **Abrir nuevamente** Claude Desktop

---

### 4. Verificar que MCP está activo

Después de reiniciar Claude Desktop, verifica que el servidor MCP está conectado:

1. Busca el **ícono de herramientas 🔧** en la interfaz de Claude Desktop
2. Haz clic en el ícono
3. Deberías ver: **"postgres-dte-facturas (connected)"**

Si ves "connected", ¡estás listo para usar MCP! 🎉

---

### 5. Verificación en Claude Code CLI

Si usas Claude Code CLI, verifica con:

```bash
# Dentro de Claude Code CLI
/mcp

# Deberías ver:
# ✓ postgres-dte-facturas (connected)
```

---

## Uso en Claude Desktop

### Consultas Básicas

Simplemente escribe preguntas en lenguaje natural:

```
Usuario: ¿Cuántas facturas hay en total?

Claude: Consultando la base de datos...
[ejecuta: SELECT COUNT(*) FROM ventas]
Hay 1,247 facturas registradas en el sistema.
```

```
Usuario: Muéstrame los 5 clientes con mayor facturación

Claude: [ejecuta query con GROUP BY y ORDER BY]
Aquí están los 5 clientes con mayor facturación:

1. Empresa XYZ S.A. - $45,230,000 CLP
2. Comercial ABC Ltda. - $38,450,000 CLP
3. Servicios DEF S.A. - $32,100,000 CLP
...
```

```
Usuario: ¿Cuál fue el mejor mes de ventas en 2024?

Claude: [analiza ventas por mes en 2024]
El mejor mes fue diciembre 2024 con un total de $125,450,000 CLP
en 342 facturas.
```

---

### Consultas Avanzadas

#### Comparaciones Temporales

```
Usuario: Compara las ventas de enero 2024 vs enero 2025

Claude: [ejecuta query con GROUP BY mes y filtro por año]

Comparación de ventas de enero:
- Enero 2024: $12,500,000 CLP (85 facturas)
- Enero 2025: $15,800,000 CLP (103 facturas)
- Incremento: 26.4% en facturación, 21.2% en número de facturas
```

#### Análisis Geográfico

```
Usuario: ¿Qué productos se vendieron más en Santiago?

Claude: [JOIN entre ventas, productos, clientes con filtro por comuna]

Top 5 productos más vendidos en Santiago:
1. Producto A - 450 unidades ($2,250,000 CLP)
2. Producto B - 380 unidades ($1,900,000 CLP)
3. Producto C - 320 unidades ($1,600,000 CLP)
...
```

#### Análisis Financiero

```
Usuario: ¿Cuánto IVA hemos recaudado este año?

Claude: [suma IVA de facturas del año actual]
En lo que va del año 2025 (hasta enero 18), has recaudado
un total de $3,450,000 CLP en IVA.
```

---

### Consultas con Contexto Conversacional

Claude recuerda el contexto de la conversación, permitiendo preguntas de seguimiento:

```
Usuario: ¿Cuántos clientes hay en Santiago?

Claude: Hay 156 clientes registrados en Santiago.

Usuario: ¿Cuál es su facturación promedio?

Claude: [usa contexto: clientes de Santiago]
La facturación promedio de los clientes en Santiago es de $2,450,000 CLP.

Usuario: Muéstrame el top 3

Claude: [ejecuta query filtrado por Santiago con ORDER BY facturación DESC LIMIT 3]
Top 3 clientes en Santiago:
1. Empresa A - $15,200,000 CLP
2. Empresa B - $12,800,000 CLP
3. Empresa C - $10,500,000 CLP
```

---

## Uso en Claude Code CLI

### Dentro del Proyecto

```bash
# Navegar al directorio del proyecto
cd C:\Users\Usuario\Desktop\Proyecto_Factura_Copia

# Iniciar Claude Code CLI
claude-code

# Verificar MCP
/mcp

# Hacer preguntas directamente
¿Cuántas facturas procesamos este mes?
```

### Consultas Rápidas desde Terminal

```bash
# Query directo desde línea de comandos
claude-code -p "¿Cuál es el cliente con mayor facturación?"

# Query con análisis
claude-code -p "Analiza las ventas del último trimestre y dame insights"
```

---

## Ejemplos por Categoría

### 📊 Estadísticas Generales

```
¿Cuántas facturas hay en total?
¿Cuántos clientes únicos tenemos?
¿Cuál es el monto total facturado?
¿Cuántos productos diferentes vendemos?
Dame un resumen general de la base de datos
```

### 👥 Análisis de Clientes

```
Top 10 clientes por facturación
Lista de clientes en Las Condes
Clientes que no han comprado en 3 meses
¿Qué cliente tiene la factura individual más alta?
Distribución de clientes por comuna
¿Cuántos clientes nuevos agregamos este mes?
Clientes que compraron más de 10 veces
```

### 📦 Análisis de Productos

```
¿Cuál es el producto más vendido? (por cantidad)
Producto con mayor ingreso total
Top 5 productos del último mes
Productos que solo se vendieron una vez
Precio promedio de cada producto
¿Qué producto tiene el precio unitario más alto?
Lista de productos ordenados por ganancia
```

### 📅 Análisis Temporal

```
Ventas por mes del último año
¿Cuál fue el mejor día de ventas?
Comparar Q1 2024 vs Q1 2025
Facturas emitidas hoy
Tendencia de ventas de los últimos 6 meses
¿En qué mes vendemos menos históricamente?
Promedio de facturas por día
```

### 💰 Análisis Financiero

```
Facturación total por mes
Monto promedio por factura
Facturas mayores a $500,000
IVA recaudado por mes
Total de impuestos adicionales este año
¿Cuál es la factura más alta registrada?
Distribución de montos (rangos: 0-100k, 100k-500k, 500k+)
```

### 🗺️ Análisis Geográfico

```
Ventas totales por comuna
¿En qué comuna vendemos más?
Top 3 comunas por número de clientes
Facturación promedio por comuna
Comparar ventas en Santiago vs regiones
Comunas sin ventas en el último mes
```

### 🔍 Consultas Específicas

```
Encuentra todas las facturas de [nombre cliente]
Busca facturas emitidas el [fecha específica]
Muéstrame productos que contengan "cable" en el nombre
Facturas con impuesto adicional mayor a $50,000
Clientes cuya razón social contiene "S.A."
```

---

## Capacidades del Servidor MCP PostgreSQL

El servidor oficial de PostgreSQL MCP proporciona automáticamente:

### Tools (Herramientas)

1. **query** - Ejecutar consultas SELECT
   - Solo read-only (no INSERT/UPDATE/DELETE)
   - Timeout configurable (30 segundos por defecto)
   - Límite de resultados (1000 filas)

2. **list_tables** - Listar tablas disponibles
   - Muestra todas las tablas públicas
   - Incluye vistas y vistas materializadas

3. **describe_table** - Schema de una tabla
   - Columnas y tipos de datos
   - Primary keys
   - Foreign keys
   - Índices

### Resources (Recursos)

- **Schema Information**: Metadata de tablas automáticamente expuesta
- **Table Data**: Acceso a datos de tablas como recursos MCP

### Seguridad

✅ **Usuario read-only**: Solo permisos SELECT
✅ **Queries validadas**: Rechaza INSERT/UPDATE/DELETE
✅ **Timeout**: Queries lentos se cancelan automáticamente
✅ **Sin exposición de credenciales**: Manejadas en configuración local

---

## Troubleshooting

### Error: "MCP server not found"

**Síntoma**: Claude Desktop no muestra el servidor MCP o dice "not found"

**Soluciones**:

1. **Verificar Node.js**:
   ```bash
   node --version
   # Debe ser v18 o superior
   ```

2. **Verificar configuración JSON**:
   - Abre `claude_desktop_config.json`
   - Verifica que el JSON sea válido (usa https://jsonlint.com/)
   - Verifica que no haya errores de sintaxis (comas, llaves)

3. **Reiniciar completamente Claude Desktop**:
   - No solo cerrar ventana, sino "Quit" completo
   - Esperar 5 segundos
   - Abrir nuevamente

4. **Ver logs**:
   - Windows: `%APPDATA%\Claude\logs\`
   - Busca archivos `.log` recientes
   - Busca errores relacionados con "mcp" o "postgres"

---

### Error: "Connection failed to PostgreSQL"

**Síntoma**: El servidor MCP está listado pero dice "connection failed" o "error"

**Soluciones**:

1. **Verificar que PostgreSQL está corriendo**:
   ```bash
   # Windows (PowerShell como administrador)
   Get-Service -Name postgresql*

   # Si no está corriendo:
   Start-Service postgresql-x64-17
   ```

2. **Probar conexión manual**:
   ```bash
   psql -h localhost -U mcp_readonly -d dte_facturas_chile
   # Password: mcp_readonly_2025
   ```

3. **Verificar credenciales**:
   - Usuario: `mcp_readonly`
   - Password: `mcp_readonly_2025`
   - Database: `dte_facturas_chile`
   - Puerto: `5432`

4. **Verificar que el usuario existe**:
   ```bash
   psql -h localhost -U postgres -d dte_facturas_chile
   # Luego ejecutar:
   \du mcp_readonly
   ```

5. **Recrear usuario si es necesario**:
   ```sql
   -- Conectado como postgres
   DROP USER IF EXISTS mcp_readonly;
   CREATE USER mcp_readonly WITH PASSWORD 'mcp_readonly_2025';
   GRANT CONNECT ON DATABASE dte_facturas_chile TO mcp_readonly;
   GRANT USAGE ON SCHEMA public TO mcp_readonly;
   GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
   ```

---

### Error: "Permission denied"

**Síntoma**: MCP se conecta pero dice "permission denied" al ejecutar queries

**Solución**:

Ejecuta como usuario `postgres`:
```sql
\c dte_facturas_chile
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO mcp_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO mcp_readonly;
```

---

### MCP server inicia pero no responde

**Síntoma**: El servidor aparece como "connected" pero queries no funcionan

**Soluciones**:

1. **Ver logs de Claude Desktop**:
   - Windows: `%APPDATA%\Claude\logs\`
   - macOS: `~/Library/Logs/Claude/`
   - Busca errores en los archivos `.log`

2. **Probar servidor MCP manualmente**:
   ```bash
   npx -y @modelcontextprotocol/server-postgres --help

   # Debería descargar e instalar el servidor si es necesario
   # y mostrar ayuda del comando
   ```

3. **Limpiar caché de npx**:
   ```bash
   npm cache clean --force
   ```

4. **Verificar firewall**:
   - Asegúrate de que el puerto 5432 está abierto en localhost
   - Windows Firewall no debería bloquear conexiones locales

---

### Queries lentos o timeout

**Síntoma**: Claude dice "query took too long" o "timeout"

**Soluciones**:

1. **Simplificar la pregunta**:
   - En lugar de "dame todos los datos", pregunta algo específico
   - Usa límites: "top 10", "últimos 5 días", etc.

2. **Verificar índices** (como usuario postgres):
   ```sql
   -- Ver índices existentes
   \di

   -- Ver queries lentos
   SELECT * FROM pg_stat_activity WHERE state = 'active';
   ```

3. **Optimizar base de datos**:
   ```sql
   -- Como usuario postgres
   VACUUM ANALYZE;
   REINDEX DATABASE dte_facturas_chile;
   ```

---

## Mejores Prácticas

### 1. Preguntas Claras y Específicas

❌ **Mal**: "dame datos"
✅ **Bien**: "¿Cuántas facturas hay en enero 2025?"

❌ **Mal**: "clientes"
✅ **Bien**: "Muéstrame los 10 clientes con mayor facturación"

❌ **Mal**: "ventas"
✅ **Bien**: "¿Cuál fue el total de ventas en diciembre 2024?"

---

### 2. Usar Contexto Conversacional

Claude recuerda la conversación, aprovecha esto:

```
Usuario: ¿Cuántos clientes hay en Santiago?
Claude: 156 clientes

Usuario: ¿Cuál es su facturación promedio?
Claude: [usa contexto: clientes de Santiago] $2,450,000 CLP promedio

Usuario: Muéstrame los 3 mejores
Claude: [usa contexto: top 3 clientes de Santiago por facturación]
```

---

### 3. Pedir Explicaciones del SQL

Para aprender o verificar:

```
Usuario: ¿Cuál es el producto más vendido? Explica cómo lo calculaste

Claude: [muestra query SQL + explicación]
Para determinar el producto más vendido, ejecuté:

SELECT nombre_producto, SUM(cantidad) as total
FROM productos
GROUP BY nombre_producto
ORDER BY total DESC
LIMIT 1;

Esto suma las cantidades de cada producto agrupando por nombre,
ordena de mayor a menor, y toma el primero.

Resultado: Producto A - 1,245 unidades
```

---

### 4. Usar Formatos de Fecha Consistentes

PostgreSQL entiende varios formatos, pero el más seguro es **ISO 8601**:

✅ **Bien**: "2025-01-15" (YYYY-MM-DD)
⚠️ **Funciona pero ambiguo**: "15/01/2025"
⚠️ **Evitar**: "enero 15" (puede confundir años)

**Ejemplos**:
```
Facturas entre 2024-12-01 y 2024-12-31
Ventas del día 2025-01-18
Facturas emitidas después del 2024-06-01
```

---

### 5. Limitar Resultados en Queries Grandes

En lugar de pedir "todos", pide "top N" o "últimos N":

❌ **Puede ser lento**: "Dame todas las facturas"
✅ **Rápido**: "Dame las últimas 10 facturas"
✅ **Rápido**: "Top 5 productos más vendidos"

---

### 6. Validar Resultados Importantes

Para decisiones de negocio críticas:

1. **Pedir que muestre el SQL ejecutado**:
   ```
   ¿Cuál fue la facturación de diciembre? Muestra el SQL
   ```

2. **Validar manualmente** con query directo si es crítico:
   ```bash
   psql -h localhost -U mcp_readonly -d dte_facturas_chile
   # Ejecutar el mismo query manualmente
   ```

3. **Cruzar con Excel** si es posible:
   - Comparar totales con `base_datos_ventas.xlsx`
   - Deben coincidir exactamente

---

## Limitaciones

### Del Servidor MCP PostgreSQL

- ❌ Solo consultas SELECT (no puede escribir/modificar datos)
- ❌ Queries muy complejos pueden causar timeout (30 segundos por defecto)
- ❌ Resultado limitado a ~1000 filas por query
- ❌ No puede ejecutar funciones PL/pgSQL personalizadas
- ❌ No puede crear tablas temporales

### De Claude (LLM)

- ⚠️ Puede interpretar mal preguntas ambiguas (sé específico)
- ⚠️ Necesita contexto claro sobre nombres de tablas/columnas
- ⚠️ Formatos de fecha deben ser explícitos (YYYY-MM-DD recomendado)
- ⚠️ Puede generar SQL incorrecto para preguntas muy complejas (pide ver el SQL)

### De PostgreSQL en Local

- ⚠️ Performance depende de tu máquina (índices ayudan)
- ⚠️ Queries en tablas grandes (100k+ filas) pueden ser lentos
- ⚠️ Sin réplicas (si PostgreSQL cae, MCP no funciona)

---

## FAQ

### ¿Necesito instalar algo en Python?

**No.** El servidor MCP de PostgreSQL se ejecuta vía `npx` (Node.js). No requiere código Python adicional ni dependencias de Python.

Solo necesitas:
- Node.js (v18+)
- PostgreSQL corriendo
- Claude Desktop

---

### ¿Puedo usar esto para modificar datos?

**No.** El usuario `mcp_readonly` solo tiene permisos de lectura (SELECT). No puede:
- Insertar datos (INSERT)
- Actualizar datos (UPDATE)
- Eliminar datos (DELETE)
- Crear/modificar tablas (DDL)

Para modificar datos, usa la interfaz Streamlit de procesamiento de facturas (`app.py`).

---

### ¿Los datos se envían a la nube?

**Parcialmente**. Aquí está exactamente qué se envía y qué no:

✅ **Se queda en tu máquina**:
- Los datos de PostgreSQL nunca salen de localhost
- Las credenciales están solo en tu configuración local
- El servidor MCP corre localmente (vía npx)

⚠️ **Se envía a Anthropic**:
- Tu pregunta en lenguaje natural ("¿Cuántas facturas hay?")
- El schema de la base de datos (nombres de tablas y columnas)
- Los resultados de las queries (para que Claude los formatee)

**Recomendación**: Si tienes datos ultra-sensibles (números de cuenta, datos personales), considera:
- Anonimizar datos antes de procesarlos
- Usar Claude en modo privado
- Revisar las políticas de privacidad de Anthropic

---

### ¿Puedo usar esto en producción?

**Sí, con consideraciones**:

✅ **Seguro para**:
- Análisis de datos
- Reportes ad-hoc
- Exploración de datos
- Auditorías
- Dashboards personales

⚠️ **Consideraciones**:
- Es read-only (no puede romper nada)
- Usuario con permisos limitados (seguro)
- Queries ejecutados por LLM (verificar resultados importantes)
- Depende de conexión a Internet (para Claude API)

**No recomendado para**:
- Sistemas críticos en tiempo real
- Procesos automatizados sin supervisión
- Aplicaciones públicas (solo uso interno)

---

### ¿Cómo desactivo MCP?

**Opción 1: Deshabilitar temporalmente**

Edita `claude_desktop_config.json` y comenta la entrada:
```json
{
  "mcpServers": {
    // "postgres-dte-facturas": { ... }
  }
}
```

Reinicia Claude Desktop.

**Opción 2: Eliminar permanentemente**

Elimina la entrada completa de `postgres-dte-facturas` del JSON.

---

### ¿Puedo conectar a múltiples bases de datos?

**Sí.** Agrega múltiples servidores MCP con nombres distintos:

```json
{
  "mcpServers": {
    "postgres-dte-facturas": {
      "command": "npx",
      "args": ["...", "dte_facturas_chile"]
    },
    "postgres-otra-db": {
      "command": "npx",
      "args": ["...", "otra_base_datos"]
    }
  }
}
```

Claude podrá consultar ambas bases y hasta hacer joins entre ellas en la conversación.

---

### ¿Funciona sin conexión a Internet?

**No.** MCP requiere:
- Conexión a Internet para que Claude (API de Anthropic) procese las preguntas
- PostgreSQL en localhost (funciona offline)
- Servidor MCP local (funciona offline)

**El único componente que requiere Internet es la API de Claude.**

---

### ¿Hay costo adicional?

**Depende de tu plan de Claude**:

- **Claude Desktop gratis**: Limitaciones de uso (mensajes por día)
- **Claude Pro**: Uso ilimitado (con límites razonables)
- **Claude API**: Pagas por tokens (queries SQL usan pocos tokens)

**El servidor MCP es gratis** (open source de Anthropic).

---

## Recursos Adicionales

### Documentación

- **[CLAUDE_MCP.md](../CLAUDE_MCP.md)**: Especificación completa de MCP para este proyecto
- **[MCP Official Docs](https://modelcontextprotocol.io)**: Documentación oficial del protocolo
- **[PostgreSQL MCP Server](https://github.com/modelcontextprotocol/servers/tree/main/src/postgres)**: Código fuente del servidor

### Queries SQL de Ejemplo

Ver: **[consultas_sql_ejemplos.md](consultas_sql_ejemplos.md)** - 30+ queries útiles que puedes ejecutar

### UI Informativa

Ejecuta la interfaz Streamlit para una guía visual:
```bash
streamlit run docs/mcp_integration_guide.py
```

### Soporte

- **GitHub Issues**: Para bugs o sugerencias del proyecto
- **Claude Help**: [claude.ai/help](https://claude.ai/help)
- **MCP Community**: [Discord de Model Context Protocol](https://discord.gg/modelcontextprotocol)

---

## Changelog

### v1.0.0 (2025-01-18)
- ✨ Integración inicial de MCP PostgreSQL
- 📝 Documentación completa
- 🎨 UI Streamlit informativa
- 🔧 Configuración automática de servidor MCP
- ✅ Tests y validación

---

**Última Actualización**: 2025-01-18
**Versión MCP**: 2025-11-25
**Servidor**: @modelcontextprotocol/server-postgres
**Autor**: Sistema de Facturas DTE Chile
