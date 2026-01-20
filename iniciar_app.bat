@echo off
REM Script para iniciar la aplicación de Facturas DTE
REM Activa el entorno virtual y lanza Streamlit automáticamente

echo ============================================
echo   Sistema de Facturas DTE Chile
echo ============================================
echo.
echo Activando entorno virtual...

REM Cambiar al directorio del proyecto
cd /d "%~dp0"

REM Activar entorno virtual
call venv\Scripts\activate.bat

echo.
echo Entorno virtual activado.
echo Iniciando Streamlit...
echo.
echo ============================================
echo   La app se abrirá en tu navegador
echo   URL: http://localhost:8502
echo ============================================
echo.
echo Para detener la app: presiona Ctrl+C
echo.

REM Lanzar Streamlit
streamlit run app.py

REM Pausar al final si hay error
pause
