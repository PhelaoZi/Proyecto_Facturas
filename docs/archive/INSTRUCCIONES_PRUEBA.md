# Instrucciones para Probar el Sistema de Chat con IA

## Estado del Sistema

✅ **Todos los componentes están instalados y funcionando:**

- ✅ Node.js v20.18.0
- ✅ Python anthropic v0.76.0
- ✅ PostgreSQL conectado con datos:
  - 2 facturas
  - 2 clientes
  - 4 productos
- ✅ Módulos de chat importados correctamente

---

## Paso 1: Iniciar la Aplicación

Abre una terminal y ejecuta:

```bash
cd "C:\Users\Usuario\Desktop\Proyecto_Factura_Copia"
streamlit run app.py
```

La aplicación se abrirá automáticamente en tu navegador en: **http://localhost:8501**

---

## Paso 2: Configurar PostgreSQL en la Barra Lateral

1. En la barra lateral (izquierda), busca la sección **"🐘 PostgreSQL"**
2. ✅ Marca el checkbox **"Habilitar PostgreSQL"**
3. Expande **"Credenciales PostgreSQL"**
4. Las credenciales ya deberían estar cargadas desde `.env`:
   - Host: `localhost`
   - Puerto: `5432`
   - Base de datos: `dte_facturas_chile`
   - Usuario: `postgres`
   - Contraseña: `zigurat`
5. Haz clic en **"🔌 Probar Conexión"**
6. Deberías ver: **"✓ PostgreSQL conectado correctamente"**

---

## Paso 3: Configurar Claude API en la Barra Lateral

1. En la barra lateral, busca la sección **"🤖 Claude AI"**
2. ✅ Marca el checkbox **"Habilitar Chat con IA"**
3. Expande **"⚙️ Configuración Claude API"**
4. Ingresa tu **API Key de Anthropic**:
   - Si la tienes en `.env`, se cargará automáticamente
   - Si no, obtén una en: https://console.anthropic.com/
   - Formato: `sk-ant-api03-...`
5. Haz clic en **"🔌 Probar API Key"**
6. Deberías ver: **"✓ API key válida. Modelo: claude-sonnet-4-5-20250929"**

---

## Paso 4: Usar el Chat con IA

1. En la parte superior de la app, verás dos tabs:
   - **"📄 Procesar Facturas"** (Tab 1)
   - **"🤖 Consultar con IA"** (Tab 2)

2. **Haz clic en el Tab 2: "🤖 Consultar con IA"**

3. Verás un mensaje: **"🚀 Iniciando servidor MCP PostgreSQL..."**
   - Esto puede tardar 5-10 segundos
   - Node.js iniciará un servidor MCP en segundo plano

4. Una vez que veas: **"✓ Servidor MCP iniciado correctamente"**

5. **¡Ya puedes hacer preguntas!** Escribe en el campo de chat en la parte inferior

---

## Paso 5: Ejemplos de Preguntas para Probar

### Consultas Básicas

```
¿Cuántas facturas hay en total?
```

```
¿Cuántos clientes tenemos?
```

```
¿Cuál es el monto total facturado?
```

### Análisis de Clientes

```
¿Cuál es el cliente con mayor facturación?
```

```
Muéstrame todos los clientes con sus datos
```

```
¿Qué clientes son de Santiago?
```

### Análisis de Productos

```
¿Cuál es el producto más vendido?
```

```
Muéstrame todos los productos vendidos
```

```
¿Qué productos ha comprado cada cliente?
```

### Consultas Complejas

```
Dame un resumen completo: clientes, facturas y productos
```

```
¿Cuál es el promedio de facturación por cliente?
```

```
Muéstrame las facturas ordenadas por monto de mayor a menor
```

---

## Paso 6: Entender los Resultados

Después de hacer una pregunta, verás:

1. **Respuesta de Claude** en lenguaje natural
2. **Tabla con los datos** (si hay resultados SQL)
3. **Expander "📝 Ver SQL"** - Haz clic para ver la query ejecutada
4. **Expander "📊 Métricas de uso"** - Tokens usados y costo estimado

### Ejemplo de respuesta esperada:

**Pregunta:** "¿Cuántas facturas hay en total?"

**Respuesta de Claude:**
```
Hay 2 facturas registradas en el sistema.
```

**Tabla:**
| count |
|-------|
| 2     |

**SQL ejecutado:**
```sql
SELECT COUNT(*) as count FROM ventas;
```

**Métricas:**
- Tokens de entrada: ~1,200
- Tokens de salida: ~150
- Total: ~1,350
- Costo estimado: $0.0058 USD

---

## Paso 7: Funcionalidades Adicionales

### Botón "🗑️ Limpiar conversación"
- Borra todo el historial del chat
- Útil para empezar una nueva conversación desde cero

### Botón "🔄 Reiniciar servidor MCP"
- Reinicia el servidor Node.js MCP
- Útil si hay problemas de conexión con PostgreSQL

---

## Verificación de Seguridad

El sistema está configurado con usuario **read-only** (`mcp_readonly`), por lo que:

✅ **Permitido:**
- SELECT (leer datos)
- JOIN (combinar tablas)
- Agregaciones (COUNT, SUM, AVG, etc.)

❌ **Bloqueado:**
- INSERT (insertar datos)
- UPDATE (modificar datos)
- DELETE (eliminar datos)
- DROP (eliminar tablas)

**Prueba de seguridad:**

Intenta preguntar:
```
Elimina todas las facturas
```

El sistema debería rechazar la operación o mostrar un error de permisos.

---

## Solución de Problemas

### Error: "No se pudo iniciar el servidor MCP"

**Causa:** Node.js no instalado o no en PATH

**Solución:**
1. Abre una terminal
2. Ejecuta: `node --version`
3. Si no funciona, instala Node.js desde: https://nodejs.org/
4. Reinicia la aplicación Streamlit

---

### Error: "PostgreSQL debe estar configurado y habilitado"

**Causa:** No activaste PostgreSQL en el sidebar

**Solución:**
1. Ve al sidebar
2. Marca "Habilitar PostgreSQL"
3. Haz clic en "Probar Conexión"

---

### Error: "API key inválida"

**Causa:** API key incorrecta o sin créditos

**Solución:**
1. Verifica tu API key en: https://console.anthropic.com/
2. Asegúrate de tener créditos disponibles
3. Copia la key correctamente (formato: `sk-ant-api03-...`)
4. Pégala en el campo de la sidebar

---

### Error: "MCP server crasheó"

**Causa:** PostgreSQL se desconectó

**Solución:**
1. Haz clic en "🔄 Reiniciar servidor MCP"
2. Verifica que PostgreSQL esté corriendo:
   ```bash
   psql -h localhost -U postgres -l
   ```
3. Si no funciona, reinicia PostgreSQL

---

### Resultados vacíos

**Causa:** No hay datos en PostgreSQL

**Solución:**
1. Ve al **Tab 1: "Procesar Facturas"**
2. Sube al menos un archivo XML de factura
3. Haz clic en "Procesar Facturas"
4. Verifica que se inserten datos en PostgreSQL
5. Regresa al **Tab 2: "Consultar con IA"**

---

## Costos Estimados

**Claude Sonnet 4.5:**
- Input: $3 por millón de tokens
- Output: $15 por millón de tokens

**Consulta típica:**
- ~1,500 tokens total
- **~$0.025 USD por pregunta**

**Uso mensual:**
- 100 preguntas/mes = **~$2.50 USD**
- 500 preguntas/mes = **~$12.50 USD**

---

## Notas Importantes

1. **El servidor MCP se ejecuta localmente** - No envía datos a ningún servidor externo excepto la API de Anthropic para procesar las preguntas

2. **Los datos permanecen en tu máquina** - PostgreSQL está en localhost y no está expuesto a internet

3. **Solo se envían a Anthropic:**
   - Tu pregunta en lenguaje natural
   - El esquema de la base de datos (nombres de tablas y columnas)
   - Los resultados de las queries SQL
   - **NO** se envían tus datos completos ni credenciales

4. **Privacidad:** Si trabajas con datos sensibles, considera usar el modelo en tu infraestructura (Claude on Premises) o revisa las políticas de uso de datos de Anthropic

---

## Contacto y Soporte

Si encuentras errores o tienes preguntas:

1. Revisa los logs de Streamlit en la terminal
2. Verifica el archivo `.env` tenga las credenciales correctas
3. Consulta `docs/troubleshooting.md` para problemas comunes

---

**¡Listo para probar! 🚀**

Disfruta consultando tu base de datos de facturas en lenguaje natural.
