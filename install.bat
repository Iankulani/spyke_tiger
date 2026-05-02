@echo off
REM Spyke Tiger - Windows Installation Script
REM Author: Ian Carter Kulani
REM Version: 2.3.1

title Spyke Tiger Installer
color 0C

echo ================================================
echo            🐅 SPYKE TIGER INSTALLER
echo ================================================
echo.

:: Check Python
echo [*] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.7+ from https://python.org
    pause
    exit /b 1
)

:: Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set pyver=%%i
echo [OK] Python %pyver% found

:: Install pip if needed
echo.
echo [*] Checking pip...
pip --version >nul 2>&1
if errorlevel 1 (
    echo [*] Installing pip...
    python -m ensurepip --upgrade
)

:: Create virtual environment
echo.
echo [*] Creating virtual environment...
if exist spyke_env (
    echo [*] Virtual environment already exists
) else (
    python -m venv spyke_env
    echo [OK] Virtual environment created
)

:: Activate and install packages
echo.
echo [*] Installing Python packages...
call spyke_env\Scripts\activate.bat

:: Upgrade pip
python -m pip install --upgrade pip

:: Install requirements
if exist requirements.txt (
    pip install -r requirements.txt
) else (
    pip install paramiko flask flask-socketio cryptography psutil requests discord.py telethon slack-sdk python-nmap dnspython whois geoip2
)

:: Create directories
echo.
echo [*] Creating directories...
if not exist .spyke_tiger mkdir .spyke_tiger
if not exist reports mkdir reports
if not exist scans mkdir scans

:: Create config file
echo.
echo [*] Creating configuration...
(
echo {
echo     "version": "2.3.1",
echo     "web_port": 5000,
echo     "log_level": "INFO",
echo     "themes": {
echo         "primary": "red",
echo         "secondary": "orange"
echo     },
echo     "startup": {
echo         "web_server": true,
echo         "discord_bot": false,
echo         "telegram_bot": false,
echo         "slack_bot": false
echo     }
echo }
) > .spyke_tiger\config.json

:: Create start script
echo.
echo [*] Creating start script...
(
echo @echo off
echo call spyke_env\Scripts\activate.bat
echo python spyke_tiger.py
echo pause
) > start_spyke.bat

:: Create desktop shortcut (optional)
echo.
choice /C YN /M "Create desktop shortcut?"
if errorlevel 2 goto :no_shortcut
if errorlevel 1 (
    echo [*] Creating desktop shortcut...
    powershell -Command "$WS = New-Object -ComObject WScript.Shell; $SC = $WS.CreateShortcut('%USERPROFILE%\Desktop\Spyke Tiger.lnk'); $SC.TargetPath = '%CD%\start_spyke.bat'; $SC.WorkingDirectory = '%CD%'; $SC.Save()"
    echo [OK] Desktop shortcut created
)
:no_shortcut

:: Installation complete
echo.
echo ================================================
echo    ✓ Spyke Tiger installation complete!
echo ================================================
echo.
echo To start Spyke Tiger:
echo   1. Run: start_spyke.bat
echo   2. OR activate environment and run:
echo      spyke_env\Scripts\activate
echo      python spyke_tiger.py
echo.
echo Web interface: http://localhost:5000
echo.
pause