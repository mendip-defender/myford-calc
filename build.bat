@echo off
REM Builds dist\MyfordLatheTools.exe on Windows.
REM Needs Python 3.10 or newer from python.org (tick "Add python.exe to PATH" when installing).
setlocal
cd /d "%~dp0"

py -3 -m venv .venv || goto :error
call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip || goto :error
python -m pip install -r requirements-dev.txt || goto :error

echo Running tests...
python -m unittest discover -s tests || goto :error

echo Building exe...
pyinstaller --noconfirm --clean MyfordLatheTools.spec || goto :error

echo.
echo Done: dist\MyfordLatheTools.exe
goto :eof

:error
echo.
echo Build failed. See the messages above.
exit /b 1
