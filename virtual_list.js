/**
 * Virtual List - Optimisation #4
 * 
 * Affiche uniquement les lignes visibles pour gérer de grandes listes
 * sans ralentissement. Économise mémoire et CPU.
 * 
 * Usage:
 *   const vlist = new VirtualList(container, {
 *     rowHeight: 32,
 *     renderRow: (row, index) => createRowElement(row),
 *     data: myLargeArray
 *   });
 */

class VirtualList {
    constructor(container, options = {}) {
        this.container = container;
        this.options = Object.assign({
            rowHeight: 32,
            bufferSize: 10,  // Lignes supplémentaires à rendre hors écran
            renderRow: null,  // Fonction (row, index) => HTMLElement
            data: [],
            onScroll: null,
            overscan: 5  // Lignes de margin pour scroll fluide
        }, options);
        
        this.data = this.options.data || [];
        this.visibleStart = 0;
        this.visibleEnd = 0;
        this.renderedRows = new Map();  // index -> element
        
        this.init();
    }
    
    init() {
        // Structure DOM
        this.viewport = document.createElement('div');
        this.viewport.className = 'vlist-viewport';
        this.viewport.style.cssText = `
            position: relative;
            overflow-y: auto;
            overflow-x: hidden;
            height: 100%;
            will-change: scroll-position;
        `;
        
        this.spacer = document.createElement('div');
        this.spacer.className = 'vlist-spacer';
        this.spacer.style.cssText = `
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            pointer-events: none;
        `;
        
        this.content = document.createElement('div');
        this.content.className = 'vlist-content';
        this.content.style.cssText = `
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            will-change: transform;
        `;
        
        this.viewport.appendChild(this.spacer);
        this.viewport.appendChild(this.content);
        this.container.appendChild(this.viewport);
        
        // Événements
        this.viewport.addEventListener('scroll', () => this.handleScroll());
        window.addEventListener('resize', () => this.handleResize());
        
        this.render();
    }
    
    setData(data) {
        this.data = data || [];
        this.renderedRows.clear();
        this.updateSpacerHeight();
        this.render();
    }
    
    updateSpacerHeight() {
        const totalHeight = this.data.length * this.options.rowHeight;
        this.spacer.style.height = `${totalHeight}px`;
    }
    
    handleScroll() {
        const scrollTop = this.viewport.scrollTop;
        const viewportHeight = this.viewport.clientHeight;
        
        // Calculer la plage visible avec overscan
        const start = Math.floor(scrollTop / this.options.rowHeight);
        const end = Math.ceil((scrollTop + viewportHeight) / this.options.rowHeight);
        
        const overscan = this.options.overscan;
        this.visibleStart = Math.max(0, start - overscan);
        this.visibleEnd = Math.min(this.data.length, end + overscan);
        
        this.render();
        
        if (this.options.onScroll) {
            this.options.onScroll(scrollTop, this.visibleStart, this.visibleEnd);
        }
    }
    
    handleResize() {
        // Recalculer au redimensionnement
        requestAnimationFrame(() => this.render());
    }
    
    render() {
        if (!this.options.renderRow) {
            console.error('VirtualList: renderRow function required');
            return;
        }
        
        this.updateSpacerHeight();
        
        // Supprimer les lignes hors de la vue
        const toRemove = [];
        for (const [index, element] of this.renderedRows) {
            if (index < this.visibleStart || index >= this.visibleEnd) {
                element.remove();
                toRemove.push(index);
            }
        }
        toRemove.forEach(index => this.renderedRows.delete(index));
        
        // Ajouter les nouvelles lignes visibles
        const fragment = document.createDocumentFragment();
        let needsAppend = false;
        
        for (let i = this.visibleStart; i < this.visibleEnd; i++) {
            if (!this.renderedRows.has(i)) {
                const row = this.data[i];
                if (row) {
                    const element = this.options.renderRow(row, i);
                    element.style.cssText = `
                        position: absolute;
                        top: ${i * this.options.rowHeight}px;
                        left: 0;
                        right: 0;
                        height: ${this.options.rowHeight}px;
                    `;
                    element.dataset.index = i;
                    this.renderedRows.set(i, element);
                    fragment.appendChild(element);
                    needsAppend = true;
                }
            }
        }
        
        if (needsAppend) {
            this.content.appendChild(fragment);
        }
    }
    
    scrollToIndex(index, behavior = 'smooth') {
        const scrollTop = index * this.options.rowHeight;
        this.viewport.scrollTo({
            top: scrollTop,
            behavior: behavior
        });
    }
    
    getVisibleRange() {
        return {
            start: this.visibleStart,
            end: this.visibleEnd
        };
    }
    
    getRenderedCount() {
        return this.renderedRows.size;
    }
    
    destroy() {
        this.viewport.removeEventListener('scroll', this.handleScroll);
        window.removeEventListener('resize', this.handleResize);
        this.renderedRows.clear();
        this.container.innerHTML = '';
    }
}


/**
 * Table Virtuelle - Version optimisée pour les tableaux
 */
class VirtualTable extends VirtualList {
    constructor(container, options = {}) {
        options.renderRow = options.renderRow || ((row, index) => {
            return this.renderTableRow(row, index);
        });
        
        super(container, options);
        
        this.columns = options.columns || [];
        this.renderHeader();
    }
    
    renderHeader() {
        const header = document.createElement('div');
        header.className = 'vtable-header';
        header.style.cssText = `
            position: sticky;
            top: 0;
            z-index: 10;
            background: white;
            border-bottom: 1px solid #ddd;
        `;
        
        const headerRow = document.createElement('div');
        headerRow.className = 'vtable-header-row';
        headerRow.style.cssText = `
            display: flex;
            height: ${this.options.rowHeight}px;
            align-items: center;
        `;
        
        this.columns.forEach(col => {
            const cell = document.createElement('div');
            cell.className = 'vtable-header-cell';
            cell.style.cssText = `
                flex: ${col.flex || 1};
                padding: 8px;
                font-weight: bold;
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
            `;
            cell.textContent = col.label || col.key;
            
            if (col.sortable) {
                cell.style.cursor = 'pointer';
                cell.addEventListener('click', () => {
                    if (this.options.onSort) {
                        this.options.onSort(col.key);
                    }
                });
            }
            
            headerRow.appendChild(cell);
        });
        
        header.appendChild(headerRow);
        this.container.insertBefore(header, this.viewport);
    }
    
    renderTableRow(row, index) {
        const rowElement = document.createElement('div');
        rowElement.className = 'vtable-row';
        rowElement.style.cssText = `
            display: flex;
            align-items: center;
            border-bottom: 1px solid #eee;
        `;
        
        // Hover effect
        rowElement.addEventListener('mouseenter', () => {
            rowElement.style.backgroundColor = '#f5f5f5';
        });
        rowElement.addEventListener('mouseleave', () => {
            rowElement.style.backgroundColor = 'transparent';
        });
        
        this.columns.forEach(col => {
            const cell = document.createElement('div');
            cell.className = 'vtable-cell';
            cell.style.cssText = `
                flex: ${col.flex || 1};
                padding: 8px;
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
            `;
            
            const value = col.render 
                ? col.render(row[col.key], row, index)
                : row[col.key];
            
            if (typeof value === 'string') {
                cell.textContent = value;
            } else if (value instanceof HTMLElement) {
                cell.appendChild(value);
            } else {
                cell.innerHTML = value;
            }
            
            rowElement.appendChild(cell);
        });
        
        return rowElement;
    }
}


/**
 * Helper: Lazy Loading
 * Charge les données par chunks au scroll
 */
class LazyLoader {
    constructor(options = {}) {
        this.options = Object.assign({
            threshold: 0.8,  // Charger à 80% du scroll
            chunkSize: 100,
            fetchData: null,  // async function(offset, limit)
            onLoad: null,
            onError: null
        }, options);
        
        this.data = [];
        this.loading = false;
        this.hasMore = true;
        this.offset = 0;
    }
    
    async loadMore() {
        if (this.loading || !this.hasMore) {
            return;
        }
        
        this.loading = true;
        
        try {
            const chunk = await this.options.fetchData(
                this.offset,
                this.options.chunkSize
            );
            
            if (chunk && chunk.length > 0) {
                this.data.push(...chunk);
                this.offset += chunk.length;
                
                if (chunk.length < this.options.chunkSize) {
                    this.hasMore = false;
                }
                
                if (this.options.onLoad) {
                    this.options.onLoad(this.data, chunk);
                }
            } else {
                this.hasMore = false;
            }
        } catch (error) {
            if (this.options.onError) {
                this.options.onError(error);
            }
            console.error('LazyLoader error:', error);
        } finally {
            this.loading = false;
        }
    }
    
    shouldLoadMore(scrollProgress) {
        return scrollProgress >= this.options.threshold && 
               !this.loading && 
               this.hasMore;
    }
    
    reset() {
        this.data = [];
        this.offset = 0;
        this.hasMore = true;
        this.loading = false;
    }
}


// Export pour utilisation
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { VirtualList, VirtualTable, LazyLoader };
}

// Exemple d'utilisation dans Disk2Fly
/*
// 1. Créer une Virtual Table
const vtable = new VirtualTable(document.getElementById('file-list'), {
    rowHeight: 32,
    columns: [
        { key: 'name', label: 'Nom', flex: 2, sortable: true },
        { key: 'size', label: 'Taille', flex: 1, sortable: true,
          render: (val) => formatBytes(val) },
        { key: 'modified', label: 'Modifié', flex: 1, sortable: true }
    ],
    data: filesData,
    onSort: (key) => {
        // Trier et mettre à jour
        const sorted = sortData(filesData, key);
        vtable.setData(sorted);
    }
});

// 2. Avec Lazy Loading
const loader = new LazyLoader({
    chunkSize: 250,
    fetchData: async (offset, limit) => {
        const response = await fetch('/api/children', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ offset, limit, scan_id: currentScanId })
        });
        const data = await response.json();
        return data.rows;
    },
    onLoad: (allData, newChunk) => {
        vtable.setData(allData);
    }
});

// Charger au scroll
vtable.options.onScroll = (scrollTop, start, end) => {
    const progress = scrollTop / (vtable.spacer.offsetHeight - vtable.viewport.clientHeight);
    if (loader.shouldLoadMore(progress)) {
        loader.loadMore();
    }
};

// Chargement initial
loader.loadMore();
*/
