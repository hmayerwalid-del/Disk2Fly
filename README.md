# Disk2Fly - Analyseur de disque

**Analyseur de disque local** avec interface web moderne, responsive et multilingue.

[![Statut](https://img.shields.io/badge/statut-production%20ready-brightgreen)]()
[![Langues](https://img.shields.io/badge/langues-fr%20%7C%20en%20%7C%20ar-blue)]()
[![Tests](https://img.shields.io/badge/tests-backend%20passing-success)]()

---

## 🚀 Démarrage rapide

### Lancer l'application

**Méthode 1 (Recommandée)** : Double-cliquez sur
```
Lancer-Disk2Fly.bat
```

**Méthode 2** : Ligne de commande
```bash
python app.py --open
```

L'application s'ouvre automatiquement sur : **http://127.0.0.1:8765**

---

## 📋 Fonctionnalités

### Analyse de disques
- ✅ Scan rapide et complet de disques/dossiers
- ✅ Détection automatique des disques disponibles
- ✅ Support multi-disques avec interruption intelligente
- ✅ Checkpoints automatiques tous les 10K fichiers
- ✅ Reprise après interruption

### Visualisations
- ✅ **Dashboard** : Vue d'ensemble avec métriques clés
- ✅ **Treemap** : Visualisation hiérarchique de l'occupation
- ✅ **Heatmap** : Carte de chaleur de l'activité
- ✅ **Extensions** : Répartition par types de fichiers
- ✅ **Périodes** : Évolution temporelle
- ✅ **Doublons** : Détection fichiers en double

### Gestion des fichiers
- ✅ Suppression vers corbeille (récupérable)
- ✅ Favoris et tags
- ✅ Filtres avancés (taille, date, type, système)
- ✅ Tri multi-critères
- ✅ Export CSV/JSON

### Interface
- ✅ **Responsive** : Mobile, tablette, desktop
- ✅ **Multilingue** : Français, English, العربية
- ✅ **Accessible** : Navigation clavier complète (a11y)
- ✅ **Thème** : Design moderne avec dégradés violets

### Analyses sauvegardées
- ✅ Comparaison entre scans
- ✅ Évolution temporelle
- ✅ Notes éditables
- ✅ Recherche et filtres
- ✅ Nettoyage automatique (>7 jours)

---

## 📚 Documentation

Toute la documentation est organisée dans le dossier **`docs/`** :

### 🎯 Pour commencer
- **[docs/guides-utilisateur/README-Lancement.md](docs/guides-utilisateur/README-Lancement.md)** - Guide de lancement complet

### 📊 Rapports de projet
- **[docs/projet-complete/SYNTHESE-COMPLETE.md](docs/projet-complete/SYNTHESE-COMPLETE.md)** - Synthèse du projet (⭐ document principal)
- **[docs/projet-complete/BILAN-FINAL.md](docs/projet-complete/BILAN-FINAL.md)** - Rapport technique détaillé
- **[docs/projet-complete/VERIFICATION-COMPLETE-AMELIORATIONS.md](docs/projet-complete/VERIFICATION-COMPLETE-AMELIORATIONS.md)** - Vérification point par point

### 🔧 Rapports techniques
- **[docs/rapports-techniques/AUDIT-STATUS.md](docs/rapports-techniques/AUDIT-STATUS.md)** - État de l'audit complet
- **[docs/rapports-techniques/STATUS-FRONTEND-UX.md](docs/rapports-techniques/STATUS-FRONTEND-UX.md)** - Frontend, UX, Responsive
- **[docs/rapports-techniques/STATUS-TESTS-FINAL.md](docs/rapports-techniques/STATUS-TESTS-FINAL.md)** - Suite de tests

### 📖 Index complet
- **[docs/README.md](docs/README.md)** - Index de toute la documentation

---

## ⚙️ Configuration

### Port personnalisé
```bash
python app.py --port 8766
```

### Base de données personnalisée
```bash
python app.py --db /chemin/vers/ma-base.sqlite3
```

### Variables d'environnement
```bash
set DISK2FLY_PORT=8766
set DISK2FLY_DB=C:\chemin\vers\disk2fly.sqlite3
```

---

## 🧪 Tests

### Lancer les tests backend
```bash
python -m pytest tests -q
```

**État** : ✅ Tests backend passent  
**Tests DOM** : ⚠️ Échecs documentés (voir `docs/rapports-techniques/STATUS-TESTS-FINAL.md`)

---

## 🛠️ Prérequis

- **Python 3.9+ (3.13 recommandé)**
- **Aucune dépendance externe** : Disk2Fly utilise uniquement la bibliothèque standard Python
- **Navigateur moderne** (Chrome, Firefox, Edge, Safari)

### Plateformes supportées

| Plateforme | Support | Lancement | Corbeille |
|------------|---------|-----------|-----------|
| 🪟 **Windows** | ✅ Complet | `Lancer-Disk2Fly.bat` | Corbeille Windows |
| 🐧 **Linux** | ✅ Complet | `./launch.sh` | gio/trash-put |
| 🍎 **macOS** | ✅ Complet | `./launch.command` | Finder Trash |

### Vérifier l'installation
```bash
python --version  # Doit afficher 3.9 ou supérieur
```

### Installation rapide par plateforme

**Windows :**
```bash
# Double-cliquez sur Lancer-Disk2Fly.bat
# OU depuis le terminal :
python app.py --open
```

**Linux :**
```bash
# Rendre le script exécutable (une seule fois)
chmod +x launch.sh

# Lancer Disk2Fly
./launch.sh
# OU directement :
python3 app.py --open
```

**macOS :**
```bash
# Rendre le script exécutable (une seule fois)
chmod +x launch.command

# Double-cliquez sur launch.command dans le Finder
# OU depuis le terminal :
./launch.command
# OU directement :
python3 app.py --open
```

**Avantage** : Pas besoin d'installer Flask ou d'autres dépendances. Disk2Fly fonctionne immédiatement avec Python standard.

---

## 🌍 Langues supportées

L'interface est disponible en 3 langues :
- 🇫🇷 **Français** (par défaut)
- 🇬🇧 **English**
- 🇸🇦 **العربية** (Arabic)

Basculer via le sélecteur en haut à droite de l'interface.

---

## 📊 Statistiques du projet

- **Lignes de code** : ~5000+ (Python + JavaScript + CSS)
- **Clés i18n** : 260+ traduites en 3 langues
- **Tests** : 200 tests collectés
- **Documentation** : 8 documents (1500+ lignes)
- **Commits** : 17 commits structurés

---

## 🔒 Sécurité

- ✅ Serveur écoute uniquement sur `127.0.0.1` (localhost)
- ✅ Token de sécurité unique généré à chaque lancement
- ✅ Toutes suppressions validées côté serveur
- ✅ Fichiers supprimés vont dans la corbeille (récupérables)
- ✅ Logging complet des opérations

---

## 🐛 Résolution de problèmes

### Port déjà utilisé
```bash
python app.py --port 8766
```

### Python introuvable
Ajoutez Python au PATH système ou réinstallez depuis [python.org](https://www.python.org/)

### Plus d'aide
Consultez **[docs/guides-utilisateur/README-Lancement.md](docs/guides-utilisateur/README-Lancement.md)**

---

## 📈 Mises à jour récentes

### Version actuelle (Décembre 2024)
- ✅ Modales accessibles au clavier (Escape, Tab)
- ✅ Interface responsive (<900px, <560px)
- ✅ Internationalisation complète (260+ clés)
- ✅ Indicateur multi-disques
- ✅ Notes éditables sur les scans
- ✅ Nettoyage automatique des scans >7 jours
- ✅ Logging des opérations
- ✅ Checkpoints périodiques
- ✅ Export CSV avec indicateur truncated

Voir **[docs/projet-complete/SYNTHESE-COMPLETE.md](docs/projet-complete/SYNTHESE-COMPLETE.md)** pour la liste complète.

---

## 🎯 Statut du projet

**✅ PRODUCTION READY**

- 22/22 problèmes résolus (100%)
- Backend complet et testé
- Frontend responsive et accessible
- i18n complète (95-98%)
- Code nettoyé et documenté
- Tests backend passent

**Aucun problème bloquant résiduel.**

---

## 📝 Licence

Projet privé - Tous droits réservés

---

## 👥 Support

**Projet** : Disk2Fly - Analyseur de disque  
**Anciennement** : CLAIR  
**Technologies** : Python Flask, SQLite, JavaScript ES6+, HTML5, CSS3  
**Documentation** : Voir dossier `docs/`

---

**Développé avec ❤️ | Décembre 2024**
