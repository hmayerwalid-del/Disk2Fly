# 📸 Images et Captures d'Écran

Ce dossier contient toutes les images utilisées dans la documentation du projet.

## Images requises pour le README principal

### 1. Cover / Bannière
**Fichier** : `cover.png` ou `banner.png`  
**Dimensions recommandées** : 1200×400 px  
**Format** : PNG ou JPG  
**Contenu suggéré** :
- Logo Clair / Disk2Fly
- Titre stylisé
- Tagline : "Analyseur d'espace disque intelligent"
- Design moderne avec dégradé ou motif

### 2. Interface principale
**Fichier** : `interface-main.png`  
**Dimensions** : 1920×1080 px (plein écran)  
**Contenu** :
- Vue d'ensemble de l'application
- Dashboard avec statistiques
- Treemap visible
- Interface propre et organisée

### 3. Refresh incrémental
**Fichier** : `refresh-tracking.png`  
**Dimensions** : 1200×800 px  
**Contenu** :
- Badges de refresh visibles : `[↻ Modifiés X] [＋ Ajoutés Y] [✖ Supprimés Z]`
- Ou modal récapitulatif ouvert
- Mise en évidence de la fonctionnalité

### 4. Sélecteur de langue
**Fichier** : `i18n-selector.png`  
**Dimensions** : 800×600 px  
**Contenu** :
- Sélecteur de langue visible (🇫🇷 🇬🇧 🇸🇦)
- Interface dans différentes langues (montage)
- Ou mode RTL arabe

### 5. Recherche et filtres
**Fichier** : `search-filters.png`  
**Dimensions** : 1200×800 px  
**Contenu** :
- Barre de recherche active avec syntaxe
- Dropdown de filtres par type
- Badge de résultats
- Liste filtrée visible

### 6. Dashboard et graphiques
**Fichier** : `dashboard.png`  
**Dimensions** : 1200×900 px  
**Contenu** :
- Graphique en anneau de l'espace disque
- Top 10 des dossiers volumineux
- Cartes de statistiques
- Vue complète du dashboard

### 7. Treemap
**Fichier** : `treemap.png`  
**Dimensions** : 1200×800 px  
**Contenu** :
- Treemap coloré et interactif
- Hiérarchie de dossiers visible
- Tooltips ou labels

### 8. Détection de doublons
**Fichier** : `duplicates.png`  
**Dimensions** : 1200×700 px  
**Contenu** :
- Interface de détection de doublons
- Liste des fichiers dupliqués
- Statistiques d'espace gagnable

### 9. Mobile responsive
**Fichier** : `mobile-responsive.png`  
**Dimensions** : Variable (montage de plusieurs vues)  
**Contenu** :
- Vue desktop + tablette + mobile côte à côte
- Montage montrant l'adaptation responsive

### 10. Architecture (diagramme)
**Fichier** : `architecture-diagram.png`  
**Dimensions** : 1400×1000 px  
**Format** : PNG avec fond transparent de préférence  
**Contenu** :
- Schéma de l'architecture 3-tiers
- Backend (Python/Flask)
- Frontend (HTML/JS)
- Base de données (SQLite)
- Flux de données

---

## Comment capturer les images

### Outils recommandés
- **Windows** : Outil Capture d'écran (Win + Shift + S)
- **Éditeur** : Paint.NET, GIMP, ou Photoshop
- **Compression** : TinyPNG, Squoosh

### Bonnes pratiques
1. **Résolution** : Capturer en haute résolution (1080p minimum)
2. **Nettoyage** : Supprimer les informations sensibles (chemins personnels)
3. **Cadrage** : Centrer la fonctionnalité importante
4. **Format** :
   - PNG pour les captures avec texte (meilleure netteté)
   - JPG pour les grandes images (meilleure compression)
5. **Compression** : Optimiser les images avant commit (< 500 Ko par image)
6. **Nommage** : Utiliser des noms descriptifs en minuscules avec tirets

### Checklist avant capture
- [ ] Application lancée : `python app.py`
- [ ] Navigateur en mode incognito (pas de plugins)
- [ ] Zoom navigateur à 100%
- [ ] Données de test intéressantes chargées
- [ ] Interface dans l'état voulu (menu ouvert, modal visible, etc.)
- [ ] Curseur hors de la zone de capture si possible

---

## Captures alternatives (ASCII art)

Si vous n'avez pas encore fait les captures, le README utilise actuellement des représentations ASCII pour illustrer l'interface. Remplacez-les par de vraies images dès que possible pour un rendu professionnel.

---

## Images actuellement utilisées

| Fichier | Utilisé dans | Statut |
|---------|--------------|--------|
| `cover.png` | README.md (bannière) | ⏳ À créer |
| `interface-main.png` | README.md (aperçu) | ⏳ À créer |
| `refresh-tracking.png` | README.md (fonctionnalité) | ⏳ À créer |
| `i18n-selector.png` | README.md (i18n) | ⏳ À créer |
| `search-filters.png` | README.md (recherche) | ⏳ À créer |
| `dashboard.png` | README.md (dashboard) | ⏳ À créer |
| `treemap.png` | README.md (visualisation) | ⏳ À créer |
| `duplicates.png` | README.md (doublons) | ⏳ À créer |
| `mobile-responsive.png` | README.md (responsive) | ⏳ À créer |
| `architecture-diagram.png` | docs/design/ARCHITECTURE.md | ⏳ À créer |

---

## Contribution

Lorsque vous ajoutez une image :

1. **Placer le fichier** dans ce dossier (`docs/images/`)
2. **Mettre à jour** le tableau ci-dessus
3. **Référencer** dans la documentation concernée
4. **Vérifier** que l'image s'affiche correctement sur GitHub

---

**Note** : Les captures d'écran doivent être mises à jour à chaque changement majeur d'interface.
