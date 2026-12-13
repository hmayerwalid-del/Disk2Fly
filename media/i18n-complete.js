/**
 * Disk2Fly - Complétion i18n et responsive
 * Ajoute les data-i18n manquants et active le responsive
 */
(function () {
  'use strict';

  // Map des sélecteurs vers clés i18n (seulement ce qui manque)
  const I18N_MAP = [
    // Boutons toolbar
    { sel: 'button[data-pop="m-view"]', text: 'show', wrap: true },
    { sel: 'button[data-pop="m-cols"]', text: 'columns_btn', wrap: true },
    
    // Menus et dialogues
    { sel: '.menu#m-view .mh', text: 'show' },
    { sel: '.menu#m-cols .mh', text: 'columns_btn' },
    { sel: '#m-disks .mh', text: 'multi_disk_hdr' },
    
    // Sidebar filters - Labels
    { sel: '.sidebar .fl:contains("Filtres enregistrés")', text: 'saved_filters_lbl' },
    { sel: '.sidebar .fl:contains("Recherche rapide")', text: 'quick_search_lbl' },
    { sel: '.sidebar .fl:contains("Taille min")', text: 'size_range_lbl' },
    { sel: '.sidebar .fl:contains("Type / Extension")', text: 'type_ext_lbl' },
    { sel: '.sidebar summary:contains("Date de modification")', text: 'mod_date_range' },
    { sel: '.sidebar summary:contains("Catégorie et élément")', text: 'category_item' },
    { sel: '.sidebar summary:contains("Recherche de doublons")', text: 'dup_search' },
    { sel: '.sidebar .switch span:contains("Masquer le système")', text: 'hide_system_files' },
    
    // Exclusions box
    { sel: '#excl h4:contains("Chemins et types")', text: 'paths_types_hdr' },
    { sel: '#excl h5:contains("Chemins à ignorer")', text: 'paths_ignore_hdr' },
    { sel: '#excl h5:contains("Extensions à ignorer")', text: 'ext_ignore_hdr' },
    { sel: '#excl h4:contains("Période et taille")', text: 'period_size_hdr' },
    { sel: '#excl h5:contains("Exclure modifiés entre")', text: 'exclude_modified_between' },
    { sel: '#excl h5:contains("Ignorer hors taille")', text: 'exclude_size_range' },
    
    // Resume notice
    { sel: '#resumeNotice b:contains("interrompue")', text: 'resumed_scan_title' },
    { sel: '#resumeBtn', text: 'resume', wrap: true },
    { sel: '#ignoreResumeBtn', text: 'ignore_resume', wrap: true },
    
    // Buttons
    { sel: '#addPath', text: 'add_btn', wrap: true },
    { sel: '#sfSave:contains("Enregistrer")', text: 'save_btn' },
    { sel: '#findDuplicates:contains("Chercher")', text: 'search_btn', wrap: true },
    { sel: '#resetF:contains("Réinitialiser")', text: 'reset_filters' },
    
    // Table headers - done dynamically in init
  ];

  // Mapping de textes français vers clés i18n pour complétion
  const TEXT_TO_KEY_MAP = {
    // Buttons and labels
    'Affichage': 'show',
    'Colonnes': 'columns_btn',
    'Ajouter': 'add_btn',
    'Parcourir': 'browse_folder',
    'Enregistrer': 'save_btn',
    'Chercher': 'search_btn',
    'Effacer': 'clear_btn',
    'Réinitialiser': 'reset_filters',
    'Reprendre': 'resume',
    'Ignorer': 'ignore_resume',
    
    // Sections
    'Filtres enregistrés': 'saved_filters_lbl',
    'Recherche rapide': 'quick_search_lbl',
    'Taille min / max': 'size_range_lbl',
    'Type / Extension': 'type_ext_lbl',
    'Date de modification': 'mod_date_range',
    'Catégorie et élément': 'category_item',
    'Recherche de doublons': 'dup_search',
    'Masquer le système': 'hide_system_files',
    
    // Exclusions
    'Chemins et types': 'paths_types_hdr',
    'Chemins à ignorer': 'paths_ignore_hdr',
    'Extensions à ignorer': 'ext_ignore_hdr',
    'Période et taille': 'period_size_hdr',
    'Exclure modifiés entre': 'exclude_modified_between',
    'Ignorer hors taille': 'exclude_size_range',
    'Ignorer le système': 'exclude_system_checkbox',
    
    // Resume
    'Analyse interrompue sauvegardée': 'resumed_scan_title',
    
    // Misc
    'Aucun filtre actif.': 'no_active_filters',
    'Chercher dans tout le scan': 'search_whole_scan',
    'Mêmes valeurs sur les critères cochés.': 'dup_criteria_hint',
    'Même nom': 'dup_same_name',
    'Même taille': 'dup_same_size',
    'Même date de création': 'dup_same_created',
    'Même date de modification': 'dup_same_modified',
    'Même type (extension)': 'dup_same_type',
    'Même catégorie': 'dup_same_owner',
  };

  // Translations additions (for keys not in translations.json)
  const MISSING_TRANSLATIONS = {
    fr: {
      'columns_btn': 'Colonnes',
      'add_btn': 'Ajouter',
      'browse_folder': 'Parcourir',
      'save_btn': 'Enregistrer',
      'search_btn': 'Chercher',
      'clear_btn': 'Effacer',
      'ignore_resume': 'Ignorer',
      'saved_filters_lbl': 'Filtres enregistrés',
      'quick_search_lbl': 'Recherche rapide',
      'size_range_lbl': 'Taille min / max',
      'type_ext_lbl': 'Type / Extension',
      'mod_date_range': 'Date de modification',
      'category_item': 'Catégorie et élément',
      'dup_search': 'Recherche de doublons',
      'hide_system_files': 'Masquer le système',
      'paths_types_hdr': 'Chemins et types',
      'paths_ignore_hdr': 'Chemins à ignorer',
      'ext_ignore_hdr': 'Extensions à ignorer',
      'period_size_hdr': 'Période et taille',
      'exclude_modified_between': 'Exclure modifiés entre',
      'exclude_size_range': 'Ignorer hors taille',
      'exclude_system_checkbox': 'Ignorer le système',
      'resumed_scan_title': 'Analyse interrompue sauvegardée',
      'no_active_filters': 'Aucun filtre actif.',
      'search_whole_scan': 'Chercher dans tout le scan',
      'dup_criteria_hint': 'Mêmes valeurs sur les critères cochés.',
      'dup_same_name': 'Même nom',
      'dup_same_size': 'Même taille',
      'dup_same_created': 'Même date de création',
      'dup_same_modified': 'Même date de modification',
      'dup_same_type': 'Même type (extension)',
      'dup_same_owner': 'Même catégorie',
      'multi_disk_hdr': 'Scanner plusieurs disques',
      'scan_sel_btn': 'Scanner la sélection',
      'commands_btn': 'Commandes',
      'a11y_btn': 'Accessibilité',
      'local_badge': 'TRAITEMENT LOCAL',
      'analyses_btn': 'Analyses',
      'disks_btn': 'Disques',
      'free_space_btn': 'Libérer de l\'espace',
      'total_space_lbl': 'Espace total',
      'in_view_lbl': 'Dans la vue',
      'browse_btn': 'Parcourir…',
      'analyze_btn': 'Analyser',
      'sidebar_toggle_filters': 'Filtres',
    },
    en: {
      'columns_btn': 'Columns',
      'add_btn': 'Add',
      'browse_folder': 'Browse',
      'save_btn': 'Save',
      'search_btn': 'Search',
      'clear_btn': 'Clear',
      'ignore_resume': 'Ignore',
      'saved_filters_lbl': 'Saved filters',
      'quick_search_lbl': 'Quick search',
      'size_range_lbl': 'Min / Max size',
      'type_ext_lbl': 'Type / Extension',
      'mod_date_range': 'Modification date',
      'category_item': 'Category and item',
      'dup_search': 'Duplicate search',
      'hide_system_files': 'Hide system files',
      'paths_types_hdr': 'Paths and types',
      'paths_ignore_hdr': 'Paths to ignore',
      'ext_ignore_hdr': 'Extensions to ignore',
      'period_size_hdr': 'Period and size',
      'exclude_modified_between': 'Exclude modified between',
      'exclude_size_range': 'Exclude size range',
      'exclude_system_checkbox': 'Exclude system',
      'resumed_scan_title': 'Interrupted scan saved',
      'no_active_filters': 'No active filters.',
      'search_whole_scan': 'Search whole scan',
      'dup_criteria_hint': 'Same values on checked criteria.',
      'dup_same_name': 'Same name',
      'dup_same_size': 'Same size',
      'dup_same_created': 'Same creation date',
      'dup_same_modified': 'Same modification date',
      'dup_same_type': 'Same type (extension)',
      'dup_same_owner': 'Same category',
      'multi_disk_hdr': 'Scan multiple disks',
      'scan_sel_btn': 'Scan selection',
      'commands_btn': 'Commands',
      'a11y_btn': 'Accessibility',
      'local_badge': 'LOCAL PROCESSING',
      'analyses_btn': 'Scans',
      'disks_btn': 'Disks',
      'free_space_btn': 'Free up space',
      'total_space_lbl': 'Total space',
      'in_view_lbl': 'In view',
      'browse_btn': 'Browse…',
      'analyze_btn': 'Analyze',
      'sidebar_toggle_filters': 'Filters',
    },
    ar: {
      'columns_btn': 'الأعمدة',
      'add_btn': 'إضافة',
      'browse_folder': 'تصفح',
      'save_btn': 'حفظ',
      'search_btn': 'بحث',
      'clear_btn': 'مسح',
      'ignore_resume': 'تجاهل',
      'saved_filters_lbl': 'الفلاتر المحفوظة',
      'quick_search_lbl': 'بحث سريع',
      'size_range_lbl': 'الحجم الأدنى / الأقصى',
      'type_ext_lbl': 'النوع / الامتداد',
      'mod_date_range': 'تاريخ التعديل',
      'category_item': 'الفئة والعنصر',
      'dup_search': 'بحث المكررات',
      'hide_system_files': 'إخفاء ملفات النظام',
      'paths_types_hdr': 'المسارات والأنواع',
      'paths_ignore_hdr': 'المسارات المتجاهلة',
      'ext_ignore_hdr': 'الامتدادات المتجاهلة',
      'period_size_hdr': 'الفترة والحجم',
      'exclude_modified_between': 'استبعاد المعدلة بين',
      'exclude_size_range': 'استبعاد نطاق الحجم',
      'exclude_system_checkbox': 'استبعاد النظام',
      'resumed_scan_title': 'تحليل متوقف محفوظ',
      'no_active_filters': 'لا توجد فلاتر نشطة.',
      'search_whole_scan': 'البحث في التحليل بالكامل',
      'dup_criteria_hint': 'قيم متطابقة على المعايير المحددة.',
      'dup_same_name': 'نفس الاسم',
      'dup_same_size': 'نفس الحجم',
      'dup_same_created': 'نفس تاريخ الإنشاء',
      'dup_same_modified': 'نفس تاريخ التعديل',
      'dup_same_type': 'نفس النوع (الامتداد)',
      'dup_same_owner': 'نفس الفئة',
      'multi_disk_hdr': 'تحليل أقراص متعددة',
      'scan_sel_btn': 'تحليل المحدد',
      'commands_btn': 'الأوامر',
      'a11y_btn': 'إمكانية الوصول',
      'local_badge': 'معالجة محلية',
      'analyses_btn': 'التحليلات',
      'disks_btn': 'الأقراص',
      'free_space_btn': 'تحرير المساحة',
      'total_space_lbl': 'المساحة الإجمالية',
      'in_view_lbl': 'في العرض',
      'browse_btn': 'تصفح…',
      'analyze_btn': 'تحليل',
      'sidebar_toggle_filters': 'الفلاتر',
    },
  };

  // Merge missing translations into window.translations
  function mergeMissingTranslations() {
    if (!window.translations) window.translations = { fr: {}, en: {}, ar: {} };
    
    for (const lang of ['fr', 'en', 'ar']) {
      Object.assign(window.translations[lang], MISSING_TRANSLATIONS[lang]);
    }
  }

  // Add data-i18n to elements by text content
  function addI18nByText() {
    document.querySelectorAll('button, label, h4, h5, summary, span.fl, .mh, .hint').forEach((el) => {
      if (el.hasAttribute('data-i18n')) return;
      
      const text = el.textContent.trim();
      const key = TEXT_TO_KEY_MAP[text];
      
      if (key) {
        el.setAttribute('data-i18n', key);
      }
    });
  }

  // Add data-i18n to specific buttons by wrapping text nodes
  function wrapButtonTexts() {
    // Buttons Affichage/Colonnes
    const viewBtn = document.querySelector('button[data-pop="m-view"]');
    if (viewBtn && !viewBtn.querySelector('[data-i18n]')) {
      const nodes = Array.from(viewBtn.childNodes);
      nodes.forEach((node) => {
        if (node.nodeType === 3 && node.textContent.trim() === 'Affichage') {
          const span = document.createElement('span');
          span.setAttribute('data-i18n', 'show');
          span.textContent = node.textContent.trim();
          node.replaceWith(span);
        }
      });
    }
    
    const colsBtn = document.querySelector('button[data-pop="m-cols"]');
    if (colsBtn && !colsBtn.querySelector('[data-i18n]')) {
      const nodes = Array.from(colsBtn.childNodes);
      nodes.forEach((node) => {
        if (node.nodeType === 3 && node.textContent.trim() === 'Colonnes') {
          const span = document.createElement('span');
          span.setAttribute('data-i18n', 'columns_btn');
          span.textContent = node.textContent.trim();
          node.replaceWith(span);
        }
      });
    }
  }

  // Setup sidebar toggle for mobile
  function setupSidebarToggle() {
    // Create toggle button
    const toggleBtn = document.createElement('button');
    toggleBtn.className = 'sidebar-toggle';
    toggleBtn.setAttribute('aria-label', 'Toggle filters');
    toggleBtn.innerHTML = `
      <svg><use href="#i-sliders"/></svg>
      <span class="badge" id="sidebarBadge">0</span>
    `;
    
    // Create overlay
    const overlay = document.createElement('div');
    overlay.className = 'sidebar-overlay';
    
    document.body.appendChild(toggleBtn);
    document.body.appendChild(overlay);
    
    const sidebar = document.querySelector('.sidebar');
    if (!sidebar) return;
    
    // Initial state
    if (window.innerWidth <= 900) {
      sidebar.classList.add('collapsed');
    }
    
    // Toggle handler
    function toggleSidebar() {
      sidebar.classList.toggle('collapsed');
      overlay.classList.toggle('show');
      
      if (!sidebar.classList.contains('collapsed')) {
        // Focus first focusable element in sidebar
        const firstInput = sidebar.querySelector('input, button, select');
        if (firstInput) firstInput.focus();
      }
    }
    
    toggleBtn.addEventListener('click', toggleSidebar);
    overlay.addEventListener('click', toggleSidebar);
    
    // Update badge with active filter count
    function updateBadge() {
      const chips = document.querySelectorAll('#chips .chip:not(.clr)');
      const count = chips.length;
      const badge = document.getElementById('sidebarBadge');
      if (badge) {
        badge.textContent = count;
        badge.hidden = count === 0;
      }
      
      // Update toggle label
      const lang = document.documentElement.lang || 'fr';
      const filterText = window.translations?.[lang]?.['sidebar_toggle_filters'] || 'Filtres';
      toggleBtn.setAttribute('aria-label', `${filterText} (${count})`);
    }
    
    // Observe changes to chips
    const chipsContainer = document.getElementById('chips');
    if (chipsContainer) {
      const observer = new MutationObserver(updateBadge);
      observer.observe(chipsContainer, { childList: true, subtree: true });
      updateBadge();
    }
    
    // Auto-close on filter apply (mobile)
    const applyBtn = document.getElementById('applyF');
    if (applyBtn) {
      applyBtn.addEventListener('click', () => {
        if (window.innerWidth <= 900 && !sidebar.classList.contains('collapsed')) {
          setTimeout(toggleSidebar, 300);
        }
      });
    }
    
    // Handle resize
    window.addEventListener('resize', () => {
      if (window.innerWidth > 900) {
        sidebar.classList.remove('collapsed');
        overlay.classList.remove('show');
      }
    });
  }

  // Setup treemap/heatmap resize observers
  function setupResizeObservers() {
    // Treemap
    const treemapContainer = document.getElementById('v-treemap');
    if (treemapContainer && window.ResizeObserver) {
      const observer = new ResizeObserver(() => {
        // Trigger treemap recalculation if visible
        if (!treemapContainer.hidden && typeof window.renderTreemapView === 'function') {
          debounce(() => window.renderTreemapView(), 300)();
        }
      });
      observer.observe(treemapContainer);
    }
    
    // Heatmap
    const heatmapContainer = document.getElementById('v-heatmap');
    if (heatmapContainer && window.ResizeObserver) {
      const observer = new ResizeObserver(() => {
        // Trigger heatmap recalculation if visible
        if (!heatmapContainer.hidden && typeof window.renderHeatmapView === 'function') {
          debounce(() => window.renderHeatmapView(), 300)();
        }
      });
      observer.observe(heatmapContainer);
    }
  }

  // Simple debounce
  function debounce(fn, delay) {
    let timer;
    return function (...args) {
      clearTimeout(timer);
      timer = setTimeout(() => fn.apply(this, args), delay);
    };
  }

  // Initialize
  function init() {
    mergeMissingTranslations();
    addI18nByText();
    wrapButtonTexts();
    setupSidebarToggle();
    setupResizeObservers();
    
    // Trigger translatePage if available
    if (typeof window.translatePage === 'function') {
      window.translatePage();
    }
    
    console.log('[i18n-complete] Initialization complete');
  }

  // Run after DOM loaded
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
