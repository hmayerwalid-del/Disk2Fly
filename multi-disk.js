/**
 * Disk2Fly - Multi-Disk Scanner
 * Scan simultané de plusieurs disques
 */

(function() {
    'use strict';

    let availableDisks = [];
    let activeScans = {};
    
    /**
     * Initialise le module multi-disques
     */
    async function init() {
        console.log('[Multi-Disk] Initializing...');
        
        // Créer interface si nécessaire
        createMultiDiskInterface();
        
        // Charger liste des disques
        await loadAvailableDisks();
        
        console.log('[Multi-Disk] Initialization complete');
    }
    
    /**
     * Charge la liste des disques disponibles
     */
    async function loadAvailableDisks() {
        try {
            const response = await fetch('/api/disks', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Disk2Fly-Token': window.token || ''
                },
                body: JSON.stringify({})
            });
            
            if (!response.ok) {
                console.warn('[Multi-Disk] API /api/disks not available yet');
                return;
            }
            
            const data = await response.json();
            availableDisks = data.disks || [];
            
            console.log(`[Multi-Disk] Found ${availableDisks.length} disks:`, availableDisks);
            
            // Afficher les disques
            renderDisksGrid();
        } catch (error) {
            console.warn('[Multi-Disk] Failed to load disks:', error.message);
        }
    }
    
    /**
     * Crée l'interface multi-disques
     */
    function createMultiDiskInterface() {
        // Chercher si l'interface existe déjà
        let container = document.getElementById('multiDiskContainer');
        if (container) return;
        
        // Créer section multi-disques
        container = document.createElement('div');
        container.id = 'multiDiskContainer';
        container.className = 'multi-disk-container';
        container.style.cssText = `
            margin: 20px 0;
            padding: 20px;
            background: #f9f9f9;
            border-radius: 8px;
        `;
        
        container.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
                <h3 style="margin: 0; color: #333;">
                    💾 Scanner plusieurs disques
                </h3>
                <button id="scanAllSelected" class="primary" disabled style="padding: 10px 20px;">
                    🚀 Scanner les disques sélectionnés
                </button>
            </div>
            <div id="disksGrid" class="disks-grid" style="
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
                gap: 15px;
                margin-bottom: 20px;
            "></div>
            <div id="scanProgress" class="scan-progress" style="display: none; margin-top: 20px;">
                <h4>Scans en cours:</h4>
                <div id="activeScans"></div>
            </div>
        `;
        
        // Insérer avant le premier card
        const firstCard = document.querySelector('.card');
        if (firstCard) {
            firstCard.parentNode.insertBefore(container, firstCard);
        }
        
        // Gestionnaires
        document.getElementById('scanAllSelected').addEventListener('click', scanSelectedDisks);
    }
    
    /**
     * Affiche la grille des disques
     */
    function renderDisksGrid() {
        const grid = document.getElementById('disksGrid');
        if (!grid) return;
        
        if (availableDisks.length === 0) {
            grid.innerHTML = `
                <div style="grid-column: 1 / -1; text-align: center; padding: 40px; color: #999;">
                    <p>Aucun disque détecté ou API non disponible</p>
                    <p style="font-size: 0.9em;">L'API /api/disks doit être implémentée côté serveur</p>
                </div>
            `;
            return;
        }
        
        grid.innerHTML = availableDisks.map(disk => createDiskCard(disk)).join('');
        
        // Ajouter listeners sur les checkboxes
        grid.querySelectorAll('.disk-checkbox').forEach(cb => {
            cb.addEventListener('change', updateScanButton);
        });
        
        // Ajouter listeners sur les boutons scan individuels
        grid.querySelectorAll('.disk-scan-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const diskPath = e.target.dataset.disk;
                scanSingleDisk(diskPath);
            });
        });
    }
    
    /**
     * Crée une carte disque
     */
    function createDiskCard(disk) {
        const percentUsed = disk.total > 0 ? (disk.used / disk.total * 100) : 0;
        const isScanning = activeScans[disk.letter];
        
        return `
            <div class="disk-card" data-disk="${disk.letter}" style="
                background: white;
                border: 2px solid ${isScanning ? '#4caf50' : '#ddd'};
                border-radius: 8px;
                padding: 15px;
                cursor: pointer;
                transition: all 0.3s;
            ">
                <div style="display: flex; align-items: center; margin-bottom: 12px;">
                    <input type="checkbox" class="disk-checkbox" id="disk_${disk.letter}" 
                           value="${disk.letter}" style="margin-right: 10px;">
                    <label for="disk_${disk.letter}" style="cursor: pointer; flex: 1;">
                        <div style="font-size: 1.2em; font-weight: bold; color: #333;">
                            💾 ${disk.letter}
                        </div>
                        <div style="font-size: 0.9em; color: #666;">
                            ${disk.label || 'Sans nom'} · ${disk.fstype || 'N/A'}
                        </div>
                    </label>
                </div>
                
                <div style="margin: 12px 0;">
                    <div style="display: flex; justify-content: space-between; font-size: 0.85em; margin-bottom: 4px;">
                        <span style="color: #666;">Utilisé: ${formatBytes(disk.used)}</span>
                        <span style="color: ${percentUsed > 90 ? '#d32f2f' : '#666'};">
                            ${percentUsed.toFixed(1)}%
                        </span>
                    </div>
                    <div class="progress-bar" style="height: 8px; background: #eee; border-radius: 4px; overflow: hidden;">
                        <div style="
                            height: 100%;
                            width: ${percentUsed}%;
                            background: ${percentUsed > 90 ? '#d32f2f' : percentUsed > 75 ? '#ff9800' : '#4caf50'};
                            transition: width 0.3s;
                        "></div>
                    </div>
                    <div style="font-size: 0.8em; color: #999; margin-top: 4px;">
                        Libre: ${formatBytes(disk.free)} / ${formatBytes(disk.total)}
                    </div>
                </div>
                
                <button class="disk-scan-btn secondary" data-disk="${disk.letter}" 
                        ${isScanning ? 'disabled' : ''} style="width: 100%; padding: 8px; font-size: 0.9em;">
                    ${isScanning ? '⏳ Scan en cours...' : '🔍 Scanner ce disque'}
                </button>
                
                ${isScanning ? `
                    <div style="margin-top: 10px; font-size: 0.85em; color: #4caf50;">
                        ⚡ Scan actif...
                    </div>
                ` : ''}
            </div>
        `;
    }
    
    /**
     * Met à jour le bouton "Scanner tous"
     */
    function updateScanButton() {
        const checkboxes = document.querySelectorAll('.disk-checkbox:checked');
        const btn = document.getElementById('scanAllSelected');
        if (btn) {
            btn.disabled = checkboxes.length === 0;
            btn.textContent = checkboxes.length > 0 ? 
                `🚀 Scanner ${checkboxes.length} disque(s)` : 
                '🚀 Scanner les disques sélectionnés';
        }
    }
    
    /**
     * Scanne les disques sélectionnés
     */
    async function scanSelectedDisks() {
        const checkboxes = document.querySelectorAll('.disk-checkbox:checked');
        const disks = Array.from(checkboxes).map(cb => cb.value);
        
        if (disks.length === 0) return;
        
        console.log(`[Multi-Disk] Starting scan for ${disks.length} disks:`, disks);
        
        // Lancer scans en parallèle
        const promises = disks.map(disk => scanSingleDisk(disk));
        
        try {
            await Promise.all(promises);
            console.log('[Multi-Disk] All scans completed');
        } catch (error) {
            console.error('[Multi-Disk] Some scans failed:', error);
        }
    }
    
    /**
     * Scanne un disque individuel
     */
    async function scanSingleDisk(diskPath) {
        console.log(`[Multi-Disk] Scanning ${diskPath}...`);
        
        try {
            // Marquer comme actif
            activeScans[diskPath] = {
                status: 'running',
                start: Date.now()
            };
            
            // Rafraîchir UI
            renderDisksGrid();
            
            // Lancer le scan via l'API normale
            const response = await fetch('/api/scan', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Disk2Fly-Token': window.token || ''
                },
                body: JSON.stringify({
                    root: diskPath,
                    mode: 'full'
                })
            });
            
            const result = await response.json();
            
            activeScans[diskPath] = {
                status: 'completed',
                jobId: result.jobId,
                end: Date.now()
            };
            
            console.log(`[Multi-Disk] Scan ${diskPath} started, job:`, result.jobId);
            
            // Monitorer le scan
            monitorScan(diskPath, result.jobId);
            
        } catch (error) {
            console.error(`[Multi-Disk] Failed to scan ${diskPath}:`, error);
            activeScans[diskPath] = {
                status: 'error',
                error: error.message
            };
            renderDisksGrid();
        }
    }
    
    /**
     * Monitore un scan actif
     */
    function monitorScan(diskPath, jobId) {
        const interval = setInterval(async () => {
            try {
                const response = await fetch('/api/status', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-Disk2Fly-Token': window.token || ''
                    },
                    body: JSON.stringify({ jobId })
                });
                
                const status = await response.json();
                
                if (status.status === 'done' || status.status === 'completed') {
                    clearInterval(interval);
                    delete activeScans[diskPath];
                    renderDisksGrid();
                    console.log(`[Multi-Disk] Scan ${diskPath} completed`);
                } else if (status.status === 'error') {
                    clearInterval(interval);
                    activeScans[diskPath] = { status: 'error', error: status.message };
                    renderDisksGrid();
                }
            } catch (error) {
                clearInterval(interval);
                console.error(`[Multi-Disk] Monitor error for ${diskPath}:`, error);
            }
        }, 2000);
    }
    
    /**
     * Formate les bytes
     */
    function formatBytes(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return (bytes / Math.pow(k, i)).toFixed(1) + ' ' + sizes[i];
    }
    
    // Initialisation au chargement
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        // Attendre un peu que les autres modules se chargent
        setTimeout(init, 1000);
    }
    
    // Export pour debug
    window.multiDisk = {
        reload: loadAvailableDisks,
        disks: () => availableDisks,
        scans: () => activeScans
    };
    
})();
