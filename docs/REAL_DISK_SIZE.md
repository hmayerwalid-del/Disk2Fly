# Analyse de taille réelle sur disque

## Vue d'ensemble

Cette fonctionnalité calcule la taille réellement occupée sur le disque par les fichiers, en tenant compte de l'allocation par cluster et de la compression NTFS sur Windows.

## Problématique

La taille logique d'un fichier (celle retournée par `os.stat().st_size`) ne correspond pas toujours à l'espace réellement occupé sur le disque :

1. **Allocation par cluster** : Les systèmes de fichiers allouent l'espace par blocs (généralement 4 Ko). Un fichier de 100 octets occupe donc 4096 octets sur le disque.

2. **Compression NTFS** : Sur Windows, les fichiers peuvent être compressés de manière transparente, réduisant l'espace réellement utilisé.

3. **Fichiers épars** : Certains fichiers peuvent contenir de grandes sections de zéros qui ne sont pas physiquement stockées.

## Exemple

```
Fichier texte de 500 octets
├── Taille logique : 500 octets
└── Taille sur disque : 4096 octets (1 cluster de 4 Ko)

Fichier vidéo de 1 Go compressé
├── Taille logique : 1 073 741 824 octets
└── Taille sur disque : 850 000 000 octets (compression NTFS)
```

## Implémentation technique

### Windows

Sur Windows, la fonction utilise l'API `GetCompressedFileSizeW` de kernel32.dll :

```python
def get_real_disk_size(path: str, logical_size: int) -> int | None:
    """Calcule la taille réellement occupée sur le disque."""
    kernel32 = ctypes.windll.kernel32
    GetCompressedFileSizeW = kernel32.GetCompressedFileSizeW
    
    high = wintypes.DWORD(0)
    low = GetCompressedFileSizeW(path, ctypes.byref(high))
    
    real_size = (high.value << 32) | low
    return real_size
```

Cette API retourne :
- La taille compressée pour les fichiers compressés NTFS
- La taille réelle occupée par cluster pour les fichiers normaux
- 0 pour les fichiers épars (sparse files)

### Linux/Unix

Sur les systèmes Unix, on pourrait utiliser `st_blocks * 512` pour obtenir le nombre de blocs réellement alloués, mais cette fonctionnalité n'est pas implémentée dans la version actuelle.

## Base de données

La colonne `real_size` a été ajoutée à la table `entries` :

```sql
CREATE TABLE entries(
    sid INTEGER NOT NULL,
    id INTEGER NOT NULL,
    parent INTEGER,
    name TEXT NOT NULL,
    fl INTEGER NOT NULL,
    size INTEGER NOT NULL,
    ct INTEGER,
    mt INTEGER,
    real_size INTEGER,  -- Nouvelle colonne
    PRIMARY KEY(sid, id)
) WITHOUT ROWID;
```

- **NULL** : La taille réelle n'a pas été calculée (ancien scan ou dossier)
- **Valeur** : Taille réelle en octets

## Affichage dans l'interface

L'interface affiche deux informations pour les fichiers :

1. **Taille fichier** : La taille logique du fichier
2. **Sur disque** : La taille réellement occupée (si disponible et différente)

La différence est affichée uniquement si elle dépasse 10% :

```
Taille fichier : 500 octets
Sur disque : 4 Ko (+700%)

Taille fichier : 10 Mo
Sur disque : 7 Mo (-30%, compression)
```

## Impact sur les performances

Le calcul de la taille réelle nécessite un appel API supplémentaire par fichier, ce qui peut ralentir le scan. Pour cette raison :

1. Le calcul est effectué uniquement pour les **fichiers** (pas les dossiers)
2. Le calcul est **optionnel** et peut être désactivé dans les paramètres futurs
3. Les erreurs de lecture sont ignorées silencieusement (retourne NULL)

## Statistiques

Les statistiques de scan incluent maintenant :
- Taille logique totale (comme avant)
- Différence entre taille logique et réelle (nouveau)
- Pourcentage d'économie ou de surconsommation

## Cas d'usage

Cette fonctionnalité est particulièrement utile pour :

1. **Identifier les petits fichiers** : Comprendre pourquoi des milliers de petits fichiers occupent beaucoup d'espace (allocation par cluster)

2. **Détecter la compression** : Voir quels fichiers bénéficient de la compression NTFS

3. **Optimiser l'espace** : Décider s'il faut activer la compression sur certains dossiers

4. **Analyse précise** : Obtenir une vue exacte de l'occupation réelle du disque

## Limitations

1. **Windows uniquement** : La fonctionnalité utilise des API Windows. Sur d'autres systèmes, `real_size` reste NULL.

2. **Performances** : L'appel API supplémentaire peut ralentir le scan de 10-20%.

3. **Dossiers** : La taille réelle n'est pas calculée pour les dossiers (elle est calculée comme la somme des fichiers contenus).

4. **Accès refusé** : Si l'accès au fichier est refusé, `real_size` sera NULL.

## Configuration future

Dans une version future, un paramètre permettra de désactiver le calcul de la taille réelle :

```json
{
  "calculate_real_size": true,  // Par défaut activé
  "real_size_threshold": 10     // Afficher la différence si > 10%
}
```

## Migration

Les bases de données existantes sont automatiquement mises à jour :
- La colonne `real_size` est ajoutée automatiquement si elle n'existe pas
- Les anciens scans conservent NULL pour `real_size`
- Les nouveaux scans calculent la taille réelle automatiquement

Aucune action manuelle n'est requise.

## Tests

Pour tester la fonctionnalité :

1. Créer un petit fichier texte (< 1 Ko)
2. Lancer un scan du dossier contenant ce fichier
3. Vérifier dans l'explorateur que "Sur disque" affiche 4 Ko
4. Créer un fichier sur un dossier avec compression NTFS activée
5. Vérifier que la taille sur disque est inférieure à la taille logique

## Références

- [GetCompressedFileSizeW - Microsoft Docs](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getcompressedfilesizew)
- [NTFS Compression](https://learn.microsoft.com/en-us/windows/win32/fileio/file-compression-and-decompression)
- [File System Allocation Units](https://learn.microsoft.com/en-us/windows/win32/fileio/disk-management)
