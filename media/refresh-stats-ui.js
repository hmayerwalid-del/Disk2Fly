/**
 * UI pour afficher les statistiques de refresh en temps réel
 * À intégrer dans index.html
 */

/**
 * Met à jour l'affichage des statistiques de refresh
 * @param {Object} meta - Métadonnées du scan depuis /api/job/{sid}
 */
function updateRefreshStats(meta) {
  // Si pas de stats de refresh, nettoyer l'affichage et sortir
  if (!meta || !meta.refresh_stats || meta.mode !== 'refresh') {
    const container = document.getElementById('refreshStatsContainer');
    if (container) container.remove();
    return;
  }

  const stats = meta.refresh_stats;
  const liveStats = document.querySelector('.live-stats');
  
  if (!liveStats) return;

  // Créer le conteneur s'il n'existe pas
  let container = document.getElementById('refreshStatsContainer');
  
  if (!container) {
    container = document.createElement('div');
    container.id = 'refreshStatsContainer';
    container.style.display = 'contents';
    liveStats.appendChild(container);
  }

  // Créer les badges avec les stats
  const badges = [];
  
  if (stats.updated > 0) {
    badges.push(`
      <span class="refresh-stat-badge refresh-updated" title="Fichiers dont la taille, dates ou permissions ont changé">
        <span class="badge-icon">↻</span> Modifiés <b>${stats.updated.toLocaleString()}</b>
      </span>
    `);
  }
  
  if (stats.added > 0) {
    badges.push(`
      <span class="refresh-stat-badge refresh-added" title="Nouveaux fichiers créés depuis le dernier scan">
        <span class="badge-icon">＋</span> Ajoutés <b>${stats.added.toLocaleString()}</b>
      </span>
    `);
  }
  
  if (stats.deleted > 0) {
    badges.push(`
      <span class="refresh-stat-badge refresh-deleted" title="Fichiers qui n'existent plus sur le disque">
        <span class="badge-icon">✖</span> Supprimés <b>${stats.deleted.toLocaleString()}</b>
      </span>
    `);
  }

  container.innerHTML = badges.join('');
}

/**
 * Affiche un résumé modal quand le refresh est terminé
 * @param {Object} stats - Les statistiques finales {updated, added, deleted}
 * @param {Number} totalFiles - Nombre total de fichiers après refresh
 */
function showRefreshSummary(stats, totalFiles) {
  if (!stats || (stats.updated === 0 && stats.added === 0 && stats.deleted === 0)) {
    // Aucun changement, juste un toast simple
    showToast('✓ Actualisation terminée — Aucun changement détecté');
    return;
  }

  const unchanged = totalFiles - (stats.updated + stats.added);
  
  const modal = document.createElement('div');
  modal.className = 'modal show';
  modal.setAttribute('role', 'dialog');
  modal.setAttribute('aria-labelledby', 'refreshSummaryTitle');
  
  modal.innerHTML = `
    <div class="dialog refresh-summary-dialog">
      <h3 id="refreshSummaryTitle">✓ Actualisation terminée</h3>
      <p style="color:var(--muted);margin:4px 0 16px">Voici ce qui a changé depuis le dernier scan</p>
      
      <div class="refresh-summary-stats">
        ${stats.updated > 0 ? `
          <div class="summary-row summary-updated">
            <span class="summary-icon">↻</span>
            <span class="summary-label">Fichiers modifiés</span>
            <b class="summary-count">${stats.updated.toLocaleString()}</b>
          </div>
        ` : ''}
        
        ${stats.added > 0 ? `
          <div class="summary-row summary-added">
            <span class="summary-icon">＋</span>
            <span class="summary-label">Fichiers ajoutés</span>
            <b class="summary-count">${stats.added.toLocaleString()}</b>
          </div>
        ` : ''}
        
        ${stats.deleted > 0 ? `
          <div class="summary-row summary-deleted">
            <span class="summary-icon">✖</span>
            <span class="summary-label">Fichiers supprimés</span>
            <b class="summary-count">${stats.deleted.toLocaleString()}</b>
          </div>
        ` : ''}
        
        <div class="summary-row summary-unchanged">
          <span class="summary-icon">→</span>
          <span class="summary-label">Fichiers inchangés</span>
          <b class="summary-count">${unchanged.toLocaleString()}</b>
        </div>
      </div>
      
      <div class="dialog-actions">
        <button class="secondary" onclick="this.closest('.modal').remove()">OK</button>
        <button class="primary" onclick="this.closest('.modal').remove();if(typeof switchTab === 'function') switchTab('changes')">
          Voir les changements →
        </button>
      </div>
    </div>
  `;
  
  document.body.appendChild(modal);
  
  // Fermer avec Escape
  const closeHandler = (e) => {
    if (e.key === 'Escape') {
      modal.remove();
      document.removeEventListener('keydown', closeHandler);
    }
  };
  document.addEventListener('keydown', closeHandler);
  
  // Fermer en cliquant sur le fond
  modal.addEventListener('click', (e) => {
    if (e.target === modal) {
      modal.remove();
      document.removeEventListener('keydown', closeHandler);
    }
  });
}

/**
 * Affiche un toast simple (si la fonction n'existe pas déjà)
 */
function showToast(message) {
  if (typeof window.showToast === 'function') {
    window.showToast(message);
    return;
  }
  
  // Fallback si showToast n'existe pas
  const toast = document.createElement('div');
  toast.className = 'toast show';
  toast.textContent = message;
  document.body.appendChild(toast);
  
  setTimeout(() => {
    toast.classList.remove('show');
    setTimeout(() => toast.remove(), 200);
  }, 3000);
}

// Styles CSS à ajouter
const refreshStatsStyles = `
<style id="refresh-stats-styles">
/* Badges de statistiques de refresh */
.refresh-stat-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px 10px;
  border-radius: 99px;
  font-size: 10px;
  font-weight: 600;
  border: 1px solid;
  white-space: nowrap;
}

.refresh-stat-badge .badge-icon {
  font-size: 12px;
  font-weight: 700;
}

.refresh-stat-badge b {
  margin-left: 2px;
  font-weight: 800;
}

.refresh-updated {
  background: #e0f8f0;
  border-color: #7dcb9f;
  color: #1a7a4e;
}

.refresh-added {
  background: #fff3e0;
  border-color: #ffb366;
  color: #d97706;
}

.refresh-deleted {
  background: #ffe4e6;
  border-color: #fca5a5;
  color: #dc2626;
}

/* Modal de résumé */
.refresh-summary-dialog {
  max-width: 440px;
}

.refresh-summary-stats {
  display: grid;
  gap: 10px;
  margin: 16px 0 20px;
}

.summary-row {
  display: grid;
  grid-template-columns: 32px 1fr auto;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 13px;
  border: 1px solid;
}

.summary-icon {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 700;
}

.summary-label {
  font-weight: 600;
  color: var(--ink);
}

.summary-count {
  font-size: 16px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.summary-updated {
  background: #f0fdf4;
  border-color: #86efac;
}

.summary-updated .summary-icon {
  background: #dcfce7;
  color: #16a34a;
}

.summary-updated .summary-count {
  color: #16a34a;
}

.summary-added {
  background: #fffbeb;
  border-color: #fcd34d;
}

.summary-added .summary-icon {
  background: #fef3c7;
  color: #d97706;
}

.summary-added .summary-count {
  color: #d97706;
}

.summary-deleted {
  background: #fef2f2;
  border-color: #fca5a5;
}

.summary-deleted .summary-icon {
  background: #fee2e2;
  color: #dc2626;
}

.summary-deleted .summary-count {
  color: #dc2626;
}

.summary-unchanged {
  background: #f8fafc;
  border-color: #e2e8f0;
}

.summary-unchanged .summary-icon {
  background: #f1f5f9;
  color: #64748b;
}

.summary-unchanged .summary-label {
  color: #64748b;
}

.summary-unchanged .summary-count {
  color: #475569;
}

/* Animation d'apparition */
@keyframes badge-pop-in {
  from {
    opacity: 0;
    transform: scale(0.9);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

.refresh-stat-badge {
  animation: badge-pop-in 0.3s ease-out;
}

/* Responsive */
@media (max-width: 580px) {
  .refresh-stat-badge {
    font-size: 9px;
    padding: 4px 8px;
  }
  
  .refresh-stat-badge .badge-icon {
    font-size: 10px;
  }
  
  .summary-row {
    grid-template-columns: 28px 1fr auto;
    gap: 8px;
    padding: 8px 10px;
    font-size: 12px;
  }
  
  .summary-icon {
    width: 24px;
    height: 24px;
    font-size: 13px;
  }
  
  .summary-count {
    font-size: 14px;
  }
}
</style>
`;

// Injecter les styles si ce script est chargé
if (typeof document !== 'undefined' && !document.getElementById('refresh-stats-styles')) {
  document.head.insertAdjacentHTML('beforeend', refreshStatsStyles);
}

// Export pour utilisation modulaire si besoin
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { updateRefreshStats, showRefreshSummary };
}
