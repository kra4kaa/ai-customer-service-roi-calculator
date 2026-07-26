@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE=.venv\Scripts\python.exe"
set "HASH_FILE=.venv\requirements.sha256"
set "SKIP_INSTALL=0"

if /I "%~1"=="--skip-install" set "SKIP_INSTALL=1"

if not exist "%PYTHON_EXE%" (
    echo [1/3] Tworze lokalne srodowisko .venv...
    py -3 -m venv .venv
    if errorlevel 1 (
        python -m venv .venv
    )
    if errorlevel 1 (
        echo Nie udalo sie utworzyc srodowiska .venv.
        pause
        exit /b 1
    )
)

if "%SKIP_INSTALL%"=="1" (
    echo [2/3] Pomijam instalacje zaleznosci --skip-install.
    goto run_app
)

for /f "usebackq delims=" %%H in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "(Get-FileHash -Algorithm SHA256 'requirements.txt').Hash"`) do set "REQ_HASH=%%H"
set "OLD_HASH="
if exist "%HASH_FILE%" set /p OLD_HASH=<"%HASH_FILE%"

if "%REQ_HASH%"=="%OLD_HASH%" (
    echo [2/3] Zaleznosci sa juz aktualne.
) else (
    echo [2/3] Instaluje lub aktualizuje zaleznosci...
    "%PYTHON_EXE%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Instalacja zaleznosci nie powiodla sie.
        pause
        exit /b 1
    )
    echo %REQ_HASH%>"%HASH_FILE%"
)

:run_app
echo [3/3] Uruchamiam aplikacje Streamlit...
"%PYTHON_EXE%" -m streamlit run app/app.py

endlocal
