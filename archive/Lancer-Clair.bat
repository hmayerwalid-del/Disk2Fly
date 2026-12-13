@echo off
rem Double-cliquez ce fichier : demarre Clair et ouvre le navigateur.
rem Fermer cette fenetre (ou Ctrl+C) arrete le serveur.
setlocal
title Clair - Analyseur de disque
cd /d "%~dp0"

set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY where python >nul 2>&1 && set "PY=python"
if not defined PY goto nopython

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 goto nopython

echo Demarrage de Clair... (fermez cette fenetre pour arreter le serveur)
echo.
%PY% app.py --open %*
if errorlevel 1 goto failed
goto end

:nopython
echo Python 3.10 ou plus recent est introuvable.
echo Installez-le depuis https://www.python.org/downloads/ et cochez "Add python.exe to PATH".
echo.
pause
exit /b 1

:failed
echo.
echo Clair s'est arrete avec une erreur. Si le port est deja utilise, essayez :
echo     Lancer-Clair.bat --port 8766
echo.
pause
exit /b 1

:end
endlocal
