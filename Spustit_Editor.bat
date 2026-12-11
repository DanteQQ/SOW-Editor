@echo off
title State of War - Level Editor
cls
echo ====================================================
echo   State of War - Mission Architect (Level Editor)
echo ====================================================
echo.

cd /d "%~dp0"

if exist "%~dp0Editor\app.py" (
    set "EDITOR_DIR=%~dp0Editor"
) else if exist "%~dp0app.py" (
    set "EDITOR_DIR=%~dp0"
) else (
    echo [CHYBA] Soubor app.py nebyl nalezen!
    echo Hledano v:
    echo   - "%~dp0Editor\app.py"
    echo   - "%~dp0app.py"
    echo.
    pause
    exit /b 1
)

set "PY_CMD="
where py >nul 2>nul
if not errorlevel 1 set "PY_CMD=py"

if "%PY_CMD%"=="" (
    where python >nul 2>nul
    if not errorlevel 1 set "PY_CMD=python"
)

if "%PY_CMD%"=="" (
    where python3 >nul 2>nul
    if not errorlevel 1 set "PY_CMD=python3"
)

if "%PY_CMD%"=="" (
    echo [CHYBA / ERROR] Python nebyl v systemu nalezen!
    echo.
    echo Prosim nainstalujte Python z: https://www.python.org/downloads/
    echo Pri instalaci zaskrtnete: "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo Nalezen Python: %PY_CMD%

%PY_CMD% -c "import PIL" >nul 2>nul
if errorlevel 1 (
    echo [INFO] Knihovna Pillow pro graficky generator terenu nebyla nalezena.
    echo [INFO] Probiha rychla instalace pomoci pip...
    %PY_CMD% -m pip install Pillow --quiet
    if not errorlevel 1 (
        echo [INFO] Knihovna Pillow byla uspesne nainstalovana!
    )
)

echo Spoustim editor server a oteviram webovy prohlizec...
echo.

cd /d "%EDITOR_DIR%"
%PY_CMD% app.py

if errorlevel 1 (
    echo.
    echo [CHYBA / ERROR] Server skoncil s chybou.
)

echo.
pause
