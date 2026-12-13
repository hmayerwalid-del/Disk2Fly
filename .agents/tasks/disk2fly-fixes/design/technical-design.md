# Document de Design Technique — Disk2Fly
## Corrections & Améliorations Complètes

**Version** : 1.0  
**Date** : 2024-01-XX  
**Projet** : Disk2Fly (anciennement Clair)  
**Auteur** : Design Subagent

---

## Table des matières

1. [Vue d'ensemble](#1-vue-densemble)
2. [Architecture actuelle](#2-architecture-actuelle)
3. [Priorité 1 — Fiabilité & Fonctionnalités](#3-priorité-1--fiabilité--fonctionnalités)
4. [Priorité 2 — Responsive, Ergonomie & i18n](#4-priorité-2--responsive-ergonomie--i18n)
5. [Priorité 3 — Qualité & Nettoyage](#5-priorité-3--qualité--nettoyage)
6. [Stratégie de migration](#6-stratégie-de-migration)
7. [Plan de validation](#7-plan-de-validation)
8. [Risques & mitigation](#8-risques--mitigation)

---

## 1. Vue d'ensemble

### 1.1 Contexte

Disk2Fly est une application web d'analyse de disques avec :
- **Backend** : Flask (app.py ~3100 lignes) + SQLite
- **Frontend** : Vanilla JS (index.html ~4000+ lignes) + CSS intégré
- **Dépendances** : Python 3.8+, tkinter (optionnel pour sélecteur de dossiers)
- **Base de données** : SQLite avec tables `scans`, `entries`, `pending`, `baseline`, `history`, `scan_checkpoints`

L'audit technique a révélé :
- **Backend** : fonctions stub non implémentées, checkpoints non utilisés, troncature CSV silencieuse
- **Frontend** : i18n 90% manquante (25/219 clés), responsive cassé <900px, modales non a11y-conformes
- **Tests** : 153 failed (ancien token X-Clair-Token), 3 passed, 44 errors
- **Dépôt** : fichiers morts accumulés

### 1.2 Objectifs du design

Ce document décrit l'approche technique pour résoudre tous les problèmes identifiés en 3 priorités :

1. **Fiabilité & fonctionnalités** (P1) : modales a11y, multi-disques, export CSV, fonctions backend
2. **Responsive, ergonomie & i18n** (P2) : traductions complètes, responsive <900px, UX améliorée
3. **Qualité & nettoyage** (P3) : tests mis à jour, dépôt nettoyé

### 1.3 Contraintes

- **Rétrocompatibilité** : ne pas casser les fonctionnalités existantes
- **Navigateurs modernes** : ES6+ (Chrome/Edge/Firefox/Safari récents)
- **Style visuel** : préserver le design 3D "capsule" actuel
- **Tests** : tous les tests doivent passer après corrections

---

## 2. Architecture actuelle

### 2.1 Stack technique

**Backend (app.py)**
```
Flask HTTP Server (ThreadingHTTPServer)
├── SQLite database (disk2fly.sqlite3)
│   ├── scans: métadonnées des analyses
│   ├── entries: fichiers/dossiers indexés
│   ├── pending: file d'attente de scan
│   ├── baseline: comparaison refresh
│   ├── history: snapshots temporels
│   └── scan_checkpoints: points de reprise
├── Token-based security (X-Disk2Fly-Token)
├── CORS + Host validation
└── API REST endpoints (~40 routes)
```

**Frontend (index.html + media/)**
```
index.html (~4000 lignes)
├── CSS intégré (design system "capsule 3D")
├── Vanilla JS (~2500 lignes)
│   ├── Gestion de scan (runScan, pollProgress)
│   ├── 13 onglets/vues (Dashboard, Treemap, Extensions, etc.)
│   ├── Treemap/Heatmap (tmSquarify)
│   └── Favoris, comparaison, export
└── media/saved-scans-list.js (~600 lignes)
    └── Liste analyses sauvegardées
```

**Traductions (translations.json)**
- 219 clés × 3 langues (fr, en, ar)
- Chargement : `getJson('/translations.json')`
- Application : fonction `translateUI()` (ligne ~875)

### 2.2 Flux de scan

```
1. User clicks "Analyser"
   ↓
2. POST /api/scan {root, mode, exclude}
   ↓
3. Backend creates scan in DB (status='queued')
   ↓
4. Worker thread processes scan (run_job)
   ├── Scan filesystem recursively
   ├── Insert into entries table
   ├── Update pending queue
   └── Save checkpoints (si appelé)
   ↓
5. Frontend polls GET /api/scan/{jobId}
   ↓
6. Display results in tabs (Treemap, Explorer, etc.)
```

### 2.3 Modales actuelles

**Modales présentes dans index.html :**
1. `confirmDialog()` (ligne ~2521) — confirmation de suppression ✓ a11y
2. `showRefreshSummary()` (ligne ~1415) — résumé actualisation ✗ pas de Escape
3. `showComparisonModal()` (saved-scans-list.js ligne ~460) — comparaison scans ✗ pas de piège Tab
4. `compareGroup()` (index.html ligne ~3098) — comparaison groupe ✗ pas de Escape
5. Comparaison historique (ligne ~3710) — ✗ pas de Escape

**Problème** : seul `confirmDialog` a fermeture Escape et restauration focus

### 2.4 État de l'i18n

**Actuellement traduit** (25 occurrences data-i18n) :
- Hero (titre, sous-titre)
- Boutons principaux (analyser, pause, stop)
- 13 onglets
- Quelques labels

**Non traduit** (~194 clés restantes) :
- Filtres (exclusions, tri)
- Colonnes de tableau
- Dialogues (confirmation, erreurs)
- Menu saved-scans-list (0 data-i18n)
- 13 vues complètes (doublons, nettoyage, etc.)

---

## 3. Priorité 1 — Fiabilité & Fonctionnalités

### 3.1 Modales 100% conformes a11y

**Objectif** : Toutes les modales doivent avoir fermeture Escape, restauration focus, piège Tab.

#### 3.1.1 Approche technique

**Créer un helper commun `createModal(options)`** :

```javascript
/**
 * Crée une modale accessible avec gestion clavier complète.
 * @param {Object} options
 * @param {string} options.content - HTML de la modale
 * @param {Function} [options.onClose] - Callback à la fermeture
 * @param {boolean} [options.trapFocus=true] - Piéger le focus
 * @returns {Object} {element, close, focusFirst}
 */
function createModal({ content, onClose, trapFocus = true }) {
  const prevFocus = document.activeElement;
  
  const modal = document.createElement('div');
  modal.className = 'modal show';
  modal.setAttribute('role', 'dialog');
  modal.setAttribute('aria-modal', 'true');
  modal.innerHTML = content;
  
  // Collecte des éléments focusables
  const getFocusable = () => {
    return Array.from(modal.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    )).filter(el => !el.disabled && el.offsetParent !== null);
  };
  
  // Gestion Escape
  const onKeyDown = (e) => {
    if (e.key === 'Escape') {
      e.stopPropagation();
      close();
    }
    
    // Piège Tab
    if (trapFocus && e.key === 'Tab') {
      const focusable = getFocusable();
      if (focusable.length === 0) return;
      
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
  };
  
  const close = () => {
    document.removeEventListener('keydown', onKeyDown, true);
    modal.remove();
    prevFocus?.focus?.();
    onClose?.();
  };
  
  document.addEventListener('keydown', onKeyDown, true);
  document.body.appendChild(modal);
  
  const focusFirst = () => {
    const focusable = getFocusable();
    if (focusable.length > 0) focusable[0].focus();
  };
  
  return { element: modal, close, focusFirst };
}
```

#### 3.1.2 Refactoring des modales existantes

**1. `showRefreshSummary()` (ligne ~1415)**
- Remplacer création manuelle par `createModal()`
- Ajouter piège Tab et fermeture Escape
- Bouton "Fermer" focus par défaut

**2. `showComparisonModal()` (saved-scans-list.js ligne ~460)**
- Utiliser `createModal()`
- Ajouter piège Tab (actuellement seulement Escape)

**3. `compareGroup()` (ligne ~3098)**
- Remplacer `modal.className = 'modal show'` par `createModal()`
- Ajouter Escape et piège Tab

**4. Comparaison historique (ligne ~3710)**
- Même approche que `compareGroup()`

**5. `confirmDialog()` (ligne ~2521)**
- Déjà conforme, mais utiliser `createModal()` pour uniformiser

#### 3.1.3 Validation

**Tests manuels a11y** :
1. Ouvrir modale → focus premier élément ✓
2. Appuyer Escape → modale se ferme, focus restauré ✓
3. Tab/Shift+Tab → boucle sur éléments focusables ✓
4. Clic extérieur → modale se ferme (si souhaité) ✓

**Tests automatisés** (test_front_a11y.py à créer) :
```python
def test_modal_escape_key():
    # Ouvrir modale refresh summary
    # Simuler Escape
    # Vérifier modale fermée
    
def test_modal_focus_trap():
    # Ouvrir modale avec 3 boutons
    # Tab × 3 → focus boucle au premier
    # Shift+Tab × 3 → focus boucle au dernier
```

---

### 3.2 Protéger multi-disques et export CSV

#### 3.2.1 Multi-disques : interrompre la file si échec

**Problème actuel** (ligne 1231-1241 `#scanSelDisks`) :
```javascript
for (const d of sel) {
  await runScan('full', d.root);  // continue même si erreur
}
```

**Solution** : vérifier le statut après chaque scan

**Fichier** : `index.html` ligne ~1231

**Code à remplacer** :
```javascript
// AVANT
byId('scanSelDisks').onclick = async () => {
  const sel = disksCache.filter((d) => byId('dchk' + d.root).checked);
  if (!sel.length) { toast('Aucun disque sélectionné.'); return; }
  closeMenu();
  for (const d of sel) await runScan('full', d.root);
  toast(`${sel.length} disques scannés.`);
};
```

**Code après** :
```javascript
byId('scanSelDisks').onclick = async () => {
  const sel = disksCache.filter((d) => byId('dchk' + d.root).checked);
  if (!sel.length) { toast('Aucun disque sélectionné.'); return; }
  
  closeMenu();
  
  let completed = 0;
  for (let i = 0; i < sel.length; i++) {
    const d = sel[i];
    
    // Indicateur "Disque X/Y" dans #ptxt
    const ptxt = byId('ptxt');
    if (ptxt) {
      ptxt.innerHTML = `<strong>Disque ${i + 1}/${sel.length}</strong> : ${esc(d.root)}`;
    }
    
    try {
      const result = await runScan('full', d.root);
      
      // Vérifier le statut final
      if (result && ['stopped', 'interrupted', 'error'].includes(result.status)) {
        toast(`⚠️ Scan interrompu sur ${d.root}. Arrêt de la file.`);
        break;
      }
      
      completed++;
    } catch (err) {
      toast(`❌ Erreur sur ${d.root} : ${err.message}. Arrêt de la file.`);
      break;
    }
  }
  
  toast(`${completed}/${sel.length} disque(s) scanné(s).`);
};
```

**Modification de `runScan()`** : retourner le résultat final

```javascript
// À la fin de runScan(), ligne ~1200
async function runScan(mode = 'full', path = null) {
  // ... code existant ...
  
  // Attendre la fin du scan
  const finalState = await new Promise((resolve) => {
    const interval = setInterval(async () => {
      const st = await getJson('/api/scan/' + jobId);
      if (!['running', 'queued', 'paused'].includes(st.status)) {
        clearInterval(interval);
        resolve(st);
      }
    }, 1000);
  });
  
  return finalState;  // ← AJOUTER CE RETOUR
}
```

#### 3.2.2 Export CSV : exposer troncature

**Problème** : `api_export_scan()` (app.py ligne 2684) applique `LIMIT 25000` sans avertir.

**Solution** : retourner `truncated: true` + `total_entries` ou streamer sans limite.

**Choix de design** : **Streamer le CSV complet** (meilleure UX, pas de limite arbitraire)

**Fichier** : `app.py` ligne ~2684

**Approche 1 : Streaming CSV (recommandé)**

```python
@app.route('/api/scan/export', methods=['POST'])
def api_export_scan():
    """Export CSV complet en streaming (pas de limite 25000)."""
    guard()
    body = get_json_body()
    scan_id = body.get('scanId')
    
    if not scan_id:
        raise ApiError(400, "Missing scanId")
    
    with closing(connect()) as db:
        scan = db.execute("SELECT id, root FROM scans WHERE id=?", (scan_id,)).fetchone()
        if not scan:
            raise ApiError(404, "Scan not found")
        
        sid = scan['id']
        root = scan['root']
        
        def generate_csv():
            """Générateur CSV ligne par ligne."""
            # En-tête BOM UTF-8 + headers
            yield '\ufeff'
            yield 'Nom;Chemin;Taille (octets);Type;Modifié;Créé\r\n'
            
            # Curseur en streaming pour ne pas charger tout en RAM
            cursor = db.execute("""
                SELECT name, parent, size, fl, mt, ct 
                FROM entries 
                WHERE sid=? 
                ORDER BY parent, name COLLATE NOCASE
            """, (sid,))
            
            paths_cache = {}  # Cache pour reconstruire chemins
            
            for row in cursor:
                name = row['name']
                parent = row['parent']
                size = row['size']
                is_dir = row['fl'] & FL_DIR
                mt = fmt_ts(row['mt']) or ''
                ct = fmt_ts(row['ct']) or ''
                
                # Reconstruire chemin complet
                if parent in paths_cache:
                    full_path = paths_cache[parent] + '\\' + name
                else:
                    full_path = name  # Racine
                
                paths_cache[row['id']] = full_path if 'id' in row.keys() else full_path
                
                # Échapper CSV
                def csv_escape(v):
                    return '"' + str(v).replace('"', '""') + '"'
                
                type_str = 'Dossier' if is_dir else 'Fichier'
                
                line = ';'.join([
                    csv_escape(name),
                    csv_escape(full_path),
                    str(size),
                    type_str,
                    csv_escape(mt),
                    csv_escape(ct)
                ]) + '\r\n'
                
                yield line
        
        # Réponse streaming
        from flask import Response
        filename = f"scan-{scan_id}-{int(time.time())}.csv"
        headers = {
            'Content-Type': 'text/csv; charset=utf-8',
            'Content-Disposition': f'attachment; filename="{filename}"'
        }
        
        return Response(generate_csv(), headers=headers)
```

**Approche 2 : Retourner indicateur truncated (alternative)**

Si streaming trop complexe :

```python
# Ligne ~2684
entries_query = """
    SELECT name, parent, size, fl, mt, ct 
    FROM entries 
    WHERE sid=? 
    ORDER BY parent, name COLLATE NOCASE
"""

# Compter total AVANT LIMIT
total_count = db.execute(
    "SELECT COUNT(*) as cnt FROM entries WHERE sid=?", 
    (sid,)
).fetchone()['cnt']

# Appliquer LIMIT seulement si nécessaire
limit = 25000
truncated = total_count > limit
entries = db.execute(entries_query + f" LIMIT {limit}", (sid,)).fetchall()

return {
    'success': True,
    'data': {
        'scan': dict(scan),
        'entries': [dict(e) for e in entries],
        'truncated': truncated,
        'total_entries': total_count,
        'returned_entries': len(entries)
    }
}
```

**Frontend** : afficher avertissement si truncated

```javascript
// saved-scans-list.js ligne ~445
if (data.truncated) {
  showMsg(`⚠️ Export limité à ${data.returned_entries} / ${data.total_entries} entrées`);
}
```

**Choix final** : **Approche 1 (streaming)** pour éviter toute limite.

---

### 3.3 Finaliser fonctions backend sans UI

#### 3.3.1 Notes : ajouter édition/affichage

**Route existante** : `POST /api/scan/notes` (app.py ligne 3046)

**Problème** : route fonctionne mais pas d'UI

**Solution** : ajouter champ notes dans saved-scans-list.js

**Fichier** : `media/saved-scans-list.js`

**1. Ajouter bouton "Notes" dans actions**

```javascript
// Ligne ~240 dans renderScanItem()
<button type="button" class="saved-scan-notes" title="Modifier les notes" aria-label="Notes">
  <svg aria-hidden="true"><use href="#i-edit"/></svg>
</button>
```

**2. Ajouter gestionnaire d'événement**

```javascript
// Ligne ~290 après attachEvents
$('.saved-scan-notes', item)?.addEventListener('click', (e) => {
  e.stopPropagation();
  editNotes(scan);
});
```

**3. Créer fonction `editNotes()`**

```javascript
async function editNotes(scan) {
  const currentNotes = scan.notes || '';
  
  const modal = createModal({
    content: `
      <div class="dialog" style="max-width:580px">
        <h3>📝 Notes pour ${esc(scan.root)}</h3>
        <textarea id="notesInput" 
          style="width:100%;min-height:120px;padding:10px;border:1px solid var(--p2);border-radius:8px;font-family:inherit;font-size:12px;resize:vertical"
          placeholder="Ajoutez des notes pour cette analyse...">${esc(currentNotes)}</textarea>
        <div class="dialog-actions" style="margin-top:12px">
          <button type="button" class="btn" data-close>Annuler</button>
          <button type="button" class="btn btn-primary" data-save>Enregistrer</button>
        </div>
      </div>
    `,
    onClose: () => {}
  });
  
  modal.element.querySelector('[data-close]').addEventListener('click', modal.close);
  
  modal.element.querySelector('[data-save]').addEventListener('click', async () => {
    const notes = modal.element.querySelector('#notesInput').value.trim();
    
    try {
      const res = await fetch('/api/scan/notes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scanId: scan.id, notes })
      });
      
      const data = await res.json();
      if (!res.ok || !data.success) {
        throw new Error(data.error || 'Erreur de sauvegarde');
      }
      
      scan.notes = notes;
      modal.close();
      showMsg('✓ Notes enregistrées');
    } catch (err) {
      showMsg(`❌ ${err.message}`);
    }
  });
  
  modal.focusFirst();
}
```

**4. Afficher indicateur si notes présentes**

```javascript
// Dans renderScanItem(), ajouter après saved-scan-meta
${scan.notes ? '<span class="saved-scan-has-notes" title="Cette analyse a des notes">📝</span>' : ''}
```

#### 3.3.2 Cleanup auto : appeler automatiquement ou depuis réglage

**Route existante** : `POST /api/scan/cleanup-old` (app.py ligne 3064)

**Problème** : jamais appelé, champ `auto_cleanup_date` inutilisé

**Solution 1 (recommandée)** : Bouton manuel dans #m-saved

```javascript
// saved-scans-list.js ligne ~130 (après saved-scans-footer)
<button type="button" class="btn btn-sm saved-scans-cleanup-old" 
  title="Supprimer les analyses de plus de 7 jours (non épinglées)">
  <svg aria-hidden="true"><use href="#i-clock"/></svg>
  Nettoyer anciennes (>7 jours)
</button>
```

**Gestionnaire** :

```javascript
async function cleanupOldScans() {
  const ok = await confirmDialog({
    title: 'Nettoyage automatique',
    message: 'Supprimer les analyses de plus de 7 jours (non épinglées) ?\n\nCette action est irréversible.',
    confirmLabel: 'Nettoyer'
  });
  
  if (!ok) return;
  
  try {
    const res = await fetch('/api/scan/cleanup-old', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({})
    });
    
    const data = await res.json();
    if (!res.ok || !data.success) {
      throw new Error(data.error || 'Erreur de nettoyage');
    }
    
    await loadScans();
    showMsg(`✓ ${data.deleted || 0} analyse(s) supprimée(s)`);
  } catch (err) {
    showMsg(`❌ ${err.message}`);
  }
}
```

**Solution 2** : Nettoyage automatique au démarrage serveur

```python
# app.py ligne ~3200 dans init_storage()
def init_storage():
    # ... code existant ...
    
    # Nettoyage automatique au démarrage
    cleanup_old_scans_on_startup()

def cleanup_old_scans_on_startup():
    """Nettoie automatiquement les analyses expirées au démarrage."""
    with closing(connect()) as db:
        cutoff = datetime.now().astimezone().isoformat(timespec='seconds')
        result = db.execute("""
            DELETE FROM scans 
            WHERE pinned=0 
            AND auto_cleanup_date IS NOT NULL 
            AND auto_cleanup_date < ?
        """, (cutoff,))
        
        deleted = result.rowcount
        if deleted > 0:
            print(f"[Disk2Fly] Nettoyage automatique : {deleted} analyse(s) supprimée(s)")
            shrink(db)
```

**Choix final** : **Solution 1** (bouton manuel) + **Solution 2** (auto au démarrage)

#### 3.3.3 Operations log : tracer ou supprimer

**Routes stub** : `GET/POST /api/operations/log` (lignes 2904, 2994)

**Problème** : toujours retourne `{"operations": [], "read_only": True}`

**Choix de design** : **Implémenter le journal d'opérations** (utile pour audit)

**1. Créer table `operations`**

```python
# SCHEMA ligne ~40
CREATE TABLE IF NOT EXISTS operations(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    operation TEXT NOT NULL,
    target_type TEXT,
    target_path TEXT,
    target_count INTEGER DEFAULT 1,
    success INTEGER DEFAULT 1,
    error TEXT,
    user_agent TEXT,
    scan_id INTEGER
);
CREATE INDEX IF NOT EXISTS operations_ts ON operations(timestamp DESC);
CREATE INDEX IF NOT EXISTS operations_scan ON operations(scan_id);
```

**2. Logger les opérations de suppression**

```python
# app.py après chaque suppression réussie
def log_operation(db, operation, target_type=None, target_path=None, 
                  target_count=1, success=True, error=None, scan_id=None):
    """Enregistre une opération dans le journal."""
    db.execute("""
        INSERT INTO operations(timestamp, operation, target_type, target_path, 
                              target_count, success, error, scan_id)
        VALUES(?, ?, ?, ?, ?, ?, ?, ?)
    """, (now(), operation, target_type, target_path, target_count, 
          1 if success else 0, error, scan_id))

# Ligne ~2560 dans api_delete()
# Après move_to_trash_universal()
for path in result['moved']:
    log_operation(db, 'delete', 'file', path, success=True, scan_id=job.sid)

for err in result['errors']:
    log_operation(db, 'delete', 'file', err['path'], 
                  success=False, error=err['error'], scan_id=job.sid)
```

**3. Implémenter GET /api/operations/log**

```python
# Ligne ~2904
@app.route('/api/operations/log', methods=['GET'])
def api_get_operations():
    """Retourne le journal des opérations."""
    guard()
    limit = int(request.args.get('limit', 100))
    offset = int(request.args.get('offset', 0))
    
    with closing(connect()) as db:
        ops = db.execute("""
            SELECT id, timestamp, operation, target_type, target_path,
                   target_count, success, error, scan_id
            FROM operations
            ORDER BY timestamp DESC
            LIMIT ? OFFSET ?
        """, (limit, offset)).fetchall()
        
        total = db.execute("SELECT COUNT(*) as cnt FROM operations").fetchone()['cnt']
        
        return {
            'success': True,
            'operations': [dict(op) for op in ops],
            'total': total,
            'limit': limit,
            'offset': offset,
            'read_only': False
        }
```

**Alternative** : Si journal non souhaité, **supprimer les routes stub**

```python
# Supprimer lignes 2904-2906 et 2994-2996
# Retirer de la documentation API
```

**Choix final** : **Implémenter le journal** (valeur ajoutée pour audit/debug)

#### 3.3.4 Comparateur inter-scans : avertir si root différent

**Route** : `api_compare_scans()` (app.py ligne 2711)

**Problème** : compare 2 scans même si racines différentes, pas de détail par dossier

**Solution** : ajouter avertissement + top dossiers ajoutés/grossis

```python
# Ligne ~2711
@app.route('/api/scan/compare', methods=['POST'])
def api_compare_scans():
    """Compare deux analyses avec détails par dossier."""
    guard()
    body = get_json_body()
    scan_id1 = body.get('scanId1')
    scan_id2 = body.get('scanId2')
    
    if not scan_id1 or not scan_id2:
        raise ApiError(400, "Missing scanId1 or scanId2")
    
    with closing(connect()) as db:
        scan1 = db.execute(
            "SELECT id, root, files, folders, bytes, created FROM scans WHERE id=?", 
            (scan_id1,)
        ).fetchone()
        scan2 = db.execute(
            "SELECT id, root, files, folders, bytes, created FROM scans WHERE id=?", 
            (scan_id2,)
        ).fetchone()
        
        if not scan1 or not scan2:
            raise ApiError(404, "One or both scans not found")
        
        # Avertissement si racines différentes
        different_roots = scan1['root'] != scan2['root']
        
        # Différences globales
        files_diff = scan2['files'] - scan1['files']
        folders_diff = scan2['folders'] - scan1['folders']
        bytes_diff = scan2['bytes'] - scan1['bytes']
        
        files_percent = (files_diff / scan1['files'] * 100) if scan1['files'] > 0 else 0
        bytes_percent = (bytes_diff / scan1['bytes'] * 100) if scan1['bytes'] > 0 else 0
        
        result = {
            'success': True,
            'comparison': {
                'scan1': {
                    'id': scan1['id'],
                    'root': scan1['root'],
                    'files': scan1['files'],
                    'folders': scan1['folders'],
                    'bytes': scan1['bytes'],
                    'date': scan1['created']
                },
                'scan2': {
                    'id': scan2['id'],
                    'root': scan2['root'],
                    'files': scan2['files'],
                    'folders': scan2['folders'],
                    'bytes': scan2['bytes'],
                    'date': scan2['created']
                },
                'differences': {
                    'files_diff': files_diff,
                    'files_percent': round(files_percent, 2),
                    'folders_diff': folders_diff,
                    'bytes_diff': bytes_diff,
                    'bytes_percent': round(bytes_percent, 2)
                },
                'warnings': []
            }
        }
        
        if different_roots:
            result['comparison']['warnings'].append({
                'type': 'different_roots',
                'message': f"Les deux analyses comparent des racines différentes : {scan1['root']} vs {scan2['root']}"
            })
        
        # Si même racine, calculer top dossiers ajoutés/grossis
        if not different_roots:
            # Dossiers présents dans scan2 mais pas scan1
            added_folders = db.execute("""
                SELECT e2.name, e2.size
                FROM entries e2
                WHERE e2.sid=? AND e2.fl & ? = ?
                AND NOT EXISTS (
                    SELECT 1 FROM entries e1 
                    WHERE e1.sid=? AND e1.name=e2.name AND e1.parent=e2.parent
                )
                ORDER BY e2.size DESC
                LIMIT 10
            """, (scan2['id'], FL_DIR, FL_DIR, scan1['id'])).fetchall()
            
            # Dossiers avec croissance significative
            grown_folders = db.execute("""
                SELECT e1.name, e1.size as old_size, e2.size as new_size,
                       (e2.size - e1.size) as growth
                FROM entries e1
                JOIN entries e2 ON e1.name=e2.name AND e1.parent=e2.parent
                WHERE e1.sid=? AND e2.sid=?
                AND e1.fl & ? = ? AND e2.fl & ? = ?
                AND e2.size > e1.size
                ORDER BY growth DESC
                LIMIT 10
            """, (scan1['id'], scan2['id'], FL_DIR, FL_DIR, FL_DIR, FL_DIR)).fetchall()
            
            result['comparison']['top_folders'] = {
                'added': [{'name': f['name'], 'size': f['size']} for f in added_folders],
                'grown': [{'name': f['name'], 'old_size': f['old_size'], 
                          'new_size': f['new_size'], 'growth': f['growth']} 
                         for f in grown_folders]
            }
        
        return result
```

**Frontend** : afficher avertissement + top folders dans modale

```javascript
// saved-scans-list.js ligne ~460 showComparisonModal()
${comparison.warnings.length > 0 ? `
  <div style="background:#fff4d4;border:1px solid #f4b53f;border-radius:8px;padding:10px;margin-bottom:12px">
    <strong>⚠️ Avertissement :</strong>
    ${comparison.warnings.map(w => `<div>${esc(w.message)}</div>`).join('')}
  </div>
` : ''}

${comparison.top_folders ? `
  <div style="margin-top:16px">
    <h4 style="font-size:12px;margin-bottom:8px">📁 Dossiers ajoutés (top 10)</h4>
    ${comparison.top_folders.added.map(f => `
      <div style="font-size:11px;padding:4px 0">
        ${esc(f.name)} — ${esc(formatSize(f.size))}
      </div>
    `).join('')}
    
    <h4 style="font-size:12px;margin:12px 0 8px">📈 Dossiers avec croissance (top 10)</h4>
    ${comparison.top_folders.grown.map(f => `
      <div style="font-size:11px;padding:4px 0">
        ${esc(f.name)} — ${esc(formatSize(f.old_size))} → ${esc(formatSize(f.new_size))} 
        (+${esc(formatSize(f.growth))})
      </div>
    `).join('')}
  </div>
` : ''}
```

#### 3.3.5 Checkpoints : décider si save_checkpoint() doit être appelé

**Problème** : `save_checkpoint()` défini (ligne 294) mais jamais appelé dans `run_job()`

**Solution** : **Appeler périodiquement dans run_job()** (tous les 5000 fichiers ou 30s)

```python
# app.py ligne ~700 dans run_job()
def run_job(job: Job):
    # ... code existant ...
    
    checkpoint_interval = 30  # secondes
    checkpoint_files = 5000   # fichiers
    last_checkpoint_time = time.time()
    last_checkpoint_files = 0
    
    # Dans la boucle de scan
    for root, dirs, files in os.walk(start_path):
        # ... scan logic ...
        
        # Sauvegarder checkpoint périodiquement
        if (time.time() - last_checkpoint_time > checkpoint_interval or 
            job.files - last_checkpoint_files > checkpoint_files):
            
            with closing(connect()) as db:
                save_checkpoint(db, job)
            
            last_checkpoint_time = time.time()
            last_checkpoint_files = job.files
    
    # Checkpoint final avant status='done'
    with closing(connect()) as db:
        save_checkpoint(db, job)
        db.execute("UPDATE scans SET status='done', updated=? WHERE id=?", 
                   (now(), job.sid))
```

**Alternative** : Si redondant avec `pending`, **documenter et garder pour reprise après crash**

**Choix final** : **Implémenter les checkpoints** (utile pour reprise après interruption)

---

### 3.4 Résumé Priorité 1

| Problème | Solution | Fichiers modifiés |
|----------|----------|-------------------|
| Modales non a11y | Helper `createModal()` + refactor 5 modales | index.html, saved-scans-list.js |
| Multi-disques non interruptible | Vérifier statut après chaque scan | index.html ligne ~1231 |
| Export CSV tronqué | Streaming CSV sans limite | app.py ligne ~2684 |
| Notes sans UI | Ajouter bouton + modal dans saved-scans-list | saved-scans-list.js |
| Cleanup auto jamais appelé | Bouton manuel + auto au démarrage | saved-scans-list.js, app.py init_storage() |
| Operations log stub | Implémenter table + logger suppressions | app.py SCHEMA + routes 2904,2994 |
| Comparateur limité | Ajouter avertissement + top dossiers | app.py ligne ~2711, saved-scans-list.js |
| Checkpoints non utilisés | Appeler save_checkpoint() dans run_job | app.py ligne ~700 |

---

## 4. Priorité 2 — Responsive, Ergonomie & i18n

### 4.1 Compléter traductions fr/en/ar

**Objectif** : Utiliser les 219 clés de translations.json dans index.html et saved-scans-list.js

#### 4.1.1 Approche technique

**Fichier** : `index.html` ligne ~875 `translateUI()`

**Stratégie** :
1. Identifier tous les textes hardcodés en français
2. Remplacer par `data-i18n="cle"` ou `data-i18n-placeholder="cle"`
3. Ajouter attributs aux éléments dynamiques (JS)
4. Appeler `translateUI()` après création dynamique

**Liste des zones à traduire** :

| Zone | Clés i18n manquantes | Localisation |
|------|---------------------|--------------|
| **Filtres & Exclusions** | `exclusions`, `paths`, `extensions`, `system`, `date_from`, `date_to`, `min_size`, `max_size` | Ligne ~600-680 |
| **Tri multi-critère** | `sort_by`, `ascending`, `descending`, `name`, `size`, `modified` | Ligne ~2200 |
| **Colonnes tableau** | `name`, `path`, `size`, `modified`, `type` | Ligne ~2400 |
| **Dialogues** | `confirm_delete`, `confirm_delete_message`, `cancel`, `confirm` | Ligne ~2521 |
| **Vues spécifiques** | 13 onglets (doublons, cleanup, etc.) | Lignes 2800-3800 |
| **Saved-scans-list** | `saved_scans`, `refresh`, `pin`, `export`, `delete` | saved-scans-list.js ligne ~100-500 |

#### 4.1.2 Plan d'implémentation

**Étape 1 : Ajouter data-i18n aux éléments HTML existants**

```html
<!-- AVANT -->
<button type="button" class="btn">Filtrer</button>

<!-- APRÈS -->
<button type="button" class="btn" data-i18n="apply_filters">Filtrer</button>
```

**Exemple : Exclusions (ligne ~600)**
```html
<div class="excl-toggle" id="exclBtn">
  <svg><use href="#i-filter-x"/></svg>
  <span data-i18n="exclusions">Exclusions</span>
  <small id="exclSummary">dossiers · types · dates · tailles</small>
  <span class="pm" id="exclPm">+</span>
</div>

<!-- Dans le panneau -->
<label class="lab"><svg><use href="#i-folder-x"/></svg><span data-i18n="exclude_paths">Chemins exclus</span></label>
<label class="lab"><svg><use href="#i-file-x"/></svg><span data-i18n="exclude_extensions">Extensions exclues</span></label>
<label><input type="checkbox" id="excludeSystem"><span data-i18n="exclude_system">Exclure les fichiers système</span></label>
```

**Étape 2 : Traduire saved-scans-list.js**

```javascript
// Ligne ~100 createSavedScansList()
menuContainer.innerHTML = `
  <div class="saved-scans-list">
    <div class="saved-scans-header">
      <span class="saved-scans-count">0 <span data-i18n="saved_scans">analyses</span></span>
      <div class="saved-scans-hacts">
        <button type="button" class="btn btn-icon btn-sm saved-scans-refresh" 
          data-i18n-title="tooltip_refresh" title="Rafraîchir">
          <svg><use href="#i-refresh"/></svg>
        </button>
      </div>
    </div>
    <div class="saved-scans-items">
      <div class="saved-scans-empty">
        <svg><use href="#i-inbox"/></svg>
        <p data-i18n="no_saved_scans">Aucune analyse enregistrée</p>
      </div>
    </div>
  </div>
`;

// Appeler translateUI() après création
if (typeof window.translateUI === 'function') {
  window.translateUI();
}
```

**Étape 3 : Traduire textes dynamiques en JS**

```javascript
// Fonction helper pour traduire dynamiquement
function t(key, fallback = '') {
  return window.TR?.[key] || fallback;
}

// Exemple dans renderScanItem() ligne ~240
const statusLabel = {
  done: t('status_done', 'Terminé'),
  running: t('status_running', 'En cours'),
  paused: t('status_paused', 'En pause'),
  interrupted: t('status_interrupted', 'Interrompu')
}[scan.status] || scan.status;
```

**Étape 4 : Ajouter clés manquantes à translations.json**

```json
{
  "fr": {
    "no_saved_scans": "Aucune analyse enregistrée",
    "status_done": "Terminé",
    "status_running": "En cours",
    "status_paused": "En pause",
    "status_interrupted": "Interrompu",
    "pin": "Épingler",
    "unpin": "Désépingler",
    "pinned": "Épinglé",
    "compare": "Comparer",
    "export": "Exporter",
    "share": "Partager",
    "notes": "Notes"
  },
  "en": {
    "no_saved_scans": "No saved scans",
    "status_done": "Complete",
    "status_running": "Running",
    "status_paused": "Paused",
    "status_interrupted": "Interrupted",
    "pin": "Pin",
    "unpin": "Unpin",
    "pinned": "Pinned",
    "compare": "Compare",
    "export": "Export",
    "share": "Share",
    "notes": "Notes"
  },
  "ar": {
    "no_saved_scans": "لا توجد تحليلات محفوظة",
    "status_done": "مكتمل",
    "status_running": "جارٍ",
    "status_paused": "متوقف مؤقتًا",
    "status_interrupted": "متوقف",
    "pin": "تثبيت",
    "unpin": "إلغاء التثبيت",
    "pinned": "مثبت",
    "compare": "مقارنة",
    "export": "تصدير",
    "share": "مشاركة",
    "notes": "ملاحظات"
  }
}
```

#### 4.1.3 Checklist exhaustive

**index.html** (~170 clés manquantes) :
- [ ] Filtres : paths, extensions, system, dates, sizes (10 clés)
- [ ] Tri : sort_by, name, size, modified, ascending, descending (10 clés)
- [ ] Colonnes : name, path, size, type, modified, created (8 clés)
- [ ] Dialogues : confirm, cancel, delete, warning (12 clés)
- [ ] Vue Doublons : duplicates_title, search_duplicates, group_by (15 clés)
- [ ] Vue Cleanup : cleanup_title, smart_cleanup, presets (20 clés)
- [ ] Vue Top : top_title, show_files, show_folders (8 clés)
- [ ] Vue Favoris : favorites_title, add_to_favorites, clear (10 clés)
- [ ] Vue Extensions : extensions_title, by_extension (8 clés)
- [ ] Vue Owners : owners_title, system, user (6 clés)
- [ ] Vue Périodes : periods_title, by_month, by_year (8 clés)
- [ ] Vue Tailles : sizes_title, size_distribution (8 clés)
- [ ] Vue Treemap : treemap_title, color_by (10 clés)
- [ ] Vue Heatmap : heatmap_title, reset (5 clés)
- [ ] Vue Historique : history_title, compare, snapshot (12 clés)
- [ ] Messages : scanning, error, success (20 clés)

**saved-scans-list.js** (~40 clés manquantes) :
- [ ] Actions : pin, compare, export, share, delete (5 clés)
- [ ] Statuts : done, running, paused, interrupted (4 clés)
- [ ] Labels : files, folders, size, date (4 clés)
- [ ] Modales : comparison, delete_confirm (10 clés)
- [ ] Messages : error, success, loading (10 clés)
- [ ] Boutons : refresh, toggle_detail, clean (7 clés)

**Total : ~210 clés à ajouter** (sur 219 existantes)

---

### 4.2 Corriger responsive <900px et <560px

**Problème** : Heatmap en 5 colonnes hardcodé, sidebar filtres toujours visible, Treemap/Heatmap figés

#### 4.2.1 Heatmap responsive

**Problème** : `style="grid-template-columns:repeat(5,minmax(0,1fr))"` hardcodé ligne 3632

**Solution** : Remplacer par classes CSS responsive

```html
<!-- AVANT ligne ~3632 -->
<div class="heatmap-cards" style="grid-template-columns:repeat(5,minmax(0,1fr))">

<!-- APRÈS -->
<div class="heatmap-cards"></div>
```

**CSS à ajouter** (ligne ~200 dans <style>) :

```css
.heatmap-cards {
  display: grid;
  gap: 8px;
  grid-template-columns: repeat(5, minmax(0, 1fr)); /* Par défaut 5 colonnes */
}

@media (max-width: 900px) {
  .heatmap-cards {
    grid-template-columns: repeat(2, minmax(0, 1fr)); /* 2 colonnes <900px */
  }
}

@media (max-width: 560px) {
  .heatmap-cards {
    grid-template-columns: 1fr; /* 1 colonne <560px */
  }
}
```

#### 4.2.2 Sidebar filtres en tiroir <900px

**Problème** : `.sidebar` des filtres reste visible et pousse le contenu

**Solution** : Convertir en tiroir repliable avec overlay

**HTML** : Ajouter bouton toggle mobile

```html
<!-- Ligne ~780 avant .sidebar -->
<button type="button" class="btn btn-icon sidebar-toggle" id="sidebarToggle" 
  aria-label="Filtres" aria-expanded="false" hidden>
  <svg><use href="#i-filter"/></svg>
  <span class="filter-badge" id="filterBadge" hidden>3</span>
</button>
```

**CSS** :

```css
/* Ligne ~220 */
.sidebar-toggle {
  display: none;
  position: relative;
}

.filter-badge {
  position: absolute;
  top: -4px;
  right: -4px;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 99px;
  background: var(--gold);
  color: var(--vd3);
  font: 800 10px var(--font);
  display: grid;
  place-items: center;
}

@media (max-width: 900px) {
  .sidebar-toggle {
    display: inline-flex;
  }
  
  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: min(320px, 85vw);
    background: #fff;
    box-shadow: 4px 0 16px #140e4540;
    z-index: 60;
    transform: translateX(-100%);
    transition: transform 0.3s ease;
    overflow-y: auto;
  }
  
  .sidebar.show {
    transform: translateX(0);
  }
  
  /* Overlay */
  .sidebar-overlay {
    position: fixed;
    inset: 0;
    background: #140e4577;
    z-index: 59;
    display: none;
  }
  
  .sidebar-overlay.show {
    display: block;
  }
}
```

**JS** :

```javascript
// Ligne ~1050 après resize handler
const sidebarToggle = byId('sidebarToggle');
const sidebar = $('.sidebar');
let sidebarOverlay;

function updateSidebarResponsive() {
  if (window.innerWidth <= 900) {
    sidebarToggle.hidden = false;
    sidebar.classList.remove('show');
    
    // Créer overlay si inexistant
    if (!sidebarOverlay) {
      sidebarOverlay = document.createElement('div');
      sidebarOverlay.className = 'sidebar-overlay';
      sidebarOverlay.onclick = closeSidebar;
      document.body.appendChild(sidebarOverlay);
    }
  } else {
    sidebarToggle.hidden = true;
    sidebar.classList.remove('show');
    if (sidebarOverlay) {
      sidebarOverlay.classList.remove('show');
    }
  }
  
  updateFilterBadge();
}

function toggleSidebar() {
  const isOpen = sidebar.classList.toggle('show');
  sidebarToggle.setAttribute('aria-expanded', String(isOpen));
  sidebarOverlay?.classList.toggle('show', isOpen);
}

function closeSidebar() {
  sidebar.classList.remove('show');
  sidebarToggle.setAttribute('aria-expanded', 'false');
  sidebarOverlay?.classList.remove('show');
}

function updateFilterBadge() {
  const activeFilters = countActiveFilters(); // À implémenter
  const badge = byId('filterBadge');
  if (activeFilters > 0) {
    badge.textContent = activeFilters;
    badge.hidden = false;
  } else {
    badge.hidden = true;
  }
}

sidebarToggle.onclick = toggleSidebar;
addEventListener('resize', updateSidebarResponsive);
updateSidebarResponsive();
```

**Compteur filtres actifs** :

```javascript
function countActiveFilters() {
  let count = 0;
  if (byId('scopeAll').checked) count++; // Affichage fichiers+dossiers
  if (byId('hideSystem').checked) count++; // Masquer système
  if ($('#paths input').value.trim()) count++; // Chemins exclus
  if (byId('excludeExtensions').value.trim()) count++; // Extensions
  if (byId('excludeDateFrom').value) count++; // Date depuis
  if (byId('excludeDateTo').value) count++; // Date jusqu'à
  if (byId('excludeMinSize').value) count++; // Taille min
  if (byId('excludeMaxSize').value) count++; // Taille max
  return count;
}
```

#### 4.2.3 Treemap/Heatmap recalcul au resize

**Problème** : `resize` (ligne 1039) ne fait que `closeMenu()`, pas de recalcul

**Solution** : Ajouter ResizeObserver + debounce

```javascript
// Ligne ~1039 remplacer addEventListener('resize', closeMenu)
let resizeTimer;
addEventListener('resize', () => {
  closeMenu();
  
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    updateSidebarResponsive();
    
    // Recalculer Treemap si visible
    if (currentView === 'treemap') {
      renderTreemap(globalEntries);
    }
    
    // Recalculer Heatmap si visible
    if (currentView === 'heatmap') {
      renderHeatmap(globalEntries);
    }
  }, 300); // Debounce 300ms
});

// Ajouter ResizeObserver pour treemap-container
const treemapContainer = byId('tm');
if (treemapContainer && window.ResizeObserver) {
  const treemapObserver = new ResizeObserver(() => {
    if (currentView === 'treemap') {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => renderTreemap(globalEntries), 150);
    }
  });
  treemapObserver.observe(treemapContainer);
}
```

**Modifier `tmSquarify()`** (ligne ~3470) pour recalculer coordonnées :

```javascript
// Ligne ~3470
function tmSquarify(tm, nodes, colors) {
  const rect = tm.getBoundingClientRect();
  const w = rect.width;
  const h = rect.height;
  
  if (w === 0 || h === 0) return; // Conteneur invisible
  
  // ... reste du code existant avec w, h dynamiques ...
}
```

---

### 4.3 Ergonomie #m-saved

**Objectif** : Champ recherche + afficher files/bytes sans mode détail

#### 4.3.1 Champ de recherche/filtre

**HTML** : Ajouter input avant saved-scans-items

```javascript
// saved-scans-list.js ligne ~105
<div class="saved-scans-header">
  <span class="saved-scans-count">0 analyse</span>
  <div class="saved-scans-hacts">
    <!-- Nouveau : champ recherche -->
    <input type="search" class="saved-scans-search" id="savedSearch" 
      placeholder="Rechercher..." 
      aria-label="Rechercher une analyse"
      style="width:160px;height:26px;padding:0 8px;border:1px solid var(--p2);border-radius:99px;font-size:11px">
    
    <button type="button" class="btn btn-icon btn-sm saved-scans-refresh">
      <svg><use href="#i-refresh"/></svg>
    </button>
    <button type="button" class="btn btn-icon btn-sm saved-scans-toggle-detail">
      <svg><use href="#i-info"/></svg>
    </button>
  </div>
</div>
```

**JS filtre** :

```javascript
let searchQuery = '';

function attachEvents() {
  // ... existant ...
  
  const searchInput = byId('savedSearch');
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      searchQuery = e.target.value.trim().toLowerCase();
      renderScans();
    });
  }
}

function renderScans() {
  // ... code existant ...
  
  // Filtrer par recherche
  let filtered = scans;
  if (searchQuery) {
    filtered = scans.filter(scan => 
      scan.root.toLowerCase().includes(searchQuery) ||
      scan.status.toLowerCase().includes(searchQuery) ||
      (scan.notes && scan.notes.toLowerCase().includes(searchQuery))
    );
  }
  
  const totalScans = filtered.length;
  // ... reste du code avec filtered au lieu de scans ...
}
```

#### 4.3.2 Afficher files/bytes sur 1 ligne

**Problème** : actuellement besoin d'activer "mode détail" pour voir files/bytes

**Solution** : toujours afficher sur 1 ligne condensée

```javascript
// Ligne ~240 renderScanItem()
<div class="saved-scan-meta">
  <span class="saved-scan-meta-item">
    <svg><use href="#i-clock"/></svg>
    ${esc(formatDate(scan.created))}
  </span>
  
  <!-- Toujours afficher files/bytes (condensé) -->
  <span class="saved-scan-meta-item">
    <svg><use href="#i-file"/></svg>
    ${esc(nf(scan.files || 0))} · ${esc(formatSize(scan.bytes || 0))}
  </span>
  
  <span class="saved-scan-status ${esc(statusClass)}">${esc(statusLabel)}</span>
  ${isPinned ? '<span class="saved-scan-pin-tag">📌</span>' : ''}
</div>

<!-- Mode détail optionnel pour folders -->
${CONFIG.showDetailedInfo ? `
  <div class="saved-scan-details">
    <span class="saved-scan-detail">${esc(nf(scan.folders || 0))} dossiers</span>
  </div>
` : ''}
```

---

### 4.4 Résumé Priorité 2

| Problème | Solution | Fichiers modifiés |
|----------|----------|-------------------|
| i18n 90% manquante | Ajouter ~210 data-i18n | index.html, saved-scans-list.js |
| Heatmap 5 col hardcodé | CSS responsive @media | index.html <style> ligne ~200 |
| Sidebar filtres fixe | Tiroir repliable <900px | index.html CSS + JS ligne ~1050 |
| Treemap/Heatmap figés | ResizeObserver + debounce | index.html JS ligne ~1039 |
| #m-saved pas de recherche | Input search + filtre | saved-scans-list.js ligne ~105 |
| Files/bytes cachés | Afficher sur 1 ligne | saved-scans-list.js ligne ~240 |

---

## 5. Priorité 3 — Qualité & Nettoyage

### 5.1 Mettre à jour suite tests/

**Problème** : 153 failed, ancien token X-Clair-Token, sélecteurs DOM obsolètes

#### 5.1.1 Migration token

**Fichiers** : `tests/test_clair.py`, `tests/test_front_a11y.py`, `tests/test_refresh_tracking.py`

**Remplacements** :

```python
# AVANT
os.environ["CLAIR_PERMANENT"] = "1"
import app

class ClairTest(unittest.TestCase):
    # ...
    @classmethod
    def call(cls, method, path, body=None, token="auto", headers=None):
        h = headers or {}
        if token == "auto": h["X-Clair-Token"] = cls.token

# APRÈS
os.environ["DISK2FLY_PERMANENT"] = "1"
import app

class Disk2FlyTest(unittest.TestCase):
    # ...
    @classmethod
    def call(cls, method, path, body=None, token="auto", headers=None):
        h = headers or {}
        if token == "auto": h["X-Disk2Fly-Token"] = cls.token
```

**Rechercher/remplacer dans tous les tests** :
- `ClairTest` → `Disk2FlyTest`
- `X-Clair-Token` → `X-Disk2Fly-Token`
- `CLAIR_PERMANENT` → `DISK2FLY_PERMANENT`

#### 5.1.2 Mise à jour sélecteurs DOM

**test_front_a11y.py** : vérifier que les sélecteurs correspondent au nouveau HTML

**Exemple** :

```python
# AVANT (si ancien index.html avait #scanButton)
def test_scan_button_exists(self):
    self.assertIsNotNone(self.soup.find(id='scanButton'))

# APRÈS (nouveau index.html a #bStart)
def test_scan_button_exists(self):
    self.assertIsNotNone(self.soup.find(id='bStart'))
```

**Checklist sélecteurs à vérifier** :
- `#bStart` (bouton Analyser)
- `#bRefresh` (bouton Refresh)
- `#bPause`, `#bStop`
- `#rootPath` (input chemin)
- `.tab[data-view="treemap"]` (onglets)
- `#m-saved` (menu saved scans)
- `.sidebar` (filtres)

#### 5.1.3 Nouveaux tests

**Créer test_modals_a11y.py** :

```python
"""Tests d'accessibilité des modales."""
import unittest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class ModalA11yTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = webdriver.Chrome()
        cls.driver.get('http://127.0.0.1:8765')
    
    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()
    
    def test_modal_escape_closes(self):
        """Vérifier que Escape ferme la modale."""
        # Ouvrir modale refresh summary (simuler)
        # ...
        modal = self.driver.find_element(By.CSS_SELECTOR, '.modal.show')
        self.assertIsNotNone(modal)
        
        # Appuyer Escape
        webdriver.ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()
        
        # Vérifier modale fermée
        WebDriverWait(self.driver, 2).until(
            EC.invisibility_of_element_located((By.CSS_SELECTOR, '.modal.show'))
        )
    
    def test_modal_focus_trap(self):
        """Vérifier que Tab boucle dans la modale."""
        # Ouvrir modale avec 3 boutons
        # ...
        buttons = self.driver.find_elements(By.CSS_SELECTOR, '.modal.show button')
        self.assertEqual(len(buttons), 3)
        
        # Tab × 3 → focus boucle
        for _ in range(3):
            webdriver.ActionChains(self.driver).send_keys(Keys.TAB).perform()
        
        focused = self.driver.switch_to.active_element
        self.assertEqual(focused, buttons[0])
```

**Créer test_responsive.py** :

```python
"""Tests responsive <900px."""
import unittest
from selenium import webdriver

class ResponsiveTest(unittest.TestCase):
    def setUp(self):
        self.driver = webdriver.Chrome()
    
    def tearDown(self):
        self.driver.quit()
    
    def test_sidebar_hidden_mobile(self):
        """Vérifier que sidebar est cachée <900px."""
        self.driver.set_window_size(800, 600)
        self.driver.get('http://127.0.0.1:8765')
        
        sidebar = self.driver.find_element(By.CSS_SELECTOR, '.sidebar')
        self.assertFalse(sidebar.is_displayed())
        
        toggle = self.driver.find_element(By.ID, 'sidebarToggle')
        self.assertTrue(toggle.is_displayed())
    
    def test_heatmap_2col_mobile(self):
        """Vérifier que heatmap passe en 2 colonnes <900px."""
        self.driver.set_window_size(800, 600)
        self.driver.get('http://127.0.0.1:8765')
        
        heatmap = self.driver.find_element(By.CSS_SELECTOR, '.heatmap-cards')
        computed = self.driver.execute_script(
            "return window.getComputedStyle(arguments[0]).gridTemplateColumns", 
            heatmap
        )
        
        # 2 colonnes = "1fr 1fr"
        self.assertIn('1fr', computed)
        cols = computed.split()
        self.assertEqual(len(cols), 2)
```

#### 5.1.4 Commande de test

```bash
# Lancer tous les tests
python -m pytest tests/ -v

# Lancer tests spécifiques
python -m pytest tests/test_clair.py -v
python -m pytest tests/test_modals_a11y.py -v

# Avec couverture
python -m pytest tests/ --cov=app --cov-report=html
```

---

### 5.2 Nettoyer dépôt

**Objectif** : Archiver/supprimer fichiers morts

#### 5.2.1 Fichiers à supprimer

**Liste identifiée** :
```
7index.html
app_patch.py
index.html.backup-20261211-001016
index.html.backup-20261212-204827
index.html.backup-20261212-223830
Lancer-Clair.bat
media/corrections.js
media/corrections.js.backup-20261213-111941
media/refresh-stats-ui.js
rapports/*.txt (temporaires)
rapports/*.md (temporaires)
```

**Approche** : Créer dossier `_archive/` et déplacer au lieu de supprimer

```bash
# Depuis le dépôt Disk2Fly
mkdir -p _archive/backups
mkdir -p _archive/obsolete

# Déplacer backups
mv index.html.backup-* _archive/backups/
mv media/corrections.js.backup-* _archive/backups/

# Déplacer obsolètes
mv 7index.html _archive/obsolete/
mv app_patch.py _archive/obsolete/
mv Lancer-Clair.bat _archive/obsolete/
mv media/corrections.js _archive/obsolete/
mv media/refresh-stats-ui.js _archive/obsolete/

# Supprimer rapports temporaires (après vérification)
rm -f rapports/*.txt
rm -f rapports/*.md
```

**Ajouter à .gitignore** :

```
# .gitignore
_archive/
*.backup-*
rapports/*.txt
rapports/*.md
```

#### 5.2.2 Renommer références Clair → Disk2Fly

**Fichiers à vérifier** :
- `README.md` : remplacer Clair par Disk2Fly
- `package.json` (si existe) : nom du projet
- Commentaires dans `app.py` : quelques occurrences "Clair"
- `tests/` : noms de classes et variables

**Recherche globale** :

```bash
# Trouver toutes les occurrences "Clair"
grep -r "Clair" --include="*.py" --include="*.md" --include="*.json" .

# Remplacer (attention aux faux positifs)
# Faire manuellement ou avec sed
```

---

### 5.3 Résumé Priorité 3

| Problème | Solution | Action |
|----------|----------|--------|
| Tests avec ancien token | Remplacer X-Clair-Token → X-Disk2Fly-Token | tests/*.py |
| Sélecteurs DOM obsolètes | Mettre à jour IDs (#bStart, etc.) | test_front_a11y.py |
| Pas de tests a11y | Créer test_modals_a11y.py | Nouveau fichier |
| Pas de tests responsive | Créer test_responsive.py | Nouveau fichier |
| Fichiers morts | Déplacer vers _archive/ | Commande bash |
| Références Clair | Renommer en Disk2Fly | Grep + replace |

---

## 6. Stratégie de migration

### 6.1 Ordre d'implémentation

**Phase 1 : Fondations (2-3 jours)**
1. Créer helper `createModal()` (index.html)
2. Refactorer 5 modales existantes
3. Tests manuels a11y
4. Migration token tests (X-Clair-Token → X-Disk2Fly-Token)

**Phase 2 : Backend (3-4 jours)**
5. Implémenter streaming CSV export
6. Ajouter table `operations` + logger
7. Enrichir `api_compare_scans()` avec top folders
8. Implémenter checkpoints dans `run_job()`
9. Créer `cleanup_old_scans_on_startup()`

**Phase 3 : Frontend fonctionnel (2-3 jours)**
10. UI Notes (saved-scans-list.js)
11. Bouton cleanup old scans
12. Interruption multi-disques avec indicateur
13. Tests backend (api_export, api_compare, operations)

**Phase 4 : Responsive & i18n (4-5 jours)**
14. CSS responsive (heatmap, sidebar tiroir)
15. ResizeObserver pour treemap/heatmap
16. Ajouter ~210 data-i18n dans index.html
17. Traduire saved-scans-list.js
18. Ajouter clés manquantes à translations.json
19. Tests responsive (Selenium)

**Phase 5 : Ergonomie & qualité (2 jours)**
20. Champ recherche #m-saved
21. Afficher files/bytes sans mode détail
22. Nettoyage dépôt (_archive/)
23. Renommer Clair → Disk2Fly

**Phase 6 : Tests & validation (2-3 jours)**
24. Créer test_modals_a11y.py
25. Mettre à jour test_front_a11y.py
26. Lancer suite complète : `pytest tests/ -v`
27. Validation manuelle sur Chrome/Firefox/Edge
28. Tests a11y avec NVDA/JAWS

**Total : 15-20 jours** (estimation avec 1 développeur fullstack)

### 6.2 Branches Git recommandées

```
main
├── feature/p1-modals-a11y
├── feature/p1-backend-functions
├── feature/p1-multi-disk-csv
├── feature/p2-responsive
├── feature/p2-i18n
├── feature/p3-tests
└── feature/p3-cleanup
```

**Workflow** :
1. Créer branche feature
2. Implémenter + tests unitaires
3. Code review
4. Merge dans `develop`
5. Tests intégration
6. Merge dans `main`

### 6.3 Rétrocompatibilité

**Garanties** :
- API backend : pas de breaking changes (nouvelles routes additives)
- Base de données : migrations non-destructives (`ALTER TABLE ADD COLUMN`)
- Frontend : fonctionnalités existantes préservées
- Tokens : X-Disk2Fly-Token accepté, ancien X-Clair-Token rejeté (par design)

**Migration utilisateur** :
- Pas d'action requise (sauf relancer tests avec nouveau token)
- Base SQLite migrée automatiquement au démarrage
- Anciennes bases incompatibles mises en quarantaine (`.ancienne-YYYYMMDD`)

---

## 7. Plan de validation

### 7.1 Tests unitaires

**Backend (pytest)** :
```python
# tests/test_backend.py
def test_export_csv_streaming():
    # Créer scan avec 30000 entrées
    # Appeler api_export_scan()
    # Vérifier que toutes les entrées sont présentes

def test_operations_log():
    # Supprimer fichiers
    # Vérifier que operations table contient les entrées

def test_compare_scans_different_roots():
    # Comparer 2 scans avec racines différentes
    # Vérifier warning présent

def test_checkpoints_created():
    # Lancer scan
    # Vérifier que scan_checkpoints contient au moins 1 entrée
```

**Frontend (Jest + Testing Library)** :
```javascript
// tests/frontend/modal.test.js
describe('createModal', () => {
  test('closes on Escape key', () => {
    const modal = createModal({ content: '<div>Test</div>' });
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(modal.element).not.toBeInTheDocument();
  });
  
  test('traps focus on Tab', () => {
    const modal = createModal({ 
      content: '<button>1</button><button>2</button><button>3</button>' 
    });
    // Tab × 3 → focus boucle
  });
});
```

### 7.2 Tests intégration

**Playwright E2E** :
```javascript
// tests/e2e/scan-flow.spec.js
test('multi-disk scan stops on error', async ({ page }) => {
  await page.goto('http://localhost:8765');
  
  // Ouvrir menu disques
  await page.click('[data-pop="m-disks"]');
  
  // Sélectionner 3 disques
  await page.check('#dchkC:');
  await page.check('#dchkD:');
  await page.check('#dchkE:');
  
  // Lancer scan
  await page.click('#scanSelDisks');
  
  // Simuler erreur sur D:
  // ...
  
  // Vérifier que scan s'arrête
  await expect(page.locator('#ptxt')).toContainText('Disque 2/3');
  await expect(page.locator('.toast')).toContainText('interrompu');
});
```

### 7.3 Tests accessibilité

**Manuel (checklist WCAG 2.1 AA)** :
- [ ] Toutes les modales ont `role="dialog"` et `aria-modal="true"`
- [ ] Focus piégé dans modales (Tab boucle)
- [ ] Escape ferme les modales
- [ ] Focus restauré après fermeture
- [ ] Boutons ont `aria-label` si pas de texte
- [ ] Images décoratives ont `aria-hidden="true"`
- [ ] Contraste texte ≥ 4.5:1 (texte normal)
- [ ] Contraste texte ≥ 3:1 (texte large)
- [ ] Navigation clavier complète (sans souris)

**Automatisé (axe-core)** :
```javascript
// tests/e2e/a11y.spec.js
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('no accessibility violations', async ({ page }) => {
  await page.goto('http://localhost:8765');
  
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
});
```

**Lecteurs d'écran** (tests manuels) :
- NVDA (Windows) : vérifier annonces modales
- JAWS (Windows) : navigation au clavier
- VoiceOver (macOS) : ordre de lecture logique

### 7.4 Tests responsive

**Tailles d'écran à valider** :
- 1920×1080 (desktop)
- 1366×768 (laptop)
- 1024×768 (tablette paysage)
- 768×1024 (tablette portrait)
- 480×800 (mobile)
- 360×640 (mobile petit)

**Checklist par taille** :
- [ ] Heatmap adapte nombre de colonnes
- [ ] Sidebar filtres accessible (tiroir <900px)
- [ ] Treemap/Heatmap recalculés au resize
- [ ] Boutons accessibles (taille ≥ 44×44px)
- [ ] Textes lisibles (pas de débordement)
- [ ] Scroll vertical uniquement (pas horizontal)

### 7.5 Tests performance

**Benchmarks** :
```python
# tests/test_performance.py
def test_scan_100k_files():
    # Créer arbre avec 100 000 fichiers
    # Mesurer temps de scan
    # Assert < 60s

def test_export_csv_50k_entries():
    # Scan avec 50 000 entrées
    # Mesurer temps export streaming
    # Assert < 10s

def test_treemap_render_1k_nodes():
    # 1000 nœuds dans treemap
    # Mesurer temps tmSquarify()
    # Assert < 200ms
```

**Critères** :
- Scan 100k fichiers : < 60s
- Export CSV 50k : < 10s
- Rendu Treemap 1k nœuds : < 200ms
- Responsive resize : < 100ms (debounce)

---

## 8. Risques & mitigation

### 8.1 Risques techniques

| Risque | Impact | Probabilité | Mitigation |
|--------|--------|-------------|------------|
| **Streaming CSV dépasse mémoire** | Haut | Faible | Curseur SQLite + générateur Python (yield) |
| **Responsive casse layout existant** | Moyen | Moyen | Media queries isolées, tests sur 6 tailles |
| **i18n oublie certaines clés** | Faible | Moyen | Script validation : grep data-i18n vs translations.json |
| **Modales helper incompatible** | Moyen | Faible | Tests unitaires + E2E pour chaque modale |
| **Checkpoints ralentissent scan** | Moyen | Moyen | Intervalle 30s + 5000 fichiers, désactivable |
| **Migration base échoue** | Haut | Faible | Quarantaine automatique + backup avant ALTER TABLE |

### 8.2 Risques fonctionnels

| Risque | Impact | Probabilité | Mitigation |
|--------|--------|-------------|------------|
| **Multi-disques interrompu frustrant** | Moyen | Faible | Afficher clairement "Disque X/Y" + raison arrêt |
| **Operations log trop verbeux** | Faible | Moyen | Rotation auto (supprimer >30 jours) |
| **Notes perdues si scan supprimé** | Haut | Faible | Notes dans table scans, cascade delete |
| **Cleanup auto supprime trop** | Haut | Moyen | Nettoyage manuel par défaut, auto optionnel |
| **Comparaison scans lente** | Moyen | Faible | Index sur entries.name + LIMIT 10 top folders |

### 8.3 Risques utilisateur

| Risque | Impact | Probabilité | Mitigation |
|--------|--------|-------------|------------|
| **i18n incomplet déroutant** | Moyen | Moyen | Fallback français si clé manquante |
| **Responsive mobile inutilisable** | Haut | Faible | Tests sur vrais mobiles (Chrome DevTools insuffisant) |
| **a11y lecteur écran non testé** | Haut | Moyen | Tests manuels NVDA/JAWS obligatoires |
| **Export CSV trop lent** | Moyen | Faible | Afficher barre progression ou streaming download |

### 8.4 Plan de rollback

**Si problème critique en production** :
1. Revenir au commit précédent (`git revert` ou `git reset --hard`)
2. Restaurer base SQLite depuis backup `.ancienne-*`
3. Communiquer aux utilisateurs (changelog)

**Backups recommandés** :
- Base SQLite avant chaque déploiement
- Code source tagué (Git tags `v1.0.0`, `v1.1.0`, etc.)

---

## Annexes

### A. Mapping complet clés i18n manquantes

**Fichier** : `translations-mapping.xlsx` (à créer)

| Clé | Français | Anglais | Arabe | Localisation | Priorité |
|-----|----------|---------|-------|--------------|----------|
| `exclusions` | Exclusions | Exclusions | استثناءات | index.html:611 | P2 |
| `exclude_paths` | Chemins exclus | Excluded paths | المسارات المستبعدة | index.html:650 | P2 |
| ... | ... | ... | ... | ... | ... |

### B. Checklist revue de code

**Avant merge** :
- [ ] Tests unitaires passent (`pytest tests/ -v`)
- [ ] Tests E2E passent (`playwright test`)
- [ ] Couverture ≥ 80% (`pytest --cov`)
- [ ] Lint propre (`flake8 app.py`, `eslint index.html`)
- [ ] Pas de console.log() oublié
- [ ] Commentaires clairs pour code complexe
- [ ] Documentation API mise à jour (si nouvelles routes)
- [ ] Changelog.md mis à jour

### C. Script validation i18n

```python
#!/usr/bin/env python3
"""Valide que toutes les clés data-i18n existent dans translations.json."""
import json
import re
from pathlib import Path

def validate_i18n():
    # Charger translations.json
    with open('translations.json') as f:
        translations = json.load(f)
    
    fr_keys = set(translations['fr'].keys())
    
    # Parser index.html
    html = Path('index.html').read_text(encoding='utf-8')
    html_keys = set(re.findall(r'data-i18n="([^"]+)"', html))
    
    # Parser saved-scans-list.js
    js = Path('media/saved-scans-list.js').read_text(encoding='utf-8')
    js_keys = set(re.findall(r'data-i18n="([^"]+)"', js))
    
    all_used_keys = html_keys | js_keys
    
    # Clés manquantes dans translations.json
    missing_in_json = all_used_keys - fr_keys
    
    # Clés définies mais non utilisées
    unused_keys = fr_keys - all_used_keys
    
    print(f"✓ {len(all_used_keys)} clés i18n utilisées")
    print(f"✓ {len(fr_keys)} clés définies dans translations.json")
    
    if missing_in_json:
        print(f"\n❌ {len(missing_in_json)} clés manquantes dans translations.json:")
        for key in sorted(missing_in_json):
            print(f"  - {key}")
        return False
    
    if unused_keys:
        print(f"\n⚠️ {len(unused_keys)} clés définies mais non utilisées:")
        for key in sorted(unused_keys):
            print(f"  - {key}")
    
    print("\n✓ Validation i18n OK")
    return True

if __name__ == '__main__':
    exit(0 if validate_i18n() else 1)
```

**Usage** :
```bash
python validate_i18n.py
```

### D. Architecture finale (après corrections)

```
Disk2Fly/
├── app.py (backend Flask + SQLite)
│   ├── Routes API (~45)
│   ├── Job runner (scan multithread)
│   ├── Operations logger (nouveau)
│   ├── Checkpoints (activé)
│   └── CSV streaming (nouveau)
│
├── index.html (frontend ~4500 lignes)
│   ├── Helper createModal() (nouveau)
│   ├── 5 modales a11y-conformes
│   ├── ~230 data-i18n (complété)
│   ├── CSS responsive @media
│   ├── Sidebar tiroir mobile
│   └── Treemap/Heatmap ResizeObserver
│
├── media/
│   └── saved-scans-list.js (~700 lignes)
│       ├── UI Notes (nouveau)
│       ├── Recherche/filtre (nouveau)
│       ├── Files/bytes 1 ligne
│       └── ~40 data-i18n (complété)
│
├── translations.json
│   └── 219 clés × 3 langues (complet)
│
├── tests/ (mis à jour)
│   ├── test_clair.py → test_disk2fly.py
│   ├── test_modals_a11y.py (nouveau)
│   ├── test_responsive.py (nouveau)
│   └── test_operations_log.py (nouveau)
│
├── disk2fly.sqlite3
│   ├── scans (notes, auto_cleanup_date)
│   ├── entries (real_size colonne)
│   ├── operations (nouveau)
│   └── scan_checkpoints (utilisé)
│
└── _archive/ (nouveau)
    ├── backups/ (*.backup-*)
    └── obsolete/ (7index.html, app_patch.py, etc.)
```

---

## Conclusion

Ce design technique couvre l'ensemble des corrections et améliorations pour Disk2Fly, organisées en 3 priorités :

**P1 (Fiabilité)** : modales a11y, multi-disques interruptible, export CSV complet, fonctions backend finalisées
**P2 (UX)** : i18n complète, responsive <900px, ergonomie améliorée
**P3 (Qualité)** : tests mis à jour, dépôt nettoyé

L'implémentation est estimée à **15-20 jours** avec un développeur fullstack expérimenté, en suivant l'ordre défini dans la stratégie de migration. Tous les changements sont rétrocompatibles et testables de manière isolée.

Les risques identifiés ont des mitigations claires, et le plan de validation garantit la qualité du livrable final.

**Prochaines étapes** :
1. Revue du design par l'équipe
2. Validation des choix techniques (streaming CSV, operations log)
3. Création des branches Git feature/*
4. Début de l'implémentation phase 1 (fondations)
