// Assistant de nettoyage intelligent pour Disk2Fly
// Détecte automatiquement les fichiers et dossiers à nettoyer

class CleanupAssistant {
  constructor() {
    this.colors = {
      primary: '#a4373a',
      success: '#17795b',
      warning: '#e2a35e',
      danger: '#ba4747',
      muted: '#9b85be'
    };
    
    this.recommendations = [];
    this.selectedItems = new Set();
    this.currentScanId = null;
    
    this.init();
  }

  init() {
    // Écouter le bouton d'analyse
    const smartBtn = document.getElementById('smartCleanupBtn');
    if (smartBtn) {
      smartBtn.addEventListener('click', () => this.runSmartAnalysis());
    }

    // Écouter le bouton "Accepter tout"
    const acceptAllBtn = document.getElementById('acceptAllBtn');
    if (acceptAllBtn) {
      acceptAllBtn.addEventListener('click', () => this.acceptAllRecommendations());
    }

    // Vérifier s'il y a un scan actif
    this.checkActiveScan();
  }

  async checkActiveScan() {
    try {
      const response = await fetch('/api/scans', {
        headers: { 'X-Disk2Fly-Token': window.TOKEN }
      });
      
      if (response.ok) {
        const scans = await response.json();
        if (scans && scans.length > 0) {
          // Prendre le scan le plus récent avec statut 'done'
          const activeScan = scans.find(s => s.status === 'done');
          if (activeScan) {
            this.currentScanId = activeScan.id;
          }
        }
      }
    } catch (error) {
      console.error('Erreur lors de la vérification du scan actif:', error);
    }
  }

  async runSmartAnalysis() {
    if (!this.currentScanId) {
      this.showToast(window.i18n?.t('message_no_scan', 'Veuillez d\'abord effectuer un scan de disque'), 'warning');
      return;
    }

    const btn = document.getElementById('smartCleanupBtn');
    const resultsDiv = document.getElementById('smartCleanupResults');
    const listDiv = document.getElementById('smartCleanupList');
    
    // Désactiver le bouton pendant l'analyse
    btn.disabled = true;
    btn.textContent = window.i18n?.t('scanning', 'Analyse en cours...');
    
    this.recommendations = [];
    this.selectedItems = new Set();

    try {
      // Récupérer les données du scan
      const response = await fetch(`/api/scan/${this.currentScanId}/entries?parent=root&sort=size&dir=desc&limit=10000`, {
        headers: { 'X-Disk2Fly-Token': window.TOKEN }
      });

      if (!response.ok) {
        throw new Error(window.i18n?.t('error_load_failed', 'Impossible de récupérer les données du scan'));
      }

      const data = await response.json();
      
      // Analyser les données pour trouver les fichiers à nettoyer
      await this.analyzeForCleanup(data);

      // Afficher les résultats
      if (this.recommendations.length > 0) {
        resultsDiv.hidden = false;
        this.renderRecommendations(listDiv);
        document.getElementById('acceptAllBtn').disabled = false;
      } else {
        this.showToast(window.i18n?.t('message_system_clean', 'Aucune recommandation trouvée. Votre système est déjà propre !'), 'success');
        resultsDiv.hidden = true;
      }

    } catch (error) {
      console.error('Erreur lors de l\'analyse:', error);
      this.showToast(window.i18n?.t('error_scan_failed', 'Erreur lors de l\'analyse') + ': ' + error.message, 'danger');
      resultsDiv.hidden = true;
    } finally {
      btn.disabled = false;
      btn.textContent = window.i18n?.t('smart_cleanup_btn', 'Analyser maintenant');
    }
  }

  async analyzeForCleanup(data) {
    const entries = data.entries || [];
    const categories = {
      caches: { items: [], size: 0, icon: '🗄️', labelKey: 'cleanup_caches', color: '#70a8ca' },
      installers: { items: [], size: 0, icon: '📦', labelKey: 'cleanup_installers', color: '#e2a35e' },
      devFolders: { items: [], size: 0, icon: '👨‍💻', labelKey: 'cleanup_dev_folders', color: '#9b85be' },
      oldDownloads: { items: [], size: 0, icon: '📥', labelKey: 'cleanup_old_downloads', color: '#d78d4a' },
      tempVideos: { items: [], size: 0, icon: '🎬', labelKey: 'cleanup_temp_videos', color: '#ba4747' },
      largeTemp: { items: [], size: 0, icon: '🗑️', labelKey: 'cleanup_large_temp', color: '#8f98a3' }
    };

    const now = Date.now();
    const sixMonthsAgo = now - (6 * 30 * 24 * 60 * 60 * 1000);
    const oneYearAgo = now - (365 * 24 * 60 * 60 * 1000);

    for (const entry of entries) {
      const name = entry.name.toLowerCase();
      const path = entry.path || '';
      const size = entry.size || 0;
      const isDir = entry.fl & 2;
      const mt = entry.mt ? entry.mt * 1000 : null;

      // Caches applicatifs
      if (this.isCacheFolder(name, path)) {
        categories.caches.items.push(entry);
        categories.caches.size += size;
      }
      // Anciens installateurs (>100 Mo)
      else if (!isDir && size > 100 * 1024 * 1024 && this.isInstaller(name)) {
        categories.installers.items.push(entry);
        categories.installers.size += size;
      }
      // Dossiers de développement inutilisés
      else if (isDir && this.isDevFolder(name) && size > 10 * 1024 * 1024) {
        categories.devFolders.items.push(entry);
        categories.devFolders.size += size;
      }
      // Téléchargements anciens (>6 mois et >50 Mo)
      else if (!isDir && size > 50 * 1024 * 1024 && mt && mt < sixMonthsAgo && this.isInDownloads(path)) {
        categories.oldDownloads.items.push(entry);
        categories.oldDownloads.size += size;
      }
      // Vidéos temporaires
      else if (!isDir && this.isTempVideo(name, path) && size > 100 * 1024 * 1024) {
        categories.tempVideos.items.push(entry);
        categories.tempVideos.size += size;
      }
      // Fichiers temporaires volumineux (>500 Mo)
      else if (!isDir && size > 500 * 1024 * 1024 && this.isTempFile(name, path)) {
        categories.largeTemp.items.push(entry);
        categories.largeTemp.size += size;
      }
    }

    // Créer les recommandations
    for (const [key, category] of Object.entries(categories)) {
      if (category.items.length > 0) {
        this.recommendations.push({
          id: key,
          label: window.i18n?.t(category.labelKey, category.labelKey),
          icon: category.icon,
          color: category.color,
          items: category.items.slice(0, 50), // Limiter à 50 items par catégorie
          totalSize: category.size,
          totalCount: category.items.length
        });
      }
    }
  }

  isCacheFolder(name, path) {
    const cachePatterns = [
      'cache', 'caches', '__pycache__', '.cache',
      'npm-cache', 'yarn-cache', 'pip-cache',
      'browser-cache', 'chromecache', 'firefoxcache',
      'thumbnails', 'thumbcache', 'iconcache'
    ];
    
    const pathLower = path.toLowerCase();
    return cachePatterns.some(p => 
      name.includes(p) || 
      pathLower.includes('\\appdata\\local\\') && name.includes('cache') ||
      pathLower.includes('\\temp\\') ||
      pathLower.includes('\\tmp\\')
    );
  }

  isInstaller(name) {
    const installerExtensions = ['.msi', '.exe', '.dmg', '.pkg', '.deb', '.rpm'];
    const installerKeywords = ['setup', 'install', 'installer', 'setup-', '_setup', 'install_'];
    
    return installerExtensions.some(ext => name.endsWith(ext)) &&
           installerKeywords.some(kw => name.includes(kw));
  }

  isDevFolder(name) {
    const devFolders = [
      'node_modules', '__pycache__', '.git',
      'venv', 'env', '.env', 'virtualenv',
      'vendor', 'bower_components',
      'target', 'build', 'dist', '.gradle',
      'bin', 'obj', 'packages'
    ];
    
    return devFolders.includes(name);
  }

  isInDownloads(path) {
    const pathLower = path.toLowerCase();
    return pathLower.includes('\\downloads\\') || 
           pathLower.includes('\\téléchargements\\') ||
           pathLower.includes('/downloads/');
  }

  isTempVideo(name, path) {
    const videoExtensions = ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v'];
    const tempKeywords = ['temp', 'tmp', 'cache', 'buffer', 'preview', 'draft'];
    
    return videoExtensions.some(ext => name.endsWith(ext)) &&
           tempKeywords.some(kw => name.includes(kw) || path.toLowerCase().includes(kw));
  }

  isTempFile(name, path) {
    const pathLower = path.toLowerCase();
    return name.startsWith('~') ||
           name.endsWith('.tmp') ||
           name.endsWith('.temp') ||
           name.endsWith('.bak') ||
           name.endsWith('.old') ||
           pathLower.includes('\\temp\\') ||
           pathLower.includes('\\tmp\\') ||
           pathLower.includes('\\temporary\\');
  }

  renderRecommendations(container) {
    const totalSize = this.recommendations.reduce((sum, rec) => sum + rec.totalSize, 0);
    const totalCount = this.recommendations.reduce((sum, rec) => sum + rec.totalCount, 0);

    let html = `
      <div style="padding: 14px; background: linear-gradient(110deg, #f3efff, #eaf8f4); border-radius: 10px; margin-bottom: 14px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
          <div>
            <div style="font-size: 11px; color: #693b68; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em;" data-i18n="analysis_results">${window.i18n?.t('analysis_results', 'Résultat de l\'analyse')}</div>
            <div style="font-size: 20px; font-weight: 800; color: #a4373a; margin-top: 3px;">${this.formatSize(totalSize)} <span data-i18n="recoverable">${window.i18n?.t('recoverable', 'récupérables')}</span></div>
          </div>
          <div style="text-align: right;">
            <div style="font-size: 11px; color: #693b68; font-weight: 800;" data-i18n="total">${window.i18n?.t('total', 'Total')}</div>
            <div style="font-size: 16px; font-weight: 700; color: #17152b;">${totalCount} <span data-i18n="items">${window.i18n?.t('items', 'éléments')}</span></div>
          </div>
        </div>
      </div>
    `;

    for (const rec of this.recommendations) {
      html += this.renderRecommendationCard(rec);
    }

    container.innerHTML = html;

    // Ajouter les écouteurs d'événements
    this.attachEventListeners();
  }

  renderRecommendationCard(rec) {
    const previewItems = rec.items.slice(0, 5);
    const remainingCount = rec.totalCount - 5;
    const itemsLabel = window.i18n?.t('items', 'éléments');
    const selectAllLabel = window.i18n?.t('select_all_category', 'Tout sélectionner');

    return `
      <div class="cleanup-category" style="margin-bottom: 14px; border: 1px solid #d8d1e9; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 14px rgba(48, 32, 87, 0.08);">
        <div style="padding: 12px 15px; background: linear-gradient(110deg, ${rec.color}15, ${rec.color}08); border-bottom: 1px solid ${rec.color}30; display: flex; align-items: center; justify-content: space-between;">
          <div style="display: flex; align-items: center; gap: 10px; flex: 1;">
            <span style="font-size: 24px;">${rec.icon}</span>
            <div>
              <div style="font-size: 13px; font-weight: 800; color: #17152b;">${rec.label}</div>
              <div style="font-size: 11px; color: #60647a; margin-top: 2px;">${rec.totalCount} ${itemsLabel} • ${this.formatSize(rec.totalSize)}</div>
            </div>
          </div>
          <label style="display: flex; align-items: center; gap: 8px; cursor: pointer; padding: 6px 12px; border-radius: 8px; background: white; border: 1px solid ${rec.color}40;">
            <input type="checkbox" class="category-checkbox" data-category="${rec.id}" style="accent-color: ${rec.color};">
            <span style="font-size: 12px; font-weight: 700; color: #17152b;">${selectAllLabel}</span>
          </label>
        </div>
        <div style="padding: 10px 15px; background: white;">
          <div class="cleanup-items" style="display: grid; gap: 6px;">
            ${previewItems.map((item, idx) => this.renderCleanupItem(item, rec.id, idx, rec.color)).join('')}
          </div>
          ${remainingCount > 0 ? `
            <div style="margin-top: 10px; padding: 8px; background: #f9f7fc; border-radius: 8px; text-align: center;">
              <button class="secondary show-more-btn" data-category="${rec.id}" style="padding: 5px 12px; font-size: 11px;">
                ${window.i18n?.t('show_more', 'Afficher {count} élément(s) supplémentaire(s)').replace('{count}', remainingCount)}
              </button>
            </div>
          ` : ''}
        </div>
      </div>
    `;
  }

  renderCleanupItem(item, categoryId, index, color) {
    const itemId = `${categoryId}-${index}`;
    const isDir = item.fl & 2;
    const icon = isDir ? '📁' : '📄';
    
    return `
      <label class="cleanup-item" style="display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: 8px; cursor: pointer; transition: background 0.15s; border: 1px solid #eee8f5;" 
             onmouseover="this.style.background='#f9f7fc'" 
             onmouseout="this.style.background='white'">
        <input type="checkbox" class="item-checkbox" data-item-id="${itemId}" data-category="${categoryId}" data-entry-id="${item.id}" style="accent-color: ${color};">
        <span style="font-size: 16px; flex: none;">${icon}</span>
        <div style="flex: 1; min-width: 0;">
          <div style="font-size: 12px; font-weight: 650; color: #17152b; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${this.escapeHtml(item.name)}</div>
          <div style="font-size: 10px; color: #60647a; font-family: Consolas, monospace; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${this.escapeHtml(item.path || '')}</div>
        </div>
        <div style="font-size: 11px; font-weight: 700; color: #a4373a; font-family: Consolas, monospace; white-space: nowrap;">${this.formatSize(item.size)}</div>
      </label>
    `;
  }

  attachEventListeners() {
    // Écouteur pour les cases à cocher de catégorie
    document.querySelectorAll('.category-checkbox').forEach(checkbox => {
      checkbox.addEventListener('change', (e) => {
        const categoryId = e.target.dataset.category;
        const isChecked = e.target.checked;
        
        // Cocher/décocher tous les items de la catégorie
        document.querySelectorAll(`.item-checkbox[data-category="${categoryId}"]`).forEach(itemCheckbox => {
          itemCheckbox.checked = isChecked;
          if (isChecked) {
            this.selectedItems.add(itemCheckbox.dataset.itemId);
          } else {
            this.selectedItems.delete(itemCheckbox.dataset.itemId);
          }
        });
        
        this.updateAcceptAllButton();
      });
    });

    // Écouteur pour les cases à cocher d'item
    document.querySelectorAll('.item-checkbox').forEach(checkbox => {
      checkbox.addEventListener('change', (e) => {
        const itemId = e.target.dataset.itemId;
        const categoryId = e.target.dataset.category;
        
        if (e.target.checked) {
          this.selectedItems.add(itemId);
        } else {
          this.selectedItems.delete(itemId);
          // Décocher la case de catégorie si un item est décoché
          const categoryCheckbox = document.querySelector(`.category-checkbox[data-category="${categoryId}"]`);
          if (categoryCheckbox) {
            categoryCheckbox.checked = false;
          }
        }
        
        this.updateAcceptAllButton();
      });
    });

    // Écouteur pour les boutons "Afficher plus"
    document.querySelectorAll('.show-more-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const categoryId = e.target.dataset.category;
        this.showAllItemsInCategory(categoryId);
      });
    });
  }

  showAllItemsInCategory(categoryId) {
    const rec = this.recommendations.find(r => r.id === categoryId);
    if (!rec) return;

    const categoryDiv = document.querySelector(`.cleanup-category:has(.category-checkbox[data-category="${categoryId}"])`);
    if (!categoryDiv) return;

    const itemsContainer = categoryDiv.querySelector('.cleanup-items');
    if (!itemsContainer) return;

    // Afficher tous les items
    itemsContainer.innerHTML = rec.items.map((item, idx) => 
      this.renderCleanupItem(item, rec.id, idx, rec.color)
    ).join('');

    // Supprimer le bouton "Afficher plus"
    const moreBtn = categoryDiv.querySelector('.show-more-btn');
    if (moreBtn && moreBtn.parentElement && moreBtn.parentElement.parentElement) {
      moreBtn.parentElement.parentElement.remove();
    }

    // Réattacher les écouteurs
    this.attachEventListeners();
  }

  updateAcceptAllButton() {
    const acceptAllBtn = document.getElementById('acceptAllBtn');
    if (acceptAllBtn) {
      const deleteText = window.i18n?.t('delete_selected_items', 'Supprimer {count} élément(s) sélectionné(s)');
      const acceptText = window.i18n?.t('accept_all_recommendations', 'Accepter toutes les recommandations');
      acceptAllBtn.textContent = this.selectedItems.size > 0 
        ? deleteText.replace('{count}', this.selectedItems.size)
        : acceptText;
    }
  }

  async acceptAllRecommendations() {
    const itemsToDelete = [];
    
    // Si aucun item sélectionné, sélectionner tout
    if (this.selectedItems.size === 0) {
      document.querySelectorAll('.item-checkbox').forEach(checkbox => {
        this.selectedItems.add(checkbox.dataset.itemId);
        checkbox.checked = true;
      });
      document.querySelectorAll('.category-checkbox').forEach(checkbox => {
        checkbox.checked = true;
      });
    }

    // Collecter les IDs d'entrées à supprimer
    document.querySelectorAll('.item-checkbox:checked').forEach(checkbox => {
      const entryId = parseInt(checkbox.dataset.entryId);
      if (entryId) {
        itemsToDelete.push(entryId);
      }
    });

    if (itemsToDelete.length === 0) {
      this.showToast('Aucun élément sélectionné', 'warning');
      return;
    }

    // Demander confirmation
    const totalSize = this.calculateSelectedSize();
    const confirmed = await this.confirmDeletion(itemsToDelete.length, totalSize);
    
    if (!confirmed) return;

    // Afficher la progression
    this.showDeletionProgress(itemsToDelete.length);

    try {
      // Supprimer les fichiers via l'API
      const response = await fetch('/api/delete', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Disk2Fly-Token': window.TOKEN
        },
        body: JSON.stringify({
          sid: this.currentScanId,
          ids: itemsToDelete
        })
      });

      if (!response.ok) {
        throw new Error('Erreur lors de la suppression');
      }

      const result = await response.json();
      
      this.hideDeletionProgress();
      
      if (result.moved && result.moved.length > 0) {
        this.showToast(
          `${result.moved.length} élément(s) déplacé(s) vers la corbeille. ${this.formatSize(totalSize)} récupéré(s).`,
          'success'
        );
        
        // Rafraîchir la liste
        this.selectedItems.clear();
        await this.runSmartAnalysis();
      } else {
        this.showToast('Aucun élément n\'a pu être supprimé', 'warning');
      }

    } catch (error) {
      console.error('Erreur lors de la suppression:', error);
      this.hideDeletionProgress();
      this.showToast('Erreur lors de la suppression: ' + error.message, 'danger');
    }
  }

  calculateSelectedSize() {
    let totalSize = 0;
    document.querySelectorAll('.item-checkbox:checked').forEach(checkbox => {
      const categoryId = checkbox.dataset.category;
      const itemIndex = parseInt(checkbox.dataset.itemId.split('-')[1]);
      const rec = this.recommendations.find(r => r.id === categoryId);
      if (rec && rec.items[itemIndex]) {
        totalSize += rec.items[itemIndex].size || 0;
      }
    });
    return totalSize;
  }

  async confirmDeletion(count, size) {
    return new Promise((resolve) => {
      const modal = document.createElement('div');
      modal.className = 'modal show';
      
      const title = window.i18n?.t('confirm_deletion_title', '⚠️ Confirmation de suppression');
      const message = window.i18n?.t('confirm_deletion_message', 'Vous êtes sur le point de supprimer <strong>{count} élément(s)</strong> pour un total de <strong>{size}</strong>.')
        .replace('{count}', count)
        .replace('{size}', this.formatSize(size));
      const info = window.i18n?.t('confirm_deletion_info', 'Les fichiers seront déplacés vers la corbeille et pourront être restaurés si nécessaire.');
      const checkboxLabel = window.i18n?.t('confirm_deletion_checkbox', 'Je comprends que ces fichiers seront supprimés');
      const cancelLabel = window.i18n?.t('cancel', 'Annuler');
      const deleteLabel = window.i18n?.t('delete', 'Supprimer');
      
      modal.innerHTML = `
        <div class="dialog">
          <h3>${title}</h3>
          <p>${message}</p>
          <p>${info}</p>
          <div style="margin: 16px 0; padding: 12px; background: #fff4df; border: 1px solid #f1dba9; border-radius: 8px;">
            <label style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
              <input type="checkbox" id="confirmDeleteCheckbox" style="accent-color: #a4373a;">
              <span style="font-size: 13px; color: #7c5924; font-weight: 700;">${checkboxLabel}</span>
            </label>
          </div>
          <div class="dialog-actions">
            <button class="secondary" id="cancelDelete">${cancelLabel}</button>
            <button class="primary" id="confirmDelete" disabled style="background: #ba4747;">${deleteLabel}</button>
          </div>
        </div>
      `;
      
      document.body.appendChild(modal);

      const confirmCheckbox = modal.querySelector('#confirmDeleteCheckbox');
      const confirmBtn = modal.querySelector('#confirmDelete');
      
      confirmCheckbox.addEventListener('change', () => {
        confirmBtn.disabled = !confirmCheckbox.checked;
      });

      modal.querySelector('#cancelDelete').addEventListener('click', () => {
        modal.remove();
        resolve(false);
      });

      modal.querySelector('#confirmDelete').addEventListener('click', () => {
        modal.remove();
        resolve(true);
      });

      modal.addEventListener('click', (e) => {
        if (e.target === modal) {
          modal.remove();
          resolve(false);
        }
      });
    });
  }

  showDeletionProgress(count) {
    const modal = document.createElement('div');
    modal.className = 'modal show';
    modal.id = 'deletionProgressModal';
    
    const title = window.i18n?.t('deletion_in_progress', '🗑️ Suppression en cours');
    const message = window.i18n?.t('deleting_items', 'Suppression de {count} élément(s)...').replace('{count}', count);
    const wait = window.i18n?.t('please_wait', 'Veuillez patienter...');
    
    modal.innerHTML = `
      <div class="dialog">
        <h3>${title}</h3>
        <p>${message}</p>
        <div style="margin: 20px 0;">
          <div class="bar" style="height: 8px;">
            <i style="width: 50%; animation: progress-shine 1.5s linear infinite;"></i>
          </div>
        </div>
        <p style="font-size: 12px; color: #60647a; text-align: center;">${wait}</p>
      </div>
    `;
    
    document.body.appendChild(modal);
  }

  hideDeletionProgress() {
    const modal = document.getElementById('deletionProgressModal');
    if (modal) {
      modal.remove();
    }
  }

  formatSize(bytes) {
    if (bytes === 0) return '0 o';
    const k = 1024;
    const sizes = ['o', 'Ko', 'Mo', 'Go', 'To'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 10) / 10 + ' ' + sizes[i];
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  showToast(message, type = 'info') {
    const existingToast = document.querySelector('.toast');
    if (existingToast) {
      existingToast.remove();
    }

    const toast = document.createElement('div');
    toast.className = 'toast show';
    toast.textContent = message;
    
    const colors = {
      success: '#17795b',
      warning: '#e2a35e',
      danger: '#ba4747',
      info: '#70a8ca'
    };
    
    if (colors[type]) {
      toast.style.background = colors[type];
    }
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
      toast.classList.remove('show');
      setTimeout(() => toast.remove(), 300);
    }, 4000);
  }
}

// Initialiser l'assistant au chargement de la page
document.addEventListener('DOMContentLoaded', () => {
  window.cleanupAssistant = new CleanupAssistant();
});
