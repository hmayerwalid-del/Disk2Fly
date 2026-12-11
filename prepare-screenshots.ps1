# ═══════════════════════════════════════════════════════════════
#  🎬 Script de Préparation pour les Captures d'Écran
# ═══════════════════════════════════════════════════════════════
#
#  Ce script prépare automatiquement un environnement de test
#  pour capturer des screenshots professionnels de Disk2Fly.
#
# ═══════════════════════════════════════════════════════════════

param(
    [switch]$Clean,
    [string]$TestFolder = "C:\DemoScan_Disk2Fly"
)

$ErrorActionPreference = "Stop"

# ═══════════════════════════════════════════════════════════════
#  FONCTIONS UTILITAIRES
# ═══════════════════════════════════════════════════════════════

function Write-Step {
    param([string]$Message)
    Write-Host "`n▶ $Message" -ForegroundColor Cyan
}

function Write-Success {
    param([string]$Message)
    Write-Host "  ✓ $Message" -ForegroundColor Green
}

function Write-Info {
    param([string]$Message)
    Write-Host "  ℹ $Message" -ForegroundColor Yellow
}

function Write-Error-Custom {
    param([string]$Message)
    Write-Host "  ✗ $Message" -ForegroundColor Red
}

# ═══════════════════════════════════════════════════════════════
#  NETTOYAGE (SI DEMANDÉ)
# ═══════════════════════════════════════════════════════════════

if ($Clean) {
    Write-Step "Nettoyage du dossier de test..."
    
    if (Test-Path $TestFolder) {
        Remove-Item -Path $TestFolder -Recurse -Force
        Write-Success "Dossier $TestFolder supprimé"
    } else {
        Write-Info "Aucun dossier à nettoyer"
    }
    
    Write-Host "`n✅ Nettoyage terminé!" -ForegroundColor Green
    exit 0
}

# ═══════════════════════════════════════════════════════════════
#  CRÉATION DU DOSSIER DE TEST
# ═══════════════════════════════════════════════════════════════

Write-Host "`n╔═══════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   🎬 PRÉPARATION ENVIRONNEMENT DE SCREENSHOTS    ║" -ForegroundColor Cyan
Write-Host "╚═══════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

Write-Step "Création du dossier de test: $TestFolder"

if (Test-Path $TestFolder) {
    Write-Info "Le dossier existe déjà, nettoyage..."
    Remove-Item -Path $TestFolder -Recurse -Force
}

New-Item -ItemType Directory -Path $TestFolder -Force | Out-Null
Write-Success "Dossier racine créé"

# ═══════════════════════════════════════════════════════════════
#  CRÉATION DE LA STRUCTURE DE DOSSIERS
# ═══════════════════════════════════════════════════════════════

Write-Step "Création de la structure de dossiers..."

$folders = @(
    "Documents\Rapports",
    "Documents\Factures",
    "Documents\Contrats",
    "Images\Photos\2024",
    "Images\Photos\2023",
    "Images\Captures",
    "Videos\Tutoriels",
    "Videos\Clips",
    "Code\Projets\WebApp",
    "Code\Projets\DesktopApp",
    "Code\Scripts",
    "Archives\Backup_2024",
    "Archives\Backup_2023",
    "Téléchargements",
    "Musique\Albums",
    "Données\Base"
)

foreach ($folder in $folders) {
    $path = Join-Path $TestFolder $folder
    New-Item -ItemType Directory -Path $path -Force | Out-Null
}

Write-Success "$($folders.Count) dossiers créés"

# ═══════════════════════════════════════════════════════════════
#  GÉNÉRATION DE FICHIERS RÉALISTES
# ═══════════════════════════════════════════════════════════════

Write-Step "Génération de fichiers de test..."

# Documents texte (5-500 Ko)
Write-Info "Documents..."
1..30 | ForEach-Object {
    $size = Get-Random -Minimum 5KB -Maximum 500KB
    $name = "document_$_.txt"
    $path = Join-Path "$TestFolder\Documents\Rapports" $name
    fsutil file createnew $path $size 2>&1 | Out-Null
}

1..20 | ForEach-Object {
    $size = Get-Random -Minimum 10KB -Maximum 300KB
    $name = "facture_2024_$_.pdf"
    $path = Join-Path "$TestFolder\Documents\Factures" $name
    fsutil file createnew $path $size 2>&1 | Out-Null
}

Write-Success "50 documents créés"

# Images (500 Ko - 10 Mo)
Write-Info "Images..."
1..40 | ForEach-Object {
    $size = Get-Random -Minimum 500KB -Maximum 10MB
    $name = "IMG_$_.jpg"
    $path = Join-Path "$TestFolder\Images\Photos\2024" $name
    fsutil file createnew $path $size 2>&1 | Out-Null
}

1..25 | ForEach-Object {
    $size = Get-Random -Minimum 300KB -Maximum 5MB
    $name = "screenshot_$_.png"
    $path = Join-Path "$TestFolder\Images\Captures" $name
    fsutil file createnew $path $size 2>&1 | Out-Null
}

Write-Success "65 images créées"

# Vidéos (10 Mo - 500 Mo)
Write-Info "Vidéos..."
1..10 | ForEach-Object {
    $size = Get-Random -Minimum 10MB -Maximum 500MB
    $name = "video_$_.mp4"
    $path = Join-Path "$TestFolder\Videos\Tutoriels" $name
    fsutil file createnew $path $size 2>&1 | Out-Null
}

Write-Success "10 vidéos créées"

# Fichiers de code (5-200 Ko)
Write-Info "Fichiers de code..."
1..50 | ForEach-Object {
    $size = Get-Random -Minimum 5KB -Maximum 200KB
    $extensions = @("js", "py", "html", "css", "json")
    $ext = $extensions | Get-Random
    $name = "file_$_.$ext"
    $path = Join-Path "$TestFolder\Code\Projets\WebApp" $name
    fsutil file createnew $path $size 2>&1 | Out-Null
}

Write-Success "50 fichiers de code créés"

# Archives (50 Mo - 1 Go)
Write-Info "Archives..."
1..5 | ForEach-Object {
    $size = Get-Random -Minimum 50MB -Maximum 1GB
    $name = "backup_2024_0$_.zip"
    $path = Join-Path "$TestFolder\Archives\Backup_2024" $name
    fsutil file createnew $path $size 2>&1 | Out-Null
}

Write-Success "5 archives créées"

# Fichiers divers
Write-Info "Fichiers divers..."
1..30 | ForEach-Object {
    $size = Get-Random -Minimum 1KB -Maximum 50MB
    $name = "fichier_$_.dat"
    $path = Join-Path "$TestFolder\Téléchargements" $name
    fsutil file createnew $path $size 2>&1 | Out-Null
}

Write-Success "30 fichiers divers créés"

# ═══════════════════════════════════════════════════════════════
#  CRÉATION DE FICHIERS DUPLIQUÉS (pour démo doublons)
# ═══════════════════════════════════════════════════════════════

Write-Step "Création de doublons pour la démo..."

$sourceFile = Join-Path "$TestFolder\Documents\Rapports" "document_1.txt"
$duplicates = @(
    "$TestFolder\Documents\document_1_copie.txt",
    "$TestFolder\Téléchargements\document_1_backup.txt",
    "$TestFolder\Archives\document_1_old.txt"
)

foreach ($dup in $duplicates) {
    Copy-Item -Path $sourceFile -Destination $dup -Force
}

Write-Success "3 doublons créés (pour démo)"

# ═══════════════════════════════════════════════════════════════
#  STATISTIQUES
# ═══════════════════════════════════════════════════════════════

Write-Step "Calcul des statistiques..."

$allFiles = Get-ChildItem -Path $TestFolder -Recurse -File
$totalFiles = $allFiles.Count
$totalSize = ($allFiles | Measure-Object -Property Length -Sum).Sum
$totalFolders = (Get-ChildItem -Path $TestFolder -Recurse -Directory).Count

$sizeGB = [math]::Round($totalSize / 1GB, 2)
$sizeMB = [math]::Round($totalSize / 1MB, 0)

Write-Host "`n╔═══════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║              📊 STATISTIQUES                      ║" -ForegroundColor Green
Write-Host "╠═══════════════════════════════════════════════════╣" -ForegroundColor Green
Write-Host "║  Dossier    : $TestFolder" -ForegroundColor White
Write-Host "║  Fichiers   : $totalFiles fichiers" -ForegroundColor White
Write-Host "║  Dossiers   : $totalFolders dossiers" -ForegroundColor White
Write-Host "║  Taille     : $sizeGB Go ($sizeMB Mo)" -ForegroundColor White
Write-Host "║  Doublons   : 3 fichiers (pour démo)" -ForegroundColor White
Write-Host "╚═══════════════════════════════════════════════════╝`n" -ForegroundColor Green

# ═══════════════════════════════════════════════════════════════
#  INSTRUCTIONS SUIVANTES
# ═══════════════════════════════════════════════════════════════

Write-Host "╔═══════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║            🎬 PROCHAINES ÉTAPES                   ║" -ForegroundColor Cyan
Write-Host "╠═══════════════════════════════════════════════════╣" -ForegroundColor Cyan
Write-Host "║                                                   ║" -ForegroundColor White
Write-Host "║  1️⃣  Lancer l'application:                        ║" -ForegroundColor White
Write-Host "║     python app.py                                ║" -ForegroundColor Yellow
Write-Host "║                                                   ║" -ForegroundColor White
Write-Host "║  2️⃣  Ouvrir le navigateur (mode incognito):       ║" -ForegroundColor White
Write-Host "║     http://127.0.0.1:8765                        ║" -ForegroundColor Yellow
Write-Host "║                                                   ║" -ForegroundColor White
Write-Host "║  3️⃣  Scanner le dossier de test:                  ║" -ForegroundColor White
Write-Host "║     $TestFolder" -ForegroundColor Yellow
Write-Host "║                                                   ║" -ForegroundColor White
Write-Host "║  4️⃣  Suivre le guide de screenshots:              ║" -ForegroundColor White
Write-Host "║     docs\GUIDE_SCREENSHOTS.md                    ║" -ForegroundColor Yellow
Write-Host "║                                                   ║" -ForegroundColor White
Write-Host "╚═══════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

# ═══════════════════════════════════════════════════════════════
#  SCRIPT DE TEST REFRESH (OPTIONNEL)
# ═══════════════════════════════════════════════════════════════

Write-Host "╔═══════════════════════════════════════════════════╗" -ForegroundColor Magenta
Write-Host "║      🔄 TESTER LE REFRESH INCRÉMENTAL            ║" -ForegroundColor Magenta
Write-Host "╠═══════════════════════════════════════════════════╣" -ForegroundColor Magenta
Write-Host "║                                                   ║" -ForegroundColor White
Write-Host "║  Après le scan initial, exécuter:                ║" -ForegroundColor White
Write-Host "║                                                   ║" -ForegroundColor White
Write-Host "║  .\modify-test-files.ps1                         ║" -ForegroundColor Yellow
Write-Host "║                                                   ║" -ForegroundColor White
Write-Host "║  Puis cliquer sur '↻ Mise à jour rapide'        ║" -ForegroundColor White
Write-Host "║  dans l'interface pour voir les badges.          ║" -ForegroundColor White
Write-Host "║                                                   ║" -ForegroundColor White
Write-Host "╚═══════════════════════════════════════════════════╝`n" -ForegroundColor Magenta

# Créer le script de modification pour tester le refresh
$modifyScriptContent = @'
# Script pour modifier des fichiers et tester le refresh

$TestFolder = "C:\DemoScan_Disk2Fly"

Write-Host "`n🔄 Modification de fichiers pour tester le refresh...`n" -ForegroundColor Cyan

# Modifier 5 fichiers
Write-Host "↻ Modification de 5 fichiers..." -ForegroundColor Yellow
1..5 | ForEach-Object {
    $file = Get-ChildItem "$TestFolder\Documents\Rapports" -File | Select-Object -First 1
    if ($file) {
        Add-Content -Path $file.FullName -Value "`nModification $(Get-Date)"
    }
}

# Ajouter 3 nouveaux fichiers
Write-Host "＋ Ajout de 3 nouveaux fichiers..." -ForegroundColor Green
1..3 | ForEach-Object {
    $name = "nouveau_fichier_$_.txt"
    $path = Join-Path $TestFolder $name
    "Nouveau fichier $(Get-Date)" | Out-File -FilePath $path
}

# Supprimer 2 fichiers
Write-Host "✖ Suppression de 2 fichiers..." -ForegroundColor Red
Get-ChildItem "$TestFolder\Téléchargements" -File | Select-Object -First 2 | ForEach-Object {
    Remove-Item $_.FullName -Force
}

Write-Host "`n✅ Modifications terminées!" -ForegroundColor Green
Write-Host "   Maintenant, cliquez sur '↻ Mise à jour rapide' dans l'interface.`n" -ForegroundColor Cyan
'@

$modifyScriptPath = Join-Path $PSScriptRoot "modify-test-files.ps1"
$modifyScriptContent | Out-File -FilePath $modifyScriptPath -Encoding UTF8 -Force

Write-Success "Script de modification créé: modify-test-files.ps1"

Write-Host "`n✅ Préparation terminée! Prêt pour les screenshots! 🎬`n" -ForegroundColor Green
