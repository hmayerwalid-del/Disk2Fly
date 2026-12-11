# 🧪 Guide de Test Manuel - Stats de Refresh

## Préparation

### 1. Créer un dossier de test

```powershell
# Créer un dossier de test
$testDir = "C:\TestRefresh"
New-Item -Path $testDir -ItemType Directory -Force

# Créer quelques fichiers
1..10 | ForEach-Object {
    "Contenu initial fichier $_" | Out-File "$testDir\fichier$_.txt"
}

# Créer un sous-dossier
New-Item -Path "$testDir\sous_dossier" -ItemType Directory -Force
"Contenu sub" | Out-File "$testDir\sous_dossier\sub.txt"
```

### 2. Lancer l'application

```powershell
cd "c:\Users\PCS\Documents\ChatGPT\disque\DiskiFree\Disk2Fly"
python app.py
```

Ouvrir : http://127.0.0.1:8765

---

## 🧪 Test 1 : Scan Initial

### Actions
1. Dans l'interface, saisir : `C:\TestRefresh`
2. Cliquer sur "Nouveau scan"
3. Attendre la fin

### Résultat attendu
```
✅ Fichiers : 11
✅ Dossiers : 1
✅ Pas de stats de refresh (c'est un scan initial)
```

---

## 🧪 Test 2 : Modifier des fichiers

### Actions
```powershell
# Modifier 3 fichiers
"Contenu modifié !" | Out-File "C:\TestRefresh\fichier1.txt"
"Contenu modifié !" | Out-File "C:\TestRefresh\fichier2.txt"
"Contenu modifié !" | Out-File "C:\TestRefresh\fichier3.txt"
```

### Refresh
1. Cliquer sur "↻ Mise à jour rapide"
2. Observer pendant le scan

### Résultat attendu (pendant le scan)
```
✅ Badges visibles :
   [↻ Modifiés 3]

✅ Total fichiers : toujours 11
✅ État : "running"
```

### Résultat attendu (après le scan)
```
✅ Modal récapitulatif :
   ↻ 3 fichiers modifiés
   ＋ 0 fichiers ajoutés
   ✖ 0 fichiers supprimés
   → 8 fichiers inchangés
```

---

## 🧪 Test 3 : Supprimer des fichiers

### Actions
```powershell
# Supprimer 2 fichiers
Remove-Item "C:\TestRefresh\fichier4.txt"
Remove-Item "C:\TestRefresh\fichier5.txt"
```

### Refresh
1. Cliquer sur "↻ Mise à jour rapide"
2. Observer

### Résultat attendu (pendant)
```
✅ Badge visible :
   [✖ Supprimés 2]

✅ Total fichiers : passe à 9
```

### Résultat attendu (après)
```
✅ Modal :
   ↻ 0 fichiers modifiés
   ＋ 0 fichiers ajoutés
   ✖ 2 fichiers supprimés
   → 9 fichiers inchangés
```

### Vérification en base
```python
# Dans une console Python
import sqlite3
conn = sqlite3.connect("disk2fly.sqlite3")
result = conn.execute("SELECT COUNT(*) FROM entries WHERE sid=(SELECT MAX(id) FROM scans)").fetchone()
print(f"Fichiers en base : {result[0]}")
# Doit afficher : 10 (9 fichiers + 1 dossier racine)
```

---

## 🧪 Test 4 : Ajouter des fichiers

### Actions
```powershell
# Ajouter 3 nouveaux fichiers
"Nouveau 1" | Out-File "C:\TestRefresh\nouveau1.txt"
"Nouveau 2" | Out-File "C:\TestRefresh\nouveau2.txt"
"Nouveau 3" | Out-File "C:\TestRefresh\nouveau3.txt"
```

### Refresh
1. Cliquer sur "↻ Mise à jour rapide"

### Résultat attendu (pendant)
```
✅ Badge visible :
   [＋ Ajoutés 3]

✅ Total fichiers : passe à 12
```

### Résultat attendu (après)
```
✅ Modal :
   ↻ 0 fichiers modifiés
   ＋ 3 fichiers ajoutés
   ✖ 0 fichiers supprimés
   → 9 fichiers inchangés
```

---

## 🧪 Test 5 : Mix de tout

### Actions
```powershell
# Modifier 2
"Modif A" | Out-File "C:\TestRefresh\fichier6.txt"
"Modif B" | Out-File "C:\TestRefresh\fichier7.txt"

# Supprimer 1
Remove-Item "C:\TestRefresh\fichier8.txt"

# Ajouter 2
"Fresh 1" | Out-File "C:\TestRefresh\fresh1.txt"
"Fresh 2" | Out-File "C:\TestRefresh\fresh2.txt"
```

### Refresh
1. Cliquer sur "↻ Mise à jour rapide"

### Résultat attendu (pendant)
```
✅ Badges visibles :
   [↻ Modifiés 2]
   [＋ Ajoutés 2]
   [✖ Supprimés 1]

✅ Total fichiers : passe à 13
```

### Résultat attendu (après)
```
✅ Modal :
   ↻ 2 fichiers modifiés
   ＋ 2 fichiers ajoutés
   ✖ 1 fichiers supprimés
   → 10 fichiers inchangés

✅ Bouton "Voir les changements" → ouvre l'onglet Changes
```

---

## 🧪 Test 6 : Supprimer un dossier entier

### Actions
```powershell
# Supprimer le sous-dossier
Remove-Item "C:\TestRefresh\sous_dossier" -Recurse
```

### Refresh
1. Cliquer sur "↻ Mise à jour rapide"

### Résultat attendu
```
✅ Badge :
   [✖ Supprimés 2] (le dossier + son contenu)

✅ Total :
   - Dossiers : passe à 0
   - Fichiers : reste à 13

✅ Le sous_dossier et son contenu sont retirés de la base
```

---

## 🧪 Test 7 : Aucun changement

### Actions
```powershell
# Ne rien faire
```

### Refresh
1. Cliquer sur "↻ Mise à jour rapide"

### Résultat attendu
```
✅ Aucun badge pendant le scan
✅ Toast simple à la fin : "Aucun changement détecté"
✅ Pas de modal
```

---

## 🧪 Test 8 : Changement de type (fichier → dossier)

### Actions
```powershell
# Supprimer un fichier et créer un dossier du même nom
Remove-Item "C:\TestRefresh\fichier9.txt"
New-Item -Path "C:\TestRefresh\fichier9.txt" -ItemType Directory -Force
"Inside" | Out-File "C:\TestRefresh\fichier9.txt\inside.txt"
```

### Refresh
1. Cliquer sur "↻ Mise à jour rapide"

### Résultat attendu
```
✅ Badge :
   [✖ Supprimés 1] (ancien fichier)
   [＋ Ajoutés 2] (nouveau dossier + inside.txt)

✅ Le type est correctement mis à jour
✅ Pas d'erreur "type mismatch"
```

---

## 🧪 Test 9 : Modifier un gros fichier

### Actions
```powershell
# Créer un gros fichier
1..100000 | ForEach-Object { "Ligne $_" } | Out-File "C:\TestRefresh\gros.txt"
```

### Refresh initial
```
✅ Le fichier est ajouté
```

### Modifier le fichier
```powershell
1..200000 | ForEach-Object { "Ligne modifiée $_" } | Out-File "C:\TestRefresh\gros.txt"
```

### Refresh
```
✅ Badge : [↻ Modifiés 1]
✅ La nouvelle taille est correctement enregistrée
✅ Pas de duplication d'entrée
```

---

## 🧪 Test 10 : Performance (beaucoup de fichiers)

### Actions
```powershell
# Créer 500 fichiers
1..500 | ForEach-Object {
    "File $_" | Out-File "C:\TestRefresh\bulk_$_.txt"
}
```

### Scan initial
```
✅ Scan complet termine sans erreur
✅ Total : ~514 fichiers
```

### Modifier 50 fichiers
```powershell
1..50 | ForEach-Object {
    "Modified $_" | Out-File "C:\TestRefresh\bulk_$_.txt"
}
```

### Refresh
```
✅ Badge : [↻ Modifiés 50]
✅ Refresh plus rapide qu'un scan complet
✅ Pas d'erreur de mémoire ou timeout
✅ Les compteurs sont précis
```

---

## 📊 Checklist complète

### Backend
- [ ] Les fichiers modifiés sont UPDATE en base
- [ ] Les fichiers supprimés sont DELETE de la base
- [ ] Les nouveaux fichiers sont INSERT en base
- [ ] Les dossiers supprimés retirent tout leur contenu
- [ ] Les changements de type (fichier↔dossier) sont gérés
- [ ] Aucune entrée orpheline en base après refresh
- [ ] La table `pending` est bien nettoyée
- [ ] L'API `/api/job/{sid}` retourne `refresh_stats`

### Frontend
- [ ] Les badges s'affichent pendant le refresh
- [ ] Les badges disparaissent après le refresh
- [ ] Le modal s'affiche avec les bonnes stats
- [ ] Le bouton "Voir les changements" fonctionne
- [ ] Toast simple quand aucun changement
- [ ] Les couleurs des badges sont correctes
- [ ] Responsive (badges lisibles sur mobile)
- [ ] Pas d'erreur dans la console (F12)

### Performance
- [ ] Le refresh est plus rapide qu'un scan complet
- [ ] Pas de fuite mémoire (refresh répétés)
- [ ] Fonctionne avec des milliers de fichiers
- [ ] Les stats sont mises à jour en temps réel

---

## 🔧 Nettoyage après les tests

```powershell
# Supprimer le dossier de test
Remove-Item "C:\TestRefresh" -Recurse -Force

# Supprimer la base de test (optionnel)
Remove-Item "c:\Users\PCS\Documents\ChatGPT\disque\DiskiFree\Disk2Fly\disk2fly.sqlite3*"
```

---

## 📸 Screenshots attendus

### Pendant un refresh

```
┌───────────────────────────────────────────────────┐
│  C:\TestRefresh                     [↻ Mise à jour]│
│  ━━━━━━━━━━━━━━━━━━━━━━ 85%                     │
│                                                    │
│  Fichiers 13 · Dossiers 0 · Volume 2.1 Mo         │
│                                                    │
│  [↻ Modifiés 2] [＋ Ajoutés 2] [✖ Supprimés 1]   │
│                                                    │
│  C:\TestRefresh\fresh2.txt                        │
└───────────────────────────────────────────────────┘
```

### Modal de fin

```
╔══════════════════════════════════════╗
║                                       ║
║    ✓ Actualisation terminée           ║
║    Voici ce qui a changé             ║
║                                       ║
║  ┌─────────────────────────────────┐ ║
║  │  ↻ Fichiers modifiés        2  │ ║
║  │  ＋ Fichiers ajoutés         2  │ ║
║  │  ✖ Fichiers supprimés       1  │ ║
║  │  → Fichiers inchangés      10  │ ║
║  └─────────────────────────────────┘ ║
║                                       ║
║       [OK]  [Voir les changements →] ║
║                                       ║
╚══════════════════════════════════════╝
```

---

## ✅ Validation finale

Si tous les tests passent :
- ✅ Le système fonctionne parfaitement !
- ✅ Les fichiers modifiés sont MAJ
- ✅ Les fichiers supprimés sont retirés
- ✅ L'interface est claire et informative
- ✅ Prêt pour la production !

---

**Durée estimée des tests** : 15-20 minutes  
**Pré-requis** : Python 3.7+, PowerShell  
**Navigateur recommandé** : Chrome, Firefox, Edge
