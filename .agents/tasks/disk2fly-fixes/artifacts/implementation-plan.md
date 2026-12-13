# Plan d'Implémentation — Disk2Fly Corrections Complètes

**Projet** : Disk2Fly  
**Tâche** : Corrections techniques backend/frontend/responsive/a11y/i18n/tests  
**Base** : Document de design technique approuvé  
**Date** : 2025-01-XX

---

## Contexte d'exécution

**Technologies** :
- Backend : Python 3.13, Flask, SQLite
- Frontend : Vanilla JS, HTML5, CSS3 (pas de framework)
- Tests : pytest (backend), aucun framework frontend actuellement
- Build : aucun (pas de package.json, pas de build system)
- Lancement : `python app.py --open`
- Tests : `python -m pytest tests/ -q`

**Commandes de vérification** :
- Tests backend : `python -m pytest tests/ -v`
- Lancer serveur : `python app.py --port 8765`
- Accès interface : http://127.0.0.1:8765

**Fichiers principaux** :
- Backend : `app.py` (~3100 lignes)
- Frontend : `index.html` (~4000+ lignes HTML+CSS+JS inline)
- JS externe : `media/saved-scans-list.js` (~600 lignes)
- Tests : `tests/test_clair.py`, `tests/test_front_a11y.py`, `tests/test_refresh_tracking.py`

---

## Plan ordonné par dépendances

### PRIORITÉ 1 — Fiabilité & Fonctionnalités

- [ ] **1. Créer helper `createModal()` pour modales accessibles**
      
      Implémenter fonction JavaScript centralisée avec fermeture Escape, restauration focus, piège Tab.
      
      **Fichiers** : `index.html` (ajouter dans section `<script>` ligne ~875)
      
      **Vérifier** : Ouvrir console dev, taper `typeof createModal === 'function'` → doit retourner `true`. Pas de tests automatisés à ce stade (étape 24 les créera).

- [ ] **2. Refactorer les 5 modales existantes avec `createModal()`**
      
      Remplacer la création manuelle de modales dans `showRefreshSummary()`, `showComparisonModal()`, `compareGroup()`, comparaison historique, `confirmDialog()` par appels à `createModal()`.
      
      **Fichiers** : 
      - `index.html` lignes ~1415 (`showRefreshSummary`), ~2521 (`confirmDialog`), ~3098 (`compareGroup`), ~3710 (comparaison historique)
      - `media/saved-scans-list.js` ligne ~460 (`showComparisonModal`)
      
      **Vérifier** : Tester manuellement chaque modale (ouvrir, appuyer Escape → ferme, Tab × N → focus boucle, clic extérieur → ferme si souhaité). Focus restauré après fermeture.

- [ ] **3. Implémenter streaming CSV export complet (sans limite 25000)**
      
      Modifier `api_export_scan()` pour générer CSV ligne par ligne avec générateur Python, retourner `Response(generate_csv(), mimetype='text/csv')`.
      
      **Fichiers** : `app.py` ligne ~2684
      
      **Vérifier** : Créer scan avec >25000 entrées, appeler `/api/scan/export` → CSV contient TOUTES les lignes (vérifier `wc -l fichier.csv`).

- [ ] **4. Créer table `operations` et logger suppressions**
      
      Ajouter table dans SCHEMA (ligne ~40), créer fonction `log_operation(db, operation, ...)`, appeler depuis `api_delete()` après chaque suppression.
      
      **Fichiers** : `app.py` lignes ~40 (SCHEMA), ~2560 (`api_delete`), ~2904 (GET route), ~2994 (POST route stub à implémenter)
      
      **Vérifier** : Supprimer fichiers via UI, requête SQL `SELECT * FROM operations` → contient entrées avec `operation='delete'`, `success=1`, chemins corrects.

- [ ] **5. Enrichir `api_compare_scans()` : avertissement racines différentes + top dossiers**
      
      Ajouter champ `warnings[]` si `scan1.root != scan2.root`, calculer top 10 dossiers ajoutés et top 10 dossiers grossis (si même racine).
      
      **Fichiers** : `app.py` ligne ~2711
      
      **Vérifier** : Comparer 2 scans de racines différentes → response contient `warnings` avec message. Comparer 2 scans même racine → response contient `top_folders.added` et `top_folders.grown`.

- [ ] **6. Implémenter checkpoints périodiques dans `run_job()`**
      
      Appeler `save_checkpoint(db, job)` tous les 5000 fichiers ou toutes les 30 secondes dans la boucle de scan, et checkpoint final avant `status='done'`.
      
      **Fichiers** : `app.py` ligne ~700 (fonction `run_job`)
      
      **Vérifier** : Lancer scan d'un gros disque, interrompre en cours → requête `SELECT * FROM scan_checkpoints WHERE sid=X` contient au moins 1 ligne avec données intermédiaires.

- [ ] **7. Ajouter bouton "Cleanup old scans" + auto au démarrage**
      
      Créer fonction `cleanup_old_scans_on_startup()` appelée depuis `init_storage()`, ajouter bouton dans `media/saved-scans-list.js` avec confirmation.
      
      **Fichiers** : 
      - `app.py` ligne ~3200 (`init_storage`) et nouvelle fonction
      - `media/saved-scans-list.js` ligne ~130 (après footer, ajouter bouton + handler)
      
      **Vérifier** : Créer scan avec `auto_cleanup_date` passée non épinglé, redémarrer serveur → scan supprimé automatiquement. Cliquer bouton manuel → dialogue confirmation, scans >7j supprimés.

- [ ] **8. UI Notes : ajouter édition/affichage dans saved-scans-list**
      
      Ajouter bouton "Notes" dans actions de chaque scan, créer fonction `editNotes(scan)` avec modale `createModal()`, appeler `/api/scan/notes POST`.
      
      **Fichiers** : `media/saved-scans-list.js` lignes ~240 (bouton), ~290 (handler), nouvelle fonction `editNotes()`
      
      **Vérifier** : Cliquer bouton Notes → modale s'ouvre avec textarea, saisir texte, enregistrer → requête POST réussit, scan.notes mis à jour, indicateur 📝 affiché si notes présentes.

- [ ] **9. Protéger multi-disques : interrompre file si échec + indicateur**
      
      Modifier gestionnaire `#scanSelDisks` pour vérifier statut après chaque scan, arrêter si `stopped|interrupted|error`, afficher "Disque X/Y" dans `#ptxt`.
      
      **Fichiers** : `index.html` ligne ~1231
      
      **Vérifier** : Sélectionner 3 disques dont 1 inaccessible, lancer scan multi → s'arrête au disque en erreur, toast affiche "Scan interrompu sur [disque]. Arrêt de la file", `#ptxt` affiche "Disque 2/3".

---

### PRIORITÉ 2 — Responsive, Ergonomie & i18n

- [ ] **10. CSS responsive : Heatmap 2 colonnes <900px, 1 colonne <560px**
      
      Remplacer style inline `grid-template-columns:repeat(5,...)` par classe `.heatmap-cards`, ajouter media queries dans `<style>`.
      
      **Fichiers** : `index.html` ligne ~3632 (HTML), ligne ~200 (CSS)
      
      **Vérifier** : Redimensionner navigateur à 800px largeur → Heatmap affiche 2 colonnes. À 480px → 1 colonne. Pas de débordement horizontal.

- [ ] **11. Sidebar filtres en tiroir repliable <900px avec overlay**
      
      Ajouter bouton toggle mobile `#sidebarToggle`, classes `.sidebar.show` + `.sidebar-overlay`, fonction `toggleSidebar()` + `updateSidebarResponsive()`.
      
      **Fichiers** : `index.html` ligne ~780 (HTML bouton), ~220 (CSS), ~1050 (JS)
      
      **Vérifier** : À <900px, sidebar cachée par défaut, bouton visible. Cliquer bouton → sidebar slide depuis gauche avec overlay. Cliquer overlay ou Escape → sidebar se ferme.

- [ ] **12. Badge compteur filtres actifs sur bouton toggle sidebar**
      
      Implémenter fonction `countActiveFilters()`, afficher badge `#filterBadge` si >0 filtres actifs.
      
      **Fichiers** : `index.html` JS ligne ~1050
      
      **Vérifier** : Activer 3 filtres (exclusions, dates, tailles) à <900px → badge affiche "3". Désactiver tous → badge caché.

- [ ] **13. Treemap/Heatmap recalcul au resize avec debounce**
      
      Remplacer `addEventListener('resize', closeMenu)` par handler debounced qui appelle `renderTreemap()` / `renderHeatmap()` selon vue active, ajouter `ResizeObserver` sur `#tm`.
      
      **Fichiers** : `index.html` lignes ~1039 (resize handler), ~3470 (`tmSquarify` pour calcul dynamique)
      
      **Vérifier** : Afficher Treemap, redimensionner fenêtre → Treemap se recalcule après 300ms. Pas de débordement, coordonnées correctes.

- [ ] **14. Champ recherche dans saved-scans-list**
      
      Ajouter input search dans header, implémenter filtre par `scan.root`, `scan.status`, `scan.notes`.
      
      **Fichiers** : `media/saved-scans-list.js` ligne ~105 (HTML input), fonction `renderScans()` pour filtrage
      
      **Vérifier** : Taper "C:" dans recherche → seuls scans avec root contenant "C:" affichés. Recherche insensible à la casse.

- [ ] **15. Afficher files/bytes sur 1 ligne sans mode détail**
      
      Modifier `renderScanItem()` pour toujours afficher `files · bytes` dans `.saved-scan-meta`, garder mode détail optionnel pour `folders`.
      
      **Fichiers** : `media/saved-scans-list.js` ligne ~240
      
      **Vérifier** : Ouvrir menu saved scans → chaque scan affiche "X fichiers · Y Go" sur 1 ligne, sans activer mode détail.

- [ ] **16. Ajouter ~170 attributs data-i18n manquants dans index.html**
      
      Identifier tous les textes hardcodés français (filtres, colonnes, dialogues, 13 vues), ajouter `data-i18n="cle"` sur chaque élément.
      
      **Fichiers** : `index.html` lignes multiples (~600-3800)
      
      **Vérifier** : Chercher textes français dans HTML → tous ont `data-i18n` ou sont dynamiques. `grep -n 'Exclusions\|Filtrer\|Colonnes' index.html` → chaque occurrence a attribut.

- [ ] **17. Traduire saved-scans-list.js (~40 clés)**
      
      Remplacer textes hardcodés par appels `t('cle', 'fallback')`, ajouter `data-i18n` dans HTML généré dynamiquement, appeler `translateUI()` après création.
      
      **Fichiers** : `media/saved-scans-list.js` lignes ~100-500
      
      **Vérifier** : Basculer langue en anglais, ouvrir menu saved scans → textes traduits (actions, statuts, messages).

- [ ] **18. Compléter translations.json avec clés manquantes**
      
      Ajouter clés pour saved-scans-list (pin, compare, export, notes, statuts), vérifier 219 clés complètes pour fr/en/ar.
      
      **Fichiers** : `translations.json`
      
      **Vérifier** : Charger `/translations.json` → contient au moins 219 clés par langue. Toutes les clés `data-i18n` de index.html existent dans JSON.

- [ ] **19. Test manuel i18n : basculer fr/en/ar et vérifier traduction complète**
      
      Basculer entre les 3 langues, parcourir toutes les vues (Dashboard, Treemap, Extensions, etc.), vérifier aucun texte français résiduel.
      
      **Fichiers** : N/A (test manuel)
      
      **Vérifier** : En anglais, tous libellés traduits. En arabe, direction RTL correcte, tous libellés traduits. Aucun "Exclusions", "Filtrer", etc. en français visible.

---

### PRIORITÉ 3 — Qualité & Nettoyage

- [ ] **20. Migrer tests : X-Clair-Token → X-Disk2Fly-Token**
      
      Remplacer dans tous les fichiers tests `CLAIR_PERMANENT` → `DISK2FLY_PERMANENT`, `X-Clair-Token` → `X-Disk2Fly-Token`, `ClairTest` → `Disk2FlyTest`.
      
      **Fichiers** : `tests/test_clair.py`, `tests/test_front_a11y.py`, `tests/test_refresh_tracking.py`
      
      **Vérifier** : `python -m pytest tests/ -v` → 0 erreurs de token 403, classes renommées correctement.

- [ ] **21. Mettre à jour sélecteurs DOM dans test_front_a11y.py**
      
      Remplacer anciens sélecteurs par nouveaux (`#bStart`, `#bRefresh`, `#bPause`, `#bStop`, `#rootPath`), vérifier correspondance avec index.html actuel.
      
      **Fichiers** : `tests/test_front_a11y.py`
      
      **Vérifier** : `python -m pytest tests/test_front_a11y.py -v` → tests passent, pas d'erreur "element not found".

- [ ] **22. Créer test_modals_a11y.py avec Selenium/Playwright**
      
      Nouveau fichier testant : Escape ferme modale, Tab boucle sur éléments focusables, focus restauré après fermeture.
      
      **Fichiers** : `tests/test_modals_a11y.py` (nouveau)
      
      **Vérifier** : `python -m pytest tests/test_modals_a11y.py -v` → tous tests passent. Si Selenium non disponible, marquer test comme `@pytest.mark.skip(reason="Selenium required")`.

- [ ] **23. Créer test_responsive.py vérifiant sidebar et heatmap**
      
      Nouveau fichier testant : sidebar cachée <900px, heatmap 2 colonnes <900px, 1 colonne <560px.
      
      **Fichiers** : `tests/test_responsive.py` (nouveau)
      
      **Vérifier** : `python -m pytest tests/test_responsive.py -v` → tests passent ou skipped si Selenium absent.

- [ ] **24. Lancer suite tests complète et corriger échecs**
      
      Exécuter `python -m pytest tests/ -v`, corriger tout échec résiduel (sélecteurs, assertions, timeouts).
      
      **Fichiers** : `tests/*.py`
      
      **Vérifier** : `python -m pytest tests/ -q` → au moins 90% de réussite (objectif 100% mais acceptable si nouveaux tests Selenium skip).

- [ ] **25. Nettoyer dépôt : archiver fichiers morts**
      
      Créer dossier `_archive/`, déplacer fichiers obsolètes (7index.html, app_patch.py, *.backup-*, Lancer-Clair.bat, media/corrections.js*), ajouter à .gitignore.
      
      **Fichiers** : racine du projet, `media/`
      
      **Vérifier** : `ls _archive/` → contient tous fichiers obsolètes. `git status` → fichiers archivés non trackés. Projet propre sans backups à la racine.

- [ ] **26. Renommer références Clair → Disk2Fly dans commentaires**
      
      Rechercher occurrences "Clair" dans `app.py`, `README.md`, commentaires, renommer en Disk2Fly (sauf dans noms historiques de variables si refactor trop risqué).
      
      **Fichiers** : `app.py`, `README.md`, commentaires divers
      
      **Vérifier** : `grep -ri "clair" --include="*.py" --include="*.md" .` → aucune occurrence Clair dans nouveaux commentaires (sauf legacy OK).

---

## Digest des fichiers touchés

### Backend (app.py)

#### SCHEMA (ligne ~40)
**Bloc actuel** :
```python
CREATE TABLE IF NOT EXISTS scans(...
CREATE TABLE IF NOT EXISTS entries(...
```
**Modifications** : Ajouter `CREATE TABLE operations(...)` après `scan_checkpoints`.
**Tests** : Vérifier table existe après `init_storage()`.
**Vérification aujourd'hui** : Table `operations` n'existe pas dans schema actuel.

#### api_export_scan (ligne ~2684)
**Signature** : `@app.route('/api/scan/export', methods=['POST'])`
**Bloc** : `entries = db.execute(...).fetchall()` avec `LIMIT 25000`
**Modification** : Remplacer par générateur CSV streaming.
**Tests** : Export >25000 lignes, vérifier CSV complet.
**Vérification** : Limite 25000 appliquée actuellement, pas de streaming.

#### api_compare_scans (ligne ~2711)
**Signature** : `@app.route('/api/scan/compare', methods=['POST'])`
**Bloc** : Retour basique `files_diff`, `bytes_diff`
**Modification** : Ajouter `warnings[]` si racines différentes, `top_folders` si même racine.
**Tests** : Comparer scans différentes racines → warning présent.
**Vérification** : Pas de warnings ni top_folders aujourd'hui.

#### run_job (ligne ~700)
**Signature** : `def run_job(job: Job):`
**Bloc** : Boucle `for root, dirs, files in os.walk(...)`
**Modification** : Appeler `save_checkpoint(db, job)` tous les 5000 fichiers ou 30s.
**Tests** : Scan interrompu → table `scan_checkpoints` contient données.
**Vérification** : `save_checkpoint()` défini ligne ~294 mais jamais appelé.

#### init_storage (ligne ~3200)
**Signature** : `def init_storage():`
**Bloc** : Création tables, indices
**Modification** : Appeler `cleanup_old_scans_on_startup()` à la fin.
**Tests** : Redémarrage avec scans expirés → suppression automatique.
**Vérification** : Pas de cleanup automatique aujourd'hui.

#### api_delete (ligne ~2560)
**Signature** : `@app.route('/api/delete', methods=['POST'])`
**Bloc** : Appel `move_to_trash_universal(paths)`
**Modification** : Logger chaque suppression dans table `operations`.
**Tests** : Supprimer fichiers → table operations contient entrées.
**Vérification** : Pas de logging aujourd'hui.

### Frontend (index.html)

#### Section <script> helper createModal (ligne ~875)
**Bloc** : Fonctions utilitaires JS
**Modification** : Ajouter fonction `createModal({ content, onClose, trapFocus })`.
**Tests** : Console `typeof createModal` → 'function'.
**Vérification** : Fonction n'existe pas aujourd'hui.

#### showRefreshSummary (ligne ~1415)
**Signature** : `function showRefreshSummary(data)`
**Bloc** : Création manuelle modale
**Modification** : Utiliser `createModal()`.
**Tests** : Ouvrir modale refresh → Escape ferme, Tab boucle.
**Vérification** : Pas de Escape ni piège Tab aujourd'hui.

#### confirmDialog (ligne ~2521)
**Signature** : `function confirmDialog({ title, message, ... })`
**Bloc** : Modale déjà partiellement a11y
**Modification** : Uniformiser avec `createModal()`.
**Tests** : Toutes fonctionnalités préservées.
**Vérification** : A déjà Escape et focus, à uniformiser.

#### compareGroup (ligne ~3098)
**Signature** : Fonction inline dans handler
**Bloc** : `modal.className = 'modal show'`
**Modification** : Utiliser `createModal()`.
**Tests** : Escape ferme, Tab boucle.
**Vérification** : Pas de Escape aujourd'hui.

#### Comparaison historique (ligne ~3710)
**Bloc** : Création modale dans handler
**Modification** : Utiliser `createModal()`.
**Tests** : Escape ferme, Tab boucle.
**Vérification** : Pas de Escape aujourd'hui.

#### Multi-disques scanSelDisks (ligne ~1231)
**Signature** : `byId('scanSelDisks').onclick = async () => { ... }`
**Bloc** : Boucle `for (const d of sel) await runScan('full', d.root);`
**Modification** : Vérifier statut après chaque scan, break si erreur, afficher "Disque X/Y".
**Tests** : Scan multi avec erreur → arrêt file.
**Vérification** : Continue sur erreurs aujourd'hui.

#### CSS Heatmap (ligne ~3632 HTML + ~200 CSS)
**Bloc HTML** : `<div class="heatmap-cards" style="grid-template-columns:repeat(5,...)">` 
**Modification** : Supprimer style inline, ajouter media queries CSS.
**Tests** : Resize à 800px → 2 colonnes, 480px → 1 colonne.
**Vérification** : 5 colonnes hardcodées aujourd'hui.

#### Sidebar filtres (ligne ~780 HTML + ~220 CSS + ~1050 JS)
**Bloc** : `.sidebar` toujours visible
**Modification** : Ajouter bouton toggle, classes `.show`, overlay, handlers.
**Tests** : <900px sidebar cachée, toggle fonctionne.
**Vérification** : Toujours visible aujourd'hui.

#### Resize handler (ligne ~1039)
**Bloc** : `addEventListener('resize', closeMenu)`
**Modification** : Ajouter debounce, appeler render treemap/heatmap.
**Tests** : Resize fenêtre → recalcul après 300ms.
**Vérification** : Pas de recalcul aujourd'hui.

#### Attributs data-i18n (lignes multiples ~600-3800)
**Blocs** : Textes hardcodés français dans HTML
**Modification** : Ajouter `data-i18n="cle"` sur ~170 éléments.
**Tests** : Vérifier aucun texte français sans attribut.
**Vérification** : Seulement 25 data-i18n aujourd'hui.

### JS externe (media/saved-scans-list.js)

#### showComparisonModal (ligne ~460)
**Signature** : `function showComparisonModal(comparison)`
**Bloc** : Création modale manuelle
**Modification** : Utiliser `createModal()`.
**Tests** : Escape ferme, Tab boucle.
**Vérification** : Escape partiel, pas de piège Tab.

#### createSavedScansList header (ligne ~105)
**Bloc** : HTML header avec boutons
**Modification** : Ajouter input search `#savedSearch`.
**Tests** : Recherche filtre scans.
**Vérification** : Pas de recherche aujourd'hui.

#### renderScanItem (ligne ~240)
**Bloc** : HTML item scan
**Modifications** : 
1. Ajouter bouton Notes
2. Toujours afficher files/bytes
**Tests** : Bouton visible, notes fonctionnent, files/bytes affichés.
**Vérification** : Pas de bouton notes, files/bytes cachés en mode simple.

#### Bouton cleanup (ligne ~130)
**Bloc** : Footer saved-scans
**Modification** : Ajouter bouton "Nettoyer anciennes (>7j)".
**Tests** : Clic → confirmation, scans >7j supprimés.
**Vérification** : Pas de bouton cleanup aujourd'hui.

#### Traductions (lignes ~100-500)
**Blocs** : Textes hardcodés français
**Modification** : Remplacer par `t('cle', 'fallback')`, ajouter data-i18n.
**Tests** : Basculer langue → textes traduits.
**Vérification** : 0 data-i18n aujourd'hui.

### Fichiers JSON

#### translations.json
**Bloc** : 219 clés × 3 langues
**Modification** : Ajouter clés manquantes saved-scans-list.
**Tests** : Vérifier 219+ clés complètes.
**Vérification** : 219 clés existantes, manque saved-scans.

### Tests

#### tests/test_clair.py (ligne ~25)
**Bloc** : `os.environ["CLAIR_PERMANENT"] = "1"`, `class ClairTest`
**Modification** : Renommer en `DISK2FLY_PERMANENT`, `Disk2FlyTest`, `X-Disk2Fly-Token`.
**Tests** : pytest sans erreurs token.
**Vérification** : Anciens noms aujourd'hui, 153 failed.

#### tests/test_front_a11y.py
**Bloc** : Sélecteurs DOM obsolètes
**Modification** : Mettre à jour IDs (#bStart, #bRefresh, etc.).
**Tests** : pytest passe.
**Vérification** : Sélecteurs obsolètes, échecs.

#### tests/test_modals_a11y.py (nouveau)
**Contenu** : Tests Selenium modales
**Tests** : pytest passe ou skip si Selenium absent.
**Vérification** : Fichier n'existe pas.

#### tests/test_responsive.py (nouveau)
**Contenu** : Tests Selenium responsive
**Tests** : pytest passe ou skip.
**Vérification** : Fichier n'existe pas.

---

## Commandes de build/test projet

**Lancer serveur** :
```powershell
python app.py --port 8765 --open
```

**Tests backend** :
```powershell
python -m pytest tests/ -v
```

**Tests backend rapides** :
```powershell
python -m pytest tests/ -q
```

**Tests spécifiques** :
```powershell
python -m pytest tests/test_clair.py -v
python -m pytest tests/test_modals_a11y.py -v  # après création
```

**Vérifier fichiers obsolètes** :
```powershell
Get-ChildItem -Path . -Filter "*.backup-*" | Select-Object Name
Get-ChildItem -Path . -Filter "7index.html" | Select-Object Name
```

**Archiver fichiers** :
```powershell
New-Item -ItemType Directory -Path "_archive" -Force
Move-Item -Path "7index.html","app_patch.py","Lancer-Clair.bat" -Destination "_archive/"
Move-Item -Path "*.backup-*" -Destination "_archive/backups/" -Force
```

---

## Notes d'implémentation

1. **Ordre strict** : Les étapes 1-2 (createModal + refactor modales) doivent être complètes avant étape 8 (UI Notes) qui utilise createModal.

2. **Tests automatisés limités** : Pas de framework frontend test actuellement. Étapes 22-23 créent tests Selenium optionnels (skip si absent). Validation principalement manuelle.

3. **i18n manuel** : Étapes 16-18 nécessitent identification minutieuse de tous textes hardcodés. Utiliser `grep -n "Exclusions\|Filtrer\|Trier" index.html` pour trouver occurrences.

4. **Pas de breaking changes** : Toutes modifications sont additives ou corrections. Base de données migrée automatiquement (nouvelles tables/colonnes).

5. **Responsive CSS-only** : Pas de JS framework responsive. Media queries CSS pures + JS pour sidebar toggle.

6. **Vérification continue** : Après chaque étape, lancer `python app.py` et tester manuellement la fonctionnalité modifiée. Tests automatisés en fin (étape 24).

---

## Plan produit par l'agent de planification
Date : 2025-01-XX  
Source : Document de design technique approuvé + exploration codebase  
Statut : Prêt pour implémentation
