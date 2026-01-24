@echo off
REM Script para verificar el estado del sistema rápidamente

echo ============================================
echo   Verificacion del Sistema - Facturas DTE
echo ============================================
echo.

REM Cambiar al directorio del proyecto
cd /d "%~dp0"

REM Activar entorno virtual
call venv\Scripts\activate.bat

echo Verificando datos en Excel y PostgreSQL...
echo.

REM Ejecutar script de verificación
python scripts\verificar_datos.py

echo.
echo ============================================
echo Presiona cualquier tecla para cerrar...
pause >nul
