# ✅ Checklist des Captures d'Écran

> Guide rapide pour ne rien oublier lors des captures

---

## 📋 Préparation

- [ ] Script de préparation exécuté : `.\prepare-screenshots.ps1`
- [ ] Application lancée : `python app.py`
- [ ] Navigateur en mode incognito ouvert : http://127.0.0.1:8765
- [ ] Dossier de test scanné : `C:\DemoScan_Disk2Fly`
- [ ] Zoom navigateur à 100%
- [ ] Outil de capture prêt : `Win + Shift + S`

---

## 📸 Captures à Réaliser (10)

### 1. ⭐ Bannière / Cover
- [ ] **Fichier** : `cover.png`
- [ ] **Outil** : Canva, Figma, ou PowerPoint
- [ ] **Dimensions** : 1200×400 px
- [ ] **Contenu** :
  - Logo ou icône disque
  - Titre "Clair / Disk2Fly"
  - Sous-titre "Analyseur d'espace disque intelligent"
  - 3 fonctionnalités clés en icônes
- [ ] **Dégradé moderne** (bleu/violet ou rose/rouge)
- [ ] **Sauvegardé** dans `docs/images/cover.png`
- [ ] **Optimisé** (< 300 Ko)

---

### 2. Interface Principale
- [ ] **Fichier** : `interface-main.png`
- [ ] **Dimensions** : Plein écran (1920×1080)
- [ ] **Éléments visibles** :
  - Dashboard avec statistiques
  - Treemap coloré
  - Liste de fichiers/dossiers
  - Navigation claire
- [ ] **Pas de barre d'adresse** du navigateur
- [ ] **Pas de chemins personnels** sensibles
- [ ] **Sauvegardé** dans `docs/images/interface-main.png`
- [ ] **Optimisé** (< 500 Ko)

---

### 3. ⭐ Refresh Incrémental
- [ ] **Fichier** : `refresh-tracking.png`
- [ ] **Dimensions** : 1200×800 px
- [ ] **Préparation** :
  - Script exécuté : `.\modify-test-files.ps1`
  - Refresh lancé : "↻ Mise à jour rapide"
- [ ] **Éléments visibles** :
  - Badges : `[↻ Modifiés X]` `[＋ Ajoutés Y]` `[✖ Supprimés Z]`
  - **OU** modal récapitulatif complet
- [ ] **Chiffres > 0** pour montrer l'activité
- [ ] **Sauvegardé** dans `docs/images/refresh-tracking.png`
- [ ] **Optimisé** (< 400 Ko)

---

### 4. Sélecteur de Langue (i18n)
- [ ] **Fichier** : `i18n-selector.png`
- [ ] **Dimensions** : 800×600 px
- [ ] **Option A** : Sélecteur ouvert (dropdown visible)
- [ ] **Option B** : Montage 3 langues côte à côte
- [ ] **Langues visibles** : 🇫🇷 🇬🇧 🇸🇦
- [ ] **Sauvegardé** dans `docs/images/i18n-selector.png`
- [ ] **Optimisé** (< 300 Ko)

---

### 5. Recherche et Filtres
- [ ] **Fichier** : `search-filters.png`
- [ ] **Dimensions** : 1200×800 px
- [ ] **Éléments visibles** :
  - Barre de recherche avec syntaxe (`name:`, `ext:`, `size:>100M`)
  - Dropdown de filtres (optionnel)
  - Badge de résultats : `X résultats`
  - Liste filtrée visible
- [ ] **Sauvegardé** dans `docs/images/search-filters.png`
- [ ] **Optimisé** (< 400 Ko)

---

### 6. Dashboard et Graphiques
- [ ] **Fichier** : `dashboard.png`
- [ ] **Dimensions** : 1200×900 px
- [ ] **Éléments visibles** :
  - Graphique en anneau (espace disque)
  - Top 10 dossiers volumineux (barres)
  - Cartes de statistiques
- [ ] **Graphiques bien rendus** (couleurs visibles)
- [ ] **Données réalistes** (pas de 0)
- [ ] **Sauvegardé** dans `docs/images/dashboard.png`
- [ ] **Optimisé** (< 500 Ko)

---

### 7. Treemap
- [ ] **Fichier** : `treemap.png`
- [ ] **Dimensions** : 1200×800 px
- [ ] **Éléments visibles** :
  - Blocs colorés de tailles variées
  - Hiérarchie visible
  - Labels lisibles
- [ ] **Bien centré** (uniquement le treemap)
- [ ] **Sauvegardé** dans `docs/images/treemap.png`
- [ ] **Optimisé** (< 400 Ko)

---

### 8. Détection de Doublons
- [ ] **Fichier** : `duplicates.png`
- [ ] **Dimensions** : 1200×700 px
- [ ] **Préparation** :
  - Doublons créés par le script
  - Analyse de doublons lancée
- [ ] **Éléments visibles** :
  - Liste des doublons
  - Statistiques (espace gagnable)
  - Actions possibles
- [ ] **Sauvegardé** dans `docs/images/duplicates.png`
- [ ] **Optimisé** (< 400 Ko)

---

### 9. Mode Responsive (Mobile)
- [ ] **Fichier** : `mobile-responsive.png`
- [ ] **Dimensions** : Variable (montage)
- [ ] **Préparation** :
  - DevTools ouverts : `F12`
  - Mode responsive : `Ctrl + Shift + M`
- [ ] **Captures réalisées** :
  - Desktop : 1920×1080
  - Tablette : 768×1024
  - Mobile : 375×667
- [ ] **Montage** : 3 vues côte à côte
- [ ] **Sauvegardé** dans `docs/images/mobile-responsive.png`
- [ ] **Optimisé** (< 500 Ko)

---

### 10. Diagramme d'Architecture
- [ ] **Fichier** : `architecture-diagram.png`
- [ ] **Dimensions** : 1400×1000 px
- [ ] **Outil** : Draw.io, Excalidraw, ou PowerPoint
- [ ] **Éléments** :
  - 3 couches (Frontend / Backend / Database)
  - Composants dans chaque couche
  - Flèches de flux
- [ ] **Couleurs cohérentes**
- [ ] **Sauvegardé** dans `docs/images/architecture-diagram.png`
- [ ] **Optimisé** (< 400 Ko)

---

## 🔧 Post-traitement

Pour chaque image :

- [ ] **Redimensionnée** si nécessaire (respecter dimensions recommandées)
- [ ] **Optimisée** avec TinyPNG ou Squoosh
- [ ] **Taille** : < 500 Ko (idéal < 300 Ko)
- [ ] **Format** : PNG pour texte, JPG pour photos
- [ ] **Nommage** : minuscules avec tirets
- [ ] **Emplacement** : `docs/images/`

---

## 📝 Mise à Jour README

Une fois toutes les captures réalisées :

- [ ] Remplacer bannière en haut du README :
  ```markdown
  ![Clair / Disk2Fly](docs/images/cover.png)
  ```

- [ ] Remplacer blocs ASCII par vraies images :
  ```markdown
  ![Interface Principale](docs/images/interface-main.png)
  *Vue d'ensemble de l'interface avec dashboard et treemap*
  ```

- [ ] Vérifier tous les liens internes

- [ ] Pousser sur GitHub et vérifier le rendu :
  ```powershell
  git add docs/images/*.png
  git add README.md
  git commit -m "docs: Add professional screenshots"
  git push
  ```

- [ ] Visualiser sur GitHub et ajuster si nécessaire

---

## ✅ Validation Finale

Avant de considérer terminé :

- [ ] **Toutes les 10 captures** réalisées et optimisées
- [ ] **README.md** mis à jour avec vraies images
- [ ] **Liens** vérifiés (aucun lien cassé)
- [ ] **Affichage GitHub** validé (images visibles)
- [ ] **Tailles** respectées (< 5 Mo total pour toutes les images)
- [ ] **DOCUMENTATION_STATUS.md** mis à jour (cocher toutes les cases)

---

## 🎓 Rappels Importants

### Avant chaque capture
- ✅ Zoom navigateur à 100%
- ✅ Mode incognito (pas de plugins)
- ✅ Données de test intéressantes
- ✅ Interface dans l'état voulu

### Pendant la capture
- ✅ Cadrer correctement (centrer l'élément principal)
- ✅ Éviter les informations sensibles
- ✅ Vérifier la netteté

### Après la capture
- ✅ Recadrer proprement
- ✅ Optimiser la taille
- ✅ Vérifier le rendu

---

## ⏱️ Temps Estimé

| Tâche | Temps |
|-------|-------|
| Préparation environnement | 10 min |
| Captures standard (1-9) | 45 min |
| Diagramme d'architecture | 20 min |
| Post-traitement | 15 min |
| Mise à jour README | 10 min |
| **TOTAL** | **1h40** |

---

## 🆘 En Cas de Problème

**L'interface est vide** → Vérifier que le scan est terminé

**Les badges ne s'affichent pas** → Exécuter `.\modify-test-files.ps1` puis refresh

**Le treemap est bizarre** → Scanner un dossier avec plus de hiérarchie

**Les graphiques manquent** → Vérifier que `dashboard.js` est chargé

**Capture floue** → Vérifier zoom 100% et capturer en haute résolution

---

## 📚 Outils Rapides

**Capture** : Win + Shift + S  
**Optimisation** : https://tinypng.com/  
**Design** : https://www.canva.com/  
**Diagrammes** : https://app.diagrams.net/  

---

**Bon courage ! 🎬**
