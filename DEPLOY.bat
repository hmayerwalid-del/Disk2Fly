@echo off
REM Script de déploiement des optimisations Disk2Fly
REM Applique automatiquement tous les patches et vérifie l'installation

echo ========================================
echo   DEPLOIEMENT DES OPTIMISATIONS
echo   Disk2Fly v2.0
echo ========================================
echo.

REM Vérifier Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installe ou n'est pas dans le PATH
    pause
    exit /b 1
)

echo [1/6] Verification de Python... OK
echo.

REM Vérifier les fichiers requis
if not exist "optimizations.py" (
    echo [ERREUR] optimizations.py introuvable
    pause
    exit /b 1
)

if not exist "benchmark.py" (
    echo [ERREUR] benchmark.py introuvable
    pause
    exit /b 1
)

if not exist "virtual_list.js" (
    echo [ERREUR] virtual_list.js introuvable
    pause
    exit /b 1
)

echo [2/6] Verification des fichiers... OK
echo.

REM Vérifier l'état
echo [3/6] Verification de l'etat actuel...
python app_patch.py status
echo.

REM Proposer d'installer psutil
echo [4/6] Installation des dependances optionnelles...
echo.
echo psutil est optionnel mais recommande pour le throttling CPU.
set /p INSTALL_PSUTIL="Installer psutil? (O/n): "
if /i "%INSTALL_PSUTIL%"=="o" (
    pip install psutil
    echo.
) else if /i "%INSTALL_PSUTIL%"=="" (
    pip install psutil
    echo.
)

REM Appliquer les patches si nécessaire
echo [5/6] Application des patches...
python app_patch.py status | findstr /C:"app.py patche" >nul
if errorlevel 1 (
    echo.
    echo app.py n'est pas encore patche.
    set /p APPLY_PATCH="Appliquer les patches maintenant? (O/n): "
    if /i "!APPLY_PATCH!"=="o" (
        python app_patch.py apply
    ) else if /i "!APPLY_PATCH!"=="" (
        python app_patch.py apply
    ) else (
        echo Patches ignores.
    )
) else (
    echo app.py est deja patche.
)
echo.

REM Lancer les benchmarks
echo [6/6] Tests de performance...
set /p RUN_BENCH="Lancer les benchmarks? (O/n): "
if /i "%RUN_BENCH%"=="o" (
    python benchmark.py --quick
    echo.
) else if /i "%RUN_BENCH%"=="" (
    python benchmark.py --quick
    echo.
)

echo.
echo ========================================
echo   DEPLOIEMENT TERMINE
echo ========================================
echo.
echo Prochaines etapes:
echo   1. Redemarrez le serveur: python app.py
echo   2. Testez l'exemple: example_integration.html
echo   3. Integrez virtual_list.js dans index.html
echo.
echo Documentation:
echo   - INTEGRATION_OPTIMISATIONS.md
echo   - OPTIMISATIONS_AVANCEES.md
echo   - RESUME_IMPLEMENTATION.md
echo.

pause
