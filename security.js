/**
 * Disk2Fly - Security Module
 * Mode lecture seule, confirmations avancées, logs d'opérations
 */

(function() {
    'use strict';

    let readOnlyMode = true; // Actif par défaut
    let operationsLog = [];
    
    /**
     * Initialise le module de sécurité
     */
    function init() {
        console.log('[Security] Initializing...');
        
        // Charger préférence depuis localStorage
        const saved = localStorage.getItem('disk2fly_readonly_mode');
        readOnlyMode = saved !== null ? (saved === 'true') : true;
        
        // Créer interface
        createSecurityInterface();
        
        // Appliquer mode lecture seule
        applyReadOnlyMode();
        
        // Charger logs
        loadOperationsLog();
        
        // Intercepter suppressions
        interceptDeleteOperations();
        
        console.log('[Security] Initialization complete, read-only:', readOnlyMode);
    }
    
    /**
     * Crée l'interface de sécurité
     */
    function createSecurityInterface() {
        // 1. Toggle mode lecture seule dans le header
        const header = document.querySelector('header') || document.querySelector('.header');
        if (header) {
            const toggle = document.createElement('div');
            toggle.className = 'readonly-toggle';
            toggle.style.cssText = `
                display: flex;
                align-items: center;
                gap: 10px;
                padding: 8px 15px;
                background: ${readOnlyMode ? '#4caf50' : '#ff9800'};
                color: white;
                border-radius: 20px;
                font-size: 0.9em;
                cursor: pointer;
                user-select: none;
                transition: all 0.3s;
            `;
            
            toggle.innerHTML = `
                <span style="font-size: 1.2em;">${readOnlyMode ? '🔒' : '🔓'}</span>
                <span id="readonlyLabel">${readOnlyMode ? 'Mode Lecture Seule' : 'Mode Édition'}</span>
                <label class="switch" style="margin: 0;">
                    <input type="checkbox" id="readonlyCheckbox" ${readOnlyMode ? 'checked' : ''}>
                    <span class="slider"></span>
                </label>
            `;
            
            header.appendChild(toggle);
            
            // Style du switch
            const style = document.createElement('style');
            style.textContent = `
                .switch {
                    position: relative;
                    display: inline-block;
                    width: 44px;
                    height: 24px;
                }
                .switch input {
                    opacity: 0;
                    width: 0;
                    height: 0;
                }
                .slider {
                    position: absolute;
                    cursor: pointer;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background-color: rgba(255,255,255,0.3);
                    transition: .4s;
                    border-radius: 24px;
                }
                .slider:before {
                    position: absolute;
                    content: "";
                    height: 18px;
                    width: 18px;
                    left: 3px;
                    bottom: 3px;
                    background-color: white;
                    transition: .4s;
                    border-radius: 50%;
                }
                input:checked + .slider {
                    background-color: rgba(255,255,255,0.5);
                }
                input:checked + .slider:before {
                    transform: translateX(20px);
                }
            `;
            document.head.appendChild(style);
            
            // Gestionnaire
            document.getElementById('readonlyCheckbox').addEventListener('change', toggleReadOnlyMode);
        }
        
        // 2. Badge si mode lecture seule
        if (readOnlyMode) {
            showReadOnlyBadge();
        }
    }
    
    /**
     * Affiche badge mode lecture seule
     */
    function showReadOnlyBadge() {
        let badge = document.getElementById('readonlyBadge');
        if (!badge) {
            badge = document.createElement('div');
            badge.id = 'readonlyBadge';
            badge.style.cssText = `
                position: fixed;
                top: 10px;
                right: 10px;
                background: #4caf50;
                color: white;
                padding: 8px 15px;
                border-radius: 6px;
                font-size: 0.85em;
                font-weight: bold;
                z-index: 10000;
                box-shadow: 0 2px 8px rgba(0,0,0,0.2);
            `;
            badge.textContent = '🔒 MODE LECTURE SEULE';
            document.body.appendChild(badge);
        }
        badge.style.display = readOnlyMode ? 'block' : 'none';
    }
    
    /**
     * Bascule le mode lecture seule
     */
    function toggleReadOnlyMode() {
        readOnlyMode = !readOnlyMode;
        localStorage.setItem('disk2fly_readonly_mode', readOnlyMode);
        
        console.log('[Security] Read-only mode:', readOnlyMode);
        
        // Mettre à jour UI
        const label = document.getElementById('readonlyLabel');
        if (label) {
            label.textContent = readOnlyMode ? 'Mode Lecture Seule' : 'Mode Édition';
        }
        
        const toggle = document.querySelector('.readonly-toggle');
        if (toggle) {
            toggle.style.background = readOnlyMode ? '#4caf50' : '#ff9800';
            toggle.querySelector('span').textContent = readOnlyMode ? '🔒' : '🔓';
        }
        
        showReadOnlyBadge();
        applyReadOnlyMode();
        
        // Toast notification
        if (window.toast) {
            window.toast(readOnlyMode ? 
                '🔒 Mode lecture seule activé - Aucune modification possible' :
                '🔓 Mode édition activé - Modifications autorisées');
        }
    }
    
    /**
     * Applique le mode lecture seule
     */
    function applyReadOnlyMode() {
        // Désactiver tous les boutons de suppression/modification
        const dangerousButtons = document.querySelectorAll(
            'button.danger, button[id*="delete"], button[id*="Delete"], ' +
            'button[id*="remove"], button[id*="Remove"]'
        );
        
        dangerousButtons.forEach(btn => {
            btn.disabled = readOnlyMode;
            if (readOnlyMode) {
                btn.title = 'Désactivé en mode lecture seule';
                btn.style.opacity = '0.5';
                btn.style.cursor = 'not-allowed';
            } else {
                btn.title = '';
                btn.style.opacity = '';
                btn.style.cursor = '';
            }
        });
    }
    
    /**
     * Intercepte les opérations de suppression
     */
    function interceptDeleteOperations() {
        // Hook sur le modal de confirmation de suppression
        const confirmBtn = document.getElementById('confirmDelete');
        if (confirmBtn) {
            const originalClick = confirmBtn.onclick;
            
            confirmBtn.onclick = async function(e) {
                // Vérifier mode lecture seule
                if (readOnlyMode) {
                    e.preventDefault();
                    alert('⛔ Mode lecture seule activé\n\nDésactivez le mode lecture seule pour effectuer des suppressions.');
                    return false;
                }
                
                // Afficher confirmation avancée pour fichiers volumineux
                const message = document.getElementById('deleteMessage');
                const isBig = message && message.textContent.includes('Go');
                
                if (isBig && !await advancedConfirmation()) {
                    e.preventDefault();
                    return false;
                }
                
                // Continuer avec l'opération originale
                if (originalClick) {
                    return originalClick.call(this, e);
                }
            };
        }
    }
    
    /**
     * Confirmation avancée pour fichiers volumineux
     */
    async function advancedConfirmation() {
        return new Promise((resolve) => {
            const modal = document.createElement('div');
            modal.className = 'modal';
            modal.style.display = 'flex';
            modal.style.zIndex = '100001';
            
            modal.innerHTML = `
                <div class="dialog" style="max-width: 500px;">
                    <h3 style="color: #d32f2f;">
                        ⚠️ Confirmation de suppression
                    </h3>
                    <p>Vous êtes sur le point de supprimer des fichiers volumineux (>100 Mo).</p>
                    <p style="background: #fff3e0; padding: 12px; border-radius: 6px; border-left: 4px solid #ff9800;">
                        <strong>Cette action est définitive et irréversible.</strong>
                    </p>
                    <div style="margin: 20px 0;">
                        <label style="display: block; margin-bottom: 8px; font-weight: bold;">
                            Pour confirmer, tapez "SUPPRIMER" (en majuscules) :
                        </label>
                        <input type="text" id="confirmInput" placeholder="SUPPRIMER" 
                               style="width: 100%; padding: 10px; font-size: 1em; border: 2px solid #ddd; border-radius: 4px;">
                    </div>
                    <div style="margin: 15px 0;">
                        <label style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
                            <input type="checkbox" id="confirmCheckbox" required>
                            <span>Je comprends que cette action est définitive</span>
                        </label>
                    </div>
                    <div style="color: #999; font-size: 0.85em; text-align: center; margin: 15px 0;">
                        Le bouton sera activé dans <span id="countdown">3</span> secondes...
                    </div>
                    <div class="dialog-actions">
                        <button class="secondary" id="cancelAdv">Annuler</button>
                        <button class="primary danger" id="confirmAdv" disabled 
                                style="background: #d32f2f;">
                            Supprimer définitivement
                        </button>
                    </div>
                </div>
            `;
            
            document.body.appendChild(modal);
            
            const input = document.getElementById('confirmInput');
            const checkbox = document.getElementById('confirmCheckbox');
            const confirmBtn = document.getElementById('confirmAdv');
            const countdownSpan = document.getElementById('countdown');
            
            // Countdown 3 secondes
            let countdown = 3;
            const interval = setInterval(() => {
                countdown--;
                if (countdown > 0) {
                    countdownSpan.textContent = countdown;
                } else {
                    clearInterval(interval);
                    countdownSpan.parentElement.textContent = 'Vous pouvez maintenant confirmer';
                    checkConfirmValid();
                }
            }, 1000);
            
            function checkConfirmValid() {
                if (countdown <= 0) {
                    confirmBtn.disabled = !(
                        input.value === 'SUPPRIMER' && 
                        checkbox.checked
                    );
                }
            }
            
            input.addEventListener('input', checkConfirmValid);
            checkbox.addEventListener('change', checkConfirmValid);
            
            document.getElementById('cancelAdv').addEventListener('click', () => {
                clearInterval(interval);
                modal.remove();
                resolve(false);
            });
            
            confirmBtn.addEventListener('click', () => {
                if (input.value === 'SUPPRIMER' && checkbox.checked) {
                    clearInterval(interval);
                    modal.remove();
                    resolve(true);
                }
            });
            
            // Focus sur input
            setTimeout(() => input.focus(), 100);
        });
    }
    
    /**
     * Charge l'historique des opérations
     */
    async function loadOperationsLog() {
        try {
            const response = await fetch('/api/operations/log', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Disk2Fly-Token': window.token || ''
                },
                body: JSON.stringify({ limit: 50 })
            });
            
            if (!response.ok) {
                console.log('[Security] Operations log API not available yet');
                return;
            }
            
            const data = await response.json();
            operationsLog = data.operations || [];
            
            console.log(`[Security] Loaded ${operationsLog.length} operations`);
        } catch (error) {
            console.warn('[Security] Failed to load operations log:', error.message);
        }
    }
    
    /**
     * Affiche l'historique des opérations
     */
    function showOperationsLog() {
        const modal = document.createElement('div');
        modal.className = 'modal';
        modal.style.display = 'flex';
        
        modal.innerHTML = `
            <div class="dialog" style="max-width: 800px; max-height: 80vh;">
                <h3>📋 Historique des Opérations</h3>
                <div style="max-height: 400px; overflow-y: auto; margin: 20px 0;">
                    ${operationsLog.length === 0 ? 
                        '<p style="text-align: center; color: #999;">Aucune opération enregistrée</p>' :
                        `<table style="width: 100%; font-size: 0.9em;">
                            <thead>
                                <tr>
                                    <th>Date</th>
                                    <th>Type</th>
                                    <th>Fichier</th>
                                    <th>Statut</th>
                                </tr>
                            </thead>
                            <tbody>
                                ${operationsLog.map(op => `
                                    <tr>
                                        <td>${new Date(op.timestamp * 1000).toLocaleString('fr-FR')}</td>
                                        <td>${op.operation_type}</td>
                                        <td style="max-width: 300px; overflow: hidden; text-overflow: ellipsis;" 
                                            title="${op.file_path}">${op.file_path}</td>
                                        <td>${op.success ? '✅ Succès' : '❌ Échec'}</td>
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>`
                    }
                </div>
                <div class="dialog-actions">
                    <button class="secondary" id="closeLog">Fermer</button>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        
        document.getElementById('closeLog').addEventListener('click', () => {
            modal.remove();
        });
    }
    
    // Initialisation
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        setTimeout(init, 1000);
    }
    
    // Export pour debug
    window.security = {
        toggle: toggleReadOnlyMode,
        isReadOnly: () => readOnlyMode,
        showLog: showOperationsLog,
        reload: loadOperationsLog
    };
    
})();
