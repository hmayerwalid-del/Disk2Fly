/**
 * Disk2Fly - UI Enhancements
 * Améliorations d'interface pour les fonctionnalités backend existantes
 */

(function() {
    'use strict';

    // ═══════════════════════════════════════════════════════════════════
    // 1. AFFICHAGE TAILLE RÉELLE DISQUE
    // ═══════════════════════════════════════════════════════════════════
    
    /**
     * Ajoute la colonne "Sur disque" dans le tableau principal
     */
    function enhanceRealDiskSize() {
        // Cette fonction sera appelée lors de la génération des lignes
        // On enrichit les données affichées pour montrer real_size
        
        const originalRenderRow = window.renderRow;
        if (!originalRenderRow) return;
        
        window.renderRow = function(entry, ...args) {
            const row = originalRenderRow.call(this, entry, ...args);
            
            // Ajouter info taille réelle si disponible
            if (entry.real_size && entry.real_size !== entry.size) {
                const sizeCell = row.querySelector('.size-cell');
                if (sizeCell) {
                    const diff = Math.round((1 - entry.real_size / entry.size) * 100);
                    if (Math.abs(diff) > 10) {
                        const badge = document.createElement('span');
                        badge.className = 'badge disk-size-diff';
                        badge.textContent = diff > 0 ? `-${diff}%` : `+${Math.abs(diff)}%`;
                        badge.title = diff > 0 ? 
                            'Compression NTFS active' : 
                            'Occupation clusters (fichiers petits)';
                        badge.style.cssText = `
                            font-size: 0.7em;
                            padding: 2px 5px;
                            margin-left: 6px;
                            border-radius: 3px;
                            background: ${diff > 0 ? '#e8f5e9' : '#fff3e0'};
                            color: ${diff > 0 ? '#2e7d32' : '#e65100'};
                        `;
                        sizeCell.appendChild(badge);
                    }
                }
            }
            
            return row;
        };
    }

    // ═══════════════════════════════════════════════════════════════════
    // 2. ICÔNES ET BADGES LIENS SYMBOLIQUES
    // ═══════════════════════════════════════════════════════════════════
    
    /**
     * Ajoute icônes et badges pour les liens symboliques
     */
    function enhanceSymlinks() {
        const originalRenderRow = window.renderRow;
        if (!originalRenderRow) return;
        
        window.renderRow = function(entry, ...args) {
            const row = originalRenderRow.call(this, entry, ...args);
            
            // Détecter liens symboliques
            if (entry.is_symlink || entry.fl & 4) { // FL_SYMLINK = 4
                row.classList.add('symlink-row');
                
                // Ajouter icône au nom
                const nameCell = row.querySelector('.name-cell, td:first-child');
                if (nameCell) {
                    const icon = document.createElement('span');
                    icon.textContent = '🔗 ';
                    icon.className = 'symlink-icon';
                    icon.title = 'Lien symbolique';
                    nameCell.insertBefore(icon, nameCell.firstChild);
                    
                    // Badge avec cible
                    if (entry.symlink_target) {
                        const badge = document.createElement('span');
                        badge.className = 'badge symlink-badge';
                        badge.textContent = entry.symlink_target.includes('Junction') ? 
                            'Jonction' : 'Lien';
                        badge.title = `Cible: ${entry.symlink_target}`;
                        badge.style.cssText = `
                            font-size: 0.7em;
                            padding: 2px 5px;
                            margin-left: 6px;
                            border-radius: 3px;
                            background: #e3f2fd;
                            color: #1976d2;
                        `;
                        nameCell.appendChild(badge);
                    }
                }
            }
            
            return row;
        };
        
        // Ajouter styles CSS
        const style = document.createElement('style');
        style.textContent = `
            .symlink-row {
                font-style: italic;
                color: #1976d2;
            }
            .symlink-row:hover {
                background-color: #e3f2fd !important;
            }
            .symlink-icon {
                font-size: 0.9em;
                opacity: 0.8;
            }
        `;
        document.head.appendChild(style);
    }

    // ═══════════════════════════════════════════════════════════════════
    // 3. INFO SCAN MULTITHREAD
    // ═══════════════════════════════════════════════════════════════════
    
    /**
     * Affiche le nombre de threads actifs pendant le scan
     */
    function enhanceMultithreadInfo() {
        // Chercher la zone de statut du scan
        const statusElement = document.getElementById('scanStatus') || 
                            document.querySelector('.scan-status');
        
        if (!statusElement) {
            console.warn('[UI-Enhancements] Scan status element not found');
            return;
        }
        
        // Créer élément d'affichage workers
        const workersInfo = document.createElement('div');
        workersInfo.id = 'workersInfo';
        workersInfo.className = 'workers-info';
        workersInfo.style.cssText = `
            font-size: 0.85em;
            color: #666;
            margin-top: 8px;
            padding: 6px 10px;
            background: #f5f5f5;
            border-radius: 4px;
            display: none;
        `;
        workersInfo.innerHTML = `
            <span style="font-size: 1.2em; color: #ff9800;">⚡</span>
            <span data-i18n="workers_active">Threads actifs</span>:
            <strong id="workerCount" style="color: #ff9800;">0</strong>
        `;
        
        statusElement.appendChild(workersInfo);
        
        // Hook dans updateScanStatus pour afficher les workers
        const originalUpdateStatus = window.updateScanStatus;
        if (originalUpdateStatus) {
            window.updateScanStatus = function(status, ...args) {
                const result = originalUpdateStatus.call(this, status, ...args);
                
                // Afficher info workers si scan en cours
                if (status && (status.status === 'running' || status.status === 'scanning')) {
                    const workerCount = status.workers || status.worker_count || 
                                      (navigator.hardwareConcurrency ? 
                                       Math.min(8, Math.max(4, navigator.hardwareConcurrency)) : 4);
                    document.getElementById('workerCount').textContent = workerCount;
                    workersInfo.style.display = 'block';
                } else {
                    workersInfo.style.display = 'none';
                }
                
                return result;
            };
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    // 4. MODAL REPRISE SCAN APRÈS CRASH
    // ═══════════════════════════════════════════════════════════════════
    
    /**
     * Détecte scan interrompu et propose reprise
     */
    async function checkInterruptedScan() {
        try {
            const response = await fetch('/api/scan/interrupted', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Disk2Fly-Token': window.token || ''
                },
                body: JSON.stringify({})
            });
            
            if (!response.ok) {
                // Route pas encore implémentée côté backend
                return;
            }
            
            const data = await response.json();
            
            if (data.has_interrupted && data.checkpoint) {
                showResumeScanModal(data.checkpoint);
            }
        } catch (error) {
            // Silencieux si route n'existe pas encore
            console.log('[UI-Enhancements] Scan interrupted check skipped:', error.message);
        }
    }
    
    /**
     * Affiche modal de reprise de scan
     */
    function showResumeScanModal(checkpoint) {
        // Créer modal si n'existe pas
        let modal = document.getElementById('resumeScanModal');
        if (!modal) {
            modal = document.createElement('div');
            modal.id = 'resumeScanModal';
            modal.className = 'modal';
            modal.style.display = 'flex';
            
            const progress = checkpoint.progress_percent || 0;
            const filesScanned = checkpoint.files_scanned || 0;
            const lastPath = checkpoint.last_path || '';
            const timestamp = new Date(checkpoint.timestamp * 1000).toLocaleString('fr-FR');
            
            modal.innerHTML = `
                <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="resumeTitle">
                    <h3 id="resumeTitle" style="color: #ff9800;">
                        ⚠️ Scan interrompu détecté
                    </h3>
                    <p>Un scan était en cours et a été interrompu à <strong>${progress.toFixed(1)}%</strong></p>
                    <div style="background: #f5f5f5; padding: 12px; border-radius: 6px; margin: 15px 0; font-size: 0.9em;">
                        <div style="margin-bottom: 8px;">
                            <strong>Dernier chemin scanné:</strong><br>
                            <code style="font-size: 0.85em; word-break: break-all;">${lastPath}</code>
                        </div>
                        <div style="margin-bottom: 8px;">
                            <strong>Fichiers déjà traités:</strong> ${filesScanned.toLocaleString('fr-FR')}
                        </div>
                        <div>
                            <strong>Interrompu le:</strong> ${timestamp}
                        </div>
                    </div>
                    <div class="progress-bar" style="margin: 15px 0;">
                        <div class="progress-fill" style="width: ${progress}%; background: #ff9800;"></div>
                    </div>
                    <p style="color: #666; font-size: 0.9em;">
                        Voulez-vous reprendre ce scan là où il s'était arrêté ?
                    </p>
                    <div class="dialog-actions" style="margin-top: 20px;">
                        <button class="secondary" id="resumeIgnore">Ignorer</button>
                        <button class="secondary" id="resumeNewScan">Nouveau scan</button>
                        <button class="primary" id="resumeContinue" style="background: #4caf50;">
                            ▶️ Reprendre
                        </button>
                    </div>
                </div>
            `;
            
            document.body.appendChild(modal);
            
            // Gestionnaires d'événements
            document.getElementById('resumeIgnore').addEventListener('click', () => {
                ignoreCheckpoint(checkpoint.scan_id);
                modal.style.display = 'none';
            });
            
            document.getElementById('resumeNewScan').addEventListener('click', () => {
                deleteCheckpoint(checkpoint.scan_id);
                modal.style.display = 'none';
                // Ouvrir modal de scan normal
                const scanBtn = document.getElementById('scanBtn');
                if (scanBtn) scanBtn.click();
            });
            
            document.getElementById('resumeContinue').addEventListener('click', () => {
                resumeScan(checkpoint.scan_id);
                modal.style.display = 'none';
            });
        }
    }
    
    async function resumeScan(scanId) {
        try {
            const response = await fetch('/api/scan/resume', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Disk2Fly-Token': window.token || ''
                },
                body: JSON.stringify({ scan_id: scanId })
            });
            
            const result = await response.json();
            console.log('[UI-Enhancements] Scan resumed:', result);
            
            // Recharger la page ou démarrer monitoring
            if (window.startScan) {
                window.startScan();
            }
        } catch (error) {
            console.error('[UI-Enhancements] Failed to resume scan:', error);
            alert('Erreur lors de la reprise du scan: ' + error.message);
        }
    }
    
    async function deleteCheckpoint(scanId) {
        try {
            await fetch('/api/scan/checkpoint', {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Disk2Fly-Token': window.token || ''
                },
                body: JSON.stringify({ scan_id: scanId })
            });
        } catch (error) {
            console.warn('[UI-Enhancements] Failed to delete checkpoint:', error);
        }
    }
    
    async function ignoreCheckpoint(scanId) {
        // Marquer comme ignoré côté serveur
        await deleteCheckpoint(scanId);
    }

    // ═══════════════════════════════════════════════════════════════════
    // INITIALISATION
    // ═══════════════════════════════════════════════════════════════════
    
    function init() {
        console.log('[UI-Enhancements] Initializing...');
        
        // Attendre que le DOM soit prêt
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', init);
            return;
        }
        
        // Appliquer les améliorations
        try {
            enhanceRealDiskSize();
            console.log('[UI-Enhancements] ✓ Real disk size');
        } catch (e) {
            console.warn('[UI-Enhancements] Real disk size failed:', e);
        }
        
        try {
            enhanceSymlinks();
            console.log('[UI-Enhancements] ✓ Symlinks');
        } catch (e) {
            console.warn('[UI-Enhancements] Symlinks failed:', e);
        }
        
        try {
            enhanceMultithreadInfo();
            console.log('[UI-Enhancements] ✓ Multithread info');
        } catch (e) {
            console.warn('[UI-Enhancements] Multithread info failed:', e);
        }
        
        // Vérifier scan interrompu après 2 secondes
        setTimeout(() => {
            checkInterruptedScan().catch(e => {
                console.log('[UI-Enhancements] Check interrupted scan skipped');
            });
        }, 2000);
        
        console.log('[UI-Enhancements] Initialization complete');
    }
    
    // Démarrer l'initialisation
    init();
    
})();
