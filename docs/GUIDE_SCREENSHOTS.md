# 📸 Guide de Capture des Screenshots

Ce guide vous accompagne pas à pas pour créer toutes les captures d'écran nécessaires à la documentation professionnelle de Disk2Fly.

---

## 🎯 Objectif

Créer **10 captures d'écran professionnelles** pour illustrer le README.md et la documentation technique.

---

## 📋 Préparation (10 minutes)

### 1. Préparer l'environnement

```powershell
# 1. Lancer l'application
cd "c:\Users\PCS\Documents\ChatGPT\disque\DiskiFree\Disk2Fly"
python app.py

# 2. Ouvrir le navigateur en mode incognito
# Chrome : Ctrl + Shift + N
# Firefox : Ctrl + Shift + P
# Edge : Ctrl + Shift + N

# 3. Aller sur http://127.0.0.1:8765
```

### 2. Préparer les données de test

**Créer un dossier de test varié** :

```powershell
# Créer un dossier de démo
$testFolder = "C:\DemoScan"
New-Item -ItemType Directory -Path $testFolder -Force

# Créer quelques sous-dossiers
"Documents", "Images", "Videos", "Code", "Archives" | ForEach-Object {
    New-Item -ItemType Directory -Path "$testFolder\$_" -Force
}

# Créer des fichiers de tailles variées
1..50 | ForEach-Object {
    $size = Get-Random -Minimum 1KB -Maximum 100MB
    fsutil file createnew "$testFolder\Documents\fichier$_.txt" $size
}

1..20 | ForEach-Object {
    $size = Get-Random -Minimum 1MB -Maximum 500MB
    fsutil file createnew "$testFolder\Images\photo$_.jpg" $size
}
```

**Ou scanner un vrai dossier** avec du contenu intéressant (Documents, Téléchargements, etc.).

### 3. Faire un scan initial

1. Dans l'interface web, cliquer sur **"Nouveau scan"**
2. Sélectionner le dossier de test `C:\DemoScan` (ou un vrai dossier)
3. Attendre la fin du scan
4. Explorer l'interface pour s'habituer

---

## 📸 Captures à Réaliser

### Capture 1 : Bannière / Cover ⭐

**Fichier** : `docs/images/cover.png`  
**Dimensions** : 1200×400 px  
**Outil** : Canva, Photoshop, Figma, ou PowerPoint

**Contenu** :
```
╔═══════════════════════════════════════════════════╗
║                                                   ║
║     🌟 Clair / Disk2Fly                          ║
║     Analyseur d'espace disque intelligent         ║
║                                                   ║
║     Refresh incrémental • Multilingue • Treemap  ║
║                                                   ║
╚═══════════════════════════════════════════════════╝
```

**Étapes** :
1. Ouvrir Canva (gratuit) ou PowerPoint
2. Créer un design 1200×400 px
3. Ajouter :
   - Logo ou icône disque dur stylisé
   - Titre "Clair / Disk2Fly" en grand
   - Sous-titre "Analyseur d'espace disque intelligent"
   - 3 icônes de fonctionnalités clés
4. Utiliser un dégradé moderne (bleu/violet ou rose/rouge)
5. Exporter en PNG haute qualité

**Alternative rapide** : Utiliser l'outil de bannière GitHub (shields.io ou similar).

---

### Capture 2 : Interface Principale

**Fichier** : `docs/images/interface-main.png`  
**Dimensions** : Plein écran (1920×1080 minimum)

**Préparation** :
1. Scanner un dossier avec du contenu
2. Attendre la fin du scan
3. S'assurer que l'interface montre :
   - Dashboard avec statistiques (fichiers, dossiers, volume)
   - Treemap visible et coloré
   - Liste de fichiers/dossiers
   - Navigation claire

**Capture** :
1. `Win + Shift + S` (Windows)
2. Sélectionner la zone de l'interface (sans barre d'adresse du navigateur)
3. Coller dans Paint.NET ou éditeur d'image
4. Recadrer proprement
5. Sauvegarder : `docs/images/interface-main.png`

**Checklist avant capture** :
- [ ] Zoom navigateur à 100%
- [ ] Dashboard visible
- [ ] Treemap affiché
- [ ] Statistiques peuplées
- [ ] Pas de chemins personnels sensibles visibles

---

### Capture 3 : Refresh Incrémental ⭐

**Fichier** : `docs/images/refresh-tracking.png`  
**Dimensions** : 1200×800 px

**Préparation** :
1. Scanner un dossier (scan initial)
2. **Modifier quelques fichiers** dans ce dossier :
   ```powershell
   # Modifier 3 fichiers
   Add-Content -Path "C:\DemoScan\Documents\fichier1.txt" -Value "modification"
   Add-Content -Path "C:\DemoScan\Documents\fichier2.txt" -Value "modification"
   
   # Ajouter 2 nouveaux fichiers
   New-Item -ItemType File -Path "C:\DemoScan\nouveau1.txt"
   New-Item -ItemType File -Path "C:\DemoScan\nouveau2.txt"
   
   # Supprimer 1 fichier
   Remove-Item -Path "C:\DemoScan\Documents\fichier50.txt"
   ```
3. Dans l'interface, cliquer sur **"↻ Mise à jour rapide"**
4. Pendant le refresh, **capturer** les badges :
   - `[↻ Modifiés 3]`
   - `[＋ Ajoutés 2]`
   - `[✖ Supprimés 1]`

**OU** attendre la fin et capturer la **modal récapitulative**.

**Capture** :
1. `Win + Shift + S`
2. Capturer la zone avec les badges OU la modal
3. Sauvegarder : `docs/images/refresh-tracking.png`

**Points importants** :
- Les badges doivent être **bien visibles**
- Les chiffres doivent être **> 0** pour montrer l'activité
- Si modal : capture complète avec statistiques

---

### Capture 4 : Sélecteur de Langue (i18n)

**Fichier** : `docs/images/i18n-selector.png`  
**Dimensions** : 800×600 px

**Préparation** :
1. Dans l'interface, repérer le sélecteur de langue (header)
2. Ouvrir le menu déroulant : 🇫🇷 Français • 🇬🇧 English • 🇸🇦 العربية

**Capture - Option A (sélecteur ouvert)** :
1. Cliquer sur le sélecteur pour ouvrir le menu
2. `Win + Shift + S` rapidement (avant que le menu se ferme)
3. Capturer le sélecteur + dropdown visible

**Capture - Option B (montage multi-langues)** :
1. Interface en français → Capture
2. Changer en anglais → Capture
3. Changer en arabe → Capture
4. Assembler les 3 captures côte à côte dans un éditeur d'image

**Sauvegarder** : `docs/images/i18n-selector.png`

---

### Capture 5 : Recherche et Filtres

**Fichier** : `docs/images/search-filters.png`  
**Dimensions** : 1200×800 px

**Préparation** :
1. Scanner un dossier avec différents types de fichiers
2. Dans la barre de recherche, taper : `name:photo` ou `ext:pdf`
3. Observer les résultats filtrés + badge `X résultats`

**Capture** :
1. S'assurer que :
   - Barre de recherche visible avec syntaxe
   - Dropdown de filtres visible (optionnel)
   - Badge de résultats affiché
   - Liste de fichiers filtrée visible
2. `Win + Shift + S`
3. Capturer la zone de recherche + résultats
4. Sauvegarder : `docs/images/search-filters.png`

**Variante** : Montrer plusieurs types de recherche (name:, ext:, size:>100M).

---

### Capture 6 : Dashboard et Graphiques

**Fichier** : `docs/images/dashboard.png`  
**Dimensions** : 1200×900 px

**Préparation** :
1. Scanner un dossier volumineux
2. S'assurer que les graphiques sont visibles :
   - Graphique en anneau (espace disque utilisé/libre)
   - Top 10 des dossiers volumineux (barres horizontales)
   - Cartes de statistiques (fichiers, dossiers, volume)

**Capture** :
1. Scroller jusqu'à la section dashboard
2. `Win + Shift + S`
3. Capturer toute la zone dashboard (graphiques + stats)
4. Sauvegarder : `docs/images/dashboard.png`

**Points à vérifier** :
- Graphiques bien rendus (couleurs visibles)
- Données réalistes (pas de valeurs à 0)
- Labels lisibles

---

### Capture 7 : Treemap

**Fichier** : `docs/images/treemap.png`  
**Dimensions** : 1200×800 px

**Préparation** :
1. Scanner un dossier avec hiérarchie
2. Afficher la visualisation treemap
3. S'assurer que les blocs sont colorés et de tailles variées

**Capture** :
1. `Win + Shift + S`
2. Capturer uniquement le treemap (bien centré)
3. Sauvegarder : `docs/images/treemap.png`

**Bonus** : Survoler un bloc pour afficher le tooltip (si timing ok).

---

### Capture 8 : Détection de Doublons

**Fichier** : `docs/images/duplicates.png`  
**Dimensions** : 1200×700 px

**Préparation** :
1. Créer quelques fichiers dupliqués pour le test :
   ```powershell
   # Copier des fichiers
   Copy-Item "C:\DemoScan\Documents\fichier1.txt" "C:\DemoScan\fichier1_copie.txt"
   Copy-Item "C:\DemoScan\Documents\fichier2.txt" "C:\DemoScan\fichier2_copie.txt"
   ```
2. Scanner le dossier
3. Lancer l'analyse de doublons

**Capture** :
1. Attendre les résultats
2. `Win + Shift + S`
3. Capturer l'interface de détection :
   - Liste des doublons
   - Statistiques (espace gagnable)
   - Actions possibles
4. Sauvegarder : `docs/images/duplicates.png`

---

### Capture 9 : Mode Responsive (Mobile)

**Fichier** : `docs/images/mobile-responsive.png`  
**Dimensions** : Variable (montage)

**Préparation** :
1. Ouvrir les DevTools du navigateur : `F12`
2. Activer le mode responsive : `Ctrl + Shift + M`
3. Choisir différentes résolutions :
   - Desktop : 1920×1080
   - Tablette : 768×1024
   - Mobile : 375×667

**Capture** :
1. Vue Desktop → Capture complète
2. Vue Tablette → Capture complète
3. Vue Mobile → Capture complète
4. Ouvrir un éditeur d'image (Paint.NET, Photopea)
5. Créer un montage côte à côte des 3 vues
6. Sauvegarder : `docs/images/mobile-responsive.png`

**Alternative** : Utiliser responsivescreenshot.com ou similar.

---

### Capture 10 : Diagramme d'Architecture

**Fichier** : `docs/images/architecture-diagram.png`  
**Dimensions** : 1400×1000 px  
**Outil** : Draw.io, Excalidraw, Lucidchart, ou PowerPoint

**Contenu** :
```
┌─────────────────────────────────────────────┐
│          FRONTEND (HTML/CSS/JS)             │
│  ┌─────────┐  ┌─────────┐  ┌──────────┐   │
│  │  i18n   │  │Dashboard│  │  Treemap │   │
│  └─────────┘  └─────────┘  └──────────┘   │
└─────────────────────────────────────────────┘
                    ↕ API REST
┌─────────────────────────────────────────────┐
│          BACKEND (Python/Flask)             │
│  ┌─────────┐  ┌─────────┐  ┌──────────┐   │
│  │  Scan   │  │ Refresh │  │  Stats   │   │
│  └─────────┘  └─────────┘  └──────────┘   │
└─────────────────────────────────────────────┘
                    ↕ SQL
┌─────────────────────────────────────────────┐
│       BASE DE DONNÉES (SQLite)              │
│  scans • entries • baseline • pending       │
└─────────────────────────────────────────────┘
```

**Étapes** :
1. Ouvrir Draw.io (gratuit, web) : https://app.diagrams.net/
2. Créer un diagramme de blocs avec :
   - 3 couches (Frontend, Backend, Database)
   - Composants dans chaque couche
   - Flèches montrant les flux
3. Utiliser des couleurs cohérentes (bleu, vert, orange)
4. Exporter en PNG haute qualité
5. Sauvegarder : `docs/images/architecture-diagram.png`

---

## ✂️ Post-traitement

### 1. Redimensionner si nécessaire

```powershell
# Avec ImageMagick (si installé)
magick convert interface-main.png -resize 1920x1080 interface-main.png
```

Ou utiliser un éditeur graphique.

### 2. Optimiser la taille

**En ligne** :
- TinyPNG : https://tinypng.com/
- Squoosh : https://squoosh.app/

**Objectif** : < 500 Ko par image (idéal < 300 Ko).

### 3. Nettoyer les métadonnées

```powershell
# Avec ExifTool (optionnel)
exiftool -all= *.png
```

---

## 🔄 Mettre à jour le README

Une fois toutes les captures réalisées :

### 1. Remplacer les placeholders ASCII

Dans `README.md`, remplacer les blocs ASCII par :

```markdown
![Interface Principale](docs/images/interface-main.png)
*Vue d'ensemble de l'interface avec dashboard et treemap*

![Refresh Incrémental](docs/images/refresh-tracking.png)
*Badges de refresh en temps réel*

![Sélecteur de Langue](docs/images/i18n-selector.png)
*Support multilingue complet*
```

### 2. Ajouter la bannière en haut

```markdown
![Clair / Disk2Fly](docs/images/cover.png)
```

### 3. Vérifier l'affichage sur GitHub

Pousser les images et vérifier le rendu :

```powershell
git add docs/images/*.png
git commit -m "docs: Add professional screenshots"
git push
```

---

## ✅ Checklist Finale

Avant de considérer la documentation complète :

- [ ] Bannière créée (`cover.png`)
- [ ] Interface principale capturée
- [ ] Refresh incrémental capturé (badges ou modal)
- [ ] Sélecteur i18n capturé
- [ ] Recherche et filtres capturés
- [ ] Dashboard capturé
- [ ] Treemap capturé
- [ ] Détection de doublons capturée
- [ ] Mode responsive capturé (3 vues)
- [ ] Diagramme d'architecture créé
- [ ] Toutes les images optimisées (< 500 Ko)
- [ ] README.md mis à jour avec vraies images
- [ ] Affichage vérifié sur GitHub

---

## 🎨 Conseils pour des Captures Professionnelles

### Éclairage et Couleurs
- Capturer sur fond clair ou sombre uniforme
- Éviter les ombres ou reflets
- S'assurer que les couleurs sont fidèles

### Cadrage
- Centrer l'élément principal
- Laisser un peu d'espace autour
- Éviter de couper les éléments importants

### Résolution
- Minimum 1080p pour les captures plein écran
- Préférer PNG pour le texte (meilleure netteté)
- JPG ok pour photos ou grandes images

### Anonymisation
- Remplacer les chemins personnels (C:\Users\PCS\...) par des chemins génériques
- Flouter les informations sensibles si nécessaire
- Utiliser des données de test cohérentes

### Cohérence
- Même thème/couleurs sur toutes les captures
- Même langue (français de préférence, ou anglais)
- Même style de navigation

---

## 🆘 Problèmes Courants

### L'interface est trop chargée / brouillon
**Solution** : Utiliser un dossier de test avec données propres et organisées.

### Les badges de refresh ne s'affichent pas
**Solution** : Modifier/ajouter/supprimer plusieurs fichiers avant le refresh.

### Le treemap est vide ou bizarre
**Solution** : Scanner un dossier avec hiérarchie et fichiers de tailles variées.

### Les graphiques ne s'affichent pas
**Solution** : Vérifier que `dashboard.js` est bien chargé et que les conteneurs HTML existent.

### Capture floue ou pixelisée
**Solution** : S'assurer du zoom navigateur à 100% et capturer en haute résolution.

---

## 📚 Ressources

**Outils gratuits** :
- **Capture** : Outil Windows (Win+Shift+S), ShareX, Greenshot
- **Édition** : Paint.NET, GIMP, Photopea (web)
- **Design** : Canva, Figma (gratuit)
- **Diagrammes** : Draw.io, Excalidraw
- **Optimisation** : TinyPNG, Squoosh

**Inspirations** :
- Regarder les README de projets populaires sur GitHub
- S3 Browser, WinDirStat, TreeSize (outils similaires)

---

**Temps estimé** : 1-2 heures pour toutes les captures + post-traitement.

Bon courage ! 🚀
