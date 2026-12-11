# Disk2Fly - Ce Qu'il Reste à Faire

**Date** : 2025-01-23 00:45  
**Statut Actuel** : 58% (11/19 complètes)  
**Workflows** : Limites atteintes, implémentation manuelle nécessaire

---

## 📊 Résumé

**Ce qui marche déjà** : 11/19 améliorations (58%)  
**Backend prêt, UI manquante** : 4/19 (21%)  
**À implémenter complètement** : 4/19 (21%)

---

## 🎯 Actions Prioritaires (Par Ordre de Facilité)

### 🟢 PRIORITÉ 1 - UIs Simples (4-6h) - Gains Rapides

Ces fonctionnalités ont le backend complet, il suffit d'ajouter l'interface :

#### 1. Affichage Taille Réelle Disque (1h) ⚡ TRÈS FACILE
**Backend** : ✅ Colonne `real_size` existe, fonction `get_real_disk_size()` active  
**À faire** :
```html
<!-- Dans index.html, ajouter colonne dans table -->
<th data-i18n="disk_size">Sur disque</th>
<!-- Dans génération lignes, afficher real_size si présente -->
<td class="disk-size">{{formatBytes(real_size)}}</td>
<!-- Badge si différence >10% -->
<span class="badge diff">-15%</span>
```

**Fichiers** :
- `index.html` : Ajouter colonne + logique affichage (lignes ~2500-3000)
- `translations.json` : Vérifier clés `disk_size`, `compression_ntfs`

**Test** : Lancer scan, vérifier colonne visible avec petits fichiers

---

#### 2. Icônes Liens Symboliques (1h) ⚡ TRÈS FACILE
**Backend** : ✅ Colonnes `is_symlink`, `symlink_target` existent  
**À faire** :
```javascript
// Dans génération ligne, si is_symlink:
if (entry.is_symlink) {
    name = '🔗 ' + name;
    row.classList.add('symlink-row');
    // Tooltip avec cible
    row.title = `Lien → ${entry.symlink_target}`;
}
```

**Fichiers** :
- `index.html` : Modifier fonction de génération des lignes (lignes ~3000-3500)
- CSS : Ajouter `.symlink-row { color: #0066cc; }`
- Optionnel : Checkbox "Inclure liens" dans options scan

**Test** : Scan avec jonctions Windows (AppData), vérifier icône 🔗

---

#### 3. Info Scan Multithread (30min) ⚡ ULTRA FACILE
**Backend** : ✅ Scan multithread déjà actif  
**À faire** :
```html
<!-- Dans section scan status -->
<div class="scan-info">
    <small>⚡ {{worker_count}} threads actifs</small>
</div>
```

**Fichiers** :
- `index.html` : Ajouter affichage nb workers (lignes ~1500-2000)
- `app.py` : Retourner worker_count dans status (si pas déjà fait)

**Test** : Vérifier affichage "⚡ 8 threads actifs" pendant scan

---

#### 4. Modal Reprise Scan (2h) 🟡 MOYEN
**Backend** : ✅ Table `scan_checkpoints` existe  
**À faire** :
```javascript
// Au chargement page
fetch('/api/scan/interrupted')
  .then(r => r.json())
  .then(data => {
      if (data.has_interrupted) {
          showResumeModal(data.checkpoint);
      }
  });
```

**Fichiers** :
- `app.py` : Routes `/api/scan/interrupted` et `/api/scan/resume` (si manquantes)
- `index.html` : Modal HTML + JavaScript (nouvelles sections)
- `translations.json` : Clés `resume_scan`, `interrupted_scan_detected`

**Test** : Interrompre scan, redémarrer, vérifier modal

---

### 🟡 PRIORITÉ 2 - Fonctionnalités Complètes (15-20h)

#### 5. Treemap Avancé (4-5h) 🔴 DIFFICILE
**Librairie** : D3.js ou Apache ECharts  
**Fonctionnalités** :
- Zoom progressif (drill-down)
- Breadcrumb navigation
- Menu contextuel (clic droit)
- Couleurs par type fichier
- Animations transitions

**Fichiers à créer** :
- `treemap-advanced.js` (~500-800 lignes)
- CSS pour treemap
- Intégration D3.js ou ECharts

**Complexité** : Haute (visualisation interactive)

---

#### 6. Multi-Disques (3-4h) 🟡 MOYEN
**Backend** :
```python
# Route /api/disks
import psutil
disks = psutil.disk_partitions()
# Retourner [{letter, label, total, used, free}]
```

**Frontend** :
- Grille de cartes disques
- Sélection multiple (checkboxes)
- Scan parallèle
- Vue comparative

**Fichiers** :
- `app.py` : Routes `/api/disks`, `/api/scan/multi`
- `multi-disk.js` (~400-600 lignes)
- `index.html` : Interface grille

---

#### 7. Sécurité Renforcée (3h) 🟡 MOYEN
**Backend** :
```python
# Table operations_log
# Logger toutes opérations
```

**Frontend** :
- Toggle "Mode lecture seule" (header)
- Modal confirmation avancée (saisie nom)
- Page historique opérations

**Fichiers** :
- `app.py` : Table + routes logs
- `security.js` (~300-400 lignes)
- `index.html` : Toggle + modal + page

---

### 🔵 PRIORITÉ 3 - Distribution (10-15h)

#### 8. Build .exe Portable (3-4h) 🟡 MOYEN
```bash
# Script PyInstaller
pip install pyinstaller
pyinstaller --onefile --windowed --icon=disk2fly.ico app.py
```

**Tâches** :
- Créer `disk2fly.spec`
- Inclure toutes dépendances
- Tester sur machine vierge
- Réduire taille (<15 Mo)

**Fichiers** :
- `build_exe.py` : Script automatisation
- `disk2fly.spec` : Configuration PyInstaller
- `docs/BUILD.md` : Documentation

---

#### 9. Fenêtre Native PyWebView (4-6h) 🔴 DIFFICILE
```python
import webview
webview.create_window('Disk2Fly', 'http://127.0.0.1:8765')
webview.start()
```

**Tâches** :
- Intégrer PyWebView
- Supprimer ouverture navigateur
- System tray icon
- Menu natif

**Complexité** : Haute (refactoring architecture)

---

#### 10. Auto-Updater (2-3h) 🟡 MOYEN
```python
# Vérifier GitHub releases
import requests
latest = requests.get('https://api.github.com/repos/USER/disk2fly/releases/latest')
if latest['tag_name'] > current_version:
    notify_user()
```

**Tâches** :
- API vérification versions
- Téléchargement release
- Installation automatique
- Redémarrage app

---

## 📋 Plan d'Action Recommandé

### Option A : Finalisation Rapide (6-8h)
Focus sur les UIs simples pour atteindre 79% (15/19) :
1. ✅ Affichage taille réelle (1h)
2. ✅ Icônes symlinks (1h)
3. ✅ Info multithread (30min)
4. ✅ Modal reprise scan (2h)
5. 🎯 Multi-disques simplifié (3h)

**Résultat** : Application très complète, utilisable professionnellement

---

### Option B : Finalisation Complète (22-30h)
Toutes les 8 améliorations restantes :
1. Les 4 UIs simples (4-6h)
2. Treemap avancé (4-5h)
3. Multi-disques complet (3-4h)
4. Sécurité (3h)
5. Build .exe (3-4h)
6. PyWebView (4-6h)
7. Auto-updater (2-3h)

**Résultat** : Application 100% complète avec distribution

---

### Option C : Gains Rapides Immédiats (2h)
Seulement les 3 plus faciles :
1. ✅ Taille réelle disque (1h)
2. ✅ Icônes symlinks (1h)
3. ✅ Info multithread (30min)

**Résultat** : 74% (14/19) avec 2h de travail

---

## 🛠️ Implémentation Manuelle - Guide Pratique

### Étape 1 : Taille Réelle Disque (1h)

**1. Ouvrir index.html**
```bash
code "c:\Users\PCS\Documents\ChatGPT\disque\DiskiFree\Disk2Fly\index.html"
```

**2. Chercher la définition du tableau (ligne ~2500)**
```html
<thead>
  <tr>
    <th>Nom</th>
    <th>Taille</th>
    <!-- AJOUTER ICI -->
    <th data-i18n="disk_size">Sur disque</th>
    <th>Type</th>
    <th>Modifié</th>
  </tr>
</thead>
```

**3. Chercher la fonction de génération des lignes (ligne ~3000)**
```javascript
function renderRow(entry) {
    const row = document.createElement('tr');
    
    // Nom
    const nameCell = row.insertCell();
    nameCell.textContent = entry.name;
    
    // Taille logique
    const sizeCell = row.insertCell();
    sizeCell.textContent = formatBytes(entry.size);
    
    // AJOUTER : Taille réelle
    const realSizeCell = row.insertCell();
    if (entry.real_size && entry.real_size !== entry.size) {
        realSizeCell.textContent = formatBytes(entry.real_size);
        const diff = Math.round((1 - entry.real_size / entry.size) * 100);
        if (Math.abs(diff) > 10) {
            const badge = document.createElement('span');
            badge.className = 'badge diff';
            badge.textContent = diff > 0 ? `-${diff}%` : `+${Math.abs(diff)}%`;
            badge.title = diff > 0 ? 'Compression NTFS' : 'Allocation clusters';
            realSizeCell.appendChild(badge);
        }
    } else {
        realSizeCell.textContent = '-';
    }
    
    // ... autres colonnes
}
```

**4. Ajouter CSS**
```css
.badge.diff {
    font-size: 0.75em;
    padding: 2px 6px;
    margin-left: 8px;
    border-radius: 3px;
    background: #e8f5e9;
    color: #2e7d32;
}
```

**5. Tester**
```bash
python app.py
# Ouvrir http://127.0.0.1:8765
# Scanner et vérifier colonne "Sur disque"
```

---

### Étape 2 : Icônes Symlinks (1h)

**1. Modifier fonction renderRow**
```javascript
function renderRow(entry) {
    // ...
    
    // Nom avec icône symlink
    const nameCell = row.insertCell();
    if (entry.is_symlink) {
        nameCell.innerHTML = '🔗 ' + entry.name;
        row.classList.add('symlink-row');
        row.title = `Lien symbolique → ${entry.symlink_target || '[cible inconnue]'}`;
    } else {
        nameCell.textContent = entry.name;
    }
    
    // ...
}
```

**2. Ajouter CSS**
```css
.symlink-row {
    color: #0066cc;
    font-style: italic;
}

.symlink-row:hover {
    background-color: #e3f2fd;
}
```

---

### Étape 3 : Info Multithread (30min)

**1. Chercher section status scan (ligne ~1500)**
```html
<div id="scanStatus" class="scan-status">
    <div class="progress-bar">...</div>
    <div class="scan-stats">
        <span id="scanFiles">0 fichiers</span>
        <span id="scanSize">0 B</span>
        <!-- AJOUTER -->
        <span id="scanWorkers" class="workers-info">
            <span class="icon">⚡</span>
            <span data-i18n="workers_active">Threads actifs</span>:
            <strong id="workerCount">0</strong>
        </span>
    </div>
</div>
```

**2. JavaScript pour afficher**
```javascript
// Dans fonction updateScanStatus
function updateScanStatus(status) {
    // ... code existant ...
    
    // Afficher workers
    const workerCount = status.workers || 4; // Défaut
    document.getElementById('workerCount').textContent = workerCount;
}
```

---

## 📝 Checklist Finale

### UIs Simples
- [ ] Affichage taille réelle disque
- [ ] Icônes liens symboliques
- [ ] Info scan multithread
- [ ] Modal reprise scan

### Fonctionnalités Complètes
- [ ] Treemap avancé
- [ ] Multi-disques
- [ ] Sécurité renforcée

### Distribution
- [ ] Build .exe
- [ ] PyWebView
- [ ] Auto-updater

---

## 🎯 Recommandation

**Commence par Option C (2h)** :
1. Taille réelle disque (1h) - Impact immédiat
2. Icônes symlinks (1h) - Visuel pro
3. Info multithread (30min) - Bonus

Cela portera la progression à **74%** avec seulement 2h de travail manuel simple.

Ensuite, si temps disponible :
4. Multi-disques (3h) → 79%
5. Sécurité (3h) → 84%

---

**Documentation complète disponible dans** :
- `FINAL_STATUS.md` : Plan détaillé
- `IMPLEMENTATION_AUDIT.md` : Analyse technique
- `LISEZMOI.md` : Guide utilisateur
