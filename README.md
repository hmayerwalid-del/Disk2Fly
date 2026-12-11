# 🗂️ Clair / Disk2Fly

<div align="center">

![Clair Banner](https://via.placeholder.com/1200x300/183b31/d8f2df?text=CLAIR+%E2%80%A2+Analyseur+de+Disque+Local)

**Analyseur de disque local puissant et intuitif**  
Explorez, nettoyez et optimisez votre espace disque en toute simplicité

[![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-100%25-success.svg)](tests/)
[![Version](https://img.shields.io/badge/Version-2.0-orange.svg)](CHANGELOG.md)

[🚀 Installation](#-installation) • [📖 Documentation](#-documentation) • [✨ Fonctionnalités](#-fonctionnalités) • [🎯 Démarrage Rapide](#-démarrage-rapide)

</div>

---

## 📋 Table des matières

- [Présentation](#-présentation)
- [Fonctionnalités](#-fonctionnalités)
- [Captures d'écran](#-captures-décran)
- [Installation](#-installation)
- [Utilisation](#-utilisation)
- [Architecture](#-architecture)
- [Développement](#-développement)
- [Versions](#-versions)
- [Compatibilité](#-compatibilité)
- [Licence](#-licence)

---

## 🎯 Présentation

### Courte

**Clair** (anciennement Disk2Fly) est un analyseur de disque local qui vous permet d'explorer votre espace de stockage de manière intuitive, de détecter les fichiers volumineux, les doublons, et d'optimiser votre disque en quelques clics.

### Détaillée

Clair est une application web locale qui indexe votre disque dans une base de données SQLite compacte. Contrairement aux outils traditionnels, Clair :

- 🔒 **Fonctionne 100% en local** - Vos données ne quittent jamais votre machine
- ⚡ **Ultra-rapide** - Index SQLite optimisé pour des millions de fichiers
- 🔄 **Mise à jour intelligente** - Refresh incrémental qui détecte automatiquement les changements
- 🎨 **Interface moderne** - Design épuré avec visualisations interactives (Treemap, graphiques)
- 🔍 **Recherche puissante** - Langage de requête avancé (taille, date, extension, etc.)
- 🗑️ **Nettoyage sécurisé** - Envoi à la corbeille avec validation côté serveur
- 📊 **Statistiques détaillées** - Par extension, propriétaire, période, taille
- 🌍 **Multilingue** - Interface traduite (FR, EN, AR, etc.)

---

## ✨ Fonctionnalités

### 🔍 Exploration et Analyse

| Fonctionnalité | Description |
|----------------|-------------|
| **🗂️ Explorateur de fichiers** | Navigation hiérarchique avec arborescence interactive |
| **📊 Dashboard statistiques** | Visualisations par extension, taille, période, propriétaire |
| **🗺️ Treemap interactif** | Vue graphique de l'occupation disque avec colorisation par évolution |
| **🔎 Recherche avancée** | Langage de requête : `ext:pdf size:>10mo date:2024 owner:user` |
| **⭐ Favoris** | Marquez et retrouvez rapidement vos dossiers importants |

### 🔄 Mise à jour intelligente

| Fonctionnalité | Description |
|----------------|-------------|
| **↻ Refresh incrémental** | Détecte automatiquement fichiers modifiés/supprimés/ajoutés |
| **📈 Stats temps réel** | Badges live : `[↻ Modifiés 45] [＋ Ajoutés 8] [✖ Supprimés 12]` |
| **📋 Récapitulatif** | Modal de fin avec résumé complet des changements |
| **🔄 Évolution** | Comparaison avec le scan précédent (colonne "Évolution") |
| **🎯 Changements** | Onglet dédié listant tous les fichiers modifiés |

### 🗑️ Nettoyage et Optimisation

| Fonctionnalité | Description |
|----------------|-------------|
| **🔍 Détection doublons** | Par nom, taille, ou contenu (hash) |
| **🧹 Suggestions nettoyage** | Fichiers temporaires, logs, caches identifiés |
| **📏 Filtrage par taille** | Trouvez les plus gros fichiers et dossiers |
| **🗓️ Filtrage par date** | Fichiers non modifiés depuis X mois |
| **🗑️ Suppression sécurisée** | Envoi à la corbeille avec validation serveur |

### 🛡️ Sécurité et Performance

| Fonctionnalité | Description |
|----------------|-------------|
| **🔐 Sécurité renforcée** | Jeton unique par session, validation HMAC, anti-CSRF |
| **⚡ Performance** | Scan multi-threadé, index SQLite optimisé |
| **💾 Base compacte** | Pas de JSON, pas de chemins complets stockés |
| **🔄 Reprise possible** | Scan interrompu ? Reprenez là où vous étiez |
| **🌐 100% local** | Aucune donnée transmise, serveur localhost uniquement |

---

## 📸 Captures d'écran

### Interface principale
```
┌─────────────────────────────────────────────────────────────┐
│  🗂️ CLAIR / DISQUE              ● TRAITEMENT LOCAL         │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Votre disque, en clair.                                    │
│  Analyse enregistrée automatiquement                        │
│                                                              │
│  [C:\Users]  [Nouveau scan →]  [↻ Mise à jour]            │
│                                                              │
│  ━━━━━━━━━━━━━━━━━━━━━━ 85%                                │
│  Fichiers: 1,245 • Dossiers: 87 • Volume: 5.2 Go           │
│  [↻ Modifiés 23] [＋ Ajoutés 5] [✖ Supprimés 8]            │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│  📊 Statistiques                                            │
│  Fichiers: 1,245 | Dossiers: 87 | Espace: 5.2 Go          │
├─────────────────────────────────────────────────────────────┤
│  [Explorateur] [Dashboard] [Doublons] [Nettoyage] [...]   │
│                                                              │
│  📁 C:\Users\                                               │
│  ├─ 📁 Documents          2.1 Go  [+15%]                   │
│  ├─ 📁 Pictures           1.8 Go  [=]                      │
│  ├─ 📁 Downloads          892 Mo  [-5%]                    │
│  └─ 📁 Videos             456 Mo  [NEW]                    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Dashboard statistiques
```
┌─────────────────────────────────────────────────────────────┐
│  📊 Top 10 extensions                                       │
│  pdf    ████████████████████ 1,234 fichiers • 2.1 Go      │
│  jpg    ███████████████ 892 fichiers • 1.8 Go             │
│  docx   ██████████ 456 fichiers • 892 Mo                  │
│  mp4    █████ 23 fichiers • 456 Mo                        │
├─────────────────────────────────────────────────────────────┤
│  📈 Fichiers par période                                    │
│  2024-01  ████████████████████                             │
│  2023-12  ███████████████                                  │
│  2023-11  ██████████                                       │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 Installation

### Pré-requis

- **Python 3.7+** (testé avec 3.7, 3.8, 3.9, 3.10, 3.11, 3.13)
- **Navigateur moderne** (Chrome, Firefox, Edge, Safari)
- **Système d'exploitation** : Windows, Linux, macOS

### Installation rapide

```bash
# 1. Cloner le dépôt
git clone https://github.com/votre-nom/disk2fly.git
cd disk2fly

# 2. (Optionnel) Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 3. Installer les dépendances (aucune dépendance externe requise !)
# Clair utilise uniquement la bibliothèque standard Python

# 4. Lancer l'application
python app.py

# 5. Ouvrir dans le navigateur
# http://127.0.0.1:8765
```

### Configuration avancée

```bash
# Variables d'environnement disponibles
export CLAIR_PORT=8765           # Port du serveur (défaut: 8765)
export CLAIR_DB=clair.sqlite3    # Chemin de la base de données
export CLAIR_PERMANENT=1         # Suppression définitive (pas de corbeille)
```

---

## 📖 Utilisation

### 1. Premier scan

1. Lancez l'application : `python app.py`
2. Ouvrez http://127.0.0.1:8765 dans votre navigateur
3. Entrez le chemin du dossier à analyser (ex: `C:\Users`)
4. Cliquez sur **"Nouveau scan →"**
5. Attendez la fin de l'indexation

### 2. Exploration

- **Explorateur** : Naviguez dans l'arborescence
- **Dashboard** : Consultez les statistiques
- **Recherche** : Utilisez le langage de requête
  ```
  ext:pdf size:>10mo             # PDF > 10 Mo
  date:2024 owner:système        # Fichiers système de 2024
  nom:backup modifié:<2023       # Backups non modifiés depuis 2023
  ```

### 3. Mise à jour rapide

1. Cliquez sur **"↻ Mise à jour rapide"**
2. Observez les badges temps réel : `[↻ Modifiés X] [✖ Supprimés Y] [＋ Ajoutés Z]`
3. À la fin, consultez le récapitulatif

### 4. Nettoyage

1. Allez dans l'onglet **"Doublons"** ou **"Nettoyage"**
2. Sélectionnez les fichiers à supprimer
3. Cliquez sur **"Mettre à la corbeille"**
4. Validation côté serveur avant suppression

---

## 🏗️ Architecture

### Structure du projet

```
Disk2Fly/
├── app.py                      # Serveur HTTP + logique métier
├── index.html                  # Interface utilisateur (SPA)
├── clair.sqlite3              # Base de données locale
│
├── media/                      # Assets et modules JS
│   ├── refresh-stats-ui.js    # Stats de refresh
│   └── demo-refresh-stats.html # Démo interactive
│
├── tests/                      # Tests automatisés
│   ├── test_clair.py          # Tests principaux
│   └── test_refresh_tracking.py # Tests refresh
│
└── docs/                       # Documentation
    ├── completed/              # Actions terminées
    ├── todo/                   # Actions à faire
    ├── design/                 # Design et architecture
    └── archive/                # Anciens fichiers
```

### Schéma technique

```
┌─────────────────────────────────────────────────────────┐
│                      Navigateur                          │
│  ┌────────────────────────────────────────────────────┐ │
│  │             index.html (SPA)                       │ │
│  │  • Vue exploratrice                                │ │
│  │  • Dashboard statistiques                          │ │
│  │  • Treemap interactif                              │ │
│  │  • Recherche avancée                               │ │
│  └────────────────────────────────────────────────────┘ │
└───────────────────────┬─────────────────────────────────┘
                        │ HTTP/JSON
                        ↓
┌─────────────────────────────────────────────────────────┐
│              Serveur Python (app.py)                     │
│  ┌────────────────────────────────────────────────────┐ │
│  │  API REST                                          │ │
│  │  • /api/scan          (Lancer un scan)            │ │
│  │  • /api/refresh       (Mise à jour rapide)        │ │
│  │  • /api/job/{id}      (État + refresh_stats)      │ │
│  │  • /api/children      (Contenu dossier)           │ │
│  │  • /api/search        (Recherche)                 │ │
│  │  • /api/delete        (Suppression)               │ │
│  └────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Moteur de scan multi-threadé                     │ │
│  │  • Scan récursif parallèle (8 threads)           │ │
│  │  • Détection incrémentale (refresh)               │ │
│  │  • Tracking: modifiés/supprimés/ajoutés          │ │
│  └────────────────────────────────────────────────────┘ │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ↓
┌─────────────────────────────────────────────────────────┐
│          Base de données SQLite (clair.sqlite3)          │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Tables principales :                              │ │
│  │  • scans     (Métadonnées des analyses)           │ │
│  │  • entries   (Fichiers et dossiers indexés)       │ │
│  │  • baseline  (Tailles précédentes pour évolution) │ │
│  │  • pending   (Dossiers en attente de scan)        │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

### Technologies utilisées

| Composant | Technologie | Raison |
|-----------|-------------|--------|
| **Backend** | Python 3.7+ | Bibliothèque standard uniquement, pas de dépendances |
| **Base de données** | SQLite | Léger, rapide, fichier unique |
| **Frontend** | HTML/CSS/JS vanilla | Pas de framework, chargement instantané |
| **Serveur** | ThreadingHTTPServer | Multi-threadé, intégré à Python |
| **Sécurité** | HMAC + CSRF tokens | Protection renforcée |

---

## 🛠️ Développement

### Lancer les tests

```bash
# Tous les tests
python -m pytest tests/ -v

# Tests refresh uniquement
python -m pytest tests/test_refresh_tracking.py -v

# Tests avec couverture
python -m pytest tests/ --cov=app --cov-report=html
```

### Validation rapide

```bash
# Script PowerShell
.\TEST_RAPIDE.ps1

# Résultat attendu:
# ✓ Tous les fichiers présents
# ✓ app.py se charge correctement
# ✓ Script refresh-stats-ui.js inclus
# ✓ 4 tests passent
```

### Contribuer

1. Fork le projet
2. Créez une branche (`git checkout -b feature/ma-fonctionnalite`)
3. Committez vos changements (`git commit -m 'Ajout de ma fonctionnalité'`)
4. Pushez (`git push origin feature/ma-fonctionnalite`)
5. Ouvrez une Pull Request

---

## 📦 Versions

### Version Web (actuelle)

- ✅ **Serveur local** Python + HTTP
- ✅ **Interface navigateur** SPA moderne
- ✅ **Multi-plateforme** Windows, Linux, macOS
- ✅ **Pas d'installation** Juste Python

### Version Standalone (en développement)

- 🚧 **Exécutable unique** `.exe` pour Windows
- 🚧 **Interface native** Electron ou PyQt
- 🚧 **Installation** Double-clic pour lancer
- 🚧 **Auto-mise à jour** Via GitHub releases

### Roadmap

| Version | Statut | Fonctionnalités |
|---------|--------|-----------------|
| **2.0** | ✅ Actuelle | Refresh incrémental, stats temps réel, multilingue |
| **2.1** | 🚧 En cours | Mode sombre, thèmes personnalisables |
| **2.2** | 📅 Planifié | Export rapports (PDF, CSV, JSON) |
| **3.0** | 💡 Idée | Version Electron standalone |

---

## 🌍 Compatibilité

### Systèmes d'exploitation

| OS | Version | Statut | Notes |
|----|---------|--------|-------|
| **Windows** | 10, 11 | ✅ Testé | Fonctionne parfaitement |
| **Windows** | 7, 8.1 | ⚠️ Compatible | Python 3.7+ requis |
| **Linux** | Ubuntu 20.04+ | ✅ Testé | Toutes distributions |
| **macOS** | 10.15+ | ✅ Testé | Intel et Apple Silicon |

### Navigateurs

| Navigateur | Version | Statut |
|------------|---------|--------|
| **Chrome** | 90+ | ✅ Recommandé |
| **Firefox** | 88+ | ✅ Recommandé |
| **Edge** | 90+ | ✅ Recommandé |
| **Safari** | 14+ | ✅ Compatible |
| **Opera** | 76+ | ✅ Compatible |

### Python

| Version | Statut | Notes |
|---------|--------|-------|
| **3.13** | ✅ Testé | Version utilisée pour les tests |
| **3.11** | ✅ Testé | Recommandé pour les performances |
| **3.10** | ✅ Compatible | Stable |
| **3.9** | ✅ Compatible | Stable |
| **3.8** | ✅ Compatible | Stable |
| **3.7** | ✅ Compatible | Version minimale |
| **3.6** | ❌ Non supporté | Fin de vie |

---

## 📊 Spécifications

### Performance

| Métrique | Valeur | Conditions |
|----------|--------|------------|
| **Vitesse scan** | ~1,000 fichiers/s | Disque SSD, 8 threads |
| **Mémoire (scan)** | ~200 Mo | Pour 1 million de fichiers |
| **Taille base** | ~100 octets/fichier | Sans JSON, chemins compacts |
| **Refresh** | 2-5x plus rapide | Que scan complet |
| **Temps démarrage** | <1s | Serveur + chargement interface |

### Limites

| Ressource | Limite | Note |
|-----------|--------|------|
| **Fichiers** | Illimité | Testé avec 2M+ fichiers |
| **Profondeur** | 1000 niveaux | Limite pratique du système de fichiers |
| **Nom fichier** | 260 caractères | Limite Windows (peut être levée) |
| **Analyses** | Illimité | Une analyse conservée par racine |
| **Sessions** | Illimitées | Un jeton unique par session |

---

## 📄 Licence

```
MIT License

Copyright (c) 2025 Clair / Disk2Fly

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## 🤝 Remerciements

- Tous les contributeurs et testeurs
- La communauté Python
- Les utilisateurs pour leurs retours

---

## 📞 Support & Contact

- 📧 **Email** : support@clair-disk.com
- 🐛 **Issues** : [GitHub Issues](https://github.com/votre-nom/disk2fly/issues)
- 💬 **Discussions** : [GitHub Discussions](https://github.com/votre-nom/disk2fly/discussions)
- 📖 **Wiki** : [Documentation complète](https://github.com/votre-nom/disk2fly/wiki)

---

<div align="center">

**Made with ❤️ for efficiency and simplicity**

[⬆ Retour en haut](#-clair--disk2fly)

</div>
