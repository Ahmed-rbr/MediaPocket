@echo off
setlocal
set "APP=%LOCALAPPDATA%\MediaPocket"
where git >nul 2>&1 || goto needgit
if exist "%APP%\.git" goto existing
echo Installing Media Pocket. Sign in to GitHub in your browser if prompted.
git clone --single-branch --branch desktop-v2 https://github.com/Ahmed-rbr/MediaPocket.git "%APP%" || goto failed
:existing
cd /d "%APP%" || goto failed
if not exist update.py goto failed
if exist ".desktop\ready" del ".desktop\ready"
call Start.bat
exit /b %errorlevel%
:needgit
echo Install Git for Windows with Git Credential Manager, then run this installer again.
:failed
echo Installation incomplete. Check repository access and Python 3.12.
pause
exit /b 1
