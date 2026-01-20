@echo off
echo ============================================================
echo PREPARACION DEL SERVIDOR MCP
echo ============================================================
echo.
echo Este script ejecuta Python para preparar el servidor MCP.
echo Esto descargara paquetes npm la primera vez.
echo.
echo Puede tardar 30-60 segundos...
echo.

python preparar_mcp.py

pause
