# Guide de lancement Disk2Fly

## 🚀 Méthodes de lancement

### Méthode 1 : Double-clic sur le fichier BAT (Recommandé)
1. Double-cliquez sur **`Lancer-Disk2Fly.bat`**
2. Le serveur démarre automatiquement et ouvre votre navigateur
3. L'application est accessible à : http://127.0.0.1:8765

### Méthode 2 : Ligne de commande
```bash
# Lancement simple
python app.py

# Avec ouverture automatique du navigateur
python app.py --open

# Sur un port différent
python app.py --port 8766

# Avec base de données personnalisée
python app.py --db /chemin/vers/ma-base.sqlite3
```

## ⚙️ Configuration

### Variables d'environnement (optionnel)
```bash
# Changer le port par défaut
set DISK2FLY_PORT=8766

# Changer l'emplacement de la base de données
set DISK2FLY_DB=C:\chemin\vers\disk2fly.sqlite3
```

## 🛠️ Prérequis

- **Python 3.7+** installé
- Dépendances Flask (normalement déjà installées)

### Vérifier l'installation
```bash
python --version
python -c "import flask; print(f'Flask {flask.__version__}')"
```

### Installer les dépendances (si nécessaire)
```bash
pip install flask
```

## 📝 Utilisation

Une fois lancé :
1. L'application s'ouvre dans votre navigateur par défaut
2. Sélectionnez un dossier ou disque à analyser
3. Lancez l'analyse
4. Explorez les résultats dans les différentes vues

## 🛑 Arrêter l'application

- Appuyez sur **Ctrl+C** dans la fenêtre du serveur
- Ou fermez simplement la fenêtre de commande

## 🌍 Langues disponibles

L'interface supporte 3 langues :
- 🇫🇷 Français
- 🇬🇧 English
- 🇸🇦 العربية (Arabic)

Changez la langue via le sélecteur en haut à droite de l'interface.

## 🔒 Sécurité

- Le serveur n'écoute que sur `127.0.0.1` (localhost uniquement)
- Un token de sécurité unique est généré à chaque lancement
- Toutes les suppressions sont validées côté serveur
- Les fichiers supprimés vont dans la corbeille (récupérables)

## 🐛 Problèmes courants

### "Port déjà utilisé"
```bash
# Lancez sur un autre port
python app.py --port 8766
```

### "Python introuvable"
Ajoutez Python au PATH système ou installez depuis https://www.python.org/

### "Module 'flask' introuvable"
```bash
pip install flask
```

## 📊 Performances

- L'analyse est locale (aucune donnée envoyée en ligne)
- La base de données SQLite est compacte
- Support des gros disques (millions de fichiers)
- Export CSV limité à 25 000 lignes (indicateur de troncature affiché)

## 🔄 Mises à jour récentes

- ✅ Modales accessibles au clavier (Escape, Tab)
- ✅ Interface responsive (<900px, <560px)
- ✅ Internationalisation complète (260+ clés)
- ✅ Indicateur multi-disques
- ✅ Notes éditables sur les scans
- ✅ Nettoyage automatique des scans >7 jours
- ✅ Logging des opérations
- ✅ Checkpoints périodiques
