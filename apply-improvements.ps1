# Script PowerShell pour appliquer automatiquement les améliorations Disk2Fly 2.1
# Usage: .\apply-improvements.ps1

Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   Disk2Fly 2.1 - Application des améliorations        ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

$indexPath = "index.html"
$backupPath = "index.html.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"

# Vérifier que les fichiers nécessaires existent
Write-Host "🔍 Vérification des fichiers..." -ForegroundColor Yellow
$requiredFiles = @("i18n.js", "dashboard.js", "instant-filters.js", "translations.json", "index.html")
$missingFiles = @()

foreach ($file in $requiredFiles) {
    if (-not (Test-Path $file)) {
        $missingFiles += $file
    }
}

if ($missingFiles.Count -gt 0) {
    Write-Host "❌ Fichiers manquants:" -ForegroundColor Red
    $missingFiles | ForEach-Object { Write-Host "   - $_" -ForegroundColor Red }
    Write-Host ""
    Write-Host "Assurez-vous d'être dans le bon dossier et que tous les fichiers sont présents." -ForegroundColor Red
    exit 1
}

Write-Host "✅ Tous les fichiers requis sont présents" -ForegroundColor Green
Write-Host ""

# Créer une sauvegarde
Write-Host "💾 Création d'une sauvegarde..." -ForegroundColor Yellow
Copy-Item $indexPath $backupPath
Write-Host "✅ Sauvegarde créée: $backupPath" -ForegroundColor Green
Write-Host ""

# Lire le contenu du fichier
$content = Get-Content $indexPath -Raw -Encoding UTF8

# Vérifier si les scripts sont déjà intégrés
Write-Host "🔍 Vérification de l'état actuel..." -ForegroundColor Yellow

$hasI18n = $content -match '<script src="i18n\.js"></script>'
$hasDashboard = $content -match '<script src="dashboard\.js"></script>'
$hasFilters = $content -match '<script src="instant-filters\.js"></script>'

Write-Host "   i18n.js:            $(if ($hasI18n) { '✅ Déjà intégré' } else { '❌ Non intégré' })" -ForegroundColor $(if ($hasI18n) { 'Green' } else { 'Red' })
Write-Host "   dashboard.js:       $(if ($hasDashboard) { '✅ Déjà intégré' } else { '❌ Non intégré' })" -ForegroundColor $(if ($hasDashboard) { 'Green' } else { 'Red' })
Write-Host "   instant-filters.js: $(if ($hasFilters) { '✅ Déjà intégré' } else { '❌ Non intégré' })" -ForegroundColor $(if ($hasFilters) { 'Green' } else { 'Red' })
Write-Host ""

$modified = $false

# Ajouter dashboard.js si pas présent
if (-not $hasDashboard -and $hasI18n) {
    Write-Host "📝 Ajout de dashboard.js..." -ForegroundColor Yellow
    $content = $content -replace '(<script src="i18n\.js"></script>)', "`$1`n<script src=`"dashboard.js`"></script>"
    $modified = $true
    Write-Host "✅ dashboard.js ajouté" -ForegroundColor Green
}

# Ajouter instant-filters.js si pas présent
if (-not $hasFilters -and $hasI18n) {
    Write-Host "📝 Ajout de instant-filters.js..." -ForegroundColor Yellow
    $pattern = if ($hasDashboard) {
        '(<script src="dashboard\.js"></script>)'
    } else {
        '(<script src="i18n\.js"></script>)'
    }
    $content = $content -replace $pattern, "`$1`n<script src=`"instant-filters.js`"></script>"
    $modified = $true
    Write-Host "✅ instant-filters.js ajouté" -ForegroundColor Green
}

# Ajouter les conteneurs du dashboard si pas présents
Write-Host ""
Write-Host "📝 Ajout des conteneurs dashboard..." -ForegroundColor Yellow

$dashboardHTML = @"
<!-- Dashboard : Espace disque -->
<div class="card" style="margin: 16px 0;" id="diskUsageCard">
  <div style="padding: 16px;">
    <h3 style="margin: 0 0 15px; font-size: 14px; font-weight: 800; color: #7f3047;">
      💾 <span data-i18n="disk_usage">Espace disque</span>
    </h3>
    <div id="diskUsageChart" style="min-height: 180px;"></div>
  </div>
</div>

<!-- Dashboard : Top folders -->
<div class="card" style="margin: 16px 0;" id="topFoldersCard">
  <div style="padding: 16px;">
    <h3 style="margin: 0 0 15px; font-size: 14px; font-weight: 800; color: #7f3047;">
      📊 <span data-i18n="top_folders">Dossiers les plus volumineux</span>
    </h3>
    <div id="topFoldersChart" style="min-height: 200px;"></div>
  </div>
</div>

"@

if ($content -notmatch 'id="diskUsageChart"') {
    # Trouver où insérer (avant <div class="stats">)
    if ($content -match '<div class="stats">') {
        $content = $content -replace '(<div class="stats">)', "$dashboardHTML`$1"
        $modified = $true
        Write-Host "✅ Conteneurs dashboard ajoutés" -ForegroundColor Green
    } else {
        Write-Host "⚠️  Impossible de trouver <div class='stats'> pour insérer les conteneurs" -ForegroundColor Yellow
    }
} else {
    Write-Host "✅ Conteneurs dashboard déjà présents" -ForegroundColor Green
}

# Ajouter le script de déclenchement
Write-Host ""
Write-Host "📝 Ajout du script de déclenchement..." -ForegroundColor Yellow

$triggerScript = @"

<script>
// Déclencher les graphiques du dashboard quand un scan est chargé
let lastScanId = null;
setInterval(() => {
  if (window.jobId && window.jobId !== lastScanId) {
    lastScanId = window.jobId;
    
    // Déclencher l'événement pour les graphiques
    window.dispatchEvent(new CustomEvent('scanLoaded', { 
      detail: { scanId: window.jobId } 
    }));
  }
}, 1000);
</script>
"@

if ($content -notmatch "window\.dispatchEvent\(new CustomEvent\('scanLoaded'") {
    # Insérer avant </body>
    $content = $content -replace '(</body>)', "$triggerScript`$1"
    $modified = $true
    Write-Host "✅ Script de déclenchement ajouté" -ForegroundColor Green
} else {
    Write-Host "✅ Script de déclenchement déjà présent" -ForegroundColor Green
}

# Ajouter les traductions manquantes dans translations.json
Write-Host ""
Write-Host "📝 Vérification des traductions..." -ForegroundColor Yellow

$translationsContent = Get-Content "translations.json" -Raw -Encoding UTF8 | ConvertFrom-Json

$newKeys = @{
    "disk_usage" = @{
        "fr" = "Espace disque"
        "en" = "Disk usage"
        "ar" = "استخدام القرص"
    }
    "top_folders" = @{
        "fr" = "Dossiers les plus volumineux"
        "en" = "Largest folders"
        "ar" = "أكبر المجلدات"
    }
}

$translationsModified = $false
foreach ($key in $newKeys.Keys) {
    if (-not $translationsContent.fr.PSObject.Properties[$key]) {
        $translationsContent.fr | Add-Member -NotePropertyName $key -NotePropertyValue $newKeys[$key].fr
        $translationsContent.en | Add-Member -NotePropertyName $key -NotePropertyValue $newKeys[$key].en
        $translationsContent.ar | Add-Member -NotePropertyName $key -NotePropertyValue $newKeys[$key].ar
        $translationsModified = $true
    }
}

if ($translationsModified) {
    $translationsContent | ConvertTo-Json -Depth 10 | Set-Content "translations.json" -Encoding UTF8
    Write-Host "✅ Traductions mises à jour" -ForegroundColor Green
} else {
    Write-Host "✅ Traductions déjà à jour" -ForegroundColor Green
}

# Sauvegarder les modifications
if ($modified) {
    Write-Host ""
    Write-Host "💾 Sauvegarde des modifications..." -ForegroundColor Yellow
    $content | Set-Content $indexPath -Encoding UTF8 -NoNewline
    Write-Host "✅ Fichier index.html mis à jour" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "ℹ️  Aucune modification nécessaire - Tout est déjà intégré" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║                   ✅ TERMINÉ !                        ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host ""
Write-Host "🎉 Les améliorations Disk2Fly 2.1 ont été appliquées avec succès !" -ForegroundColor Green
Write-Host ""
Write-Host "📋 Prochaines étapes:" -ForegroundColor Yellow
Write-Host "   1. Lancer l'application:  python app.py" -ForegroundColor White
Write-Host "   2. Ouvrir le navigateur:  http://localhost:8765" -ForegroundColor White
Write-Host "   3. Tester les fonctionnalités:" -ForegroundColor White
Write-Host "      - Changer la langue (FR/EN/AR)" -ForegroundColor Gray
Write-Host "      - Scanner un dossier" -ForegroundColor Gray
Write-Host "      - Utiliser la recherche instantanée" -ForegroundColor Gray
Write-Host "      - Vérifier les graphiques du dashboard" -ForegroundColor Gray
Write-Host ""
Write-Host "💾 Une sauvegarde a été créée: $backupPath" -ForegroundColor Cyan
Write-Host "   En cas de problème, restaurez avec:" -ForegroundColor Cyan
Write-Host "   Copy-Item '$backupPath' 'index.html' -Force" -ForegroundColor Gray
Write-Host ""
Write-Host "📖 Consultez INTEGRATION.md pour plus de détails" -ForegroundColor Cyan
Write-Host ""
