/**
 * Disk2Fly - Corrections et améliorations
 * Ce fichier contient les corrections pour les problèmes identifiés
 */

(function() {
  'use strict';

// ============================================
// HELPERS ET UTILITAIRES
// ============================================

// Sélecteurs simplifiés
const $ = (sel, ctx = document) => ctx.querySelector(sel);
const $$ = (sel, ctx = document) => [...ctx.querySelectorAll(sel)];

// Formatter la taille
function formatSize(bytes) {
  if (!bytes || bytes === 0) return '0 o';
  const k = 1024;
  const sizes = ['o', 'Ko', 'Mo', 'Go', 'To'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// Nombre formaté
const nf = n => (n || 0).toLocaleString('fr-FR');

// Obtenir les lignes sélectionnées
function getSelectedRows() {
  return $$('#rows .tr input:checked').map(c => c.closest('.tr'));
}

// Toast notification amélioré
function toast(message, options = {}) {
  let toastEl = $('.toast');
  if (!toastEl) {
    toastEl = document.createElement('div');
    toastEl.className = 'toast';
    toastEl.setAttribute('role', 'status');
    document.body.appendChild(toastEl);
  }
  
  toastEl.textContent = message;
  toastEl.hidden = false;
  
  if (options.action) {
    const btn = document.createElement('button');
    btn.className = 'tbtn';
    btn.textContent = options.action.label;
    btn.onclick = () => {
      toastEl.hidden = true;
      options.action.fn();
    };
    toastEl.appendChild(btn);
  }
  
  clearTimeout(window.toastTimer);
  window.toastTimer = setTimeout(() => {
    toastEl.hidden = true;
  }, options.duration || 2500);
}

// ============================================
// CORRECTION 1: GESTION DES ANALYSES ENREGISTRÉES
// ============================================

// Gestionnaire pour le bouton Supprimer une analyse
function initDeleteScanButton() {
  const btnDelete = $('.menu#m-saved .btn-danger');
  if (!btnDelete) return;
  
  btnDelete.addEventListener('click', function() {
    const select = $('.menu#m-saved select');
    const selectedIndex = select.selectedIndex;
    
    if (selectedIndex === 0) {
      toast('⚠️ Veuillez sélectionner une analyse à supprimer');
      return;
    }
    
    const selectedText = select.options[selectedIndex].text;
    
    // Modal de confirmation
    showConfirmModal({
      title: '⚠️ Supprimer l\'analyse',
      message: `Voulez-vous vraiment supprimer l'analyse :\n\n"${selectedText}"\n\n⚠️ Cette action est irréversible.`,
      confirmText: 'Supprimer',
      confirmClass: 'btn-danger',
      onConfirm: () => {
        // Simuler la suppression (à remplacer par un vrai appel API)
        select.remove(selectedIndex);
        toast('✓ Analyse supprimée avec succès');
        
        // Si c'était la dernière, réinitialiser
        if (select.options.length === 1) {
          toast('ℹ️ Aucune analyse enregistrée');
        }
        
        // TODO: Appel API réel
        // fetch('/api/delete-scan', { ... })
      }
    });
  });
}

// Gestionnaire pour le bouton Nettoyer terminés
function initCleanScansButton() {
  const btnClean = $('.menu#m-saved .btn:not(.btn-danger)');
  if (!btnClean || btnClean.textContent.indexOf('Nettoyer') === -1) return;
  
  btnClean.addEventListener('click', function() {
    showConfirmModal({
      title: '🧹 Nettoyer les analyses',
      message: 'Supprimer toutes les analyses terminées ?\n\n⚠️ Cette action est irréversible.',
      confirmText: 'Nettoyer',
      confirmClass: 'btn-danger',
      onConfirm: () => {
        // Simuler le nettoyage
        const select = $('.menu#m-saved select');
        const count = select.options.length - 1; // -1 pour l'option par défaut
        
        // Garder seulement la première option
        while (select.options.length > 1) {
          select.remove(1);
        }
        
        toast(`✓ ${count} analyse(s) nettoyée(s)`);
        
        // TODO: Appel API réel
        // fetch('/api/clean-scans', { ... })
      }
    });
  });
}

// ============================================
// CORRECTION 2: ARBORESCENCE DES DOSSIERS
// ============================================

// Variable pour stocker l'état des nœuds
const treeState = new Map();

// Fonction pour charger les enfants d'un dossier
async function loadChildren(nodeElement) {
  const path = nodeElement.dataset.path;
  const nodeId = nodeElement.dataset.id;
  const toggle = $('.tg', nodeElement);
  
  if (!toggle || toggle.textContent === '') return; // Pas un dossier
  
  // Si déjà ouvert, fermer
  if (nodeElement.classList.contains('expanded')) {
    nodeElement.classList.remove('expanded');
    toggle.textContent = '▸';
    
    // Masquer tous les enfants
    $$('.node').forEach(n => {
      if (n.dataset.parent === nodeId) {
        n.hidden = true;
        // Fermer récursivement
        if (n.classList.contains('expanded')) {
          $('.tg', n).textContent = '▸';
          n.classList.remove('expanded');
        }
      }
    });
    return;
  }
  
  // Si déjà chargé, juste afficher
  if (treeState.has(nodeId)) {
    nodeElement.classList.add('expanded');
    toggle.textContent = '▾';
    
    $$('.node').forEach(n => {
      if (n.dataset.parent === nodeId) {
        n.hidden = false;
      }
    });
    return;
  }
  
  // Charger depuis le serveur
  toggle.textContent = '⏳';
  
  try {
    // TODO: Remplacer par le vrai endpoint
    // const res = await fetch(`/api/children?path=${encodeURIComponent(path)}&scanId=${currentScanId}`);
    // const data = await res.json();
    
    // Simulation pour la démo
    await new Promise(resolve => setTimeout(resolve, 300));
    const mockData = {
      success: true,
      children: [
        { id: `${nodeId}-1`, name: 'Documents', type: 'folder', size: 1024000, childCount: 5 },
        { id: `${nodeId}-2`, name: 'Images', type: 'folder', size: 5024000, childCount: 120 },
        { id: `${nodeId}-3`, name: 'Vidéos', type: 'folder', size: 15024000, childCount: 15 },
      ]
    };
    
    if (mockData.success) {
      const container = nodeElement.parentElement;
      const indent = (nodeElement.dataset.level || 0) * 1 + 1;
      
      mockData.children.forEach(child => {
        const childNode = createTreeNode(child, nodeId, indent);
        // Insérer après le parent
        const nextSibling = findNextSibling(nodeElement);
        if (nextSibling) {
          container.insertBefore(childNode, nextSibling);
        } else {
          container.appendChild(childNode);
        }
      });
      
      treeState.set(nodeId, true);
      nodeElement.classList.add('expanded');
      toggle.textContent = '▾';
      
      toast(`✓ ${mockData.children.length} élément(s) chargé(s)`);
    } else {
      toast('❌ Erreur de chargement');
      toggle.textContent = '▸';
    }
  } catch (err) {
    console.error('Erreur:', err);
    toast('❌ Erreur réseau');
    toggle.textContent = '▸';
  }
}

// Créer un nœud d'arborescence
function createTreeNode(item, parentId, level) {
  const node = document.createElement('div');
  node.className = 'node';
  node.dataset.id = item.id;
  node.dataset.parent = parentId;
  node.dataset.path = item.path || `${parentId}/${item.name}`;
  node.dataset.level = level;
  node.style.paddingLeft = (level * 16) + 'px';
  
  const hasChildren = item.type === 'folder' && item.childCount > 0;
  
  node.innerHTML = `
    ${hasChildren ? '<span class="tg">▸</span>' : '<span class="tg"></span>'}
    <svg><use href="#i-${item.type === 'folder' ? 'folder' : 'file'}"/></svg>
    <span>${item.name}</span>
    ${item.size ? `<span class="sz">${formatSize(item.size)}</span>` : ''}
  `;
  
  if (hasChildren) {
    node.style.cursor = 'pointer';
    node.addEventListener('click', (e) => {
      e.stopPropagation();
      loadChildren(node);
    });
  }
  
  return node;
}

// Trouver le prochain sibling (hors enfants)
function findNextSibling(node) {
  const nodeId = node.dataset.id;
  const nodes = $$('.node');
  const startIndex = nodes.indexOf(node);
  
  for (let i = startIndex + 1; i < nodes.length; i++) {
    const current = nodes[i];
    if (current.dataset.parent !== nodeId) {
      return current;
    }
  }
  
  return null;
}

// Initialiser l'arborescence
function initTreeView() {
  // L'event listener sur #treeBody existe déjà dans index.html (ligne ~1023)
  // Il appelle navigate() automatiquement au clic sur .node
  // Pas besoin de le redéfinir ici
  
  const treeBody = $('#treeBody');
  if (treeBody) {
    console.log('✓ Arborescence disponible - navigation gérée par index.html');
  } else {
    console.warn('❌ TreeBody non trouvé');
  }
}

// ============================================
// CORRECTION 3: BOUTON OUVRIR LE DOSSIER
// ============================================

function initOpenFolderButton() {
  // Chercher le bouton "Ouvrir le dossier"
  const btnOpen = $('[data-sel="open"]') || $$('.btn').find(b => 
    b.textContent.includes('Ouvrir') && b.textContent.includes('dossier')
  );
  
  if (!btnOpen) return;
  
  btnOpen.addEventListener('click', function() {
    const selected = getSelectedRows();
    
    if (selected.length === 0) {
      toast('⚠️ Veuillez sélectionner un élément');
      return;
    }
    
    const item = selected[0];
    const pathStr = item.dataset.path || '';
    
    if (!pathStr) {
      toast('❌ Chemin non disponible');
      return;
    }
    
    // Parser le chemin et naviguer
    const pathParts = pathStr.split(/[\\/]+/).map(s => s.trim()).filter(Boolean);
    
    // S'assurer que le premier élément est un lecteur
    if (!pathParts.length || !/^[A-Za-z]:$/.test(pathParts[0])) {
      pathParts.unshift('C:');
    }
    pathParts[0] = pathParts[0].toUpperCase();
    
    // Utiliser la fonction navigate globale si disponible
    if (typeof navigate === 'function') {
      navigate(pathParts);
      toast('📂 Dossier ouvert');
    } else {
      toast('❌ Fonction de navigation non disponible');
    }
  });
}

// ============================================
// CORRECTION 4: BOUTON SUPPRIMER AVEC AVERTISSEMENT
// ============================================

function initDeleteButton() {
  // Chercher le bouton supprimer
  const btnDelete = $('[data-sel="del"]') || $$('.btn-danger').find(b => 
    b.textContent.includes('Supprimer')
  );
  
  if (!btnDelete) return;
  
  // Remplacer le gestionnaire existant
  const oldHandler = btnDelete.onclick;
  btnDelete.onclick = null;
  
  btnDelete.addEventListener('click', function(e) {
    e.preventDefault();
    e.stopPropagation();
    
    const selected = getSelectedRows();
    
    if (selected.length === 0) {
      toast('⚠️ Veuillez sélectionner des éléments');
      return;
    }
    
    // Calculer les informations
    let totalSize = 0;
    let files = 0;
    let folders = 0;
    const paths = [];
    
    selected.forEach(row => {
      const type = row.dataset.type || 'file';
      const size = parseFloat(row.dataset.size || 0);
      const path = row.dataset.path || '';
      
      totalSize += size;
      if (type === 'file') files++;
      else folders++;
      paths.push(path);
    });
    
    // Afficher le modal de confirmation
    showDeleteConfirmation({
      count: selected.length,
      files: files,
      folders: folders,
      size: totalSize,
      paths: paths
    });
  });
}

// Modal de confirmation de suppression
function showDeleteConfirmation(options) {
  const modal = document.createElement('div');
  modal.className = 'modal show';
  modal.setAttribute('role', 'dialog');
  modal.setAttribute('aria-modal', 'true');
  
  modal.innerHTML = `
    <div class="dialog" style="max-width: 480px;">
      <h3 style="margin: 0 0 12px; font-size: 18px; color: var(--vd2);">
        ⚠️ Confirmer la suppression
      </h3>
      <p style="margin: 0 0 12px; color: var(--text);">
        Vous êtes sur le point de supprimer :
      </p>
      <ul style="margin: 0 0 16px; padding-left: 24px; color: var(--vd2); font-size: 13px;">
        <li><b>${options.count}</b> élément${options.count > 1 ? 's' : ''} au total</li>
        ${options.files > 0 ? `<li>${options.files} fichier${options.files > 1 ? 's' : ''}</li>` : ''}
        ${options.folders > 0 ? `<li>${options.folders} dossier${options.folders > 1 ? 's' : ''}</li>` : ''}
        <li>Taille totale : <b>${formatSize(options.size)}</b></li>
      </ul>
      <div style="padding: 12px; background: #fff6e0; border: 1px solid #f3dfae; border-left: 4px solid var(--gold); border-radius: 10px; margin-bottom: 16px;">
        <p style="margin: 0; font-size: 12px; color: var(--vd2);">
          <b>🗑️ Les éléments seront envoyés à la corbeille.</b>
        </p>
        <p style="margin: 6px 0 0; font-size: 11px; color: var(--muted);">
          Vous pourrez les restaurer depuis la corbeille de votre système d'exploitation.
        </p>
      </div>
      <div class="dialog-actions" style="display: flex; gap: 8px; justify-content: flex-end;">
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
    deleteItems(options.paths);
  };
  
  // Fermer avec Échap
  document.addEventListener('keydown', function escHandler(e) {
    if (e.key === 'Escape') {
      modal.remove();
      document.removeEventListener('keydown', escHandler);
    }
  });
  
  // Focus sur le bouton annuler
  setTimeout(() => $('#modalCancel', modal).focus(), 100);
}

// Fonction de suppression
async function deleteItems(paths) {
  if (!paths || paths.length === 0) return;
  
  toast('🗑️ Suppression en cours...');
  
  try {
    // TODO: Appel API réel
    // const res = await fetch('/api/delete', {
    //   method: 'POST',
    //   headers: { 'Content-Type': 'application/json' },
    //   body: JSON.stringify({ paths: paths })
    // });
    // const data = await res.json();
    
    // Simulation
    await new Promise(resolve => setTimeout(resolve, 800));
    
    toast(`✓ ${paths.length} élément(s) supprimé(s)`, {
      duration: 3000,
      action: {
        label: 'Annuler',
        fn: () => toast('⚠️ Annulation non implémentée (démo)')
      }
    });
    
    // Rafraîchir la vue
    setTimeout(() => {
      // TODO: Recharger les données
      // refreshCurrentView();
    }, 500);
    
  } catch (err) {
    console.error('Erreur:', err);
    toast('❌ Erreur lors de la suppression');
  }
}

// ============================================
// CORRECTION 5: MODAL DE CONFIRMATION GÉNÉRIQUE
// ============================================

function showConfirmModal(options) {
  const modal = document.createElement('div');
  modal.className = 'modal show';
  modal.setAttribute('role', 'dialog');
  modal.setAttribute('aria-modal', 'true');
  
  modal.innerHTML = `
    <div class="dialog" style="max-width: 420px;">
      <h3 style="margin: 0 0 12px; font-size: 18px; color: var(--vd2);">
        ${options.title}
      </h3>
      <p style="margin: 0 0 20px; color: var(--text); white-space: pre-line;">
        ${options.message}
      </p>
      <div class="dialog-actions" style="display: flex; gap: 8px; justify-content: flex-end;">
        <button class="btn" id="modalCancel">Annuler</button>
        <button class="btn ${options.confirmClass || 'btn-primary'}" id="modalConfirm">
          ${options.confirmText || 'Confirmer'}
        </button>
      </div>
    </div>
  `;
  
  document.body.appendChild(modal);
  
  $('#modalCancel', modal).onclick = () => {
    modal.remove();
    if (options.onCancel) options.onCancel();
  };
  
  $('#modalConfirm', modal).onclick = () => {
    modal.remove();
    if (options.onConfirm) options.onConfirm();
  };
  
  // Fermer avec Échap
  document.addEventListener('keydown', function escHandler(e) {
    if (e.key === 'Escape') {
      modal.remove();
      if (options.onCancel) options.onCancel();
      document.removeEventListener('keydown', escHandler);
    }
  });
}

// ============================================
// INITIALISATION
// ============================================

// Désactiver la sélection sur tous les éléments UI
function disableTextSelection() {
  const selectors = [
    // Boutons et onglets
    '.btn', '.tab', '.pill', '.tag', '.chip', '.badge', 'button', 'button *', '.btn *', '.tab *',
    'a.btn', 'a.tab', '.chip *', '.badge *',
    
    // Stats et labels
    '.stat span', '.lab', '.eyebrow', '.count-b', '.tl', '.tl *',
    
    // Headers et titres
    'h1', 'h2', 'h3', 'h4', '.hero-text h2', '.brand h1', '.card-title', '.section-title',
    '.mh', '.caps', '.exh h3', '.empty strong', '.page h2', '.page h3',
    
    // Conteneurs principaux
    '.hero', '.card', '.disks', '.stats', '.tabs', '.hero-text', '.brand', '.tags',
    
    // Navigation et toolbars
    '.toolbar', '.sidebar', '.navbar', '.menu', '.menu *', '.mrow', '.mrow *',
    'nav', 'nav *', '.breadcrumb', '.breadcrumb *', '.saved-actions', '.saved-actions *',
    
    // Formulaires et labels
    'label', '.fg label', '.fl', '.chk label', '.switch',
    
    // Arborescence
    '.node', '.tnode', '.tree', '.ph',
    
    // Zone de dépôt et messages
    '.drop-zone', '.drop-zone *', '.empty', '.empty *', '.note-s', '.hint', '.warn',
    
    // TABLEAU DE RÉSULTATS - En-têtes et lignes
    '.th', '.th span', '.tr', '.tr span', '.tbl .nm', '.sz', '.share', '.up', '.dn', '.fl0',
    
    // Autres éléments UI
    '.disk b', '.excl-toggle', '.pm', 'svg', '.disks-h', '.foot',
    '.exh', '.exh *', '.sortcard', '.pick b', '.page-heading', '.page-heading *',
    '.section-header', '.section-header *'
  ];
  
  // Créer une règle CSS globale avec !important
  const style = document.createElement('style');
  style.textContent = `
    ${selectors.join(',')} {
      -webkit-user-select: none !important;
      -moz-user-select: none !important;
      -ms-user-select: none !important;
      user-select: none !important;
      cursor: default;
    }
    
    /* Exceptions : éléments qui DOIVENT rester sélectionnables */
    input, textarea, .field, .path-input, 
    [contenteditable="true"], .selectable,
    table td, .tbody, .name-text {
      -webkit-user-select: text !important;
      -moz-user-select: text !important;
      -ms-user-select: text !important;
      user-select: text !important;
      cursor: text !important;
    }
  `;
  document.head.appendChild(style);
  
  console.log('✓ Sélection de texte désactivée sur les éléments UI');
  console.log('✓ ' + selectors.length + ' sélecteurs appliqués');
}

function initCorrections() {
  console.log('🔧 Initialisation des corrections Disk2Fly...');
  
  // Attendre que le DOM soit prêt
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', runInit);
  } else {
    runInit();
  }
}

function runInit() {
  try {
    // Désactiver la sélection de texte
    disableTextSelection();
    
    // Correction 1: Analyses enregistrées
    initDeleteScanButton();
    initCleanScansButton();
    console.log('✓ Boutons analyses enregistrées initialisés');
    
    // Correction 2: Arborescence
    initTreeView();
    console.log('✓ Arborescence initialisée');
    
    // Correction 3: Ouvrir dossier
    initOpenFolderButton();
    console.log('✓ Bouton ouvrir dossier initialisé');
    
    // Correction 4: Supprimer avec avertissement
    initDeleteButton();
    console.log('✓ Bouton supprimer initialisé');
    
    console.log('✅ Toutes les corrections ont été appliquées');
    
  } catch (err) {
    console.error('❌ Erreur lors de l\'initialisation:', err);
  }
}

// Lancer l'initialisation
initCorrections();

})(); // Fin de l'IIFE

