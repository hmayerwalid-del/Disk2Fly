// Filtres instantanés pour Disk2Fly
// Recherche et filtrage en temps réel sans rechargement

class InstantFilters {
  constructor() {
    this.searchTerm = '';
    this.typeFilter = '';
    this.initialized = false;
  }

  init() {
    if (this.initialized) return;
    
    // Créer et injecter les éléments UI si nécessaire
    this.createFilterUI();
    
    // Attacher les événements
    const searchInput = document.getElementById('instantSearch');
    const typeSelect = document.getElementById('typeFilter');
    const clearBtn = document.getElementById('clearFilters');

    if (searchInput) {
      let searchTimeout;
      searchInput.addEventListener('input', (e) => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
          this.searchTerm = e.target.value.toLowerCase().trim();
          this.apply();
          this.updateClearButton();
        }, 300);
      });
    }

    if (typeSelect) {
      typeSelect.addEventListener('change', (e) => {
        this.typeFilter = e.target.value;
        this.apply();
        this.updateClearButton();
      });
    }

    if (clearBtn) {
      clearBtn.addEventListener('click', () => this.clear());
    }

    this.initialized = true;
  }

  createFilterUI() {
    // Chercher la toolbar existante
    const toolbar = document.querySelector('.toolbar');
    if (!toolbar) return;

    // Vérifier si les filtres n'existent pas déjà
    if (document.getElementById('instantSearch')) return;

    // HTML des filtres
    const filtersHTML = `
      <input type="search" 
             id="instantSearch" 
             class="instant-search-input"
             placeholder="🔍 Rechercher..."
             autocomplete="off"
             data-i18n-placeholder="search_placeholder">
      <select id="typeFilter" class="type-filter-select">
        <option value="" data-i18n="type_filter_all">Tous les types</option>
        <option value="folder" data-i18n="type_filter_folders">📁 Dossiers seulement</option>
        <option value="file" data-i18n="type_filter_files">📄 Fichiers seulement</option>
        <optgroup label="Types courants">
          <option value=".pdf">📄 PDF</option>
          <option value=".jpg,.jpeg,.png,.gif,.webp">🖼️ Images</option>
          <option value=".mp4,.avi,.mkv,.mov">🎬 Vidéos</option>
          <option value=".mp3,.wav,.flac,.ogg">🎵 Audio</option>
          <option value=".doc,.docx,.txt,.odt">📝 Documents</option>
          <option value=".zip,.rar,.7z,.tar">📦 Archives</option>
          <option value=".exe,.msi,.dmg">⚙️ Exécutables</option>
        </optgroup>
      </select>
      <button id="clearFilters" class="secondary" hidden title="Réinitialiser les filtres">
        ✕ Effacer
      </button>
      <span id="filterBadge" class="filter-badge" hidden>
        <span id="filterCount">0</span> résultats
      </span>
    `;

    // Insérer au début de la toolbar
    const spacer = toolbar.querySelector('.spacer');
    if (spacer) {
      spacer.insertAdjacentHTML('beforebegin', filtersHTML);
    } else {
      toolbar.insertAdjacentHTML('afterbegin', filtersHTML);
    }

    // Ajouter les styles si nécessaire
    if (!document.getElementById('instant-filters-styles')) {
      const styles = document.createElement('style');
      styles.id = 'instant-filters-styles';
      styles.textContent = `
        .instant-search-input {
          flex: 0 1 240px;
          min-width: 150px;
          padding: 8px 12px 8px 32px;
          border: 1px solid var(--line);
          border-radius: 8px;
          background: #fff url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="%23999" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>') no-repeat 10px center;
          background-size: 14px;
          font-size: 12px;
          transition: all 0.2s ease;
        }

        .instant-search-input:focus {
          flex: 0 1 320px;
          border-color: var(--green);
          box-shadow: 0 0 0 3px rgba(23, 121, 91, 0.1);
          outline: none;
        }

        .type-filter-select {
          flex: 0 0 auto;
          padding: 8px 10px;
          border: 1px solid var(--line);
          border-radius: 8px;
          background: #fff;
          font-size: 12px;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .type-filter-select:focus {
          border-color: var(--green);
          box-shadow: 0 0 0 3px rgba(23, 121, 91, 0.1);
          outline: none;
        }

        .filter-badge {
          font-size: 11px;
          color: var(--muted);
          font-weight: 600;
          padding: 6px 10px;
          background: var(--mint);
          border-radius: 6px;
          margin-left: 8px;
        }

        .filter-badge #filterCount {
          font-weight: 800;
          color: var(--green);
        }

        @keyframes highlight-match {
          0% { background: #e0f2e9; }
          100% { background: transparent; }
        }

        tbody tr.filter-matched {
          animation: highlight-match 0.6s ease-out;
        }

        tbody tr.filter-hidden {
          display: none !important;
        }

        @media(max-width: 760px) {
          .instant-search-input {
            flex: 1 1 auto;
            min-width: 100px;
          }
          .instant-search-input:focus {
            flex: 1 1 auto;
          }
          .type-filter-select {
            flex: 0 0 auto;
            min-width: 110px;
          }
        }
      `;
      document.head.appendChild(styles);
    }

    // Réappliquer les traductions si i18n est chargé
    if (window.i18n && typeof window.i18n.updateDOM === 'function') {
      window.i18n.updateDOM();
    }
  }

  apply() {
    const tbody = document.querySelector('#resultsTable tbody') || 
                  document.querySelector('table tbody');
    
    if (!tbody) return;

    const rows = tbody.querySelectorAll('tr:not(.more-row)');
    let visibleCount = 0;
    let totalCount = rows.length;

    rows.forEach(row => {
      // Récupérer les informations de la ligne
      const nameCell = row.querySelector('.name-text');
      const name = nameCell?.textContent?.toLowerCase() || '';
      const isFolder = row.querySelector('.icon')?.textContent === '📁' ||
                       row.dataset.isFolder === 'true' ||
                       nameCell?.closest('.name-cell')?.querySelector('.icon')?.textContent?.includes('📁');
      
      // Essayer de détecter l'extension
      let extension = '';
      if (!isFolder && name.includes('.')) {
        extension = '.' + name.split('.').pop();
      }

      let show = true;

      // Filtre par texte de recherche
      if (this.searchTerm && !name.includes(this.searchTerm)) {
        show = false;
      }

      // Filtre par type
      if (this.typeFilter && show) {
        if (this.typeFilter === 'folder') {
          show = isFolder;
        } else if (this.typeFilter === 'file') {
          show = !isFolder;
        } else if (this.typeFilter.startsWith('.')) {
          // Extensions multiples séparées par virgule
          const extensions = this.typeFilter.split(',');
          show = extensions.some(ext => extension.toLowerCase() === ext.toLowerCase().trim());
        }
      }

      // Appliquer le filtre
      if (show) {
        row.classList.remove('filter-hidden');
        row.classList.add('filter-matched');
        visibleCount++;
        // Retirer l'animation après qu'elle soit terminée
        setTimeout(() => row.classList.remove('filter-matched'), 600);
      } else {
        row.classList.add('filter-hidden');
        row.classList.remove('filter-matched');
      }
    });

    // Mettre à jour le badge de comptage
    this.updateBadge(visibleCount, totalCount);
  }

  updateBadge(visible, total) {
    const badge = document.getElementById('filterBadge');
    const count = document.getElementById('filterCount');
    
    if (badge && count) {
      if (visible < total) {
        count.textContent = visible.toLocaleString();
        badge.hidden = false;
      } else {
        badge.hidden = true;
      }
    }

    // Mettre à jour le compteur principal si disponible
    const mainCount = document.querySelector('.count');
    if (mainCount && visible < total) {
      mainCount.textContent = `${visible} / ${total} éléments`;
    }
  }

  updateClearButton() {
    const clearBtn = document.getElementById('clearFilters');
    if (clearBtn) {
      const hasFilters = this.searchTerm || this.typeFilter;
      clearBtn.hidden = !hasFilters;
    }
  }

  clear() {
    const searchInput = document.getElementById('instantSearch');
    const typeSelect = document.getElementById('typeFilter');

    if (searchInput) searchInput.value = '';
    if (typeSelect) typeSelect.value = '';

    this.searchTerm = '';
    this.typeFilter = '';

    this.apply();
    this.updateClearButton();
  }

  // Réinitialiser quand un nouveau scan est chargé
  reset() {
    this.clear();
  }
}

// Instance globale
const instantFilters = new InstantFilters();

// Auto-initialisation au chargement de la page
document.addEventListener('DOMContentLoaded', () => {
  // Attendre que le tableau soit chargé
  const observer = new MutationObserver((mutations, obs) => {
    const table = document.querySelector('table tbody');
    if (table) {
      instantFilters.init();
      obs.disconnect();
    }
  });

  observer.observe(document.body, {
    childList: true,
    subtree: true
  });

  // Timeout de sécurité pour initialiser même si le tableau n'est pas détecté
  setTimeout(() => {
    instantFilters.init();
  }, 2000);
});

// Réinitialiser les filtres quand un nouveau scan est chargé
window.addEventListener('scanLoaded', () => {
  instantFilters.reset();
  // Réinitialiser après que les données soient chargées
  setTimeout(() => instantFilters.init(), 500);
});
