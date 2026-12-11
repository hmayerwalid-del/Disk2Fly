/**
 * Disk2Fly - History Tracker
 * Gestion de l'historique intelligent avec graphiques et alertes
 */

(function() {
    'use strict';

    // Configuration
    const AUTO_SNAPSHOT_INTERVAL = 24 * 60 * 60 * 1000; // 24 heures
    const GROWTH_THRESHOLD = 10; // 10% de croissance par semaine
    const LOW_SPACE_THRESHOLD = 10; // 10% d'espace libre minimum

    // État
    let currentRoot = null;
    let historyData = [];
    let chartCanvas = null;

    /**
     * Initialise le module d'historique
     */
    function init() {
        // Vérifier si un scan est chargé
        if (window.state && window.state.scan && window.state.scan.root) {
            currentRoot = window.state.scan.root;
            checkAutoSnapshot();
        }

        // Écouter les changements d'état
        document.addEventListener('scan-loaded', (e) => {
            if (e.detail && e.detail.root) {
                currentRoot = e.detail.root;
                checkAutoSnapshot();
            }
        });

        // Écouter les scans terminés pour snapshot automatique
        document.addEventListener('scan-complete', () => {
            if (currentRoot) {
                saveSnapshot();
            }
        });
    }

    /**
     * Vérifie si un snapshot automatique est nécessaire
     */
    async function checkAutoSnapshot() {
        if (!currentRoot) return;

        try {
            const response = await fetch('/api/history', {
                method: 'POST',
                body: JSON.stringify({ root: currentRoot, limit: 1 })
            });
            const data = await response.json();

            if (data.history && data.history.length > 0) {
                const lastSnapshot = data.history[0];
                const now = Date.now() / 1000;
                const timeSinceLastSnapshot = now - lastSnapshot.timestamp;

                // Si le dernier snapshot date de plus de 24h
                if (timeSinceLastSnapshot > AUTO_SNAPSHOT_INTERVAL / 1000) {
                    console.log('[History] Auto-snapshot needed');
                }
            }
        } catch (err) {
            console.warn('[History] Failed to check auto-snapshot:', err);
        }
    }

    /**
     * Enregistre un snapshot de l'état actuel
     */
    async function saveSnapshot() {
        if (!currentRoot || !window.state || !window.state.scan) return;

        try {
            const response = await fetch('/api/history/snapshot', {
                method: 'POST',
                body: JSON.stringify({
                    root: currentRoot,
                    scan_id: window.state.scan.id
                })
            });
            const data = await response.json();

            if (data.ok) {
                console.log('[History] Snapshot saved:', data.timestamp);
                showToast('Snapshot enregistré', 'success');
            }
        } catch (err) {
            console.error('[History] Failed to save snapshot:', err);
            showToast('Erreur lors de l\'enregistrement du snapshot', 'error');
        }
    }

    /**
     * Charge l'historique pour le dossier actuel
     */
    async function loadHistory() {
        if (!currentRoot) {
            showToast('Aucune analyse chargée', 'warning');
            return;
        }

        try {
            const response = await fetch('/api/history', {
                method: 'POST',
                body: JSON.stringify({ root: currentRoot, limit: 50 })
            });
            const data = await response.json();

            if (data.history) {
                historyData = data.history;
                renderHistory();
                checkAlerts();
            }
        } catch (err) {
            console.error('[History] Failed to load history:', err);
            showToast('Erreur lors du chargement de l\'historique', 'error');
        }
    }

    /**
     * Affiche l'historique dans l'interface
     */
    function renderHistory() {
        const container = document.getElementById('history-container');
        if (!container) return;

        // Créer le graphique d'évolution
        renderChart();

        // Afficher les snapshots
        const snapshotsHtml = historyData.map((snapshot, idx) => `
            <div class="history-item" data-index="${idx}">
                <div class="history-date">${snapshot.date || 'Date inconnue'}</div>
                <div class="history-stats">
                    <span>Taille: ${formatBytes(snapshot.total_size)}</span>
                    <span>Fichiers: ${snapshot.file_count.toLocaleString()}</span>
                    <span>Libre: ${formatBytes(snapshot.free_space)}</span>
                </div>
                <button class="secondary" onclick="HistoryTracker.compareWithPrevious(${idx})">
                    Comparer
                </button>
            </div>
        `).join('');

        const listContainer = container.querySelector('.history-list');
        if (listContainer) {
            listContainer.innerHTML = snapshotsHtml || '<div class="empty">Aucun historique disponible</div>';
        }
    }

    /**
     * Affiche le graphique d'évolution temporelle
     */
    function renderChart() {
        const chartContainer = document.getElementById('history-chart');
        if (!chartContainer || historyData.length < 2) return;

        // Préparer les données pour le graphique
        const labels = [];
        const sizeData = [];
        const freeData = [];

        // Trier par ordre chronologique
        const sortedData = [...historyData].reverse();

        sortedData.forEach(snapshot => {
            const date = new Date(snapshot.timestamp * 1000);
            labels.push(date.toLocaleDateString('fr-FR', { month: 'short', day: 'numeric' }));
            sizeData.push(snapshot.total_size / (1024 * 1024 * 1024)); // En GB
            freeData.push(snapshot.free_space / (1024 * 1024 * 1024));
        });

        // Créer le graphique avec Canvas
        if (!chartCanvas) {
            chartCanvas = document.createElement('canvas');
            chartCanvas.width = 800;
            chartCanvas.height = 300;
            chartContainer.appendChild(chartCanvas);
        }

        const ctx = chartCanvas.getContext('2d');
        drawLineChart(ctx, labels, [
            { label: 'Espace utilisé (GB)', data: sizeData, color: '#a4373a' },
            { label: 'Espace libre (GB)', data: freeData, color: '#1c7457' }
        ]);
    }

    /**
     * Dessine un graphique en lignes simple
     */
    function drawLineChart(ctx, labels, datasets) {
        const width = ctx.canvas.width;
        const height = ctx.canvas.height;
        const padding = 50;
        const chartWidth = width - 2 * padding;
        const chartHeight = height - 2 * padding;

        // Effacer le canvas
        ctx.clearRect(0, 0, width, height);

        // Trouver les valeurs min/max
        const allValues = datasets.flatMap(d => d.data);
        const maxValue = Math.max(...allValues);
        const minValue = Math.min(...allValues);
        const range = maxValue - minValue || 1;

        // Dessiner les axes
        ctx.strokeStyle = '#d8d1e9';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(padding, padding);
        ctx.lineTo(padding, height - padding);
        ctx.lineTo(width - padding, height - padding);
        ctx.stroke();

        // Dessiner les lignes de grille horizontales
        ctx.strokeStyle = '#eee8fb';
        for (let i = 0; i <= 5; i++) {
            const y = padding + (chartHeight * i / 5);
            ctx.beginPath();
            ctx.moveTo(padding, y);
            ctx.lineTo(width - padding, y);
            ctx.stroke();
        }

        // Dessiner les datasets
        datasets.forEach(dataset => {
            ctx.strokeStyle = dataset.color;
            ctx.fillStyle = dataset.color;
            ctx.lineWidth = 2;

            // Ligne
            ctx.beginPath();
            dataset.data.forEach((value, idx) => {
                const x = padding + (chartWidth * idx / (dataset.data.length - 1));
                const y = height - padding - ((value - minValue) / range * chartHeight);
                if (idx === 0) {
                    ctx.moveTo(x, y);
                } else {
                    ctx.lineTo(x, y);
                }
            });
            ctx.stroke();

            // Points
            dataset.data.forEach((value, idx) => {
                const x = padding + (chartWidth * idx / (dataset.data.length - 1));
                const y = height - padding - ((value - minValue) / range * chartHeight);
                ctx.beginPath();
                ctx.arc(x, y, 4, 0, Math.PI * 2);
                ctx.fill();
            });
        });

        // Labels sur l'axe X
        ctx.fillStyle = '#49465d';
        ctx.font = '11px "Trebuchet MS", sans-serif';
        ctx.textAlign = 'center';
        labels.forEach((label, idx) => {
            const x = padding + (chartWidth * idx / (labels.length - 1));
            ctx.fillText(label, x, height - padding + 20);
        });

        // Légende
        ctx.textAlign = 'left';
        let legendY = 20;
        datasets.forEach(dataset => {
            ctx.fillStyle = dataset.color;
            ctx.fillRect(width - 150, legendY, 12, 12);
            ctx.fillStyle = '#49465d';
            ctx.fillText(dataset.label, width - 130, legendY + 10);
            legendY += 20;
        });
    }

    /**
     * Compare un snapshot avec le précédent
     */
    async function compareWithPrevious(index) {
        if (index >= historyData.length - 1) {
            showToast('Aucun snapshot précédent disponible', 'warning');
            return;
        }

        const current = historyData[index];
        const previous = historyData[index + 1];

        try {
            const response = await fetch('/api/history/compare', {
                method: 'POST',
                body: JSON.stringify({
                    root: currentRoot,
                    date1: previous.timestamp,
                    date2: current.timestamp
                })
            });
            const data = await response.json();

            if (data) {
                displayComparison(data);
            }
        } catch (err) {
            console.error('[History] Failed to compare:', err);
            showToast('Erreur lors de la comparaison', 'error');
        }
    }

    /**
     * Affiche les résultats de comparaison
     */
    function displayComparison(data) {
        const modal = document.getElementById('comparison-modal');
        if (!modal) {
            createComparisonModal();
            return displayComparison(data);
        }

        // Remplir les données
        const content = modal.querySelector('.comparison-content');
        const growingFolders = data.growing_folders || [];

        let html = `
            <div class="comparison-summary">
                <h3>Comparaison: ${data.date1} → ${data.date2}</h3>
                <div class="comparison-stats">
                    <div class="stat">
                        <span class="label">Évolution taille:</span>
                        <span class="value ${data.size_diff > 0 ? 'up' : 'down'}">
                            ${data.size_diff > 0 ? '+' : ''}${formatBytes(data.size_diff)}
                        </span>
                    </div>
                    <div class="stat">
                        <span class="label">Évolution espace libre:</span>
                        <span class="value ${data.free_diff < 0 ? 'up' : 'down'}">
                            ${data.free_diff > 0 ? '+' : ''}${formatBytes(data.free_diff)}
                        </span>
                    </div>
                    <div class="stat">
                        <span class="label">Fichiers:</span>
                        <span class="value">${data.files_diff > 0 ? '+' : ''}${data.files_diff}</span>
                    </div>
                </div>
            </div>

            ${data.low_space_alert ? `
                <div class="alert alert-danger">
                    ⚠️ Alerte: Espace libre insuffisant (${data.free_space_pct}%)
                </div>
            ` : ''}

            ${growingFolders.length > 0 ? `
                <div class="growing-folders">
                    <h4>Dossiers à croissance rapide</h4>
                    <table>
                        <thead>
                            <tr>
                                <th>Dossier</th>
                                <th>Croissance</th>
                                <th>Croissance hebdo</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${growingFolders.map(folder => `
                                <tr>
                                    <td class="path">${folder.path}</td>
                                    <td class="size">${formatBytes(folder.growth)} (${folder.growth_pct}%)</td>
                                    <td class="growth ${folder.weekly_growth_pct > GROWTH_THRESHOLD ? 'warning' : ''}">
                                        ${folder.weekly_growth_pct}% / semaine
                                    </td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            ` : ''}
        `;

        content.innerHTML = html;
        modal.classList.add('show');
    }

    /**
     * Crée le modal de comparaison
     */
    function createComparisonModal() {
        const modal = document.createElement('div');
        modal.id = 'comparison-modal';
        modal.className = 'modal';
        modal.innerHTML = `
            <div class="dialog" style="max-width: 800px;">
                <button class="close-btn" onclick="this.closest('.modal').classList.remove('show')">×</button>
                <div class="comparison-content"></div>
                <div class="dialog-actions">
                    <button class="secondary" onclick="this.closest('.modal').classList.remove('show')">Fermer</button>
                </div>
            </div>
        `;
        document.body.appendChild(modal);

        // Fermer au clic sur le fond
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.classList.remove('show');
            }
        });
    }

    /**
     * Vérifie et affiche les alertes
     */
    function checkAlerts() {
        if (historyData.length < 2) return;

        const latest = historyData[0];
        const previous = historyData[1];

        // Alerte espace libre faible
        if (latest.free_space > 0) {
            const totalSpace = latest.total_size + latest.free_space;
            const freePct = (latest.free_space / totalSpace) * 100;

            if (freePct < LOW_SPACE_THRESHOLD) {
                showAlert('warning', `Espace libre faible: ${freePct.toFixed(1)}%`);
            }
        }

        // Détection de croissance rapide
        const timeDiff = latest.timestamp - previous.timestamp;
        const sizeDiff = latest.total_size - previous.total_size;

        if (timeDiff > 0 && sizeDiff > 0) {
            const growthRate = (sizeDiff / previous.total_size) * 100;
            const daysElapsed = timeDiff / (24 * 3600);
            const weeklyGrowth = (growthRate / daysElapsed) * 7;

            if (weeklyGrowth > GROWTH_THRESHOLD) {
                showAlert('info', `Croissance rapide détectée: ${weeklyGrowth.toFixed(1)}% par semaine`);
            }
        }
    }

    /**
     * Affiche une alerte
     */
    function showAlert(type, message) {
        const alertContainer = document.getElementById('history-alerts');
        if (!alertContainer) return;

        const alert = document.createElement('div');
        alert.className = `alert alert-${type}`;
        alert.textContent = message;
        alertContainer.appendChild(alert);

        // Supprimer après 10 secondes
        setTimeout(() => alert.remove(), 10000);
    }

    /**
     * Affiche un toast
     */
    function showToast(message, type = 'info') {
        if (window.showToast) {
            window.showToast(message);
        } else {
            console.log(`[History] ${type}: ${message}`);
        }
    }

    /**
     * Formate les octets en format lisible
     */
    function formatBytes(bytes) {
        if (bytes === 0) return '0 o';
        const k = 1024;
        const sizes = ['o', 'Ko', 'Mo', 'Go', 'To'];
        const i = Math.floor(Math.log(Math.abs(bytes)) / Math.log(k));
        return (bytes / Math.pow(k, i)).toFixed(1) + ' ' + sizes[i];
    }

    // Export public API
    window.HistoryTracker = {
        init,
        saveSnapshot,
        loadHistory,
        compareWithPrevious
    };

    // Auto-init
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
