# Gestion des liens symboliques et jonctions NTFS

## Vue d'ensemble

Disk2Fly détecte et gère correctement les liens symboliques et les jonctions NTFS pour éviter :
- **Les boucles infinies** lors du scan
- **Le double comptage** de l'espace disque
- **Les erreurs d'accès** sur les liens brisés

## Types de liens détectés

### 1. Liens symboliques Unix/Linux
- Créés avec `ln -s`
- Détectés via `stat.S_ISLNK(mode)`
- Fonctionne sur Windows (depuis Vista) et Unix

### 2. Jonctions NTFS (Windows)
- Spécifiques à Windows/NTFS
- Créés avec `mklink /J` ou `New-Item -ItemType Junction`
- Détectés via l'attribut `FILE_ATTRIBUTE_REPARSE_POINT` (0x400)
- Communes dans Windows (ex: `AppData\Local\Application Data`)

### 3. Liens symboliques NTFS (Windows)
- Créés avec `mklink` ou `mklink /D`
- Requièrent des privilèges administrateur
- Détectés comme les jonctions

## Fonctionnement

### Détection automatique

Le scanner détecte automatiquement les liens lors du parcours:

```python
# Lien symbolique Unix/Linux
if stat.S_ISLNK(mode):
    is_symlink = True
    symlink_target = os.readlink(entry.path)

# Jonction/Reparse point NTFS (Windows)
if os.name == 'nt' and (attrs & 0x400):
    is_symlink = True
    symlink_target = os.readlink(entry.path)
```

### Option d'inclusion

Par défaut, les liens symboliques et jonctions **ne sont pas suivis** pour éviter les problèmes.

L'utilisateur peut activer l'option "Inclure les liens symboliques et jonctions" dans les paramètres de scan pour :
- Voir les liens dans les résultats
- Analyser leur contenu (attention aux boucles!)

### Affichage dans l'interface

Les liens sont clairement identifiés :
- **Icône spéciale** : 🔗
- **Badge** : "Lien symbolique" ou "Jonction"  
- **Tooltip** : Affiche la cible du lien au survol
- **Coloration** : Style distinctif dans le tableau

## Base de données

### Schéma

Deux nouvelles colonnes dans la table `entries`:

```sql
is_symlink INTEGER DEFAULT 0,      -- 1 si c'est un lien, 0 sinon
symlink_target TEXT                -- Chemin cible du lien (NULL si non applicable)
```

### Flag dans les attributs

Un nouveau flag `FL_SYMLINK = 4` dans le champ `fl` permet une identification rapide.

## Exemples d'utilisation

### Jonctions Windows communes

```
C:\Users\<user>\AppData\Local\Application Data → C:\Users\<user>\AppData\Local
C:\Users\<user>\Documents and Settings → C:\Users\<user>
C:\Documents and Settings → C:\Users
```

### Créer une jonction de test

```cmd
mklink /J C:\test_junction C:\Windows\System32
```

### Vérifier la détection

1. Lancer Disk2Fly
2. Analyser `C:\Users\<user>\AppData\Local`
3. Activer "Inclure les liens symboliques"
4. Observer "Application Data" avec l'icône 🔗

## Prévention des boucles

### Méthode 1 : Ne pas suivre les liens (défaut)

Quand `include_symlinks = False`, les liens sont :
- Détectés et enregistrés
- Mais **pas explorés** (pas de descente dans leur arborescence)

### Méthode 2 : Tracking des chemins visités

Pour une future amélioration, on peut tracker les inodes/file IDs:

```python
visited_inodes = set()

# Avant d'explorer un dossier
inode = st.st_ino  # Unix
# ou st.st_file_index sur Windows

if inode in visited_inodes:
    continue  # Déjà visité, ne pas boucler
visited_inodes.add(inode)
```

## Performance

La détection des liens symboliques a un impact minimal :
- Vérification des attributs : O(1)
- `os.readlink()` : Rapide, ne lit que le lien, pas le contenu
- Pas de ralentissement du scan

## API

### Paramètre de scan

```json
{
  "root": "C:\\Users",
  "include_symlinks": false
}
```

### Réponse API

```json
{
  "id": 123,
  "name": "Application Data",
  "is_symlink": true,
  "symlink_target": "C:\\Users\\user\\AppData\\Local",
  "size": 0
}
```

## Limitations connues

1. **Liens brisés** : Détectés mais la cible peut être inaccessible
2. **Liens circulaires** : Risque de boucle si `include_symlinks=True` sans tracking
3. **Permissions** : Certains liens système peuvent être inaccessibles
4. **Plateformes** : Les jonctions NTFS sont spécifiques à Windows

## Bonnes pratiques

### Pour l'utilisateur

✅ **Recommandé** :
- Laisser `include_symlinks=False` par défaut
- Activer uniquement si nécessaire
- Vérifier qu'il n'y a pas de liens circulaires

❌ **À éviter** :
- Analyser des répertoires avec beaucoup de liens circulaires
- Suivre les liens système sans savoir où ils pointent

### Pour le développeur

✅ **Recommandé** :
- Toujours utiliser `follow_symlinks=False` avec `os.stat()`
- Vérifier `FILE_ATTRIBUTE_REPARSE_POINT` sur Windows
- Logger les liens détectés pour le débogage

❌ **À éviter** :
- Utiliser `os.path.exists()` sur les liens (suit automatiquement)
- Ignorer les erreurs `OSError` sur `readlink()`
- Modifier le comportement par défaut (ne pas suivre)

## Tests

### Test manuel

```bash
# Créer une jonction de test
mklink /J C:\test_junction C:\Windows

# Lancer Disk2Fly et analyser C:\
# Vérifier que "test_junction" apparaît avec l'icône 🔗

# Nettoyer
rmdir C:\test_junction
```

### Test automatisé

```python
def test_symlink_detection():
    # Créer un lien temporaire
    target = Path("C:/Windows/System32")
    link = Path("C:/temp_junction")
    subprocess.run(["mklink", "/J", str(link), str(target)], shell=True)
    
    # Scanner
    scan = start_scan(root="C:/", include_symlinks=True)
    
    # Vérifier
    entries = get_entries(scan_id)
    junction = [e for e in entries if e['name'] == 'temp_junction']
    assert len(junction) == 1
    assert junction[0]['is_symlink'] == True
    
    # Nettoyer
    link.rmdir()
```

## Références

- [Windows Junctions](https://docs.microsoft.com/en-us/windows/win32/fileio/hard-links-and-junctions)
- [Python os.readlink](https://docs.python.org/3/library/os.html#os.readlink)
- [FILE_ATTRIBUTE_REPARSE_POINT](https://docs.microsoft.com/en-us/windows/win32/fileio/file-attribute-constants)

## Historique

- **Phase 3.4** (2024) : Implémentation initiale de la gestion des liens symboliques et jonctions NTFS
  - Détection automatique
  - Option d'inclusion
  - Affichage dans l'UI
  - Documentation complète
