// Aperçu au survol (Hover Preview) pour Disk2Fly
// Tooltips riches avec informations détaillées

class HoverPreview {
  constructor() {
    this.tooltip = null;
    this.currentTarget = null;
    this.showTimeout = null;
    this.hideTimeout = null;
    this.initialized = false;
  }

  init() {
    if (this.initialized) return;
    
    // Créer le tooltip
    this.createTooltip();
    
    // Attacher les événements de manière déléguée
    document.addEventListener('mouseover', (e) => this.handleMouseOver(e), true);
    document.addEventListener('mouseout', (e) => this.handleMouseOut(e), true);
    
    this.initialized = true;
  }

  createTooltip() {
    if (this.tooltip) return;

    this.tooltip = document.createElement('div');
    this.tooltip.id = 'hoverTooltip';
    this.tooltip.className = 'hover-tooltip';
    this.tooltip.hidden = true;
    document.body.appendChild(this.tooltip);

    // Ajouter les styles
    if (!document.getElementById('hover-preview-styles')) {
      const styles = document.createElement('style');
      styles.id = 'hover-preview-styles';
      styles.textContent = `
        .hover-tooltip {
          position: fixed;
          z-index: 10000;
          background: linear-gradient(135deg, #fff 0%, #f9f7ff 100%);
          border: 1px solid #d8d1e9;
          border-radius: 12px;
          padding: 12px 16px;
          box-shadow: 0 10px 30px rgba(48, 32, 87, 0.25);
          pointer-events: none;
          max-width: 400px;
          min-width: 280px;
          font-size: 12px;
          opacity: 0;
          transform: translateY(5px);
          transition: opacity 0.2s ease, transform 0.2s ease;
        }

        .hover-tooltip.show {
          opacity: 1;
          transform: translateY(0);
        }

        .hover-tooltip-header {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 10px;
          padding-bottom: 8px;
          border-bottom: 1px solid #eadfea;
        }

        .hover-tooltip-icon {
          font-size: 20px;
          flex: none;
        }

        .hover-tooltip-name {
          font-weight: 700;
          color: #2b2150;
          font-size: 13px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
          flex: 1;
        }

        .hover-tooltip-row {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 5px 0;
          gap: 12px;
        }

        .hover-tooltip-label {
          color: #767188;
          font-size: 11px;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          font-weight: 600;
        }

        .hover-tooltip-value {
          color: #2b2150;
          font-weight: 600;
          font-size: 12px;
          text-align: right;
        }

        .hover-tooltip-mono {
          font-family: 'Consolas', 'Courier New', monospace;
          font-size: 11px;
        }

        .hover-tooltip-path {
          margin-top: 8px;
          padding-top: 8px;
          border-top: 1px solid #eadfea;
          color: #81788a;
          font-size: 10px;
          font-family: 'Consolas', 'Courier New', monospace;
          word-break: break-all;
          line-height: 1.4;
        }

        .hover-tooltip-badges {
          display: flex;
          gap: 4px;
          flex-wrap: wrap;
          margin-top: 8px;
        }

        .hover-tooltip-badge {
          padding: 2px 6px;
          border-radius: 4px;
          font-size: 9px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.05em;
        }

        .badge-system {
          background: #fff0dc;
          color: #9a5117;
        }

        .badge-large {
          background: #fde3e3;
          color: #a53d3d;
        }

        .badge-recent {
          background: #e0f8ef;
          color: #17795b;
        }

        .badge-old {
          background: #f1edfb;
          color: #633780;
        }

        @media (max-width: 768px) {
          .hover-tooltip {
            max-width: 90vw;
            min-width: 200px;
          }
        }
      `;
      document.head.appendChild(styles);
    }
  }

  handleMouseOver(e) {
    // Trouver la ligne de tableau la plus proche
    const row = e.target.closest('tr');
    if (!row || row.classList.contains('more-row')) return;

    // Éviter de recréer le tooltip pour la même ligne
    if (this.currentTarget === row) return;

    // Annuler les timeouts précédents
    clearTimeout(this.showTimeout);
    clearTimeout(this.hideTimeout);

    this.currentTarget = row;

    // Délai avant affichage (évite les tooltips intempestifs)
    this.showTimeout = setTimeout(() => {
      this.showTooltip(row, e);
    }, 500);
  }

  handleMouseOut(e) {
    clearTimeout(this.showTimeout);

    // Vérifier si on quitte vraiment la ligne
    const row = e.target.closest('tr');
    if (row === this.currentTarget) {
      this.hideTimeout = setTimeout(() => {
        this.hideTooltip();
      }, 100);
    }
  }

  showTooltip(row, event) {
    if (!this.tooltip) return;

    // Extraire les données de la ligne
    const data = this.extractRowData(row);
    if (!data) return;

    // Construire le contenu du tooltip
    const content = this.buildTooltipContent(data);
    this.tooltip.innerHTML = content;

    // Positionner le tooltip
    this.positionTooltip(event);

    // Afficher avec animation
    this.tooltip.hidden = false;
    setTimeout(() => this.tooltip.classList.add('show'), 10);
  }

  hideTooltip() {
    if (!this.tooltip) return;

    this.tooltip.classList.remove('show');
    setTimeout(() => {
      this.tooltip.hidden = true;
      this.currentTarget = null;
    }, 200);
  }

  extractRowData(row) {
    // Extraire les informations de la ligne
    const nameCell = row.querySelector('.name-text');
    const sizeCell = row.querySelector('.size');
    const dateCell = row.querySelector('.date');
    const pathCell = row.querySelector('.path');
    const icon = row.querySelector('.icon');
    const badge = row.querySelector('.badge');

    if (!nameCell) return null;

    const name = nameCell.textContent.trim();
    const size = sizeCell ? sizeCell.textContent.trim() : 'N/A';
    const date = dateCell ? dateCell.textContent.trim() : 'N/A';
    const path = pathCell ? pathCell.textContent.trim() : '';
    const iconText = icon ? icon.textContent.trim() : '📄';
    const isFolder = iconText === '📁' || row.dataset.isFolder === 'true';
    const isSystem = badge ? badge.classList.contains('system') : false;

    // Extraire plus d'infos si disponibles
    const allCells = row.querySelectorAll('td');
    let created = '';
    let modified = '';
    
    allCells.forEach(cell => {
      const text = cell.textContent.trim();
      // Essayer de détecter les dates
      if (text.match(/\d{4}-\d{2}-\d{2}/)) {
        if (!modified) {
          modified = text;
        } else if (!created) {
          created = text;
        }
      }
    });

    return {
      name,
      size,
      date: modified || date,
      created: created || date,
      path,
      icon: iconText,
      isFolder,
      isSystem,
      row
    };
  }

  buildTooltipContent(data) {
    // Calculer les badges
    const badges = [];
    if (data.isSystem) badges.push('<span class="hover-tooltip-badge badge-system">Système</span>');
    
    // Taille pour badge
    const sizeMatch = data.size.match(/([\d.]+)\s*(Go|To)/i);
    if (sizeMatch) {
      const value = parseFloat(sizeMatch[1]);
      const unit = sizeMatch[2].toLowerCase();
      if ((unit === 'go' && value >= 1) || unit === 'to') {
        badges.push('<span class="hover-tooltip-badge badge-large">Volumineux</span>');
      }
    }

    // Date pour badge
    const dateMatch = data.date.match(/\d{4}-\d{2}-\d{2}/);
    if (dateMatch) {
      const fileDate = new Date(dateMatch[0]);
      const now = new Date();
      const daysDiff = Math.floor((now - fileDate) / (1000 * 60 * 60 * 24));
      
      if (daysDiff < 7) {
        badges.push('<span class="hover-tooltip-badge badge-recent">Récent</span>');
      } else if (daysDiff > 365) {
        badges.push('<span class="hover-tooltip-badge badge-old">Ancien</span>');
      }
    }

    // Extension du fichier
    let extension = '';
    if (!data.isFolder && data.name.includes('.')) {
      extension = data.name.split('.').pop().toUpperCase();
    }

    return `
      <div class="hover-tooltip-header">
        <span class="hover-tooltip-icon">${data.icon}</span>
        <span class="hover-tooltip-name" title="${this.escapeHtml(data.name)}">${this.escapeHtml(data.name)}</span>
      </div>
      
      <div class="hover-tooltip-row">
        <span class="hover-tooltip-label">Type</span>
        <span class="hover-tooltip-value">${data.isFolder ? 'Dossier' : (extension || 'Fichier')}</span>
      </div>
      
      <div class="hover-tooltip-row">
        <span class="hover-tooltip-label">Taille</span>
        <span class="hover-tooltip-value hover-tooltip-mono">${data.size}</span>
      </div>
      
      ${data.date ? `
      <div class="hover-tooltip-row">
        <span class="hover-tooltip-label">Modifié</span>
        <span class="hover-tooltip-value hover-tooltip-mono">${data.date}</span>
      </div>
      ` : ''}
      
      ${data.created && data.created !== data.date ? `
      <div class="hover-tooltip-row">
        <span class="hover-tooltip-label">Créé</span>
        <span class="hover-tooltip-value hover-tooltip-mono">${data.created}</span>
      </div>
      ` : ''}
      
      ${badges.length > 0 ? `
      <div class="hover-tooltip-badges">
        ${badges.join('')}
      </div>
      ` : ''}
      
      ${data.path ? `
      <div class="hover-tooltip-path">
        📁 ${this.escapeHtml(data.path)}
      </div>
      ` : ''}
    `;
  }

  positionTooltip(event) {
    if (!this.tooltip) return;

    const margin = 15;
    const tooltipRect = this.tooltip.getBoundingClientRect();
    const viewportWidth = window.innerWidth;
    const viewportHeight = window.innerHeight;

    let x = event.clientX + margin;
    let y = event.clientY + margin;

    // Ajuster si déborde à droite
    if (x + tooltipRect.width > viewportWidth - margin) {
      x = event.clientX - tooltipRect.width - margin;
    }

    // Ajuster si déborde en bas
    if (y + tooltipRect.height > viewportHeight - margin) {
      y = event.clientY - tooltipRect.height - margin;
    }

    // S'assurer de ne pas sortir à gauche ou en haut
    x = Math.max(margin, x);
    y = Math.max(margin, y);

    this.tooltip.style.left = x + 'px';
    this.tooltip.style.top = y + 'px';
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  destroy() {
    if (this.tooltip && this.tooltip.parentNode) {
      this.tooltip.parentNode.removeChild(this.tooltip);
    }
    this.tooltip = null;
    this.initialized = false;
  }
}

// Instance globale
const hoverPreview = new HoverPreview();

// Auto-initialisation au chargement de la page
document.addEventListener('DOMContentLoaded', () => {
  // Attendre que le tableau soit chargé
  const observer = new MutationObserver((mutations, obs) => {
    const table = document.querySelector('table tbody');
    if (table) {
      hoverPreview.init();
      obs.disconnect();
    }
  });

  observer.observe(document.body, {
    childList: true,
    subtree: true
  });

  // Timeout de sécurité
  setTimeout(() => {
    hoverPreview.init();
  }, 2000);
});
