Write-Host "`n═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "           🧪 TEST RAPIDE - REFRESH STATS" -ForegroundColor Yellow
Write-Host "═══════════════════════════════════════════════════════`n" -ForegroundColor Cyan

# 1. Vérification des fichiers
Write-Host "✅ 1. Vérification des fichiers..." -ForegroundColor Green
$files = @(
    "media\refresh-stats-ui.js",
    "tests\test_refresh_tracking.py",
    "app.py"
)

$allOk = $true
foreach ($file in $files) {
    if (Test-Path $file) {
        Write-Host "   ✓ $file présent" -ForegroundColor Green
    } else {
        Write-Host "   ✗ $file MANQUANT" -ForegroundColor Red
        $allOk = $false
    }
}

if (-not $allOk) {
    Write-Host "`n✗ Des fichiers sont manquants" -ForegroundColor Red
    exit 1
}

# 2. Vérification app.py
Write-Host "`n✅ 2. Vérification app.py..." -ForegroundColor Green
try {
    python -c "import app; print('   ✓ app.py se charge correctement')"
} catch {
    Write-Host "   ✗ Erreur lors du chargement de app.py" -ForegroundColor Red
    exit 1
}

# 3. Vérification index.html
Write-Host "`n✅ 3. Vérification index.html..." -ForegroundColor Green
$html = Get-Content "index.html" -Raw
if ($html -match 'refresh-stats-ui\.js') {
    Write-Host "   ✓ Script refresh-stats-ui.js inclus" -ForegroundColor Green
} else {
    Write-Host "   ✗ Script non inclus" -ForegroundColor Red
    $allOk = $false
}

if ($html -match 'updateRefreshStats') {
    Write-Host "   ✓ Fonction updateRefreshStats() appelée" -ForegroundColor Green
} else {
    Write-Host "   ✗ Fonction updateRefreshStats() non appelée" -ForegroundColor Red
    $allOk = $false
}

if ($html -match 'showRefreshSummary') {
    Write-Host "   ✓ Fonction showRefreshSummary() appelée" -ForegroundColor Green
} else {
    Write-Host "   ✗ Fonction showRefreshSummary() non appelée" -ForegroundColor Red
    $allOk = $false
}

# 4. Tests automatisés
Write-Host "`n✅ 4. Lancement des tests automatisés..." -ForegroundColor Green
$testResult = python -m pytest "tests\test_refresh_tracking.py::RefreshTrackingTest" -k "modified or deleted or mixed" --tb=short -q 2>&1
Write-Host $testResult

if ($LASTEXITCODE -ne 0) {
    Write-Host "`n✗ Des tests ont échoué" -ForegroundColor Red
    exit 1
}

# Succès !
Write-Host "`n═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "                  ✅ TOUT EST OK !" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════════`n" -ForegroundColor Cyan

Write-Host "🚀 Pour utiliser :" -ForegroundColor Yellow
Write-Host "   1. python app.py"
Write-Host "   2. Ouvrir http://127.0.0.1:8765"
Write-Host "   3. Faire un scan puis une mise à jour rapide"
Write-Host ""
Write-Host "📊 Pour voir la démo :" -ForegroundColor Yellow
Write-Host "   Ouvrir media\demo-refresh-stats.html dans un navigateur"
Write-Host ""
Write-Host "📚 Documentation :" -ForegroundColor Yellow
Write-Host "   - README_REFRESH_STATS.md     (Démarrage rapide)"
Write-Host "   - GUIDE_INTEGRATION.md        (Déjà fait!)"
Write-Host "   - SYNTHESE_FINALE.md          (Récapitulatif complet)"
Write-Host ""
