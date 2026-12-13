/**
 * Disk2Fly - Liste des analyses enregistrées
 * Affichée directement dans #m-saved (1 clic), avec chargement réel,
 * épinglage persistant, comparaison, export CSV complet et nettoyage sûr.
 */
(function () {
  'use strict';

  const CONFIG = {
    showDetailedInfo: false,
    confirmDelete: true,
  };

  let scans = [];
  let currentScanId = null;
  let compareMode = false;
  let compareSelection = [];

  const $ = (sel, ctx = document) => ctx.querySelector(sel);
  const $$ = (sel, ctx = document) => [...ctx.querySelectorAll(sel)];
  const esc = (s) =>
    String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // Translation helper - reads from window.translations
  function t(key) {
    const lang = document.documentElement.lang || 'fr';
    return window.translations?.[lang]?.[key] || key;
  }

  // Get current locale
  function getLocale() {
    const lang = document.documentElement.lang || 'fr';
    return lang === 'ar' ? 'ar-SA' : lang === 'en' ? 'en-US' : 'fr-FR';
  }

  function formatSize(bytes) {
    const n = Number(bytes) || 0;
    if (n === 0) return '0 o';
    const k = 1024;
    const sizes = ['o', 'Ko', 'Mo', 'Go', 'To'];
    const i = Math.min(sizes.length - 1, Math.floor(Math.log(Math.abs(n)) / Math.log(k)));
    return (n / Math.pow(k, i)).toLocaleString(getLocale(), { maximumFractionDigits: 2 }) + ' ' + sizes[i];
  }

  function formatDate(dateStr) {
    if (!dateStr) return '—';
    const date = new Date(dateStr);
    if (Number.isNaN(date.getTime())) return String(dateStr);
    const now = new Date();
    const locale = getLocale();
    const diffDays = Math.floor((now - date) / (1000 * 60 * 60 * 24));
    if (diffDays === 0) return t('today') + ' · ' + date.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' });
    if (diffDays === 1) return t('yesterday') + ' · ' + date.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' });
    if (diffDays > 1 && diffDays < 7) return t('days_ago').replace('{days}', diffDays);
    return date.toLocaleDateString(locale, { day: '2-digit', month: '2-digit', year: 'numeric' });
  }

  function nf(n) {
    return (Number(n) || 0).toLocaleString(getLocale());
  }

  function showMsg(message) {
    if (typeof window.toast === 'function') {
      window.toast(message);
      return;
    }
    let toastEl = $('.toast');
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'toast';
      toastEl.setAttribute('role', 'status');
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = message;
    toastEl.hidden = false;
    clearTimeout(window.__savedToastT);
    window.__savedToastT = setTimeout(() => {
      toastEl.hidden = true;
    }, 2800);
  }

  function confirmDialog({ title, message, confirmLabel = null, danger = true }) {
    return new Promise((resolve) => {
      const prev = document.activeElement;
      const modal = document.createElement('div');
      modal.className = 'modal show';
      modal.setAttribute('role', 'dialog');
      modal.setAttribute('aria-modal', 'true');
      const finalConfirmLabel = confirmLabel || (danger ? t('delete') : t('confirm'));
      modal.innerHTML = `
        <div class="dialog" style="max-width:460px">
          <h3>${esc(title)}</h3>
          <p style="margin:8px 0 16px;white-space:pre-line">${esc(message)}</p>
          <div class="dialog-actions">
            <button type="button" class="btn" data-act="cancel">${t('cancel')}</button>
            <button type="button" class="btn ${danger ? 'btn-danger' : 'btn-primary'}" data-act="ok">${esc(finalConfirmLabel)}</button>
          </div>
        </div>`;
      const done = (val) => {
        document.removeEventListener('keydown', onKey, true);
        modal.remove();
        prev?.focus?.();
        resolve(val);
      };
      const onKey = (e) => {
        if (e.key === 'Escape') {
          e.stopPropagation();
          done(false);
        }
      };
      modal.addEventListener('click', (e) => {
        if (e.target === modal || e.target.closest('[data-act="cancel"]')) done(false);
        else if (e.target.closest('[data-act="ok"]')) done(true);
      });
      document.addEventListener('keydown', onKey, true);
      document.body.appendChild(modal);
      modal.querySelector('[data-act="cancel"]').focus();
    });
  }

  function createSavedScansList() {
    const menuContainer = $('.menu#m-saved');
    if (!menuContainer) return;

    menuContainer.innerHTML = `
      <div class="saved-scans-list">
        <div class="saved-scans-header">
          <input type="search" class="field" id="scanSearch" placeholder="${esc(t('search_scans'))}" style="flex:1;min-width:140px;height:26px;font-size:11px;padding:0 10px">
          <div class="saved-scans-hacts">
            <button type="button" class="btn btn-icon btn-sm saved-scans-refresh" title="${esc(t('refresh_list'))}" aria-label="${esc(t('refresh_list'))}">
              <svg aria-hidden="true"><use href="#i-refresh"/></svg>
            </button>
            <button type="button" class="btn btn-icon btn-sm saved-scans-toggle-detail" title="${esc(t('toggle_detail'))}" aria-label="${esc(t('toggle_detail'))}" aria-pressed="false">
              <svg aria-hidden="true"><use href="#i-info"/></svg>
            </button>
          </div>
        </div>
        <div class="saved-scans-count-line" style="padding:6px 12px;border-bottom:1px solid var(--p1);background:var(--p0);font:800 10.5px var(--font);color:var(--v3);text-transform:uppercase;letter-spacing:.6px">
          <span class="saved-scans-count">0 ${t('scan_count').replace('{count}', '')}</span>
        </div>
        <div class="saved-scans-items">
          <div class="saved-scans-empty">
            <svg aria-hidden="true"><use href="#i-inbox"/></svg>
            <p>${esc(t('no_scans'))}</p>
          </div>
        </div>
        <div class="saved-scans-footer">
          <button type="button" class="btn btn-sm saved-scans-clean" title="${esc(t('clean_completed_unpinned'))}">
            <svg aria-hidden="true"><use href="#i-broom"/></svg>${esc(t('clean_completed_unpinned'))}
          </button>
          <button type="button" class="btn btn-sm saved-scans-cleanup-old" title="${esc(t('clean_old_7days'))}">
            <svg aria-hidden="true"><use href="#i-clock"/></svg>${esc(t('clean_old_7days'))}
          </button>
        </div>
      </div>
    `;

    addStyles();
    attachEvents();
    loadScans();
  }

  function addStyles() {
    if ($('#saved-scans-styles')) return;
    const style = document.createElement('style');
    style.id = 'saved-scans-styles';
    style.textContent = `
      .menu#m-saved{width:min(460px,94vw);padding:0;overflow:hidden}
      .saved-scans-list{display:flex;flex-direction:column;width:100%}
      .saved-scans-header{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 12px;border-bottom:1px solid var(--p1);background:var(--p0)}
      .saved-scans-count-line{display:block}
      .saved-scans-count{font:800 10.5px var(--font);color:var(--v3);text-transform:uppercase;letter-spacing:.6px}
      .saved-scans-hacts{display:flex;gap:6px;align-items:center;flex:none}
      .saved-scans-toggle-detail[aria-pressed="true"]{background:var(--p1);box-shadow:inset 0 0 0 1px var(--v1)}
      .saved-scans-items{max-height:360px;overflow-y:auto;background:#fff}
      .saved-scans-empty{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;padding:28px 16px;color:var(--muted);text-align:center}
      .saved-scans-empty svg{width:28px;height:28px;opacity:.6}
      .saved-scans-empty p{font-size:12px}
      .saved-scan-item{display:flex;align-items:center;gap:8px;padding:9px 12px;border-bottom:1px solid var(--p1);transition:background .15s;cursor:pointer}
      .saved-scan-item:hover{background:var(--p0)}
      .saved-scan-item:last-child{border-bottom:none}
      .saved-scan-item.active{background:#e9e6ff;box-shadow:inset 3px 0 0 var(--v1)}
      .saved-scan-item.pinned{box-shadow:inset 3px 0 0 var(--gold-d)}
      .saved-scan-item.active.pinned{box-shadow:inset 3px 0 0 var(--v1),inset 6px 0 0 var(--gold-d)}
      .saved-scan-item.compare-selected{background:#e2dffb;outline:2px solid var(--v1);outline-offset:-2px}
      .saved-scan-item[hidden]{display:none}
      .saved-scan-info{flex:1;min-width:0}
      .saved-scan-path{font-size:12.5px;font-weight:700;color:var(--vd2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-bottom:3px;font-family:"DejaVu Sans Mono",ui-monospace,monospace}
      .saved-scan-meta{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:11px;color:var(--muted)}
      .saved-scan-meta-item{display:inline-flex;align-items:center;gap:4px}
      .saved-scan-meta-item svg{width:12px;height:12px}
      .saved-scan-compact-info{display:inline-flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:3px;font-size:10.5px;color:var(--muted)}
      .saved-scan-details{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-top:5px;font-size:10.5px}
      .saved-scan-detail{padding:2px 7px;background:var(--p0);border:1px solid var(--p1);border-radius:99px;color:var(--vd2);font-weight:600}
      .saved-scan-notes-indicator{display:inline-flex;align-items:center;font-size:14px;margin-left:4px}
      .saved-scan-notes-container{margin-top:8px;display:flex;flex-direction:column;gap:6px}
      .saved-scan-notes-input{width:100%;min-height:60px;padding:6px 8px;font-size:11px;font-family:inherit;border:1px solid var(--p1);border-radius:6px;resize:vertical}
      .saved-scan-notes-save{align-self:flex-end}
      .saved-scan-status{display:inline-block;padding:1px 7px;border-radius:99px;font-size:9.5px;font-weight:800;text-transform:uppercase;letter-spacing:.3px}
      .saved-scan-status.done{background:#dcf5e8;color:#14663f}
      .saved-scan-status.running,.saved-scan-status.queued{background:#fff3cd;color:#856404}
      .saved-scan-status.paused{background:#e5e2ff;color:var(--vd2)}
      .saved-scan-status.interrupted,.saved-scan-status.abandoned{background:#fdeaea;color:var(--bad)}
      .saved-scan-pin-tag{display:inline-flex;align-items:center;gap:3px;padding:1px 6px;border-radius:99px;background:#fff4d4;color:#8a5300;font-size:9.5px;font-weight:800}
      .saved-scan-actions{flex:none;display:flex;align-items:center;gap:3px}
      .saved-scan-actions button{display:inline-flex;align-items:center;justify-content:center;width:28px;height:28px;padding:0;background:transparent;border:1px solid transparent;border-radius:7px;cursor:pointer;color:var(--muted);transition:background .15s,color .15s}
      .saved-scan-actions button svg{width:15px;height:15px}
      .saved-scan-pin.is-pinned{color:#b36b00;background:#fff4d4}
      .saved-scan-pin:hover{background:var(--gold-l);color:var(--vd3)}
      .saved-scan-compare:hover{background:var(--p1);color:var(--v2)}
      .saved-scan-export:hover{background:#dcf5e8;color:var(--ok)}
      .saved-scan-share:hover{background:var(--p1);color:var(--v1)}
      .saved-scan-delete:hover{background:#fdeaea;color:var(--bad)}
      .saved-scans-footer{padding:8px 12px;border-top:1px solid var(--p1);background:var(--p0);display:flex;flex-direction:column;gap:6px}
      .saved-scans-footer .btn{width:100%}
    `;
    document.head.appendChild(style);
  }

  function attachEvents() {
    const menu = $('.menu#m-saved');
    const toggleDetail = $('.saved-scans-toggle-detail', menu);
    const refreshBtn = $('.saved-scans-refresh', menu);
    const cleanBtn = $('.saved-scans-clean', menu);
    const cleanupOldBtn = $('.saved-scans-cleanup-old', menu);
    const searchInput = $('#scanSearch', menu);

    // Empêcher la fermeture du menu sur interaction interne (sauf sélection d'un scan)
    menu.addEventListener('click', (e) => {
      if (e.target.closest('button')) e.stopPropagation();
    });

    if (toggleDetail) {
      toggleDetail.addEventListener('click', () => {
        CONFIG.showDetailedInfo = !CONFIG.showDetailedInfo;
        toggleDetail.setAttribute('aria-pressed', String(CONFIG.showDetailedInfo));
        renderScans();
      });
    }

    if (refreshBtn) {
      refreshBtn.addEventListener('click', () => loadScans());
    }

    if (cleanBtn) {
      cleanBtn.addEventListener('click', () => cleanScans());
    }

    if (cleanupOldBtn) {
      cleanupOldBtn.addEventListener('click', () => cleanupOldScans());
    }

    if (searchInput) {
      searchInput.addEventListener('input', () => renderScans());
    }
  }

  async function loadScans() {
    try {
      const res = await fetch('/api/scans');
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || `Erreur ${res.status}`);
      scans = Array.isArray(data) ? data : [];
      renderScans();
      window.dispatchEvent(new CustomEvent('savedScansUpdated', { detail: { scans } }));
      return scans;
    } catch (err) {
      console.error('[SavedScansList] Erreur chargement:', err);
      showMsg('❌ Erreur de chargement des analyses');
      return [];
    }
  }

  function renderScans() {
    const container = $('.saved-scans-items');
    const count = $('.saved-scans-count');
    const cleanBtn = $('.saved-scans-clean');
    if (!container || !count) return;

    // Filter scans by search query
    const searchQuery = ($('#scanSearch')?.value || '').trim().toLowerCase();
    let displayScans = scans;
    if (searchQuery) {
      displayScans = scans.filter((s) => 
        (s.root || '').toLowerCase().includes(searchQuery) ||
        (s.notes || '').toLowerCase().includes(searchQuery) ||
        formatDate(s.created || s.updated).toLowerCase().includes(searchQuery)
      );
    }

    const totalScans = scans.length;
    const displayCount = displayScans.length;
    const pinnedCount = scans.filter((s) => s.pinned).length;
    
    const countText = totalScans === 1 
      ? t('scan_count').replace('{count}', totalScans)
      : t('scans_count').replace('{count}', totalScans);
    const pinnedText = pinnedCount 
      ? (pinnedCount === 1 
        ? ` · ${t('pinned_count').replace('{count}', pinnedCount)}` 
        : ` · ${t('pinneds_count').replace('{count}', pinnedCount)}`)
      : '';
    
    count.textContent = countText + pinnedText;

    if (cleanBtn) {
      const cleanable = scans.filter((s) => s.status === 'done' && !s.pinned).length;
      cleanBtn.disabled = cleanable === 0;
    }

    if (totalScans === 0) {
      container.innerHTML = `
        <div class="saved-scans-empty">
          <svg aria-hidden="true"><use href="#i-inbox"/></svg>
          <p>${esc(t('no_scans'))}</p>
        </div>`;
      return;
    }

    if (searchQuery && displayCount === 0) {
      container.innerHTML = `
        <div class="saved-scans-empty">
          <svg aria-hidden="true"><use href="#i-inbox"/></svg>
          <p>${esc(t('no_results'))}</p>
        </div>`;
      return;
    }

    container.innerHTML = displayScans.map((scan) => renderScanItem(scan)).join('');

    $$('.saved-scan-item', container).forEach((item) => {
      const scanId = Number(item.dataset.scanId);
      const scan = scans.find((s) => Number(s.id) === scanId);
      if (!scan) return;

      item.addEventListener('click', (e) => {
        if (e.target.closest('.saved-scan-actions button')) return;
        if (e.target.closest('.saved-scan-notes-input')) return;
        if (e.target.closest('.saved-scan-notes-save')) return;
        loadScan(scan);
      });

      $('.saved-scan-pin', item)?.addEventListener('click', (e) => {
        e.stopPropagation();
        togglePin(scan);
      });
      $('.saved-scan-compare', item)?.addEventListener('click', (e) => {
        e.stopPropagation();
        startCompare(scan);
      });
      $('.saved-scan-export', item)?.addEventListener('click', (e) => {
        e.stopPropagation();
        exportScan(scan);
      });
      $('.saved-scan-share', item)?.addEventListener('click', (e) => {
        e.stopPropagation();
        shareScan(scan);
      });
      $('.saved-scan-delete', item)?.addEventListener('click', (e) => {
        e.stopPropagation();
        deleteScan(scan);
      });
      
      // Event handler for notes save button
      $('.saved-scan-notes-save', item)?.addEventListener('click', async (e) => {
        e.stopPropagation();
        const textarea = $('.saved-scan-notes-input', item);
        if (textarea) {
          await saveNotes(scan, textarea.value);
        }
      });
    });
  }

  function renderScanItem(scan) {
    const isActive = String(scan.id) === String(currentScanId);
    const isPinned = Boolean(scan.pinned);
    const statusClass = scan.status || 'done';
    const statusLabel = {
      done: t('scan_status_done'),
      running: t('scan_status_running'),
      queued: t('scan_status_queued'),
      paused: t('scan_status_paused'),
      interrupted: t('scan_status_interrupted'),
      abandoned: t('scan_status_abandoned'),
    }[scan.status] || scan.status;

    const basePath = scan.root || '';
    const isComp = compareMode && compareSelection.some((s) => String(s.id) === String(scan.id));
    const hasNotes = scan.notes && scan.notes.trim().length > 0;

    // Compact info: always show files/bytes on one line
    const filesText = (scan.files === 1) 
      ? t('file_count').replace('{count}', nf(scan.files))
      : t('files_count').replace('{count}', nf(scan.files || 0));
    const compactInfo = `
      <div class="saved-scan-compact-info">
        <span>${filesText} · ${esc(formatSize(scan.bytes || 0))}</span>
      </div>`;

    let detailsHTML = '';
    if (CONFIG.showDetailedInfo) {
      detailsHTML = `
        <div class="saved-scan-details">
          <span class="saved-scan-detail">${esc(formatSize(scan.bytes || 0))}</span>
          <span class="saved-scan-detail">${filesText}</span>
          <span class="saved-scan-detail">${esc(nf(scan.folders || 0))} ${t('folders')}</span>
        </div>
        <div class="saved-scan-notes-container">
          <textarea class="saved-scan-notes-input" placeholder="${esc(t('add_note'))}" data-scan-id="${esc(scan.id)}">${esc(scan.notes || '')}</textarea>
          <button type="button" class="btn btn-sm saved-scan-notes-save" data-scan-id="${esc(scan.id)}">${esc(t('save_notes'))}</button>
        </div>`;
    }

    return `
      <div class="saved-scan-item${isActive ? ' active' : ''}${isPinned ? ' pinned' : ''}${isComp ? ' compare-selected' : ''}" data-scan-id="${esc(scan.id)}">
        <div class="saved-scan-info">
          <div class="saved-scan-path" title="${esc(basePath)}">${esc(basePath)}</div>
          <div class="saved-scan-meta">
            <span class="saved-scan-meta-item">
              <svg aria-hidden="true"><use href="#i-clock"/></svg>
              ${esc(formatDate(scan.created || scan.updated))}
            </span>
            <span class="saved-scan-status ${esc(statusClass)}">${esc(statusLabel)}</span>
            ${isPinned ? `<span class="saved-scan-pin-tag" title="${esc(t('pinned_note'))}">${esc(t('pinned_label'))}</span>` : ''}
            ${hasNotes ? `<span class="saved-scan-notes-indicator" title="${esc(t('has_notes'))}">📝</span>` : ''}
          </div>
          ${compactInfo}
          ${detailsHTML}
        </div>
        <div class="saved-scan-actions">
          <button type="button" class="saved-scan-pin${isPinned ? ' is-pinned' : ''}" title="${esc(isPinned ? t('unpin') : t('pin'))}" aria-label="${esc(isPinned ? t('unpin') : t('pin'))}">
            <svg aria-hidden="true"><use href="${isPinned ? '#i-pin-off' : '#i-pin'}"/></svg>
          </button>
          <button type="button" class="saved-scan-compare" title="${esc(t('compare_scan'))}" aria-label="${esc(t('compare'))}">
            <svg aria-hidden="true"><use href="#i-git-compare"/></svg>
          </button>
          <button type="button" class="saved-scan-export" title="${esc(t('export_csv_scan'))}" aria-label="${esc(t('export'))}">
            <svg aria-hidden="true"><use href="#i-download"/></svg>
          </button>
          <button type="button" class="saved-scan-share" title="${esc(t('copy_summary'))}" aria-label="${esc(t('copy_summary'))}">
            <svg aria-hidden="true"><use href="#i-share"/></svg>
          </button>
          <button type="button" class="saved-scan-delete" title="${esc(t('delete_scan_btn'))}" aria-label="${esc(t('delete'))}">
            <svg aria-hidden="true"><use href="#i-trash"/></svg>
          </button>
        </div>
      </div>`;
  }
          <button type="button" class="saved-scan-share" title="Copier le résumé" aria-label="Partager">
            <svg aria-hidden="true"><use href="#i-share"/></svg>
          </button>
          <button type="button" class="saved-scan-delete" title="Supprimer cette analyse" aria-label="Supprimer">
            <svg aria-hidden="true"><use href="#i-trash"/></svg>
          </button>
        </div>
      </div>`;
  }

  async function loadScan(scan) {
    currentScanId = String(scan.id);
    if (typeof window.closeMenu === 'function') window.closeMenu();
    else {
      const m = $('.menu#m-saved');
      if (m) m.hidden = true;
    }
    renderScans();
    if (typeof window.loadScanById === 'function') {
      try {
        await window.loadScanById(scan.id);
        showMsg(`📂 Analyse chargée : ${scan.root}`);
      } catch (err) {
        showMsg(`❌ ${err.message || 'Impossible de charger cette analyse'}`);
      }
    } else {
      showMsg(`❌ Chargeur d'analyse indisponible`);
    }
  }

  async function deleteScan(scan) {
    if (CONFIG.confirmDelete) {
      const ok = await confirmDialog({
        title: "Supprimer l'analyse",
        message: `${scan.pinned ? 'Attention : cette analyse est épinglée.\n\n' : ''}Voulez-vous vraiment supprimer l'analyse :\n${scan.root}\n\nCette action est irréversible.`,
        confirmLabel: 'Supprimer',
      });
      if (!ok) return;
    }

    try {
      const res = await fetch('/api/delete-scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scanId: scan.id }),
      });
      const data = await res.json();
      if (!res.ok || (!data.success && !data.ok)) {
        throw new Error(data.error || 'Erreur de suppression');
      }
      scans = scans.filter((s) => String(s.id) !== String(scan.id));
      if (String(currentScanId) === String(scan.id)) currentScanId = null;
      renderScans();
      window.onScansDeleted?.(data.ids || [String(scan.id)]);
      showMsg(`✓ Analyse supprimée : ${scan.root}`);
    } catch (err) {
      console.error('[SavedScansList] Erreur suppression:', err);
      showMsg(`❌ ${err.message || 'Erreur lors de la suppression'}`);
    }
  }

  async function cleanScans() {
    const doneUnpinned = scans.filter((s) => s.status === 'done' && !s.pinned);
    const donePinned = scans.filter((s) => s.status === 'done' && s.pinned);

    if (doneUnpinned.length === 0) {
      showMsg(
        donePinned.length > 0
          ? 'ℹ️ Toutes les analyses terminées sont épinglées (protégées)'
          : 'ℹ️ Aucune analyse terminée à nettoyer'
      );
      return;
    }

    const ok = await confirmDialog({
      title: 'Nettoyer les analyses terminées',
      message: `Supprimer ${doneUnpinned.length} analyse(s) terminée(s) non épinglée(s) ?${donePinned.length ? `\n(${donePinned.length} analyse(s) épinglée(s) seront conservées)` : ''}\n\nCette action est irréversible.`,
      confirmLabel: 'Nettoyer',
    });
    if (!ok) return;

    try {
      const res = await fetch('/api/clean-scans', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      const data = await res.json();
      if (!res.ok || (!data.success && !data.ok)) {
        throw new Error(data.error || 'Erreur de nettoyage');
      }
      const deleted = data.deleted || 0;
      const deletedIds = data.ids || [];
      if (deletedIds.includes(String(currentScanId))) currentScanId = null;
      await loadScans();
      window.onScansDeleted?.(deletedIds);
      showMsg(
        `✓ ${deleted} analyse(s) supprimée(s)` +
          (data.skipped_pinned ? ` (${data.skipped_pinned} épinglée(s) conservée(s))` : '')
      );
    } catch (err) {
      console.error('[SavedScansList] Erreur nettoyage:', err);
      showMsg(`❌ ${err.message || 'Erreur lors du nettoyage'}`);
    }
  }

  async function cleanupOldScans() {
    const ok = await confirmDialog({
      title: 'Nettoyage automatique',
      message: 'Supprimer les analyses de plus de 7 jours (non épinglées) ?\n\nCette action est irréversible.',
      confirmLabel: 'Nettoyer',
    });
    if (!ok) return;

    try {
      const res = await fetch('/api/scan/cleanup-old', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        throw new Error(data.error || 'Erreur de nettoyage');
      }
      await loadScans();
      showMsg(`✓ ${data.deleted || 0} analyse(s) supprimée(s)`);
    } catch (err) {
      console.error('[SavedScansList] Erreur cleanup old:', err);
      showMsg(`❌ ${err.message || 'Erreur lors du nettoyage automatique'}`);
    }
  }

  async function togglePin(scan) {
    const newPinState = !scan.pinned;
    try {
      const res = await fetch('/api/scan/pin', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scanId: scan.id, pinned: newPinState }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        throw new Error(data.error || "Erreur d'épinglage");
      }
      scan.pinned = newPinState ? 1 : 0;
      renderScans();
      showMsg(newPinState ? '📌 Scan épinglé (protégé)' : '📍 Scan désépinglé');
    } catch (err) {
      console.error('[SavedScansList] Erreur épinglage:', err);
      showMsg(`❌ ${err.message || "Erreur lors de l'épinglage"}`);
    }
  }

  async function saveNotes(scan, notes) {
    try {
      const res = await fetch('/api/scan/notes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scanId: scan.id, notes: notes }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        throw new Error(data.error || "Erreur d'enregistrement des notes");
      }
      scan.notes = notes;
      renderScans();
      showMsg('✓ Notes enregistrées');
    } catch (err) {
      console.error('[SavedScansList] Erreur enregistrement notes:', err);
      showMsg(`❌ ${err.message || "Erreur lors de l'enregistrement des notes"}`);
    }
  }

  function startCompare(scan) {
    if (!compareMode) {
      compareMode = true;
      compareSelection = [scan];
      renderScans();
      showMsg('📊 Sélectionnez un 2ème scan à comparer');
    } else {
      if (String(compareSelection[0].id) === String(scan.id)) {
        compareMode = false;
        compareSelection = [];
        renderScans();
        showMsg('Comparaison annulée');
        return;
      }
      compareSelection.push(scan);
      executeCompare();
    }
  }

  async function executeCompare() {
    const [scan1, scan2] = compareSelection;
    try {
      const res = await fetch('/api/scan/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scanId1: scan1.id, scanId2: scan2.id }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        throw new Error(data.error || 'Erreur de comparaison');
      }
      showComparisonModal(data.comparison);
    } catch (err) {
      console.error('[SavedScansList] Erreur comparaison:', err);
      showMsg(`❌ ${err.message || 'Erreur lors de la comparaison'}`);
    } finally {
      compareMode = false;
      compareSelection = [];
      renderScans();
    }
  }

  function fmtSigned(val, formatter) {
    if (val > 0) return '+' + formatter(val);
    if (val < 0) return '−' + formatter(Math.abs(val));
    return formatter(0);
  }

  function showComparisonModal(comparison) {
    const diff = comparison.differences;
    const modalObj = window.createModal({
      content: `
      <div class="dialog" style="max-width:580px">
        <h3>📊 Comparaison des analyses</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:14px 0">
          <div style="padding:10px;border-radius:10px;background:var(--p0);border:1px solid var(--p1)">
            <div style="font-size:10px;font-weight:800;color:var(--v3);text-transform:uppercase;margin-bottom:4px">Analyse 1</div>
            <div style="font-weight:700;font-size:12px;word-break:break-all">${esc(comparison.scan1.root)}</div>
            <div style="font-size:11px;color:var(--muted);margin-top:3px">${esc(formatDate(comparison.scan1.date))}</div>
            <div style="font-size:11px;color:var(--vd2);margin-top:4px">${esc(nf(comparison.scan1.files))} fichiers · ${esc(formatSize(comparison.scan1.bytes))}</div>
          </div>
          <div style="padding:10px;border-radius:10px;background:var(--p0);border:1px solid var(--p1)">
            <div style="font-size:10px;font-weight:800;color:var(--v3);text-transform:uppercase;margin-bottom:4px">Analyse 2</div>
            <div style="font-weight:700;font-size:12px;word-break:break-all">${esc(comparison.scan2.root)}</div>
            <div style="font-size:11px;color:var(--muted);margin-top:3px">${esc(formatDate(comparison.scan2.date))}</div>
            <div style="font-size:11px;color:var(--vd2);margin-top:4px">${esc(nf(comparison.scan2.files))} fichiers · ${esc(formatSize(comparison.scan2.bytes))}</div>
          </div>
        </div>
        <div style="background:var(--p0);border:1px solid var(--p2);border-radius:10px;padding:12px;margin-bottom:16px;display:grid;gap:8px">
          <div style="display:flex;justify-content:space-between;font-size:12.5px">
            <span>Fichiers :</span>
            <b style="color:${diff.files_diff > 0 ? 'var(--bad)' : diff.files_diff < 0 ? 'var(--ok)' : 'var(--muted)'}">
              ${esc(fmtSigned(diff.files_diff, nf))} (${esc(fmtSigned(diff.files_percent, (v) => v.toFixed(1)))} %)
            </b>
          </div>
          <div style="display:flex;justify-content:space-between;font-size:12.5px">
            <span>Dossiers :</span>
            <b style="color:${diff.folders_diff > 0 ? 'var(--bad)' : diff.folders_diff < 0 ? 'var(--ok)' : 'var(--muted)'}">
              ${esc(fmtSigned(diff.folders_diff || 0, nf))}
            </b>
          </div>
          <div style="display:flex;justify-content:space-between;font-size:12.5px">
            <span>Taille totale :</span>
            <b style="color:${diff.bytes_diff > 0 ? 'var(--bad)' : diff.bytes_diff < 0 ? 'var(--ok)' : 'var(--muted)'}">
              ${esc(fmtSigned(diff.bytes_diff, formatSize))} (${esc(fmtSigned(diff.bytes_percent, (v) => v.toFixed(1)))} %)
            </b>
          </div>
        </div>
        <div class="dialog-actions">
          <button type="button" class="btn btn-primary" data-close>Fermer</button>
        </div>
      </div>`,
      onClose: null,
      trapFocus: true
    });
    modalObj.element.addEventListener('click', (e) => {
      if (e.target === modalObj.element || e.target.closest('[data-close]')) modalObj.close();
    });
    modalObj.focusFirst();
  }

  async function exportScan(scan) {
    try {
      showMsg('📥 Export CSV en cours...');
      const res = await fetch('/api/scan/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scanId: scan.id }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        throw new Error(data.error || "Erreur d'export");
      }
      const csv = generateCSV(data.data);
      downloadFile('\ufeff' + csv, `scan-${scan.id}-${Date.now()}.csv`, 'text/csv;charset=utf-8');
      
      // Message avec indicateur de troncature
      if (data.data.truncated) {
        showMsg(`⚠️ Export limité à ${nf(data.data.exported_entries)} lignes sur ${nf(data.data.total_entries)} total`);
      } else {
        showMsg(`✓ Export réussi (${nf(data.data.entries.length)} éléments)`);
      }
    } catch (err) {
      console.error('[SavedScansList] Erreur export:', err);
      showMsg(`❌ ${err.message || "Erreur lors de l'export"}`);
    }
  }

  function generateCSV(data) {
    const headers = ['Nom', 'Chemin', 'Taille (octets)', 'Type', 'Catégorie', 'Modifié', 'Créé'];
    const cell = (v) => '"' + String(v ?? '').replace(/"/g, '""') + '"';
    const rows = data.entries.map((e) => [
      cell(e.name),
      cell(e.path || e.name),
      e.size,
      cell(e.is_dir ? 'Dossier' : 'Fichier'),
      cell(e.owner || ''),
      cell(e.modified || ''),
      cell(e.created || ''),
    ]);
    
    // Ajouter un commentaire si l'export est tronqué
    const lines = [];
    if (data.truncated) {
      lines.push(`# Export limité à ${data.exported_entries} lignes sur ${data.total_entries} total`);
    }
    lines.push(headers.join(';'));
    lines.push(...rows.map((r) => r.join(';')));
    
    return lines.join('\r\n');
  }

  function downloadFile(content, filename, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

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
      navigator.clipboard
        .writeText(summary)
        .then(() => showMsg('✓ Résumé copié dans le presse-papiers'))
        .catch(() => fallbackCopy(summary));
    } else {
      fallbackCopy(summary);
    }
  }

  function fallbackCopy(text) {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.style.cssText = 'position:fixed;opacity:0';
    document.body.appendChild(textarea);
    textarea.select();
    try {
      document.execCommand('copy');
      showMsg('✓ Résumé copié dans le presse-papiers');
    } catch {
      showMsg('❌ Impossible de copier');
    }
    textarea.remove();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', createSavedScansList);
  } else {
    createSavedScansList();
  }

  window.SavedScansList = {
    reload: loadScans,
    getScans: () => scans.slice(),
    setCurrentScan: (id) => {
      currentScanId = id ? String(id) : null;
      renderScans();
    },
    toggleDetail: () => {
      CONFIG.showDetailedInfo = !CONFIG.showDetailedInfo;
      const btn = $('.saved-scans-toggle-detail');
      if (btn) btn.setAttribute('aria-pressed', String(CONFIG.showDetailedInfo));
      renderScans();
    },
  };
})();
