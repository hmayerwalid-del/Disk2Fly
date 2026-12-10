@echo off
chcp 65001 > nul
echo.
echo ═══════════════════════════════════════════════════════
echo            🧪 TEST RAPIDE - REFRESH STATS
echo ═══════════════════════════════════════════════════════
echo.

echo ✅ 1. Vérification des fichiers...
if exist "media\refresh-stats-ui.js" (
    echo    ✓ media\refresh-stats-ui.js présent
) else (
    echo    ✗ media\refresh-stats-ui.js MANQUANT
    goto :error
)

if exist "tests\test_refresh_tracking.py" (
    echo    ✓ tests\test_refresh_tracking.py présent
) else (
    echo    ✗ tests\test_refresh_tracking.py MANQUANT
    goto :error
)

echo.
echo ✅ 2. Vérification app.py...
python -c "import app; print('   ✓ app.py se charge correctement')" 2>nul
if errorlevel 1 (
    echo    ✗ Erreur lors du chargement de app.py
    goto :error
)

echo.
echo ✅ 3. Lancement des tests automatisés...
python -m pytest tests\test_refresh_tracking.py::RefreshTrackingTest -k "modified or deleted or mixed" -v --tb=short
if errorlevel 1 (
    echo    ✗ Des tests ont échoué
    goto :error
)

echo.
echo ═══════════════════════════════════════════════════════
echo                  ✅ TOUT EST OK !
echo ═══════════════════════════════════════════════════════
echo.
echo 🚀 Pour utiliser :
echo    1. python app.py
echo    2. Ouvrir http://127.0.0.1:8765
echo    3. Faire un scan puis une mise à jour rapide
echo.
echo 📊 Pour voir la démo :
echo    Ouvrir media\demo-refresh-stats.html dans un navigateur
echo.
pause
exit /b 0

:error
echo.
echo ═══════════════════════════════════════════════════════
echo                  ✗ ERREUR DÉTECTÉE
echo ═══════════════════════════════════════════════════════
echo.
pause
exit /b 1
