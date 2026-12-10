# Filtres instantanés - Spécification

## Objectif
Ajouter une recherche en temps réel dans l'interface d'exploration sans recharger les données depuis le serveur.

## Fonctionnalités

### 1. Barre de recherche
**Emplacement** : Dans la toolbar, à gauche des boutons
**Design** :
```html
<input type="search" 
       id="instantSearch" 
       class="instant-search-input"
       placeholder="🔍 Rechercher..."
       autocomplete="off">
```

**Style** :
```css
.instant-search-input {
  flex: 0 1 280px;
  min-width: 150px;
  padding: 8px 12px 8px 32px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fff url('data:image/svg+xml,...') no-repeat 10px center;
  background-size: 14px;
  font-size: 12px;
  transition: all 0.2s;
}

.instant-search-input:focus {
  flex: 0 1 400px;
  border-color: var(--green);
  box-shadow: 0 0 0 3px rgba(23, 121, 91, 0.1);
}
```

### 2. Filtre par type de fichier
**Emplacement** : À droite de la barre de recherche
**Design** :
```html
<select id="typeFilter" class="type-filter-select">
  <option value="">Tous les types</option>
  <option value="folder">📁 Dossiers seulement</option>
  <option value="file">📄 Fichiers seulement</option>
  <optgroup label="Types courants">
    <option value=".pdf">PDF</option>
    <option value=".jpg,.jpeg,.png,.gif">Images</option>
    <option value=".mp4,.avi,.mkv">Vidéos</option>
    <option value=".mp3,.wav,.flac">Audio</option>
    <option value=".doc,.docx,.txt">Documents</option>
    <option value=".zip,.rar,.7z">Archives</option>
  </optgroup>
</select>
```

### 3. Logique de filtrage

**Algorithme** :
```javascript
const filters = {
  searchTerm: '',
  typeFilter: '',
  
  // Applique les filtres sur les lignes visibles
  apply() {
    const rows = document.querySelectorAll('#resultsTable tbody tr');
    let visibleCount = 0;
    
    rows.forEach(row => {
      const name = row.querySelector('.name-text')?.textContent?.toLowerCase() || '';
      const isFolder = row.dataset.isFolder === 'true';
      const extension = row.dataset.extension || '';
      
      let show = true;
      
      // Filtre par texte
      if (this.searchTerm && !name.includes(this.searchTerm)) {
        show = false;
      }
      
      // Filtre par type
      if (this.typeFilter) {
        if (this.typeFilter === 'folder' && !isFolder) show = false;
        if (this.typeFilter === 'file' && isFolder) show = false;
        if (this.typeFilter.startsWith('.')) {
          const extensions = this.typeFilter.split(',');
          if (!extensions.some(ext => extension === ext)) show = false;
        }
      }
      
      row.style.display = show ? '' : 'none';
      if (show) visibleCount++;
    });
    
    // Mise à jour du compteur
    document.getElementById('resultCount').textContent = 
      `${visibleCount} sur ${rows.length} éléments`;
  }
};

// Debounce pour la recherche (attendre 300ms après la dernière frappe)
let searchTimeout;
document.getElementById('instantSearch').addEventListener('input', (e) => {
  clearTimeout(searchTimeout);
  searchTimeout = setTimeout(() => {
    filters.searchTerm = e.target.value.toLowerCase().trim();
    filters.apply();
  }, 300);
});

document.getElementById('typeFilter').addEventListener('change', (e) => {
  filters.typeFilter = e.target.value;
  filters.apply();
});
```

### 4. Indicateurs visuels

**Badge de résultats** :
```html
<span id="filterBadge" class="filter-badge" hidden>
  <span id="filterCount">0</span> résultats filtrés
</span>
```

**Animation** :
```css
@keyframes highlight-row {
  0% { background: var(--mint); }
  100% { background: transparent; }
}

tbody tr.matched {
  animation: highlight-row 0.6s ease-out;
}
```

### 5. Reset rapide

**Bouton** :
```html
<button id="clearFilters" class="secondary" hidden title="Réinitialiser les filtres">
  ✕ Effacer
</button>
```

**Logique** :
```javascript
document.getElementById('clearFilters').addEventListener('click', () => {
  document.getElementById('instantSearch').value = '';
  document.getElementById('typeFilter').value = '';
  filters.searchTerm = '';
  filters.typeFilter = '';
  filters.apply();
  document.getElementById('clearFilters').hidden = true;
});
```

## Améliorations futures
- [ ] Recherche par plage de taille (ex: "10mb..100mb")
- [ ] Recherche par date (ex: "modified:2024")
- [ ] Expressions régulières (toggle)
- [ ] Historique des recherches
- [ ] Raccourcis clavier (Ctrl+F pour focus)

## Tests
1. Taper "test" → seuls les fichiers/dossiers contenant "test" apparaissent
2. Sélectionner "Images" → seuls .jpg, .png, etc. apparaissent
3. Combiner recherche + type → intersection des résultats
4. Vérifier performance sur 10000+ lignes
5. Tester responsive mobile

## Intégration i18n
Ajouter dans translations.json :
```json
{
  "search_placeholder": "🔍 Rechercher...",
  "type_filter_all": "Tous les types",
  "type_filter_folders": "📁 Dossiers seulement",
  "type_filter_files": "📄 Fichiers seulement",
  "filter_clear": "Effacer",
  "filter_results": "résultats filtrés"
}
```
