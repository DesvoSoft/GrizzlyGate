@echo off
title ZBB Micro Host Engine - Test Launcher
echo ===================================================
echo   [ZBB] Preparando entorno de pruebas aislado...
echo ===================================================

:: 1. Verificar si el entorno virtual existe, si no, crearlo
IF NOT EXIST "venv" (
    echo [ZBB] Creando entorno virtual (venv)...
    python -m venv venv
)

:: 2. Activar el entorno virtual
echo [ZBB] Activando entorno virtual...
call venv\Scripts\activate

:: 3. Actualizar pip para evitar advertencias
echo [ZBB] Actualizando gestor de paquetes...
python -m pip install --upgrade pip --quiet

:: 4. Instalar dependencias (Descomenta la que decidas usar)
echo [ZBB] Verificando dependencias...
:: pip install kivy
pip install customtkinter --quiet

:: 5. Ejecutar el orquestador
echo.
echo ===================================================
echo   [ZBB] Iniciando Micro Host Engine...
echo ===================================================
python micro-host-engine/main.py --port 5000 --protocol tcp --cmd "python -m http.server 5000" --gui

:: Mantener la consola abierta en caso de error
pause
