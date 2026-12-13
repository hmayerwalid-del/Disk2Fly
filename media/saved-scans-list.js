/**
 * Disk2Fly - Liste personnalisée des analyses enregistrées
 * Remplace le <select> par une liste interactive avec boutons de suppression
 */

(function() {
  'use strict';

  // Configuration
  const CONFIG = {
    showDetailedInfo: false, // Basculer entre infos basiques et complètes
    confirmDelete: true,     // Demander confirmation avant suppression
  };

  // État
  let isOpen = false;
  let scans = [];
  let currentScanId = null;

  // Helpers
  const $ = (sel, ctx = document) => ctx.querySelector(sel);
  const $$ = (sel, ctx = document) => [...ctx.querySelectorAll(sel)];

  function formatSize(bytes) {
    if (!bytes || bytes === 0) return '0 o';
    const k = 1024;
    const sizes = ['o', 'Ko', 'Mo', 'Go', 'To'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  }

  function formatDate(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const now = new Date();
    const diffDays = Math.floor((now - date) / (1000 * 60 * 60 * 24));
    
    if (diffDays === 0) return 'Aujourd\'hui';
    if (diffDays === 1) return 'Hier';
    if (diffDays < 7) return `Il y a ${diffDays} jours`;
    if (diffDays < 30) return `Il y a ${Math.floor(diffDays / 7)} semaines`;
    
    return date.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' });
  }

  function nf(n) {
    return (n || 0).toLocaleString('fr-FR');
  }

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
    
    clearTimeout(window.toastTimer);
    window.toastTimer = setTimeout(() => {
      toastEl.hidden = true;
    }, options.duration || 2500);
  }

  // Créer le HTML du composant
  function createSavedScansList() {
    const menuContainer = $('.menu#m-saved');
    if (!menuContainer) {
      console.warn('[SavedScansList] Menu #m-saved introuvable');
      return;
    }

    // Remplacer le contenu du menu
    menuContainer.innerHTML = `
      <div class="saved-scans-list">
        <div class="saved-scans-trigger">
          <span class="saved-scans-label">Analyses enregistrées...</span>
          <svg class="saved-scans-arrow"><use href="#i-down"/></svg>
        </div>
        <div class="saved-scans-dropdown" hidden>
          <div class="saved-scans-header">
            <span class="saved-scans-count">0 analyse</span>
            <button class="saved-scans-toggle-detail" title="Basculer niveau de détail">
              <svg><use href="#i-info"/></svg>
            </button>
          </div>
          <div class="saved-scans-items">
            <div class="saved-scans-empty">
              <svg><use href="#i-inbox"/></svg>
              <p>Aucune analyse enregistrée</p>
            </div>
          </div>
          <div class="saved-scans-footer">
            <button class="btn btn-sm saved-scans-clean" title="Supprimer toutes les analyses terminées">
              🧹 Nettoyer
            </button>
          </div>
        </div>
      </div>
    `;

    // Ajouter les styles
    addStyles();

    // Attacher les événements
    attachEvents();

    // Charger les analyses
    loadScans();

    console.log('✓ Liste personnalisée des analyses enregistrées initialisée');
  }

  // Styles CSS pour le composant
  function addStyles() {
    if ($('#saved-scans-styles')) return;

    const style = document.createElement('style');
    style.id = 'saved-scans-styles';
    style.textContent = `
      .saved-scans-list {
        position: relative;
        width: 100%;
      }

      .saved-scans-trigger {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        padding: 10px 14px;
        background: var(--p0);
        border: 1px solid var(--p2);
        border-radius: 10px;
        cursor: pointer;
        transition: all 0.2s ease;
        user-select: none;
      }

      .saved-scans-trigger:hover {
        background: white;
        border-color: var(--v1);
      }

      .saved-scans-trigger.open {
        border-bottom-left-radius: 0;
        border-bottom-right-radius: 0;
        border-bottom-color: transparent;
        background: white;
      }

      .saved-scans-label {
        flex: 1;
        font-size: 13px;
        color: var(--text);
      }

      .saved-scans-arrow {
        width: 14px;
        height: 14px;
        transition: transform 0.2s ease;
        color: var(--muted);
      }

      .saved-scans-trigger.open .saved-scans-arrow {
        transform: rotate(180deg);
      }

      .saved-scans-dropdown {
        position: absolute;
        top: 100%;
        left: 0;
        right: 0;
        background: white;
        border: 1px solid var(--v1);
        border-top: none;
        border-bottom-left-radius: 10px;
        border-bottom-right-radius: 10px;
        box-shadow: 0 4px 12px rgba(43, 33, 143, 0.15);
        z-index: 100;
        max-height: 400px;
        overflow: hidden;
        display: flex;
        flex-direction: column;
      }

      .saved-scans-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 8px 14px;
        border-bottom: 1px solid var(--p1);
        background: var(--p0);
      }

      .saved-scans-count {
        font-size: 12px;
        font-weight: 600;
        color: var(--muted);
        text-transform: uppercase;
        letter-spacing: 0.5px;
      }

      .saved-scans-toggle-detail {
        padding: 4px;
        background: none;
        border: none;
        cursor: pointer;
        color: var(--muted);
        transition: color 0.2s ease;
      }

      .saved-scans-toggle-detail:hover {
        color: var(--v1);
      }

      .saved-scans-toggle-detail svg {
        width: 16px;
        height: 16px;
      }

      .saved-scans-items {
        flex: 1;
        overflow-y: auto;
        max-height: 300px;
      }

      .saved-scans-empty {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 8px;
        padding: 32px 16px;
        color: var(--muted);
        text-align: center;
      }

      .saved-scans-empty svg {
        width: 32px;
        height: 32px;
        opacity: 0.5;
      }

      .saved-scans-empty p {
        font-size: 12px;
      }

      .saved-scan-item {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        padding: 10px 14px;
        border-bottom: 1px solid var(--p1);
        transition: background 0.15s ease;
        cursor: pointer;
      }

      .saved-scan-item:hover {
        background: var(--p0);
      }

      .saved-scan-item:last-child {
        border-bottom: none;
      }

      .saved-scan-item.active {
        background: var(--p1);
      }

      .saved-scan-item.pinned {
        border-left: 3px solid var(--gold);
      }

      .saved-scan-item.compare-selected {
        background: var(--p2);
        border: 2px solid var(--v1);
      }

      .saved-scan-info {
        flex: 1;
        min-width: 0;
      }

      .saved-scan-path {
        font-size: 13px;
        font-weight: 600;
        color: var(--text);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        margin-bottom: 2px;
      }

      .saved-scan-meta {
        display: flex;
        align-items: center;
        gap: 12px;
        font-size: 11px;
        color: var(--muted);
      }

      .saved-scan-meta-item {
        display: flex;
        align-items: center;
        gap: 4px;
      }

      .saved-scan-meta-item svg {
        width: 12px;
        height: 12px;
      }

      .saved-scan-details {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-top: 4px;
        font-size: 11px;
      }

      .saved-scan-detail {
        padding: 2px 6px;
        background: var(--p1);
        border-radius: 4px;
        color: var(--vd1);
      }

      .saved-scan-status {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 10px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.3px;
      }

      .saved-scan-status.done {
        background: #d4edda;
        color: #155724;
      }

      .saved-scan-status.running {
        background: #fff3cd;
        color: #856404;
      }

      .saved-scan-status.interrupted {
        background: #f8d7da;
        color: #721c24;
      }

      .saved-scan-actions {
        display: flex;
        gap: 4px;
      }

      .saved-scan-pin,
      .saved-scan-compare,
      .saved-scan-export,
      .saved-scan-share,
      .saved-scan-delete {
        padding: 6px;
        background: none;
        border: none;
        cursor: pointer;
        color: var(--muted);
        transition: all 0.2s ease;
        border-radius: 6px;
      }

      .saved-scan-pin:hover {
        background: var(--gold);
        color: white;
      }

      .saved-scan-compare:hover {
        background: var(--v1);
        color: white;
      }

      .saved-scan-export:hover {
        background: var(--ok);
        color: white;
      }

      .saved-scan-share:hover {
        background: var(--v2);
        color: white;
      }

      .saved-scan-delete:hover {
        padding: 6px;
        background: none;
        border: none;
        cursor: pointer;
        color: var(--muted);
        transition: all 0.2s ease;
        border-radius: 6px;
      }

      .saved-scan-delete:hover {
        background: var(--bad);
        color: white;
      }

      .saved-scan-pin svg,
      .saved-scan-compare svg,
      .saved-scan-export svg,
      .saved-scan-share svg,
      .saved-scan-delete svg {
        width: 16px;
        height: 16px;
      }

      .saved-scan-pinned {
        font-size: 10px;
        margin-left: 4px;
      }

      .saved-scans-footer {
        padding: 8px 14px;
        border-top: 1px solid var(--p1);
        background: var(--p0);
      }

      .saved-scans-clean {
        width: 100%;
        height: 28px;
        font-size: 12px;
        font-weight: 600;
      }

      /* Animation d'entrée */
      @keyframes slideDown {
        from {
          opacity: 0;
          transform: translateY(-10px);
        }
        to {
          opacity: 1;
          transform: translateY(0);
        }
      }

      .saved-scans-dropdown:not([hidden]) {
        animation: slideDown 0.2s ease;
      }
    `;

    document.head.appendChild(style);
  }

  // Attacher les événements
  function attachEvents() {
    const trigger = $('.saved-scans-trigger');
    const dropdown = $('.saved-scans-dropdown');
    const toggleDetail = $('.saved-scans-toggle-detail');
    const cleanBtn = $('.saved-scans-clean');

    if (!trigger || !dropdown) return;

    // Toggle dropdown
    trigger.addEventListener('click', () => {
      isOpen = !isOpen;
      trigger.classList.toggle('open', isOpen);
      dropdown.hidden = !isOpen;
    });

    // Fermer au clic extérieur
    document.addEventListener('click', (e) => {
      if (isOpen && !e.target.closest('.saved-scans-list')) {
        isOpen = false;
        trigger.classList.remove('open');
        dropdown.hidden = true;
      }
    });

    // Toggle niveau de détail
    if (toggleDetail) {
      toggleDetail.addEventListener('click', (e) => {
        e.stopPropagation();
        CONFIG.showDetailedInfo = !CONFIG.showDetailedInfo;
        renderScans();
        toast(CONFIG.showDetailedInfo ? '📊 Infos détaillées' : '📋 Infos basiques');
      });
    }

    // Nettoyer
    if (cleanBtn) {
      cleanBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        cleanScans();
      });
    }
  }

  // Charger les analyses
  async function loadScans() {
    try {
      const res = await fetch('/api/scans');
      const data = await res.json();
      
      scans = data || [];
      renderScans();
    } catch (err) {
      console.error('[SavedScansList] Erreur chargement:', err);
      toast('❌ Erreur de chargement');
    }
  }

  // Rendre la liste
  function renderScans() {
    const container = $('.saved-scans-items');
    const count = $('.saved-scans-count');
    const trigger = $('.saved-scans-trigger');
    
    if (!container || !count || !trigger) return;

    // Mettre à jour le compteur
    const totalScans = scans.length;
    count.textContent = `${totalScans} analyse${totalScans > 1 ? 's' : ''}`;

    // Mettre à jour le label du trigger
    if (totalScans === 0) {
      $('.saved-scans-label', trigger).textContent = 'Aucune analyse';
    } else if (currentScanId) {
      const current = scans.find(s => s.id === currentScanId);
      if (current) {
        $('.saved-scans-label', trigger).textContent = current.root;
      }
    } else {
      $('.saved-scans-label', trigger).textContent = 'Analyses enregistrées...';
    }

    // Si vide, afficher le message
    if (totalScans === 0) {
      container.innerHTML = `
        <div class="saved-scans-empty">
          <svg><use href="#i-inbox"/></svg>
          <p>Aucune analyse enregistrée</p>
        </div>
      `;
      return;
    }

    // Rendre les items
    container.innerHTML = scans.map(scan => renderScanItem(scan)).join('');

    // Attacher les événements de chaque item
    $$('.saved-scan-item', container).forEach((item, index) => {
      const scan = scans[index];
      
      // Clic sur l'item = charger l'analyse
      item.addEventListener('click', (e) => {
        if (e.target.closest('button')) return;
        loadScan(scan);
      });

      // Clic sur le bouton delete
      const deleteBtn = $('.saved-scan-delete', item);
      if (deleteBtn) {
        deleteBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          deleteScan(scan);
        });
      }

      // Clic sur le bouton pin
      const pinBtn = $('.saved-scan-pin', item);
      if (pinBtn) {
        pinBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          togglePin(scan);
        });
      }

      // Clic sur le bouton compare
      const compareBtn = $('.saved-scan-compare', item);
      if (compareBtn) {
        compareBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          startCompare(scan);
        });
      }

      // Clic sur le bouton export
      const exportBtn = $('.saved-scan-export', item);
      if (exportBtn) {
        exportBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          exportScan(scan);
        });
      }

      // Clic sur le bouton share
      const shareBtn = $('.saved-scan-share', item);
      if (shareBtn) {
        shareBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          shareScan(scan);
        });
      }
    });
  }

  // Rendre un item de scan
  function renderScanItem(scan) {
    const isActive = scan.id === currentScanId;
    const statusClass = scan.status || 'done';
    const statusLabel = {
      'done': 'Terminé',
      'running': 'En cours',
      'interrupted': 'Interrompu',
      'paused': 'En pause'
    }[scan.status] || scan.status;

    const basePath = scan.root || '';
    const pathParts = basePath.split(/[\\/]/);
    const displayPath = pathParts.length > 3 
      ? `...${pathParts.slice(-2).join('/')}`
      : basePath;

    let detailsHTML = '';
    if (CONFIG.showDetailedInfo) {
      detailsHTML = `
        <div class="saved-scan-details">
          <span class="saved-scan-detail">${formatSize(scan.bytes || 0)}</span>
          <span class="saved-scan-detail">${nf(scan.files || 0)} fichiers</span>
          <span class="saved-scan-detail">${nf(scan.folders || 0)} dossiers</span>
        </div>
      `;
    }

    return `
      <div class="saved-scan-item${isActive ? ' active' : ''}${scan.pinned ? ' pinned' : ''}" data-scan-id="${scan.id}">
        <div class="saved-scan-info">
          <div class="saved-scan-path" title="${basePath}">
            ${scan.pinned ? '📌 ' : ''}${displayPath}
          </div>
          <div class="saved-scan-meta">
            <span class="saved-scan-meta-item">
              <svg><use href="#i-clock"/></svg>
              ${formatDate(scan.created || scan.updated)}
            </span>
            <span class="saved-scan-status ${statusClass}">${statusLabel}</span>
            ${scan.pinned ? '<span class="saved-scan-pinned" title="Épinglé - conservation permanente">📌</span>' : ''}
          </div>
          ${detailsHTML}
        </div>
        <div class="saved-scan-actions">
          <button class="saved-scan-pin" title="${scan.pinned ? 'Désépingler' : 'Épingler (conserver indéfiniment)'}" aria-label="${scan.pinned ? 'Désépingler' : 'Épingler'}">
            <svg><use href="${scan.pinned ? '#i-pin-off' : '#i-pin'}"/></svg>
          </button>
          <button class="saved-scan-compare" title="Comparer avec un autre scan" aria-label="Comparer">
            <svg><use href="#i-git-compare"/></svg>
          </button>
          <button class="saved-scan-export" title="Exporter en CSV" aria-label="Exporter">
            <svg><use href="#i-download"/></svg>
          </button>
          <button class="saved-scan-share" title="Copier le résumé" aria-label="Partager">
            <svg><use href="#i-share"/></svg>
          </button>
          <button class="saved-scan-delete" title="Supprimer cette analyse" aria-label="Supprimer">
            <svg><use href="#i-trash"/></svg>
          </button>
        </div>
      </div>
    `;
  }

  // Charger une analyse
  function loadScan(scan) {
    currentScanId = scan.id;
    
    // Fermer le dropdown
    isOpen = false;
    $('.saved-scans-trigger')?.classList.remove('open');
    const dropdown = $('.saved-scans-dropdown');
    if (dropdown) dropdown.hidden = true;

    // Mettre à jour l'UI
    renderScans();
    
    // TODO: Charger réellement l'analyse dans l'interface
    toast(`📂 Chargement : ${scan.root}`);
    
    // Simuler le chargement
    console.log('[SavedScansList] Chargement analyse:', scan.id, scan.root);
    
    // Si vous avez une fonction globale pour charger une analyse:
    // window.loadScanById?.(scan.id);
  }

  // Supprimer une analyse
  async function deleteScan(scan) {
    if (CONFIG.confirmDelete) {
      if (!confirm(`⚠️ Supprimer l'analyse :\n\n${scan.root}\n\nCette action est irréversible.`)) {
        return;
      }
    }

    try {
      const res = await fetch('/api/delete-scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scanId: scan.id })
      });

      const data = await res.json();

      if (data.success || data.ok) {
        // Retirer du tableau local
        scans = scans.filter(s => s.id !== scan.id);
        
        // Si c'était l'analyse courante, la déselectionner
        if (currentScanId === scan.id) {
          currentScanId = null;
        }

        renderScans();
        toast(`✓ Analyse supprimée : ${scan.root}`);
      } else {
        throw new Error(data.error || 'Erreur de suppression');
      }
    } catch (err) {
      console.error('[SavedScansList] Erreur suppression:', err);
      toast('❌ Erreur lors de la suppression');
    }
  }

  // Nettoyer les analyses terminées
  async function cleanScans() {
    const doneScans = scans.filter(s => s.status === 'done');
    
    if (doneScans.length === 0) {
      toast('ℹ️ Aucune analyse terminée à nettoyer');
      return;
    }

    if (!confirm(`🧹 Supprimer ${doneScans.length} analyse(s) terminée(s) ?\n\n⚠️ Cette action est irréversible.`)) {
      return;
    }

    try {
      const res = await fetch('/api/clean-scans', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });

      const data = await res.json();

      if (data.success || data.ok) {
        const deleted = data.deleted || 0;
        
        // Recharger les analyses
        await loadScans();
        
        toast(`✓ ${deleted} analyse(s) supprimée(s)`);
      } else {
        throw new Error(data.error || 'Erreur de nettoyage');
      }
    } catch (err) {
      console.error('[SavedScansList] Erreur nettoyage:', err);
      toast('❌ Erreur lors du nettoyage');
    }
  }

  // Épingler/désépingler une analyse
  async function togglePin(scan) {
    const newPinState = !scan.pinned;
    
    try {
      const res = await fetch('/api/scan/pin', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          scanId: scan.id,
          pinned: newPinState
        })
      });

      const data = await res.json();

      if (data.success) {
        // Mettre à jour localement
        scan.pinned = newPinState ? 1 : 0;
        renderScans();
        toast(newPinState ? '📌 Scan épinglé' : '📍 Scan désépinglé');
      } else {
        throw new Error(data.error || 'Erreur d\'épinglage');
      }
    } catch (err) {
      console.error('[SavedScansList] Erreur épinglage:', err);
      toast('❌ Erreur lors de l\'épinglage');
    }
  }

  // Variables pour la comparaison
  let compareMode = false;
  let compareSelection = [];

  // Démarrer le mode comparaison
  function startCompare(scan) {
    if (!compareMode) {
      compareMode = true;
      compareSelection = [scan];
      toast('📊 Sélectionnez un 2ème scan à comparer');
      
      // Mettre en surbrillance le scan sélectionné
      $$('.saved-scan-item').forEach(item => {
        if (item.dataset.scanId === String(scan.id)) {
          item.classList.add('compare-selected');
        }
      });
    } else {
      // Deuxième sélection
      if (compareSelection[0].id === scan.id) {
        toast('⚠️ Veuillez sélectionner un scan différent');
        return;
      }
      
      compareSelection.push(scan);
      executeCompare();
    }
  }

  // Exécuter la comparaison
  async function executeCompare() {
    const [scan1, scan2] = compareSelection;
    
    try {
      const res = await fetch('/api/scan/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          scanId1: scan1.id,
          scanId2: scan2.id
        })
      });

      const data = await res.json();

      if (data.success) {
        showComparisonModal(data.comparison);
      } else {
        throw new Error(data.error || 'Erreur de comparaison');
      }
    } catch (err) {
      console.error('[SavedScansList] Erreur comparaison:', err);
      toast('❌ Erreur lors de la comparaison');
    } finally {
      // Réinitialiser le mode comparaison
      compareMode = false;
      compareSelection = [];
      $$('.compare-selected').forEach(item => item.classList.remove('compare-selected'));
    }
  }

  // Afficher le modal de comparaison
  function showComparisonModal(comparison) {
    const diff = comparison.differences;
    const sign = (val) => val > 0 ? '+' : '';
    
    const modal = document.createElement('div');
    modal.className = 'modal show';
    modal.innerHTML = `
      <div class="dialog" style="max-width: 600px;">
        <h3 style="margin: 0 0 16px;">📊 Comparaison des scans</h3>
        
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px;">
          <div>
            <h4 style="margin: 0 0 8px; font-size: 14px; color: var(--muted);">Scan 1</h4>
            <p style="margin: 0 0 4px; font-weight: 600;">${comparison.scan1.root}</p>
            <p style="margin: 0; font-size: 12px; color: var(--muted);">${formatDate(comparison.scan1.date)}</p>
          </div>
          <div>
            <h4 style="margin: 0 0 8px; font-size: 14px; color: var(--muted);">Scan 2</h4>
            <p style="margin: 0 0 4px; font-weight: 600;">${comparison.scan2.root}</p>
            <p style="margin: 0; font-size: 12px; color: var(--muted);">${formatDate(comparison.scan2.date)}</p>
          </div>
        </div>

        <div style="background: var(--p0); border-radius: 10px; padding: 16px; margin-bottom: 16px;">
          <h4 style="margin: 0 0 12px; font-size: 14px;">Différences</h4>
          
          <div style="display: flex; flex-direction: column; gap: 8px;">
            <div style="display: flex; justify-content: space-between;">
              <span>Fichiers :</span>
              <span style="font-weight: 600; color: ${diff.files_diff > 0 ? 'var(--bad)' : 'var(--ok)'};">
                ${sign(diff.files_diff)}${nf(diff.files_diff)} (${sign(diff.files_percent)}${diff.files_percent.toFixed(1)}%)
              </span>
            </div>
            <div style="display: flex; justify-content: space-between;">
              <span>Taille :</span>
              <span style="font-weight: 600; color: ${diff.bytes_diff > 0 ? 'var(--bad)' : 'var(--ok)'};">
                ${sign(diff.bytes_diff)}${formatSize(Math.abs(diff.bytes_diff))} (${sign(diff.bytes_percent)}${diff.bytes_percent.toFixed(1)}%)
              </span>
            </div>
          </div>
        </div>

        <button class="btn" onclick="this.closest('.modal').remove()" style="width: 100%;">
          Fermer
        </button>
      </div>
    `;
    document.body.appendChild(modal);
  }

  // Exporter un scan
  async function exportScan(scan) {
    try {
      toast('📥 Export en cours...');
      
      const res = await fetch('/api/scan/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scanId: scan.id })
      });

      const data = await res.json();

      if (data.success) {
        // Créer un fichier CSV
        const csv = generateCSV(data.data);
        downloadFile(csv, `scan-${scan.id}-${Date.now()}.csv`, 'text/csv');
        toast('✓ Export réussi');
      } else {
        throw new Error(data.error || 'Erreur d\'export');
      }
    } catch (err) {
      console.error('[SavedScansList] Erreur export:', err);
      toast('❌ Erreur lors de l\'export');
    }
  }

  // Générer un CSV à partir des données
  function generateCSV(data) {
    const headers = ['Nom', 'Taille', 'Type', 'Modifié', 'Créé'];
    const rows = data.entries.map(e => [
      `"${e.name.replace(/"/g, '""')}"`,
      e.size,
      e.is_dir ? 'Dossier' : 'Fichier',
      e.modified || '',
      e.created || ''
    ]);
    
    return [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
  }

  // Télécharger un fichier
  function downloadFile(content, filename, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  // Partager un scan (copier le résumé)
  function shareScan(scan) {
    const summary = `📊 Analyse Disk2Fly
📁 ${scan.root}
📅 ${formatDate(scan.created)}

📈 Statistiques :
• ${nf(scan.files)} fichiers
• ${nf(scan.folders)} dossiers
• ${formatSize(scan.bytes)} au total

Statut : ${scan.status === 'done' ? '✅ Terminé' : scan.status}`;

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(summary)
        .then(() => toast('✓ Résumé copié dans le presse-papiers'))
        .catch(() => fallbackCopy(summary));
    } else {
      fallbackCopy(summary);
    }
  }

  // Fallback pour copier dans le presse-papiers
  function fallbackCopy(text) {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.style.position = 'fixed';
    textarea.style.opacity = '0';
    document.body.appendChild(textarea);
    textarea.select();
    try {
      document.execCommand('copy');
      toast('✓ Résumé copié dans le presse-papiers');
    } catch (err) {
      toast('❌ Impossible de copier');
    }
    document.body.removeChild(textarea);
  }

  // Nettoyer les analyses terminées
  async function cleanScans() {
    const doneScans = scans.filter(s => s.status === 'done');
    
    if (doneScans.length === 0) {
      toast('ℹ️ Aucune analyse terminée à nettoyer');
      return;
    }

    if (!confirm(`🧹 Supprimer ${doneScans.length} analyse(s) terminée(s) ?\n\n⚠️ Cette action est irréversible.`)) {
      return;
    }

    try {
      const res = await fetch('/api/clean-scans', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });

      const data = await res.json();

      if (data.success || data.ok) {
        const deleted = data.deleted || 0;
        
        // Recharger les analyses
        await loadScans();
        
        toast(`✓ ${deleted} analyse(s) supprimée(s)`);
      } else {
        throw new Error(data.error || 'Erreur de nettoyage');
      }
    } catch (err) {
      console.error('[SavedScansList] Erreur nettoyage:', err);
      toast('❌ Erreur lors du nettoyage');
    }
  }

  // Initialisation au chargement du DOM
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', createSavedScansList);
  } else {
    createSavedScansList();
  }

  // Exposer l'API publique
  window.SavedScansList = {
    reload: loadScans,
    setCurrentScan: (id) => {
      currentScanId = id;
      renderScans();
    },
    toggleDetail: () => {
      CONFIG.showDetailedInfo = !CONFIG.showDetailedInfo;
      renderScans();
    }
  };

})();
