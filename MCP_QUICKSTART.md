# 🚀 MCP PostgreSQL - Quick Start Guide

## ¿Qué es MCP?

**Model Context Protocol (MCP)** te permite hacer consultas en lenguaje natural (español) a tu base de datos PostgreSQL de facturas DTE directamente desde Claude Desktop o Claude Code CLI.

**Ejemplo:**
```
Tú: ¿Cuántas facturas hay en total?
Claude: Hay 1,247 facturas registradas en el sistema.

Tú: Muéstrame los 5 clientes con mayor facturación
Claude: [muestra tabla con los 5 clientes principales]
```

---

## 🎯 Setup en 5 Minutos

### 1. Verificar Prerrequisitos

```bash
# Verificar Node.js (debe ser v18+)
node --version

# Verificar PostgreSQL corriendo
psql -h localhost -U postgres -l | findstr dte_facturas_chile
```

**Si algo falla**, ver: [docs/mcp_testing_guide.md](docs/mcp_testing_guide.md#checklist-de-verificación-pre-instalación)

---

### 2. Configurar MCP en Claude Desktop

**Paso A: Copiar configuración**

```powershell
# Windows (PowerShell)
Copy-Item docs\mcp_config_claude_desktop.json $env:APPDATA\Claude\claude_desktop_config.json
```

**Paso B: Editar si ya tienes otros servidores MCP**

Si ya tienes un archivo `claude_desktop_config.json` con otros servidores (como `storm-mcp-context7`), abre el archivo y **agrega** la entrada `postgres-dte-facturas` dentro de `mcpServers`:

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

### 3. Reiniciar Claude Desktop

**IMPORTANTE**: Reinicio completo (Quit, no solo cerrar ventana)

1. Clic derecho en ícono de Claude → "Quit"
2. Esperar 5 segundos
3. Abrir Claude Desktop nuevamente

---

### 4. Verificar Conexión

En Claude Desktop:
1. Buscar ícono 🔧 (herramientas)
2. Debe mostrar: **"postgres-dte-facturas (connected)"**

Si dice "disconnected", ver [Troubleshooting](#troubleshooting-rápido)

---

### 5. ¡Hacer tu primera consulta!

En Claude Desktop, escribe:
```
¿Cuántas facturas hay en total?
```

Claude debería responder con el número correcto de facturas. 🎉

---

## 💬 Ejemplos de Preguntas

### Básicas
```
¿Cuántas facturas hay en total?
¿Cuántos clientes tenemos?
¿Cuál es el monto total facturado?
```

### Análisis de Clientes
```
Muéstrame los 10 clientes con mayor facturación
Clientes de Santiago
¿Qué cliente tiene la factura más alta?
```

### Análisis de Productos
```
¿Cuál es el producto más vendido?
Top 5 productos por ingresos
Productos vendidos solo una vez
```

### Análisis Temporal
```
Compara ventas de enero 2024 vs enero 2025
¿Cuál fue el mejor mes de ventas?
Facturas emitidas esta semana
```

### Análisis Geográfico
```
Ventas por comuna
¿En qué comuna vendemos más?
Facturación promedio por región
```

**Ver 50+ ejemplos más en:** [docs/mcp_usage.md](docs/mcp_usage.md#ejemplos-por-categoría)

---

## 🎨 UI Interactiva (Opcional)

Para una guía visual paso a paso y ejemplos interactivos:

```bash
cd C:\Users\Usuario\Desktop\Proyecto_Factura_Copia
streamlit run docs/mcp_integration_guide.py
```

Esto abre una interfaz web con:
- ✅ Guía de configuración visual
- ✅ Botón para probar conexión
- ✅ 50+ ejemplos de preguntas interactivos
- ✅ Ejecutor de queries SQL
- ✅ Descarga de configuración

---

## 📚 Documentación Completa

| Documento | Descripción |
|-----------|-------------|
| **[docs/mcp_usage.md](docs/mcp_usage.md)** | Guía completa (400+ líneas) con ejemplos, troubleshooting, FAQ |
| **[docs/mcp_testing_guide.md](docs/mcp_testing_guide.md)** | Guía de pruebas paso a paso con checklist |
| **[docs/mcp_integration_guide.py](docs/mcp_integration_guide.py)** | UI Streamlit interactiva |
| **[docs/mcp_config_claude_desktop.json](docs/mcp_config_claude_desktop.json)** | Plantilla de configuración |
| **[CLAUDE.md](CLAUDE.md#mcp-configuration)** | Sección MCP en documentación principal |

---

## 🔧 Troubleshooting Rápido

### Problema: MCP server not found

**Solución:**
```bash
# Verificar Node.js
node --version  # Debe ser v18+

# Probar npx
npx -y @modelcontextprotocol/server-postgres --help

# Validar JSON
python -m json.tool %APPDATA%\Claude\claude_desktop_config.json
```

---

### Problema: Connection failed

**Solución:**
```bash
# Verificar PostgreSQL corriendo
Get-Service postgresql*

# Si está detenido
Start-Service postgresql-x64-17

# Probar conexión
set PGPASSWORD=mcp_readonly_2025
psql -h localhost -U mcp_readonly -d dte_facturas_chile -c "SELECT 1;"
```

---

### Problema: Permission denied

**Solución:**
```sql
-- Como usuario postgres
\c dte_facturas_chile
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO mcp_readonly;
```

---

## ❓ FAQ

### ¿Necesito instalar algo en Python?

**No.** El servidor MCP corre vía `npx` (Node.js). No necesitas código Python adicional.

---

### ¿Puedo modificar datos con MCP?

**No.** El usuario `mcp_readonly` solo puede leer (SELECT). Para modificar datos, usa la app Streamlit principal (`app.py`).

---

### ¿Los datos se envían a la nube?

**Parcialmente:**
- ✅ PostgreSQL queda en localhost (nunca sale)
- ✅ Credenciales solo en config local
- ⚠️ Tu pregunta y resultados se envían a Anthropic API (para procesar lenguaje natural)

---

### ¿Funciona sin Internet?

**No.** Necesitas Internet para que Claude (API de Anthropic) procese tus preguntas. PostgreSQL y el servidor MCP corren localmente.

---

### ¿Hay costo?

Depende de tu plan:
- **Claude Desktop gratis**: Limitaciones de uso
- **Claude Pro**: Uso ilimitado
- **Claude API**: Pagas por tokens

El servidor MCP es gratis (open source).

---

## 🎯 Próximos Pasos

1. ✅ **Verifica que funciona**: Haz 3-5 consultas de prueba
2. ✅ **Explora ejemplos**: Revisa [docs/mcp_usage.md](docs/mcp_usage.md#ejemplos-por-categoría)
3. ✅ **Usa en producción**: Empieza a hacer consultas reales para análisis
4. ✅ **Aprende SQL**: Pide a Claude "muéstrame el SQL" para aprender
5. ✅ **Optimiza**: Si queries son lentos, revisa índices

---

## 📞 Soporte

- **Documentación completa**: [docs/mcp_usage.md](docs/mcp_usage.md)
- **Troubleshooting detallado**: [docs/mcp_testing_guide.md](docs/mcp_testing_guide.md)
- **MCP Oficial**: https://modelcontextprotocol.io
- **PostgreSQL MCP Server**: https://github.com/modelcontextprotocol/servers

---

## 🎉 ¡Listo!

Ya puedes hacer consultas en español a tu base de datos PostgreSQL desde Claude Desktop.

**Prueba ahora:**
```
¿Cuántas facturas hay en total?
```

---

**Última Actualización**: 2025-01-18
**Versión**: 1.0.0
**Implementado por**: Claude Code
