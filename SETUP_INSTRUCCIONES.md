# 🚀 Guía de Configuración del Entorno - Proyecto Facturas DTE

Instrucciones paso a paso para configurar el entorno de desarrollo completo.

---

## ✅ Pre-requisitos

### 1. Instalar Python (REQUERIDO)

**Descargar e instalar Python 3.11 o 3.12**:
- 🌐 **Sitio oficial**: https://www.python.org/downloads/
- ⚠️ **IMPORTANTE**: Durante la instalación, marcar ✅ **"Add Python to PATH"**

**Verificar instalación**:
```cmd
python --version
# Debe mostrar: Python 3.11.x o 3.12.x
```

**Si no funciona el comando `python`**, intenta:
```cmd
python3 --version
py --version
```

### 2. Instalar PostgreSQL (OPCIONAL pero recomendado)

Solo necesario si quieres usar el Chat System y análisis multi-agente.

- 🌐 **Descargar**: https://www.postgresql.org/download/windows/
- Instalar con configuración por defecto
- **Recordar la contraseña del usuario `postgres`** (la necesitarás para el .env)

**Verificar instalación**:
```cmd
psql --version
# Debe mostrar: psql (PostgreSQL) 16.x
```

### 3. Instalar Node.js (OPCIONAL - solo para MCP)

Solo necesario si quieres usar el Chat System con consultas en lenguaje natural.

- 🌐 **Descargar**: https://nodejs.org/ (versión LTS recomendada)
- Instalar con configuración por defecto

**Verificar instalación**:
```cmd
node --version
# Debe mostrar: v18.x o superior
```

---

## 📦 Configuración del Proyecto

### Paso 1: Crear Entorno Virtual

Abrir CMD o PowerShell en el directorio del proyecto:

```cmd
cd c:\Users\Vanessa\Desktop\Proyecto_Facturas\Proyecto_Facturas
python -m venv venv
```

### Paso 2: Activar Entorno Virtual

**En CMD**:
```cmd
venv\Scripts\activate
```

**En PowerShell**:
```powershell
venv\Scripts\Activate.ps1
```

**Si PowerShell da error de permisos**, ejecuta esto como administrador:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

✅ **Verificación**: Deberías ver `(venv)` al inicio de tu línea de comando.

### Paso 3: Instalar Dependencias

Con el entorno virtual activado:

```cmd
pip install --upgrade pip
pip install -r requirements.txt
```

**Dependencias que se instalarán**:
- ✅ streamlit - Framework de UI
- ✅ pandas - Procesamiento de datos
- ✅ openpyxl - Lectura/escritura de Excel
- ✅ requests - HTTP para Google Sheets sync
- ✅ psycopg2-binary - PostgreSQL driver
- ✅ python-dotenv - Variables de entorno
- ✅ anthropic - Claude API SDK

**Tiempo estimado**: 2-5 minutos

---

## 🔐 Configuración de Variables de Entorno

### Paso 4: Editar el archivo .env

Ya se creó el archivo `.env` en el directorio raíz. Necesitas editar las siguientes variables:

**Abrir con tu editor favorito**:
```cmd
notepad .env
# O usar VSCode: code .env
```

**Variables REQUERIDAS si usas PostgreSQL**:

```bash
# Cambiar TU_PASSWORD_AQUI por la contraseña real de PostgreSQL
POSTGRES_PASSWORD=TU_PASSWORD_AQUI
```

**Variables OPCIONALES**:

```bash
# Claude API Key (solo si quieres usar Chat con IA)
# Obtener en: https://console.anthropic.com/
ANTHROPIC_API_KEY=sk-ant-api03-tu_key_aqui

# Google Apps Script URL (solo si quieres sincronizar con Google Sheets)
GOOGLE_APPS_SCRIPT_URL=https://script.google.com/.../exec
```

---

## 🗄️ Configuración de PostgreSQL (OPCIONAL)

### Paso 5: Crear Base de Datos

Si instalaste PostgreSQL y quieres usar el Chat System:

**Opción A - Setup Automático (Recomendado)**:
```cmd
python setup_database.py
```

Este script interactivo:
- ✅ Crea la base de datos `dte_facturas_chile`
- ✅ Crea las tablas (clientes, ventas, productos)
- ✅ Crea vistas materializadas
- ✅ Crea usuario read-only `mcp_readonly`
- ✅ Actualiza el archivo `.env` automáticamente

**Opción B - Setup Manual**:
```cmd
psql -U postgres
CREATE DATABASE dte_facturas_chile;
\c dte_facturas_chile
\i database/init_db.sql
```

### Paso 6: Verificar Conexión PostgreSQL

```cmd
python database/test_connection.py
```

Debe mostrar:
- ✅ Conexión exitosa
- ✅ Tablas creadas (clientes, ventas, productos)
- ✅ Vistas creadas (4 vistas materializadas)

---

## 🧪 Verificación Completa del Sistema

### Paso 7: Ejecutar Script de Validación

```cmd
python verificar_sistema.py
```

Este script verifica:
- ✅ Python instalado y versión correcta
- ✅ Dependencias instaladas
- ✅ PostgreSQL accesible (si está configurado)
- ✅ Node.js instalado (si está configurado)
- ✅ API key de Claude válida (si está configurada)
- ✅ Archivos críticos presentes

**Output esperado**: Reporte con ✅/❌ para cada componente

---

## 🚀 Ejecutar la Aplicación

### Paso 8: Iniciar Streamlit

Con el entorno virtual activado:

```cmd
streamlit run app.py
```

La aplicación se abrirá automáticamente en tu navegador en: http://localhost:8501

**Tabs disponibles**:
- 📥 **Tab 0**: Procesar Facturas (cargar XMLs)
- 📊 **Tab 1**: Visualizar Datos (dashboard)
- 💬 **Tab 2**: Chat Inteligente (requiere Claude API + PostgreSQL)
- 🧠 **Tab 3**: Análisis Multi-Agente (requiere Claude API + PostgreSQL)
- 📝 **Tab 4**: Informes Generados (requiere análisis previos)

---

## 🧪 Testing Básico

### Paso 9: Probar Funcionalidad Básica

**Test 1 - XML Parsing** (siempre funcional):
```cmd
python test_parsing.py
```

**Test 2 - PostgreSQL** (si está configurado):
```cmd
python database/test_connection.py
python database/test_deduplication.py
```

**Test 3 - Chat System** (si está configurado):
```cmd
python scripts/test_multi_agent_system.py
python scripts/tests/test_mcp_detallado.py
```

---

## 🎯 Niveles de Funcionalidad

### Nivel 1 - Básico (Sin PostgreSQL ni Claude API)
✅ Procesar XMLs de facturas DTE
✅ Guardar en Excel (base_datos_ventas.xlsx)
✅ Sincronizar con Google Sheets (opcional)

**Configuración mínima**:
- Python + dependencias
- Solo Tab 0 y Tab 1 funcionales

### Nivel 2 - Intermedio (Con PostgreSQL)
✅ Todo de Nivel 1
✅ Almacenamiento en PostgreSQL
✅ Consultas SQL avanzadas
✅ Deduplicación en base de datos

**Configuración necesaria**:
- Python + dependencias
- PostgreSQL instalado y configurado
- `.env` con credenciales PostgreSQL

### Nivel 3 - Completo (Con PostgreSQL + Claude API + Node.js)
✅ Todo de Nivel 2
✅ Chat con IA (consultas en lenguaje natural)
✅ Análisis multi-agente automático
✅ Generación de reportes (Markdown/PDF)
✅ Workflows predefinidos

**Configuración necesaria**:
- Python + dependencias
- PostgreSQL instalado y configurado
- Node.js instalado
- Claude API key válida
- `.env` completamente configurado

---

## ❓ Problemas Comunes

### Python no se encuentra
**Error**: `python: command not found`
**Solución**: Reinstalar Python marcando "Add to PATH", o usar `python3` o `py`

### PostgreSQL no se conecta
**Error**: `Connection refused`
**Solución**:
1. Verificar que PostgreSQL esté corriendo: `Get-Service postgresql*`
2. Iniciar si está detenido: `Start-Service postgresql-x64-16`
3. Verificar puerto 5432 abierto
4. Verificar credenciales en `.env`

### MCP timeout al iniciar
**Error**: `MCP server timed out`
**Solución**:
1. Verificar Node.js instalado: `node --version`
2. Verificar PostgreSQL accesible
3. Primera vez puede tardar 30s descargando paquetes npm
4. Reintentar

### API Key inválida
**Error**: `Invalid API Key`
**Solución**:
1. Obtener nueva key de https://console.anthropic.com/
2. Copiar key completa (empieza con `sk-ant-api03-`)
3. Pegar en `.env` sin espacios
4. Verificar que cuenta tenga créditos

---

## 📚 Recursos Adicionales

- **Documentación completa**: Ver [CLAUDE.md](CLAUDE.md)
- **Guía MCP**: Ver [docs/mcp_usage.md](docs/mcp_usage.md)
- **Setup PostgreSQL**: Ver [docs/setup_postgresql.md](docs/setup_postgresql.md)
- **Troubleshooting**: Ver [docs/troubleshooting.md](docs/troubleshooting.md)

---

## ✅ Checklist de Configuración

- [ ] Python 3.11+ instalado
- [ ] Entorno virtual creado (`venv/`)
- [ ] Dependencias instaladas (`pip install -r requirements.txt`)
- [ ] Archivo `.env` configurado con credenciales
- [ ] PostgreSQL instalado y base de datos creada (opcional)
- [ ] Node.js instalado (opcional, para Chat)
- [ ] Claude API key configurada (opcional, para Chat)
- [ ] Aplicación ejecuta correctamente (`streamlit run app.py`)
- [ ] Tests básicos pasan (`python test_parsing.py`)

---

**¡Listo para procesar facturas DTE! 🎉**
