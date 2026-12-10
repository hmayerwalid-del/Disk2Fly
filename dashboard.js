// Dashboard amélioré pour Disk2Fly
// Graphiques et visualisations

class DashboardCharts {
  constructor() {
    this.colors = {
      primary: '#a4373a',
      secondary: '#7c2d65',
      success: '#17795b',
      info: '#70a8ca',
      warning: '#e2a35e',
      muted: '#9b85be'
    };
  }

  // Créer un graphique en anneau (donut) pour l'espace disque
  createDiskUsageDonut(containerId, data) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const { total, used, free, percent } = data;
    const size = 180;
    const strokeWidth = 25;
    const radius = (size - strokeWidth) / 2;
    const circumference = 2 * Math.PI * radius;
    const offset = circumference - (percent / 100) * circumference;

    container.innerHTML = `
      <div style="text-align: center;">
        <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" style="transform: rotate(-90deg);">
          <!-- Cercle de fond -->
          <circle
            cx="${size / 2}"
            cy="${size / 2}"
            r="${radius}"
            fill="none"
            stroke="#ede8f5"
            stroke-width="${strokeWidth}"
          />
          <!-- Cercle de progression -->
          <circle
            cx="${size / 2}"
            cy="${size / 2}"
            r="${radius}"
            fill="none"
            stroke="url(#diskGradient)"
            stroke-width="${strokeWidth}"
            stroke-dasharray="${circumference}"
            stroke-dashoffset="${offset}"
            stroke-linecap="round"
            style="transition: stroke-dashoffset 1s ease;"
          />
          <defs>
            <linearGradient id="diskGradient" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" style="stop-color:${this.colors.primary};stop-opacity:1" />
              <stop offset="100%" style="stop-color:${this.colors.secondary};stop-opacity:1" />
            </linearGradient>
          </defs>
        </svg>
        <div style="margin-top: -${size / 2 + 30}px; position: relative; z-index: 10;">
          <div style="font-size: 32px; font-weight: 800; color: ${this.colors.primary};">${percent}%</div>
          <div style="font-size: 11px; color: #767188; margin-top: 4px;">Utilisé</div>
        </div>
        <div style="margin-top: ${size / 2 - 20}px; display: flex; justify-content: space-around; padding: 0 20px;">
          <div>
            <div style="font-size: 10px; color: #767188; text-transform: uppercase;">Utilisé</div>
            <div style="font-size: 14px; font-weight: 700; color: ${this.colors.primary};">${this.formatSize(used)}</div>
          </div>
          <div>
            <div style="font-size: 10px; color: #767188; text-transform: uppercase;">Libre</div>
            <div style="font-size: 14px; font-weight: 700; color: ${this.colors.success};">${this.formatSize(free)}</div>
          </div>
        </div>
        <div style="margin-top: 10px; font-size: 11px; color: #81788a;">
          Capacité totale : <strong>${this.formatSize(total)}</strong>
        </div>
      </div>
    `;
  }

  // Top 10 des dossiers avec barres horizontales
  createTopFoldersChart(containerId, folders) {
    const container = document.getElementById(containerId);
    if (!container || !folders || folders.length === 0) return;

    const maxSize = Math.max(...folders.map(f => f.size));
    
    const html = folders.slice(0, 10).map((folder, index) => {
      const percent = (folder.size / maxSize) * 100;
      const color = this.getGradientColor(index, 10);
      
      return `
        <div class="top-folder-row" style="margin-bottom: 12px;">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
            <div style="font-size: 12px; color: #46554c; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1;">
              ${index + 1}. ${this.escapeHtml(folder.name)}
            </div>
            <div style="font-size: 11px; font-weight: 700; color: #6c7b71; margin-left: 10px; white-space: nowrap;">
              ${this.formatSize(folder.size)}
            </div>
          </div>
          <div style="height: 8px; background: #ede8f5; border-radius: 99px; overflow: hidden;">
            <div style="width: ${percent}%; height: 100%; background: ${color}; border-radius: 99px; transition: width 0.6s ease;"></div>
          </div>
        </div>
      `;
    }).join('');

    container.innerHTML = html;
  }

  // Graphique des extensions amélioré
  createExtensionsChart(containerId, extensions) {
    const container = document.getElementById(containerId);
    if (!container || !extensions || extensions.length === 0) return;

    const maxCount = Math.max(...extensions.map(e => e.value));
    
    const html = extensions.slice(0, 15).map((ext, index) => {
      const percent = (ext.value / maxCount) * 100;
      const color = this.colors.primary;
      
      return `
        <div style="display: grid; grid-template-columns: 100px 1fr 80px; gap: 10px; align-items: center; margin-bottom: 10px;">
          <div style="font-size: 11px; color: #46554c; overflow: hidden; text-overflow: ellipsis;">
            .${this.escapeHtml(ext.label)}
          </div>
          <div style="height: 9px; background: #ede8f5; border-radius: 99px; overflow: hidden;">
            <div style="width: ${percent}%; height: 100%; background: linear-gradient(90deg, ${color}, ${this.colors.secondary}); border-radius: 99px; transition: width 0.6s ease;"></div>
          </div>
          <div style="text-align: right; font-size: 10px; color: #6c7b71;">
            ${ext.value.toLocaleString()} <span style="color: #9aa79f;">·</span> ${this.formatSize(ext.bytes)}
          </div>
        </div>
      `;
    }).join('');

    container.innerHTML = html;
  }

  // Utilitaires
  formatSize(bytes) {
    if (bytes === 0) return '0 o';
    const k = 1024;
    const sizes = ['o', 'Ko', 'Mo', 'Go', 'To'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 10) / 10 + ' ' + sizes[i];
  }

  getGradientColor(index, total) {
    const hue1 = 345; // Rouge (a4373a)
    const hue2 = 170; // Vert-bleu
    const ratio = index / total;
    const hue = hue1 + (hue2 - hue1) * ratio;
    return `hsl(${hue}, 60%, 50%)`;
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

// Instance globale
const dashboardCharts = new DashboardCharts();

// Fonction pour charger et afficher les informations du disque
async function loadDiskInfo(scanId) {
  try {
    const response = await fetch('/api/disk_info', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scan_id: scanId })
    });
    
    if (!response.ok) return;
    
    const data = await response.json();
    if (data.error) return;
    
    dashboardCharts.createDiskUsageDonut('diskUsageChart', data);
  } catch (error) {
    console.error('Erreur lors du chargement des infos disque:', error);
  }
}

// Fonction pour charger et afficher le top des dossiers
async function loadTopFolders(scanId) {
  try {
    const response = await fetch('/api/top', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scan_id: scanId, what: 'dirs', limit: 10 })
    });
    
    if (!response.ok) return;
    
    const data = await response.json();
    if (data.rows) {
      dashboardCharts.createTopFoldersChart('topFoldersChart', data.rows);
    }
  } catch (error) {
    console.error('Erreur lors du chargement du top folders:', error);
  }
}

// Auto-initialisation quand un scan est chargé
window.addEventListener('scanLoaded', (e) => {
  if (e.detail && e.detail.scanId) {
    loadDiskInfo(e.detail.scanId);
    loadTopFolders(e.detail.scanId);
  }
});
