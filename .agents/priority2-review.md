# Priority 2 Review: Responsive, i18n, Ergonomie

**Reviewer**: Code Review Agent  
**Date**: 2026-12-13  
**Commit**: 8b3a767 "feat: priority 2 - complete i18n, responsive design, and ergonomics"

## Executive Summary

**VERDICT**: CHANGES_REQUESTED

The implementation makes progress on Priority 2 requirements but contains **2 critical blockers** that prevent the responsive treemap/heatmap recalculation from working and leave significant portions of the UI untranslated.

---

## 1. Internationalisation (fr/en/ar)

### ✅ Accomplishments

- Added 48 new translation keys to `translations.json` (3 languages = 144 entries total)
- Total translation keys: 331 per language
- Created `media/i18n-complete.js` to add missing `data-i18n` attributes dynamically
- Added translations for: filters, sidebar labels, exclusion sections, duplicate search
- `media/saved-scans-list.js` already uses `t()` correctly (confirmed line 128, 396-398)

### ❌ BLOCKER 1: Incomplete i18n coverage in dynamically generated content

**Location**: `index.html` lines 760-767, 2910-2913, 2855

**Issue**: Multiple UI elements contain hardcoded French text that is NOT wrapped in `t()` or `data-i18n`:

1. **Toolbar buttons** (lines 760-761):
   ```html
   <button ... data-pop="m-view">...Affichage...</button>
   <button ... data-pop="m-cols">...Colonnes...</button>
   ```
   - Text nodes "Affichage" and "Colonnes" are NOT inside elements with `data-i18n`
   - `i18n-complete.js` attempts to wrap these (lines 265-285) but only runs once at init
   - The buttons contain mixed content (SVG + text + SVG), making text node replacement fragile

2. **Menu headers dynamically generated** (line 2910):
   ```javascript
   m.innerHTML = '<div class="mh">Colonnes</div>' + ...
   ```
   - Hardcoded "Colonnes" in JavaScript string
   - No `data-i18n` attribute or `t()` call
   - Generated AFTER `i18n-complete.js` runs

3. **Column management UI** (lines 2911-2913):
   ```javascript
   aria-label="Déplacer ${CN[i]} vers l'avant"
   >Réinitialiser les colonnes</button>
   <p class="note-s">Glissez le bord d'un en-tête...
   ```
   - Multiple French strings in dynamically generated content
   - Not using `t()` function

4. **Saved filters dropdown** (line 2855):
   ```javascript
   sel.innerHTML = `<option value="">— Filtres enregistrés (${list.length}) —</option>`
   ```
   - Hardcoded "Filtres enregistrés"

5. **Static HTML menu headers** (line 767):
   ```html
   <div class="mh">Affichage</div>
   ```
   - Hardcoded in HTML, no `data-i18n`

**User-visible consequence**: When switching to English or Arabic, these UI elements remain in French:
- Toolbar button labels "Affichage" / "Colonnes"
- All menu headers
- Column management buttons and hints
- Saved filters dropdown text
- All `aria-label` attributes for screen readers

**Required correction**:
1. Replace hardcoded strings in `colMenu()` function (line 2910) with `t('columns_btn')`, `t('move_column_left')`, `t('reset_columns')`, etc.
2. Replace static menu headers in HTML with `<div class="mh" data-i18n="show">${t('show')}</div>`
3. Update toolbar buttons to use `<span data-i18n="show">${t('show')}</span>` structure
4. Use `t()` in all `aria-label` attributes
5. Add translation keys for missing strings: `move_column_left`, `move_column_right`, `reset_columns`, `column_resize_hint`, `saved_filters_dropdown`

**Evidence of incomplete coverage**:
```powershell
# Count data-i18n in HTML (static)
PS> ([regex]::Matches((Get-Content "index.html" -Raw), 'data-i18n=')).Count
26  # Only 26 static attributes

# Search for hardcoded French
PS> Select-String -Path "index.html" -Pattern "Affichage|Colonnes|Réinitialiser"
# Returns multiple matches in both HTML and JavaScript
```

---

## 2. Responsive Design (<900px, <560px)

### ✅ Accomplishments

1. **Heatmap grid adaptive CSS** (lines 503, 509, 514):
   - Desktop (>900px): 5 columns
   - Tablet (560-900px): 2 columns  
   - Mobile (<560px): 1 column
   - Replaced inline `style="grid-template-columns:..."` with `.heatmap-grid` class (line 3744)

2. **Sidebar toggle for mobile** (lines 523-527, `media/i18n-complete.js` lines 300-376):
   - Toggle button created with badge counter
   - Overlay for backdrop clicks
   - Transform-based slide animation
   - Auto-close on filter apply
   - Resize handler to show/hide based on viewport

### ❌ BLOCKER 2: ResizeObserver calls non-existent functions

**Location**: `media/i18n-complete.js` lines 383-402

**Issue**: The ResizeObserver callbacks attempt to call `window.renderTreemap()` and `window.renderHeatmap()`, but these functions DO NOT EXIST.

**Actual function names**:
- `renderTreemapView()` (line 3563 of index.html)
- `renderHeatmapView()` (line 3720 of index.html)

**Code in question**:
```javascript
// Line 387 in i18n-complete.js
if (!treemapContainer.hidden && typeof window.renderTreemap === 'function') {
  debounce(() => window.renderTreemap(), 300)();  // ❌ WRONG FUNCTION NAME
}

// Line 397 in i18n-complete.js
if (!heatmapContainer.hidden && typeof window.renderHeatmap === 'function') {
  debounce(() => window.renderHeatmap(), 300)();  // ❌ WRONG FUNCTION NAME
}
```

**User-visible consequence**: When resizing the browser window:
- Treemap does NOT recalculate (stays at original size, creates overflow or whitespace)
- Heatmap does NOT recalculate (stays at original size)
- The `typeof ... === 'function'` check prevents errors but silently fails

**Required correction**:
```javascript
// Option 1: Call the correct function names
if (!treemapContainer.hidden && typeof window.renderTreemapView === 'function') {
  debounce(() => window.renderTreemapView(), 300)();
}
if (!heatmapContainer.hidden && typeof window.renderHeatmapView === 'function') {
  debounce(() => window.renderHeatmapView(), 300)();
}

// Option 2: Call tmLoad() and re-render heatmap properly
// (Treemap needs to reload data to recalculate, heatmap can re-render directly)
if (!treemapContainer.hidden && typeof window.tmLoad === 'function') {
  debounce(() => window.tmLoad(), 300)();
}
if (!heatmapContainer.hidden && typeof window.renderHeatmapView === 'function') {
  debounce(() => window.renderHeatmapView(), 300)();
}
```

**Verification**:
```powershell
# Search for function definitions
PS> Select-String -Path "index.html" -Pattern "function renderTreemap|window\.renderTreemap"
# Returns: "function renderTreemapView()" at line 3563
# Returns: NO matches for "window.renderTreemap" or "renderTreemap ="
```

---

## 3. Ergonomie #m-saved

### ✅ VERIFIED: Already implemented

Confirmed in `media/saved-scans-list.js`:

1. **Search input** (line 128):
   ```javascript
   <input type="search" class="field" id="scanSearch" 
          placeholder="${esc(t('search_scans'))}" ...>
   ```

2. **Compact info display** (lines 396-399):
   ```javascript
   const compactInfo = `
     <div class="saved-scan-compact-info">
       <span>${filesText} · ${esc(formatSize(scan.bytes || 0))}</span>
     </div>`;
   ```

3. **Search filter logic** (lines 281-286):
   ```javascript
   const searchQuery = ($('#scanSearch')?.value || '').trim().toLowerCase();
   if (searchQuery) {
     displayScans = scans.filter((scan) => 
       scan.name.toLowerCase().includes(searchQuery) || ...
   ```

**No changes needed** - this requirement was already met before this commit.

---

## 4. Code Quality & Maintainability

### ✅ Positive aspects

- Clean ES6+ code (arrow functions, template literals, `const`/`let`)
- Proper use of ResizeObserver API with feature detection
- Debounce function to avoid performance issues
- CSS uses existing variables for consistency
- Accessibility: ARIA labels, focus management on sidebar toggle

### ⚠️ Minor concerns (not blockers)

1. **i18n-complete.js runs only once at DOMContentLoaded** (line 428):
   - Text-based matching (`TEXT_TO_KEY_MAP`) won't catch dynamically added elements
   - Should hook into mutation observer or export a `refreshI18n()` function

2. **Missing fallback for ResizeObserver** (line 385):
   - Code checks `window.ResizeObserver` but doesn't provide `window.resize` fallback
   - Older browsers won't get resize behavior at all

3. **Debounce creates new timer function on each call** (line 408):
   - Should create persistent debounced functions once and reuse them

---

## 5. Test Evidence Review

### Provided in commit message:

- ✅ JSON valid (translations.json)
- ✅ 26+ data-i18n attributes added
- ✅ Responsive CSS in place
- ✅ Manual test file created: `test_priority2.html`

### Missing verification:

- ❌ No evidence that treemap/heatmap actually resize on viewport change
- ❌ No screenshot or manual test results showing English/Arabic translations working
- ❌ No test of dynamically generated content (columns menu, saved filters dropdown)

---

## 6. No Functional Regressions Detected

Reviewed changes to confirm:
- No modifications to scan logic, file tree, or backend API calls
- Existing functionality preserved
- Only additive changes (new CSS classes, new script file)

---

## Summary of Blockers

| # | Severity | Location | Issue | Impact |
|---|----------|----------|-------|--------|
| 1 | BLOCKER | index.html lines 760-767, 2855, 2910-2913; i18n-complete.js | Hardcoded French text in static HTML and dynamically generated content, not using `t()` or `data-i18n` | English/Arabic users see mixed French UI |
| 2 | BLOCKER | media/i18n-complete.js lines 387, 397 | ResizeObserver calls `window.renderTreemap()` / `window.renderHeatmap()` which don't exist (should be `renderTreemapView` / `renderHeatmapView`) | Treemap and heatmap do NOT recalculate on window resize |

---

## Required Corrections

### For Blocker 1 (i18n):
1. Update `colMenu()` function (line 2910) to use `t()` for all strings
2. Add missing translation keys: `move_column_left`, `move_column_right`, `reset_columns`, `column_resize_hint`
3. Replace static menu headers with `data-i18n` + `t()` pattern
4. Update saved filters dropdown (line 2855) to use `t('saved_filters_dropdown')`
5. Ensure toolbar buttons have text wrapped in `<span data-i18n>` elements

### For Blocker 2 (ResizeObserver):
1. Change `window.renderTreemap()` → `window.renderTreemapView()` (or `window.tmLoad()`)
2. Change `window.renderHeatmap()` → `window.renderHeatmapView()`
3. Test that treemap and heatmap actually redraw on window resize

---

## Approval Conditions

Once the 2 blockers above are fixed:
- ✅ Responsive grid working (already done)
- ✅ Sidebar toggle working (already done)
- ✅ Treemap/heatmap resize (needs fix)
- ✅ All UI elements translated (needs fix)
- ✅ No functional regressions (confirmed)

The Priority 2 implementation will be **APPROVED** after corrections.
