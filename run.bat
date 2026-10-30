@echo off
rem Starts Offerline. Double-click this file, then use the browser tab that opens.
cd /d "%~dp0"

rem The Python environment lives outside OneDrive so thousands of library files don't sync.
set "VENV=%LOCALAPPDATA%\Offerline\venv"

if not exist "%VENV%\Scripts\python.exe" (
  echo Setting up Offerline for the first time. This takes a minute...
  py -3 -m venv "%VENV%" || goto :error
)

"%VENV%\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt || goto :error

echo.
echo Offerline is running at http://127.0.0.1:8000
echo Keep this window open while you use it. Close it to stop Offerline.
echo.
start "" http://127.0.0.1:8000
"%VENV%\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
goto :eof

:error
echo.
echo Something went wrong. See the message above.
pause
