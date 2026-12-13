# 🔧 Corrections à apporter à Disk2Fly

## 📋 Liste des problèmes identifiés

### 1. ❌ Affichage des scans enregistrés non clair
**Problème** : Le sélecteur des analyses enregistrées n'est pas assez visible et intuitif  
**Image de référence** : Image 1

**Solution à implémenter** :
- [ ] Améliorer le style de la section "ANALYSES ENREGISTRÉES"
- [ ] Rendre le dropdown plus grand et plus visible
- [ ] Ajouter une icône de calendrier/horloge pour indiquer les dates
- [ ] Améliorer le contraste des boutons "Supprimer" et "Nettoyer terminés"
- [ ] Ajouter un tooltip expliquant chaque analyse

**Code à modifier** :
```css
/* Améliorer la visibilité de la section analyses */
.saved-section {
  background: linear-gradient(135deg, #f8f7ff, #fff);
  border: 2px solid var(--p2);
  border-radius: 16px;
  padding: 16px;
  box-shadow: 0 4px 12px rgba(43, 33, 143, 0.15);
}

.saved-section select {
  font-size: 14px;
  min-height: 44px;
  font-weight: 600;
}
```

---

### 2. ❌ Boutons "Supprimer" et "Nettoyer terminés" ne fonctionnent pas
**Problème** : Les boutons dans la section analyses enregistrées ne répondent pas aux clics  
**Image de référence** : Image 1

**Solution à implémenter** :
- [ ] Ajouter les gestionnaires d'événements JavaScript
- [ ] Implémenter la fonction de suppression d'une analyse
- [ ] Implémenter la fonction de nettoyage des analyses terminées
- [ ] Ajouter une confirmation avant suppression

**Code JavaScript à ajouter** :
```javascript
// Gestionnaire pour le bouton Supprimer
$('#btnDeleteScan').addEventListener('click', function() {
  const selectedScan = $('#savedScans').value;
  if (!selectedScan) {
    toast('Veuillez sélectionner une analyse à supprimer');
    return;
  }
  
  if (confirm(`Êtes-vous sûr de vouloir supprimer l'analyse "${selectedScan}" ?\n\n⚠️ Cette action est irréversible.`)) {
    // Appel API pour supprimer
    fetch('/api/delete-scan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scanId: selectedScan })
    })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        toast('✓ Analyse supprimée');
        // Recharger la liste
        loadSavedScans();
      } else {
        toast('❌ Erreur : ' + data.error);
      }
    });
  }
});

// Gestionnaire pour le bouton Nettoyer terminés
$('#btnCleanScans').addEventListener('click', function() {
  if (confirm('Supprimer toutes les analyses terminées ?\n\n⚠️ Cette action est irréversible.')) {
    fetch('/api/clean-scans', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    .then(res => res.json())
    .then(data => {
      toast(`✓ ${data.deleted} analyse(s) supprimée(s)`);
      loadSavedScans();
    });
  }
});
```

---

### 3. ❌ Sélection de texte dans l'interface
**Problème** : Le texte des boutons, onglets et autres éléments UI peut être sélectionné  
**Statut** : ✅ **DÉJÀ CORRIGÉ**

La règle CSS suivante a déjà été ajoutée :
```css
.btn,.tab,.pill,.tag,.stat span,.lab,.eyebrow,.hero-text h2,.brand h1,.disk b,.excl-toggle,.pm,svg{
  -webkit-user-select:none;-moz-user-select:none;-ms-user-select:none;user-select:none}
```

---

### 4. ❌ Affichage des sous-dossiers dans l'arborescence ne marche pas
**Problème** : Cliquer sur un dossier dans l'arborescence ne charge pas ses sous-dossiers  
**Image de référence** : Image 3 (zone arborescence à gauche)

**Solution à implémenter** :
- [ ] Vérifier que les événements de clic sont bien attachés aux nœuds
- [ ] Implémenter le chargement dynamique des enfants
- [ ] Ajouter une animation de chargement
- [ ] Gérer les erreurs de chargement

**Code JavaScript à ajouter/corriger** :
```javascript
// Fonction pour charger les enfants d'un dossier
async function loadChildren(nodeId, path) {
  const node = $(`.node[data-id="${nodeId}"]`);
  const toggle = $('.tg', node);
  
  // Si déjà ouvert, fermer
  if (node.classList.contains('expanded')) {
    node.classList.remove('expanded');
    toggle.textContent = '▸';
    // Masquer les enfants
    $(`.node[data-parent="${nodeId}"]`).forEach(n => n.hidden = true);
    return;
  }
  
  // Charger les enfants
  toggle.textContent = '⏳'; // Indicateur de chargement
  
  try {
    const res = await fetch(`/api/children?path=${encodeURIComponent(path)}&scanId=${currentScanId}`);
    const data = await res.json();
    
    if (data.success) {
      // Créer les nœuds enfants
      const container = node.parentElement;
      data.children.forEach(child => {
        const childNode = createNode(child, nodeId);
        container.appendChild(childNode);
      });
      
      node.classList.add('expanded');
      toggle.textContent = '▾';
      
      toast(`✓ ${data.children.length} élément(s) chargé(s)`);
    } else {
      toast('❌ Erreur de chargement');
      toggle.textContent = '▸';
    }
  } catch (err) {
    toast('❌ Erreur réseau');
    toggle.textContent = '▸';
  }
}

// Fonction pour créer un nœud
function createNode(item, parentId) {
  const node = document.createElement('div');
  node.className = 'node';
  node.dataset.id = item.id;
  node.dataset.parent = parentId;
  node.dataset.path = item.path;
  
  const hasChildren = item.type === 'folder' && item.childCount > 0;
  
  node.innerHTML = `
    ${hasChildren ? '<span class="tg">▸</span>' : '<span class="tg"></span>'}
    <svg><use href="#i-${item.type === 'folder' ? 'folder' : 'file'}"/></svg>
    <span>${item.name}</span>
    ${item.size ? `<span class="sz">${formatSize(item.size)}</span>` : ''}
  `;
  
  if (hasChildren) {
    node.addEventListener('click', () => loadChildren(item.id, item.path));
  }
  
  return node;
}

// Attacher l'événement au chargement initial
document.querySelectorAll('.tree .node').forEach(node => {
  const hasChildren = node.querySelector('.tg').textContent === '▸';
  if (hasChildren) {
    node.addEventListener('click', () => {
      const id = node.dataset.id;
      const path = node.dataset.path;
      loadChildren(id, path);
    });
  }
});
```

---

### 5. ❌ Boutons de l'image 3 ne fonctionnent pas correctement
**Problème** : Les boutons "Ouvrir le dossier", "Favoris", "Exporter", "Emplacement", "Supprimer"  
**Image de référence** : Image 3

**Solutions à implémenter** :

#### 5.1. Bouton "Ouvrir le dossier"
```javascript
$('#btnOpenFolder').addEventListener('click', async function() {
  const selected = getSelectedRows();
  if (selected.length === 0) {
    toast('⚠️ Veuillez sélectionner un élément');
    return;
  }
  
  const item = selected[0];
  const path = item.dataset.path;
  
  try {
    const res = await fetch('/api/open-folder', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path: path })
    });
    
    const data = await res.json();
    if (data.success) {
      toast('✓ Dossier ouvert dans l\'explorateur');
    } else {
      toast('❌ Impossible d\'ouvrir : ' + data.error);
    }
  } catch (err) {
    toast('❌ Erreur réseau');
  }
});
```

#### 5.2. Bouton "Supprimer" avec avertissement
```javascript
$('#btnDelete').addEventListener('click', async function() {
  const selected = getSelectedRows();
  if (selected.length === 0) {
    toast('⚠️ Veuillez sélectionner des éléments');
    return;
  }
  
  // Calculer la taille totale
  const totalSize = selected.reduce((sum, row) => {
    return sum + parseFloat(row.dataset.size || 0);
  }, 0);
  
  const count = selected.length;
  const files = selected.filter(r => r.dataset.type === 'file').length;
  const folders = count - files;
  
  // Afficher le modal de confirmation
  showDeleteConfirmation({
    count: count,
    files: files,
    folders: folders,
    size: totalSize,
    onConfirm: () => {
      deleteItems(selected.map(r => r.dataset.path));
    }
  });
});

function showDeleteConfirmation(options) {
  const modal = document.createElement('div');
  modal.className = 'modal show';
  modal.innerHTML = `
    <div class="dialog">
      <h3>⚠️ Confirmer la suppression</h3>
      <p>Vous êtes sur le point de supprimer :</p>
      <ul style="margin: 12px 0; padding-left: 20px;">
        <li><b>${options.count}</b> élément${options.count > 1 ? 's' : ''}</li>
        ${options.files > 0 ? `<li>${options.files} fichier${options.files > 1 ? 's' : ''}</li>` : ''}
        ${options.folders > 0 ? `<li>${options.folders} dossier${options.folders > 1 ? 's' : ''}</li>` : ''}
        <li>Taille totale : <b>${formatSize(options.size)}</b></li>
      </ul>
      <p><b>⚠️ Les éléments seront envoyés à la corbeille.</b></p>
      <p style="font-size: 11px; color: var(--muted); margin-top: 8px;">
        Vous pourrez les restaurer depuis la corbeille de votre système.
      </p>
      <div class="dialog-actions">
        <button class="btn" id="modalCancel">Annuler</button>
        <button class="btn btn-danger" id="modalConfirm">
          <svg><use href="#i-trash"/></svg>
          Supprimer
        </button>
      </div>
    </div>
  `;
  
  document.body.appendChild(modal);
  
  $('#modalCancel', modal).onclick = () => modal.remove();
  $('#modalConfirm', modal).onclick = () => {
    modal.remove();
    options.onConfirm();
  };
  
  // Fermer avec Échap
  modal.addEventListener('keydown', e => {
    if (e.key === 'Escape') modal.remove();
  });
}

async function deleteItems(paths) {
  toast('🗑️ Suppression en cours...');
  
  try {
    const res = await fetch('/api/delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ paths: paths })
    });
    
    const data = await res.json();
    if (data.success) {
      toast(`✓ ${data.deleted} élément(s) supprimé(s)`);
      // Recharger la vue
      refreshCurrentView();
    } else {
      toast('❌ Erreur : ' + data.error);
    }
  } catch (err) {
    toast('❌ Erreur réseau');
  }
}
```

---

### 6. ❌ Onglets vides malgré le scan
**Problème** : Les onglets "Dashboard", "Doublons", "Nettoyage", etc. restent vides  
**Image de référence** : Image 2

**Solutions à implémenter** :

#### 6.1. Vérifier que les données sont chargées
```javascript
function loadTabData(tabId) {
  switch(tabId) {
    case 'dashboard':
      loadDashboardStats();
      break;
    case 'doublons':
      loadDuplicates();
      break;
    case 'nettoyage':
      loadCleanupSuggestions();
      break;
    case 'plus-gros':
      loadLargestFiles();
      break;
    case 'changements':
      loadChanges();
      break;
    case 'treemap':
      loadTreemap();
      break;
    case 'extensions':
      loadExtensions();
      break;
    case 'systeme':
      loadSystemFiles();
      break;
    case 'periode':
      loadByPeriod();
      break;
    case 'taille':
      loadBySize();
      break;
    // ... autres onglets
  }
}

// Modifier la fonction showTab pour charger les données
function showTab(id) {
  $$('.tab').forEach(t => t.setAttribute('aria-selected', t.dataset.id === id));
  $$('.view').forEach(v => v.hidden = v.id !== 'v-' + id);
  
  // Charger les données de l'onglet si nécessaire
  if (!tabsLoaded[id]) {
    loadTabData(id);
    tabsLoaded[id] = true;
  }
}
```

#### 6.2. Implémenter les fonctions de chargement
```javascript
async function loadDashboardStats() {
  try {
    const res = await fetch(`/api/stats?scanId=${currentScanId}`);
    const data = await res.json();
    
    if (data.success) {
      renderDashboard(data.stats);
    } else {
      showEmptyState('dashboard', 'Aucune donnée disponible');
    }
  } catch (err) {
    showEmptyState('dashboard', 'Erreur de chargement');
  }
}

function renderDashboard(stats) {
  const container = $('#v-dashboard .page');
  container.innerHTML = `
    <div class="stats">
      <div class="stat s-files">
        <span><svg><use href="#i-file"/></svg>FICHIERS</span>
        <b>${nf(stats.files)}</b>
      </div>
      <div class="stat s-folders">
        <span><svg><use href="#i-folder"/></svg>DOSSIERS</span>
        <b>${nf(stats.folders)}</b>
      </div>
      <div class="stat s-space">
        <span><svg><use href="#i-hdd"/></svg>ESPACE</span>
        <b>${formatSize(stats.size)}</b>
      </div>
    </div>
    <!-- Autres éléments du dashboard -->
  `;
}
```

---

## 🎯 Priorités

1. **URGENT** : Bouton supprimer avec avertissement (#5.2)
2. **URGENT** : Affichage des sous-dossiers (#4)
3. **IMPORTANT** : Boutons analyses enregistrées (#2)
4. **IMPORTANT** : Onglets vides (#6)
5. **MOYEN** : Améliorer l'affichage des scans (#1)
6. **FAIT** : Sélection de texte (#3) ✅

---

## 📝 Notes techniques

### Helpers à créer
```javascript
// Sélecteur simplifié
function $(sel, ctx = document) {
  return ctx.querySelector(sel);
}

function $$(sel, ctx = document) {
  return [...ctx.querySelectorAll(sel)];
}

// Formatter la taille
function formatSize(bytes) {
  if (bytes === 0) return '0 o';
  const k = 1024;
  const sizes = ['o', 'Ko', 'Mo', 'Go', 'To'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// Nombre formaté
const nf = n => n.toLocaleString('fr-FR');

// Obtenir les lignes sélectionnées
function getSelectedRows() {
  return $$('#rows .tr input:checked').map(c => c.closest('.tr'));
}
```

---

## ✅ Checklist de test

Après implémentation, tester :
- [ ] Chargement d'une analyse enregistrée
- [ ] Suppression d'une analyse avec confirmation
- [ ] Nettoyage des analyses terminées
- [ ] Expansion/collapse des dossiers dans l'arborescence
- [ ] Ouverture d'un dossier dans l'explorateur
- [ ] Suppression de fichiers avec modal de confirmation
- [ ] Contenu de tous les onglets après scan
- [ ] Sélection de texte (doit être bloquée sur UI)

---

**Date de création** : 12 décembre 2024  
**Version** : 1.0  
**Statut** : 📋 En attente d'implémentation
