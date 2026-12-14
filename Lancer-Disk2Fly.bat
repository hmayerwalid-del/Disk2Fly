@echo off
REM Disk2Fly - Lanceur de l'application d'analyse de disque
REM Ce script lance le serveur Flask et ouvre automatiquement le navigateur

echo ========================================
echo     Disk2Fly - Analyseur de disque
echo ========================================
echo.

REM Vérifier que Python est installé
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installé ou n'est pas dans le PATH
    echo Installez Python depuis https://www.python.org/
    pause
    exit /b 1
)

REM Vérifier que app.py existe
if not exist "app.py" (
    echo [ERREUR] app.py introuvable dans le répertoire courant
    echo Lancez ce script depuis le dossier Disk2Fly
    pause
    exit /b 1
)

echo Démarrage du serveur Disk2Fly...
echo Port par défaut: 8765
echo URL: http://127.0.0.1:8765
echo.
echo Pour changer le port: python app.py --port 8766
echo Pour arrêter: Ctrl+C dans cette fenêtre
echo.

REM Lancer l'application avec ouverture automatique du navigateur
python app.py --open

REM Si l'application s'arrête
echo.
echo ========================================
echo Disk2Fly arrêté
echo ========================================
pause
