@echo off
setlocal
cd /d "%~dp0" || goto fail
if exist ".desktop\Scripts\python.exe" goto deps
py -3.12 -m venv .desktop || py -3 -m venv .desktop || python -m venv .desktop || goto fail
:deps
if exist ".desktop\ready" goto run
echo Installing Media Pocket desktop components. Please wait...
.desktop\Scripts\python.exe -m pip install --upgrade -r requirements.txt || goto fail
powershell.exe -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Media Pocket.lnk')); $s.TargetPath=(Resolve-Path '.desktop\Scripts\pythonw.exe').Path; $s.Arguments='app.py'; $s.WorkingDirectory=(Get-Location).Path; $s.Save()"
echo ok > .desktop\ready
:run
.desktop\Scripts\python.exe app.py || goto fail
exit /b 0
:fail
echo Check your internet connection and install 64-bit Python 3.12.
pause
exit /b 1
