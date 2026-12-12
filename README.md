# 🗂️ Disk2Fly

<div align="center">

![Disk2Fly Banner](media/i1.png)

**Analyseur de disque local puissant et moderne**  
Explorez, nettoyez et optimisez votre espace disque avec une interface élégante

[![Python](https://img.shields.io/badge/Python-3.7+-5b4de0?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-f4b53f?style=for-the-badge)](LICENSE)
[![Version](https://img.shields.io/badge/Version-2.0-2f9d6a?style=for-the-badge)](CHANGELOG.md)

[🚀 Installation](#-installation) • [📖 Documentation](#-utilisation) • [✨ Fonctionnalités](#-fonctionnalités) • [🎯 Démo](#-aperçu)

</div>

---

## 🎯 Qu'est-ce que Disk2Fly ?

**Disk2Fly** est un analyseur de disque local ultra-moderne qui vous permet d'explorer votre espace de stockage de manière intuitive et visuelle. Contrairement aux outils traditionnels, Disk2Fly combine puissance et simplicité dans une interface web élégante.

### 🌟 Pourquoi Disk2Fly ?

- 🔒 **100% Local** - Vos données restent sur votre machine
- ⚡ **Ultra-rapide** - Scan intelligent avec index SQLite optimisé
- 🎨 **Interface moderne** - Design épuré avec capsules 3D et dégradés violets
- 🔄 **Mise à jour intelligente** - Refresh incrémental qui détecte les changements
- 🔍 **Recherche puissante** - Langage de requête avancé intégré
- 🗑️ **Nettoyage sécurisé** - Suppression avec validation et corbeille
- 📊 **Visualisations riches** - Graphiques, treemap, statistiques détaillées
- 🌍 **Multilingue** - Interface disponible en plusieurs langues

---

## 📸 Aperçu

![Disk2Fly Interface](media/i2.png)

### Interface principale

L'interface de Disk2Fly se distingue par son design moderne avec :

- 🎨 **Palette violette élégante** avec dégradés et effets 3D
- 🏷️ **Capsules interactives** pour tous les boutons et actions
- 📊 **Cartes statistiques colorées** avec indicateurs visuels
- 🗂️ **Onglets fluides** avec animations et transitions
- 📈 **Badges temps réel** pour suivre la progression

### Vues supplémentaires

<details>
<summary>📂 Explorateur de fichiers</summary>

![Explorateur](media/preview-explorer.svg)

Navigation hiérarchique avec arborescence interactive et tri avancé.
</details>

<details>
<summary>📊 Dashboard statistiques</summary>

![Dashboard](media/preview-dashboard.svg)

Visualisations détaillées par extension, période et taille.
</details>

<details>
<summary>🗺️ Treemap interactif</summary>

![Treemap](media/preview-treemap.svg)

Vue graphique de l'occupation disque avec colorisation par évolution.
</details>

---

## ✨ Fonctionnalités

### 🔍 Exploration et Analyse

| Fonctionnalité | Description |
|----------------|-------------|
| **📂 Explorateur hiérarchique** | Navigation intuitive dans l'arborescence avec expansion/collapsing |
| **📊 Dashboard statistiques** | Visualisations détaillées par extension, taille, période, propriétaire |
| **🗺️ Treemap interactif** | Vue graphique de l'occupation disque avec colorisation intelligente |
| **🔎 Recherche avancée** | Requêtes puissantes : `ext:pdf size:>10mo date:2024 owner:user` |
| **⭐ Favoris** | Marquez vos dossiers importants pour y accéder rapidement |
| **🎨 Colorisation** | Différenciez vos fichiers par type, taille ou date |

### 🔄 Mise à jour intelligente

| Fonctionnalité | Description |
|----------------|-------------|
| **↻ Refresh incrémental** | Détection automatique des modifications, ajouts et suppressions |
| **📈 Badges temps réel** | Suivi en direct : `[↻ Modifiés 45] [＋ Ajoutés 8] [✖ Supprimés 12]` |
| **📋 Récapitulatif détaillé** | Modal de fin avec analyse complète des changements |
| **🔄 Colonne Évolution** | Visualisez les variations de taille avec `[+15%]` ou `[-5%]` |
| **📝 Onglet Changements** | Liste exhaustive de tous les fichiers modifiés |

### 🗑️ Nettoyage et Optimisation

| Fonctionnalité | Description |
|----------------|-------------|
| **🔍 Détection de doublons** | Par nom, taille ou hash de contenu |
| **🧹 Suggestions automatiques** | Identifie fichiers temporaires, logs, caches obsolètes |
| **📏 Filtrage par taille** | Trouvez rapidement les fichiers les plus volumineux |
| **🗓️ Filtrage par date** | Fichiers non modifiés depuis X jours/mois |
| **🗑️ Suppression sécurisée** | Envoi à la corbeille avec validation côté serveur |
| **📊 Aperçu avant suppression** | Visualisez l'impact de vos suppressions |

### 🛡️ Sécurité et Performance

| Fonctionnalité | Description |
|----------------|-------------|
| **🔐 Sécurité renforcée** | Jeton unique par session + validation HMAC + protection CSRF |
| **⚡ Scan multi-threadé** | Jusqu'à 8 threads pour une performance maximale |
| **💾 Base ultra-compacte** | ~100 octets/fichier, pas de JSON, chemins optimisés |
| **🔄 Reprise de scan** | Continuez un scan interrompu sans tout recommencer |
| **🌐 100% offline** | Aucune connexion internet requise, zéro fuite de données |
| **📊 Gestion mémoire** | Consommation optimisée même avec des millions de fichiers |

---

## 🚀 Installation

### Pré-requis

- **Python 3.7+** (testé avec 3.7 à 3.13)
- **Navigateur moderne** (Chrome, Firefox, Edge, Safari)
- **Système** : Windows, Linux ou macOS

### Installation rapide

```bash
# 1. Cloner le dépôt
git clone https://github.com/votre-nom/disk2fly.git
cd disk2fly

# 2. (Optionnel) Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 3. Aucune dépendance à installer !
# Disk2Fly utilise uniquement la bibliothèque standard Python

# 4. Lancer l'application
python app.py --open

# 5. L'interface s'ouvre automatiquement dans votre navigateur
# Par défaut : http://127.0.0.1:8765
```

### Options de lancement

```bash
# Spécifier un port personnalisé
python app.py --port 9000

# Utiliser une base de données spécifique
python app.py --db /chemin/vers/ma_base.sqlite3

# Ouvrir automatiquement le navigateur
python app.py --open

# Combinaison d'options
python app.py --port 9000 --db custom.db --open
```

---

## 📖 Utilisation

### 1️⃣ Premier scan

1. **Lancez l'application** : `python app.py --open`
2. **Saisissez le chemin** du dossier à analyser (ex: `C:\Users` ou `/home/user`)
3. **Configurez les exclusions** (optionnel) :
   - Dossiers à ignorer
   - Extensions à exclure
   - Fichiers système
   - Critères de taille
4. **Cliquez sur "Lancer le scan"**
5. **Suivez la progression** en temps réel avec les badges

### 2️⃣ Explorer les résultats

#### 📂 Onglet Explorateur
- Naviguez dans l'arborescence
- Cliquez sur les dossiers pour les développer
- Visualisez les tailles et dates
- Triez par nom, taille, date ou type
- Sélectionnez plusieurs fichiers pour des actions groupées

#### 📊 Onglet Statistiques
- **Top extensions** : Graphiques des types de fichiers
- **Évolution temporelle** : Fichiers par période
- **Taille distribution** : Répartition de l'espace
- **Top propriétaires** : Qui occupe le plus d'espace

#### 🔍 Recherche avancée
Utilisez le langage de requête intégré :

```
# Exemples de recherches
ext:pdf size:>10mo                    # PDF de plus de 10 Mo
date:2024 owner:système               # Fichiers système de 2024
nom:backup modifié:<2023-01           # Backups non modifiés depuis janvier 2023
ext:log OR ext:tmp size:>100ko        # Logs ou fichiers temporaires > 100 Ko
dossier:"C:\Temp" date:>2024-11       # Dans C:\Temp depuis novembre 2024
```

### 3️⃣ Mise à jour rapide

Pour actualiser l'analyse existante sans tout rescanner :

1. **Cliquez sur "↻ Mise à jour rapide"**
2. **Observez les badges** temps réel :
   - `[↻ Modifiés X]` : fichiers dont la taille ou date a changé
   - `[✖ Supprimés Y]` : fichiers qui n'existent plus
   - `[＋ Ajoutés Z]` : nouveaux fichiers détectés
3. **Consultez le récapitulatif** en fin de scan
4. **Explorez les changements** dans l'onglet dédié

### 4️⃣ Nettoyage

Pour libérer de l'espace disque :

1. **Allez dans l'onglet "Nettoyage"**
2. **Activez les suggestions** (fichiers temporaires, logs, etc.)
3. **Ou utilisez les filtres** :
   - Taille minimale
   - Dernière modification
   - Extensions spécifiques
4. **Sélectionnez les fichiers** à supprimer
5. **Cliquez sur "Mettre à la corbeille"**
6. **Confirmez** dans la fenêtre de validation
7. **Les fichiers sont envoyés à la corbeille** (pas de suppression définitive)

---

## 🏗️ Architecture

### Structure du projet

```
Disk2Fly/
├── app.py                      # 🐍 Serveur HTTP + API REST + Moteur de scan
├── index.html                  # 🎨 Interface utilisateur (SPA moderne)
├── clair.sqlite3               # 💾 Base de données SQLite compacte
│
├── media/                      # 📦 Assets et modules
│   └── refresh-stats-ui.js     #    Widget de stats temps réel
│
├── tests/                      # 🧪 Tests automatisés
│   ├── test_clair.py           #    Tests principaux
│   └── test_refresh_tracking.py #   Tests refresh incrémental
│
├── docs/                       # 📚 Documentation
│   ├── completed/              #    Actions réalisées
│   ├── todo/                   #    Actions planifiées
│   └── design/                 #    Design et architecture
│
├── i1.png                      # 🖼️ Image de couverture
├── i2.png                      # 📸 Capture d'écran interface
├── README.md                   # 📖 Ce fichier
└── LICENSE                     # 📄 Licence MIT
```

### Flux de données

```
┌──────────────────────────────────────────────────────────────┐
│                      🌐 Navigateur Web                        │
│  ┌────────────────────────────────────────────────────────┐  │
│  │               index.html (SPA)                         │  │
│  │  • 🎨 Interface moderne avec capsules 3D              │  │
│  │  • 📂 Explorateur hiérarchique                        │  │
│  │  • 📊 Dashboard avec graphiques                       │  │
│  │  • 🔍 Recherche avancée                               │  │
│  │  • 🗺️ Treemap interactif                             │  │
│  └────────────────────────────────────────────────────────┘  │
└───────────────────────────┬──────────────────────────────────┘
                            │ 📡 HTTP/JSON
                            ↓
┌──────────────────────────────────────────────────────────────┐
│              🐍 Serveur Python (app.py)                       │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  🔌 API REST                                           │  │
│  │  • POST /api/scan          → Lancer un scan          │  │
│  │  • POST /api/refresh       → Mise à jour rapide      │  │
│  │  • GET  /api/job/{id}      → État + stats refresh    │  │
│  │  • GET  /api/children      → Contenu d'un dossier    │  │
│  │  • POST /api/search        → Recherche avancée       │  │
│  │  • POST /api/delete        → Suppression sécurisée   │  │
│  │  • GET  /api/stats         → Statistiques globales   │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  ⚡ Moteur de scan multi-threadé                      │  │
│  │  • Scan récursif parallèle (8 threads)               │  │
│  │  • Détection incrémentale (refresh intelligent)      │  │
│  │  • Tracking : modifiés/supprimés/ajoutés             │  │
│  │  • Gestion de la baseline pour comparaison           │  │
│  └────────────────────────────────────────────────────────┘  │
└───────────────────────────┬──────────────────────────────────┘
                            │
                            ↓
┌──────────────────────────────────────────────────────────────┐
│          💾 Base de données SQLite (clair.sqlite3)            │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  Tables principales :                                  │  │
│  │  • scans     → Métadonnées des analyses              │  │
│  │  • entries   → Index des fichiers et dossiers        │  │
│  │  • baseline  → Tailles précédentes (évolution)       │  │
│  │  • pending   → File d'attente de scan                │  │
│  │  • favorites → Dossiers marqués comme favoris        │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

### Technologies

| Composant | Technologie | Raison du choix |
|-----------|-------------|-----------------|
| **Backend** | Python 3.7+ | Bibliothèque standard uniquement, zéro dépendance externe |
| **Base de données** | SQLite | Ultra-léger, rapide, fichier unique, pas de configuration |
| **Frontend** | HTML/CSS/JS vanilla | Chargement instantané, pas de build, pas de framework |
| **Serveur** | ThreadingHTTPServer | Multi-threadé, intégré à Python, aucune dépendance |
| **Sécurité** | HMAC + CSRF | Protection renforcée sans bibliothèque externe |
| **Design** | CSS moderne | Capsules 3D, dégradés, animations fluides |

---

## 🧪 Tests et validation

### Lancer les tests

```bash
# Tous les tests
python -m pytest tests/ -v

# Tests refresh uniquement
python -m pytest tests/test_refresh_tracking.py -v

# Tests avec rapport de couverture
python -m pytest tests/ --cov=app --cov-report=html
```

### Script de validation rapide

```powershell
# Windows PowerShell
.\TEST_RAPIDE.ps1

# Résultat attendu:
# ✓ Tous les fichiers présents
# ✓ app.py se charge sans erreur
# ✓ refresh-stats-ui.js fonctionnel
# ✓ Tests passent (4/4)
```

---

## 🌍 Compatibilité

### Systèmes d'exploitation

| OS | Versions testées | Statut |
|----|------------------|--------|
| **Windows** | 10, 11 | ✅ Production ready |
| **Windows** | 7, 8.1 | ⚠️ Compatible (Python 3.7+ requis) |
| **Linux** | Ubuntu 20.04+, Debian 10+, Fedora 33+ | ✅ Production ready |
| **macOS** | 10.15+, 11.x, 12.x | ✅ Production ready (Intel et Apple Silicon) |

### Navigateurs

| Navigateur | Version minimale | Statut |
|------------|------------------|--------|
| **Chrome / Chromium** | 90+ | ✅ Recommandé |
| **Firefox** | 88+ | ✅ Recommandé |
| **Edge** | 90+ | ✅ Recommandé |
| **Safari** | 14+ | ✅ Compatible |
| **Opera** | 76+ | ✅ Compatible |

### Versions Python

| Version | Statut | Notes |
|---------|--------|-------|
| **3.13** | ✅ Testé | Dernière version stable |
| **3.12** | ✅ Testé | Recommandé |
| **3.11** | ✅ Testé | Excellent pour les performances |
| **3.10** | ✅ Compatible | Stable |
| **3.9** | ✅ Compatible | Stable |
| **3.8** | ✅ Compatible | Stable |
| **3.7** | ✅ Compatible | Version minimale supportée |
| **3.6 et moins** | ❌ Non supporté | Fin de vie |

---

## 📊 Performance

### Métriques de performance

| Métrique | Valeur typique | Conditions |
|----------|----------------|------------|
| **Vitesse de scan** | 500-1,500 fichiers/s | SSD, 8 threads, Windows 11 |
| **Mémoire utilisée** | 150-250 Mo | Pour 1 million de fichiers |
| **Taille de la base** | ~100 octets/fichier | Sans JSON, chemins relatifs |
| **Refresh vs scan complet** | 3-5x plus rapide | Dépend du nombre de modifications |
| **Temps de démarrage** | <1 seconde | Serveur + chargement interface |
| **Latence API** | <50ms | Sur réseau local (localhost) |

### Limites théoriques

| Ressource | Limite | Note |
|-----------|--------|------|
| **Nombre de fichiers** | Illimité | Testé avec 2M+ fichiers |
| **Profondeur d'arborescence** | 1000 niveaux | Limite pratique du système de fichiers |
| **Longueur nom de fichier** | 260 caractères | Limite Windows (peut être levée en mode long path) |
| **Nombre d'analyses** | Illimité | Une analyse conservée par racine scannée |
| **Sessions simultanées** | Illimitées | Chaque session a son propre jeton de sécurité |

---

## 🗺️ Roadmap

### Version 2.0 ✅ (Actuelle)

- ✅ Refresh incrémental intelligent
- ✅ Badges temps réel (modifiés/ajoutés/supprimés)
- ✅ Colonne Évolution avec pourcentages
- ✅ Interface modernisée avec capsules 3D
- ✅ Palette violette élégante
- ✅ Support multilingue
- ✅ Sécurité renforcée (HMAC + CSRF)

### Version 2.1 🚧 (En cours)

- 🚧 Mode sombre / clair avec switch
- 🚧 Thèmes personnalisables (couleurs)
- 🚧 Export de rapports (PDF, CSV, JSON)
- 🚧 Graphiques améliorés (Chart.js)
- 🚧 Notifications système
- 🚧 Historique des scans

### Version 2.2 📅 (Planifiée)

- 📅 Détection de doublons par hash
- 📅 Comparaison de deux scans
- 📅 Suggestions de nettoyage IA
- 📅 Plugins et extensions
- 📅 API externe pour intégrations
- 📅 Mode démon (scan automatique)

### Version 3.0 💡 (Idée)

- 💡 Application standalone (Electron)
- 💡 Installation one-click (.exe, .dmg, .deb)
- 💡 Auto-mise à jour intégrée
- 💡 Interface native système
- 💡 Intégration explorateur Windows
- 💡 Support cloud (analyse distante)

---

## 🤝 Contribuer

Nous accueillons toutes les contributions ! Voici comment participer :

### 1. Fork & Clone

```bash
# Fork le projet sur GitHub, puis :
git clone https://github.com/votre-nom/disk2fly.git
cd disk2fly
```

### 2. Créer une branche

```bash
git checkout -b feature/ma-super-fonctionnalite
```

### 3. Développer

- Ajoutez vos modifications
- Écrivez des tests pour vos fonctionnalités
- Respectez le style de code Python (PEP 8)
- Documentez votre code

### 4. Tester

```bash
python -m pytest tests/ -v
```

### 5. Commit & Push

```bash
git add .
git commit -m "✨ Ajout de ma super fonctionnalité"
git push origin feature/ma-super-fonctionnalite
```

### 6. Pull Request

Ouvrez une Pull Request sur GitHub avec une description détaillée de vos modifications.

### Code de conduite

- Soyez respectueux envers tous les contributeurs
- Acceptez les critiques constructives
- Concentrez-vous sur ce qui est meilleur pour la communauté
- Faites preuve d'empathie envers les autres

---

## 📄 Licence

```
MIT License

Copyright (c) 2025 Disk2Fly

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

## 🙏 Remerciements

- 💜 **Communauté Python** pour l'écosystème incroyable
- 🎨 **Designers** qui ont inspiré l'interface moderne
- 🧪 **Testeurs** pour leurs retours précieux
- 🌍 **Traducteurs** pour le support multilingue
- ❤️ **Contributeurs** pour leur temps et expertise

---

## 📞 Support et Contact

<div align="center">

### Besoin d'aide ?

| Canal | Lien |
|-------|------|
| 🐛 **Bugs & Issues** | [GitHub Issues](https://github.com/votre-nom/disk2fly/issues) |
| 💬 **Discussions** | [GitHub Discussions](https://github.com/votre-nom/disk2fly/discussions) |
| 📖 **Documentation** | [Wiki complet](https://github.com/votre-nom/disk2fly/wiki) |
| 📧 **Email** | support@disk2fly.dev |
| 🐦 **Twitter** | [@Disk2Fly](https://twitter.com/disk2fly) |

### ⭐ Si Disk2Fly vous est utile, n'hésitez pas à lui donner une étoile !

</div>

---

<div align="center">

**Made with 💜 for efficiency, simplicity, and beauty**

![Made with Python](https://img.shields.io/badge/Made%20with-Python-5b4de0?style=flat-square&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-2f9d6a?style=flat-square&logo=sqlite&logoColor=white)
![HTML5](https://img.shields.io/badge/Frontend-HTML5-f4b53f?style=flat-square&logo=html5&logoColor=white)

[⬆ Retour en haut](#-disk2fly)

</div>
