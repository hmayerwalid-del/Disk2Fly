/**
 * heatmap.js
 * Visualisation des fichiers par ancienneté (Disk Heatmap)
 * Affiche une treemap avec un dégradé de couleurs temporel
 */

// Catégories temporelles (en millisecondes)
const TIME_CATEGORIES = {
  RECENT: { label: '< 1 mois', days: 30, color: '#17795b' },      // Vert
  MODERATE: { label: '< 6 mois', days: 180, color: '#d9a13d' },   // Jaune
  OLD: { label: '< 1 an', days: 365, color: '#d78d4a' },          // Orange
  VERY_OLD: { label: '< 2 ans', days: 730, color: '#ba4747' },    // Rouge
  ANCIENT: { label: '> 2 ans', days: Infinity, color: '#8b2e47' } // Rouge foncé
};

// État du heatmap
let heatmapData = null;
let heatmapFilter = {
  minAge: 0,        // Âge minimum en jours
  minSize: 0,       // Taille minimale en octets
  showFolders: true,
  showFiles: true
};

/**
 * Calcule l'âge d'un fichier en jours depuis la dernière modification
 */
function getFileAge(mtime) {
  if (!mtime) return 0;
  const now = Date.now();
  const fileTime = new Date(mtime).getTime();
  return Math.floor((now - fileTime) / (1000 * 60 * 60 * 24));
}

/**
 * Détermine la catégorie temporelle d'un fichier
 */
function getTimeCategory(age) {
  for (const [key, cat] of Object.entries(TIME_CATEGORIES)) {
    if (age < cat.days) {
      return { key, ...cat };
    }
  }
  return { key: 'ANCIENT', ...TIME_CATEGORIES.ANCIENT };
}

/**
 * Calcule les statistiques du heatmap
 */
function calculateHeatmapStats(node, stats = null) {
  if (!stats) {
    stats = {
      total: { count: 0, size: 0 },
      categories: {}
    };
    
    // Initialiser les catégories
    for (const key of Object.keys(TIME_CATEGORIES)) {
      stats.categories[key] = { count: 0, size: 0, files: [] };
    }
  }

  if (!node) return stats;

  // Traiter les fichiers
  if (node.type === 'file' && node.size > 0) {
    const age = getFileAge(node.mtime);
    const category = getTimeCategory(age);
    
    stats.total.count++;
    stats.total.size += node.size;
    
    stats.categories[category.key].count++;
    stats.categories[category.key].size += node.size;
    stats.categories[category.key].files.push({
      path: node.path,
      name: node.name,
      size: node.size,
      age: age,
      mtime: node.mtime
    });
  }

  // Parcourir les enfants
  if (node.children) {
    for (const child of node.children) {
      calculateHeatmapStats(child, stats);
    }
  }

  return stats;
}

/**
 * Prépare les données pour la treemap heatmap
 */
function prepareHeatmapData(node, minAge = 0, minSize = 0) {
  if (!node) return null;

  const data = {
    name: node.name || 'Racine',
    path: node.path,
    children: []
  };

  if (node.type === 'file') {
    const age = getFileAge(node.mtime);
    if (age >= minAge && node.size >= minSize) {
      const category = getTimeCategory(age);
      return {
        name: node.name,
        path: node.path,
        size: node.size,
        age: age,
        mtime: node.mtime,
        color: category.color,
        category: category.label
      };
    }
    return null;
  }

  // Traiter les dossiers
  if (node.children) {
    for (const child of node.children) {
      const childData = prepareHeatmapData(child, minAge, minSize);
      if (childData) {
        data.children.push(childData);
      }
    }
  }

  // Ne retourner que les dossiers avec des enfants
  if (data.children.length === 0) return null;

  // Calculer la taille totale du dossier
  data.size = data.children.reduce((sum, child) => {
    return sum + (child.size || 0);
  }, 0);

  // Déterminer la couleur moyenne du dossier
  const avgAge = data.children.reduce((sum, child) => sum + (child.age || 0), 0) / data.children.length;
  const category = getTimeCategory(avgAge);
  data.color = category.color;
  data.category = category.label;
  data.age = Math.floor(avgAge);

  return data;
}

/**
 * Affiche la treemap heatmap
 */
function renderHeatmap(data) {
  const container = document.getElementById('heatmapContainer');
  if (!container || !data) return;

  container.innerHTML = '';
  
  const width = container.clientWidth;
  const height = Math.max(500, window.innerHeight - 400);

  // Créer le conteneur treemap
  const tmBox = document.createElement('div');
  tmBox.className = 'tm-box';
  tmBox.style.width = width + 'px';
  tmBox.style.height = height + 'px';
  tmBox.tabIndex = 0;
  container.appendChild(tmBox);

  // Calculer la hiérarchie
  const root = { name: 'root', children: [data] };
  const hierarchy = buildHierarchy(root, width, height);

  // Rendre les cellules
  renderCells(tmBox, hierarchy.children[0]);
}

/**
 * Construit la hiérarchie treemap
 */
function buildHierarchy(node, width, height, x = 0, y = 0) {
  const result = {
    ...node,
    x,
    y,
    width,
    height
  };

  if (!node.children || node.children.length === 0) {
    return result;
  }

  // Calculer les surfaces proportionnelles
  const totalSize = node.children.reduce((sum, child) => sum + (child.size || 0), 0);
  if (totalSize === 0) return result;

  // Algorithme de découpage simplifié (squarified treemap)
  const children = [...node.children].sort((a, b) => (b.size || 0) - (a.size || 0));
  result.children = [];

  let currentX = x;
  let currentY = y;
  let remainingWidth = width;
  let remainingHeight = height;

  for (const child of children) {
    const ratio = (child.size || 0) / totalSize;
    const area = width * height * ratio;

    let childWidth, childHeight;
    
    if (remainingWidth > remainingHeight) {
      childWidth = area / remainingHeight;
      childHeight = remainingHeight;
      
      result.children.push(
        buildHierarchy(child, childWidth, childHeight, currentX, currentY)
      );
      
      currentX += childWidth;
      remainingWidth -= childWidth;
    } else {
      childWidth = remainingWidth;
      childHeight = area / remainingWidth;
      
      result.children.push(
        buildHierarchy(child, childWidth, childHeight, currentX, currentY)
      );
      
      currentY += childHeight;
      remainingHeight -= childHeight;
    }
  }

  return result;
}

/**
 * Rend les cellules de la treemap
 */
function renderCells(container, node) {
  if (!node || node.width < 2 || node.height < 2) return;

  const cell = document.createElement('div');
  cell.className = 'tm-cell' + (node.children && node.children.length > 0 ? ' dir' : '');
  cell.style.left = node.x + 'px';
  cell.style.top = node.y + 'px';
  cell.style.width = node.width + 'px';
  cell.style.height = node.height + 'px';
  cell.style.backgroundColor = node.color || '#ccc';
  cell.dataset.path = node.path;

  // Ajouter le contenu si la cellule est assez grande
  if (node.width > 40 && node.height > 25) {
    const name = document.createElement('b');
    name.textContent = node.name;
    cell.appendChild(name);

    if (node.width > 60 && node.height > 40) {
      const info = document.createElement('small');
      info.textContent = sizeFmt(node.size) + ' • ' + (node.category || '');
      cell.appendChild(info);
    }
  }

  // Tooltip au survol
  cell.addEventListener('mouseenter', (e) => {
    showHeatmapTooltip(e, node);
  });

  cell.addEventListener('mouseleave', () => {
    hideHeatmapTooltip();
  });

  // Clic pour naviguer
  if (node.children && node.children.length > 0) {
    cell.addEventListener('click', () => {
      // Zoomer sur ce dossier
      toast('Navigation dans les sous-dossiers non implémentée dans cette version');
    });
  }

  container.appendChild(cell);

  // Rendre les enfants
  if (node.children) {
    for (const child of node.children) {
      renderCells(container, child);
    }
  }
}

/**
 * Affiche le tooltip du heatmap
 */
function showHeatmapTooltip(event, node) {
  let tip = document.getElementById('heatmapTip');
  if (!tip) {
    tip = document.createElement('div');
    tip.id = 'heatmapTip';
    tip.className = 'tm-tip';
    document.body.appendChild(tip);
  }

  const ageText = node.age !== undefined ? `${node.age} jour${node.age > 1 ? 's' : ''}` : '—';
  const mtimeText = node.mtime ? new Date(node.mtime).toLocaleDateString('fr-FR') : '—';
  
  tip.innerHTML = `
    <strong>${escapeHtml(node.name)}</strong><br>
    <span>Taille: ${sizeFmt(node.size)}</span><br>
    <span>Âge: ${ageText}</span><br>
    <span>Modifié: ${mtimeText}</span><br>
    <span>Catégorie: ${node.category || '—'}</span>
  `;

  tip.hidden = false;
  
  // Positionner le tooltip
  const x = event.clientX + 15;
  const y = event.clientY + 15;
  tip.style.left = x + 'px';
  tip.style.top = y + 'px';
}

/**
 * Cache le tooltip du heatmap
 */
function hideHeatmapTooltip() {
  const tip = document.getElementById('heatmapTip');
  if (tip) {
    tip.hidden = true;
  }
}

/**
 * Affiche les statistiques du heatmap
 */
function displayHeatmapStats(stats) {
  const container = document.getElementById('heatmapStats');
  if (!container || !stats) return;

  let html = '<div class="stats-grid">';

  // Carte totale
  html += `
    <div class="card chart-card">
      <h3>📊 Vue d'ensemble</h3>
      <div class="bars">
        <div class="bar-row">
          <div class="bar-name">Fichiers analysés</div>
          <div class="bar-value">${n(stats.total.count)}</div>
        </div>
        <div class="bar-row">
          <div class="bar-name">Espace total</div>
          <div class="bar-value">${sizeFmt(stats.total.size)}</div>
        </div>
      </div>
    </div>
  `;

  // Cartes par catégorie
  for (const [key, cat] of Object.entries(TIME_CATEGORIES)) {
    const data = stats.categories[key];
    const pct = stats.total.size > 0 ? (data.size / stats.total.size * 100).toFixed(1) : 0;
    
    html += `
      <div class="card chart-card">
        <h3>${cat.label}</h3>
        <div class="bars">
          <div class="bar-row">
            <div class="bar-name">Fichiers</div>
            <div class="bar-value">${n(data.count)}</div>
          </div>
          <div class="bar-row">
            <div class="bar-name">Espace</div>
            <div class="bar-value">${sizeFmt(data.size)}</div>
          </div>
          <div class="bar-row">
            <div class="bar-name">Part du total</div>
            <div class="bar-track">
              <div class="bar-fill" style="width:${pct}%;background:${cat.color}"></div>
            </div>
            <div class="bar-value">${pct}%</div>
          </div>
        </div>
      </div>
    `;
  }

  html += '</div>';

  // Calcul de l'espace récupérable (fichiers > 2 ans)
  const recoverable = stats.categories.VERY_OLD.size + stats.categories.ANCIENT.size;
  const recoverablePct = stats.total.size > 0 ? (recoverable / stats.total.size * 100).toFixed(1) : 0;

  html += `
    <div class="card chart-card" style="margin-top:12px;background:linear-gradient(135deg,#fff3ed,#f7f3ff)">
      <h3>💾 Espace potentiellement récupérable</h3>
      <div style="padding:8px 0">
        <div style="font-size:28px;font-weight:800;color:#a4373a;margin-bottom:4px">
          ${sizeFmt(recoverable)}
        </div>
        <div style="color:#60647a;font-size:13px">
          Fichiers non modifiés depuis plus de 2 ans (${recoverablePct}% du total)
        </div>
      </div>
    </div>
  `;

  container.innerHTML = html;
}

/**
 * Affiche la légende des couleurs
 */
function displayHeatmapLegend() {
  const container = document.getElementById('heatmapLegend');
  if (!container) return;

  let html = '<div style="display:flex;gap:16px;flex-wrap:wrap;align-items:center;padding:8px 0">';
  html += '<span style="font-weight:700;color:#693b68">Légende:</span>';

  for (const cat of Object.values(TIME_CATEGORIES)) {
    html += `
      <div style="display:flex;align-items:center;gap:6px">
        <div style="width:16px;height:16px;border-radius:3px;background:${cat.color}"></div>
        <span style="font-size:11px;color:#46534c">${cat.label}</span>
      </div>
    `;
  }

  html += '</div>';
  container.innerHTML = html;
}

/**
 * Met à jour les filtres du heatmap
 */
function updateHeatmapFilter() {
  const minAgeInput = document.getElementById('heatmapMinAge');
  const minSizeInput = document.getElementById('heatmapMinSize');

  if (minAgeInput) {
    heatmapFilter.minAge = parseInt(minAgeInput.value) || 0;
  }

  if (minSizeInput) {
    const val = parseFloat(minSizeInput.value) || 0;
    const unit = document.getElementById('heatmapSizeUnit')?.value || 'Mo';
    heatmapFilter.minSize = val * (unit === 'Go' ? 1073741824 : unit === 'Mo' ? 1048576 : 1024);
  }

  refreshHeatmap();
}

/**
 * Rafraîchit l'affichage du heatmap
 */
function refreshHeatmap() {
  if (!ROOT) {
    document.getElementById('heatmapContainer').innerHTML = 
      '<div class="empty"><strong>Aucune analyse disponible</strong>Lancez un scan pour voir le heatmap</div>';
    return;
  }

  // Calculer les stats
  const stats = calculateHeatmapStats(ROOT);
  displayHeatmapStats(stats);
  displayHeatmapLegend();

  // Préparer et afficher la treemap
  const data = prepareHeatmapData(ROOT, heatmapFilter.minAge, heatmapFilter.minSize);
  if (data) {
    renderHeatmap(data);
  } else {
    document.getElementById('heatmapContainer').innerHTML = 
      '<div class="empty"><strong>Aucun fichier correspondant</strong>Ajustez les filtres</div>';
  }
}

/**
 * Initialise le heatmap
 */
function initHeatmap() {
  // Gestionnaires d'événements pour les filtres
  const minAgeInput = document.getElementById('heatmapMinAge');
  const minSizeInput = document.getElementById('heatmapMinSize');
  const sizeUnit = document.getElementById('heatmapSizeUnit');
  const resetBtn = document.getElementById('heatmapReset');

  if (minAgeInput) {
    minAgeInput.addEventListener('input', updateHeatmapFilter);
  }

  if (minSizeInput) {
    minSizeInput.addEventListener('input', updateHeatmapFilter);
  }

  if (sizeUnit) {
    sizeUnit.addEventListener('change', updateHeatmapFilter);
  }

  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      if (minAgeInput) minAgeInput.value = '0';
      if (minSizeInput) minSizeInput.value = '0';
      if (sizeUnit) sizeUnit.value = 'Mo';
      updateHeatmapFilter();
    });
  }

  // Redimensionnement
  let resizeTimeout;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimeout);
    resizeTimeout = setTimeout(() => {
      if (document.getElementById('heatmapView')?.hidden === false) {
        refreshHeatmap();
      }
    }, 300);
  });
}

/**
 * Échappe le HTML
 */
function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// Initialiser quand le DOM est prêt
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initHeatmap);
} else {
  initHeatmap();
}
