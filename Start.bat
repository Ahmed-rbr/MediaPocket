@echo off
cd /d "%~dp0"
if exist ".envapp\Scripts\python.exe" goto deps
py -3 -m venv .envapp || python -m venv .envapp || goto fail
:deps
if exist .envapp\ready goto run
echo Installing download tools. Please wait...
.envapp\Scripts\python.exe -m pip install -U "yt-dlp[default]" gallery-dl imageio-ffmpeg requests pillow || goto fail
echo ok > .envapp\ready
:run
.envapp\Scripts\python.exe app.py || goto fail
exit /b
:fail
echo Check your internet connection and Python 3.12 installation with Tk.
pause
