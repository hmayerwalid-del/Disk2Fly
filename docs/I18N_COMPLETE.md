# Documentation I18N Complète - Disk2Fly

## Vue d'ensemble

Disk2Fly dispose d'un système de traduction complet supportant **3 langues** :
- **Français (FR)** - Langue par défaut
- **Anglais (EN)**
- **Arabe (AR)** - Avec support RTL (Right-to-Left)

Le système utilise un fichier central `translations.json` et un module JavaScript `i18n.js` pour gérer les traductions dynamiques.

## Architecture

### Fichiers principaux

1. **translations.json** - Base de données des traductions
   - Localisation : `c:/Users/PCS/Documents/ChatGPT/disque/DiskiFree/Disk2Fly/translations.json`
   - Structure : JSON avec 3 sections (fr, en, ar)
   - Nombre total de clés : **170+ clés traduites**

2. **i18n.js** - Module de gestion des traductions
   - Localisation : `c:/Users/PCS/Documents/ChatGPT/disque/DiskiFree/Disk2Fly/i18n.js`
   - Fonctionnalités :
     - Détection automatique de la langue du navigateur
     - Chargement des traductions depuis l'API
     - Mise à jour dynamique du DOM
     - Support RTL pour l'arabe
     - Persistence dans localStorage

3. **index.html** - Interface utilisateur
   - Utilise les attributs `data-i18n`, `data-i18n-placeholder`, `data-i18n-title`
   - Sélecteur de langue dans l'en-tête

## Catégories de clés de traduction

### 1. Interface générale (app_*)
- `app_title` - Titre de l'application
- `app_subtitle` - Sous-titre
- `local_mode` - Mode de traitement local

### 2. Actions de scan (scan_*, start_*, stop_*, etc.)
- `scan_folder` - Analyser un dossier
- `start_scan` - Lancer l'analyse
- `refresh`, `pause`, `resume`, `stop` - Actions de contrôle
- `scanning` - État en cours

### 3. Onglets de navigation (tab_*)
- `tab_dashboard` - Tableau de bord
- `tab_duplicates` - Doublons
- `tab_cleanup` - Nettoyage
- `tab_top` - Plus gros éléments
- `tab_changes` - Changements
- `tab_treemap` - Treemap
- `tab_extensions` - Extensions
- `tab_owners` - Système/utilisateur
- `tab_periods` - Par période
- `tab_sizes` - Par taille
- `tab_favorites` - Favoris
- `tab_heatmap` - Heatmap

### 4. Filtres et tri (filter_*, sort_*, color_*, size_*)
- `filters` - Filtres
- `reset_filters` - Réinitialiser
- `color_label` - Couleurs
- `color_by_type`, `color_by_size`, `color_by_path`, `color_by_date`
- `size_markers` - Repères de taille
- `size_color_symbol`, `size_color_only`, `size_symbol_only`

### 5. Actions utilisateur (delete_*, export_*, open_*, add_*)
- `delete_selected` - Supprimer la sélection
- `export` - Exporter
- `export_json`, `export_csv` - Types d'export
- `open_location` - Ouvrir l'emplacement
- `add_to_favorites` - Ajouter aux favoris

### 6. Messages et dialogues (confirm_*, message_*, error_*, success_*)
- `confirm_delete_title` - Titre de confirmation
- `confirm_delete_message` - Message de confirmation
- `confirm_delete_warning` - Avertissement
- `message_scan_started`, `message_scan_completed` - Messages de statut
- `error_scan_failed`, `error_delete_failed` - Messages d'erreur
- `success_deleted`, `success_exported` - Messages de succès

### 7. Nettoyage intelligent (cleanup_*, smart_*)
- `smart_cleanup_title` - Titre de l'assistant
- `smart_cleanup_desc` - Description
- `smart_cleanup_btn` - Bouton d'analyse
- `cleanup_caches` - Caches applicatifs
- `cleanup_installers` - Anciens installateurs
- `cleanup_dev_folders` - Dossiers de développement
- `cleanup_old_downloads` - Téléchargements anciens
- `cleanup_temp_videos` - Vidéos temporaires
- `cleanup_large_temp` - Fichiers temporaires volumineux

### 8. Heatmap (heatmap_*)
- `heatmap_title` - Titre Disk Heatmap
- `heatmap_reset` - Réinitialiser

### 9. Favoris (favorites_*)
- `favorites_title` - Titre de la section
- `favorites_subtitle` - Instructions
- `clear_favorites` - Vider les favoris

### 10. Pagination et affichage (pager_*, show_*)
- `show_more` - Afficher plus
- `show_files`, `show_all`, `show_folders` - Options d'affichage
- `pager_groups`, `pager_group` - Pagination

### 11. Tooltips (tooltip_*)
- `tooltip_refresh` - Tooltip pour actualiser
- `tooltip_pause` - Tooltip pour pause
- `tooltip_resume` - Tooltip pour reprendre
- `tooltip_stop` - Tooltip pour arrêter

### 12. Éléments de base (name, path, size, files, folders, etc.)
- `name`, `path`, `type`, `size`
- `files`, `folders`, `errors`
- `modified`, `created`

## Guide d'ajout d'une nouvelle langue

### Étape 1 : Ajouter les traductions dans translations.json

```json
{
  "fr": { ... },
  "en": { ... },
  "ar": { ... },
  "es": {
    "app_title": "Disk2Fly — Analizador de disco",
    "app_subtitle": "Exploración local de archivos",
    ...
  }
}
```

### Étape 2 : Ajouter la langue dans le sélecteur HTML

Dans `index.html`, trouvez le `<select id="langSelector">` et ajoutez :

```html
<select class="lang-selector" id="langSelector">
  <option value="fr">🇫🇷 Français</option>
  <option value="en">🇬🇧 English</option>
  <option value="ar">🇸🇦 العربية</option>
  <option value="es">🇪🇸 Español</option>
</select>
```

### Étape 3 : Configuration RTL (si nécessaire)

Si la langue est RTL (comme l'arabe, l'hébreu, le persan), modifiez `i18n.js` :

```javascript
setLanguage(langCode) {
  // ...
  if (['ar', 'he', 'fa'].includes(langCode)) {
    document.documentElement.setAttribute('dir', 'rtl');
  } else {
    document.documentElement.setAttribute('dir', 'ltr');
  }
  // ...
}
```

### Étape 4 : Tester

1. Ouvrir Disk2Fly
2. Sélectionner la nouvelle langue dans le menu
3. Vérifier que tous les textes sont traduits
4. Vérifier la direction du texte (LTR/RTL)
5. Tester la navigation et les interactions

## Guide d'ajout d'une nouvelle clé de traduction

### Étape 1 : Identifier le besoin

Exemple : Vous ajoutez un nouveau bouton "Comparer" dans l'interface.

### Étape 2 : Choisir un nom de clé

Conventions de nommage :
- Préfixe selon la catégorie : `button_`, `tab_`, `message_`, `error_`, etc.
- Nom descriptif en snake_case
- Exemple : `button_compare`

### Étape 3 : Ajouter dans translations.json

```json
{
  "fr": {
    ...
    "button_compare": "Comparer"
  },
  "en": {
    ...
    "button_compare": "Compare"
  },
  "ar": {
    ...
    "button_compare": "قارن"
  }
}
```

### Étape 4 : Utiliser dans le HTML

#### Pour du texte statique :
```html
<button data-i18n="button_compare">Comparer</button>
```

#### Pour un placeholder :
```html
<input data-i18n-placeholder="search_placeholder" placeholder="Rechercher...">
```

#### Pour un tooltip :
```html
<button data-i18n-title="tooltip_compare" title="Comparer deux dossiers">
  <span data-i18n="button_compare">Comparer</span>
</button>
```

### Étape 5 : Utiliser dans le JavaScript

```javascript
// Obtenir une traduction
const text = i18n.t('button_compare', 'Comparer');

// Avec remplacement de variables
const message = i18n.t('delete_selected_items', 'Supprimer {count} éléments')
  .replace('{count}', selectedCount);
```

### Étape 6 : Vérifier

1. Lancer l'application
2. Basculer entre les langues
3. Vérifier que le nouveau texte est traduit dans toutes les langues

## Support RTL (Right-to-Left)

### Configuration automatique

Le module `i18n.js` gère automatiquement le RTL pour l'arabe :

```javascript
if (langCode === 'ar') {
  document.documentElement.setAttribute('dir', 'rtl');
  document.documentElement.setAttribute('lang', 'ar');
} else {
  document.documentElement.setAttribute('dir', 'ltr');
  document.documentElement.setAttribute('lang', langCode);
}
```

### CSS pour RTL

Les styles CSS s'adaptent automatiquement grâce à :

1. **Propriétés logiques CSS** : `margin-inline-start`, `padding-inline-end`
2. **Sélecteurs RTL** : `[dir="rtl"] .element { ... }`
3. **Flexbox et Grid** : S'inversent automatiquement en RTL

Exemple dans le CSS :
```css
/* Général (LTR) */
.button {
  margin-left: 10px;
}

/* RTL */
[dir="rtl"] .button {
  margin-left: 0;
  margin-right: 10px;
}
```

### Éléments à vérifier en RTL

- ✅ Alignement du texte (droite → gauche)
- ✅ Position des icônes (après le texte au lieu d'avant)
- ✅ Navigation (tabs, breadcrumbs)
- ✅ Flèches et indicateurs de direction
- ✅ Formulaires et champs de saisie
- ✅ Menus déroulants

## Bonnes pratiques

### 1. Toujours utiliser des clés

❌ **Mauvais :**
```html
<button>Supprimer</button>
```

✅ **Bon :**
```html
<button data-i18n="delete">Supprimer</button>
```

### 2. Nommer les clés de manière cohérente

- `app_*` - Application générale
- `tab_*` - Onglets
- `button_*` - Boutons
- `message_*` - Messages informatifs
- `error_*` - Messages d'erreur
- `success_*` - Messages de succès
- `confirm_*` - Dialogues de confirmation
- `tooltip_*` - Tooltips

### 3. Éviter les traductions littérales

❌ **Littéral :**
```json
"error_network": "Network error" (EN)
```

✅ **Naturel :**
```json
"error_network": "Could not connect to the server" (EN)
```

### 4. Prévoir les variables dynamiques

```json
"delete_selected_items": "Supprimer {count} élément(s) sélectionné(s)"
```

### 5. Tester toutes les langues

Après chaque ajout :
1. Basculer en FR
2. Basculer en EN
3. Basculer en AR (vérifier RTL)

## API JavaScript

### Méthodes disponibles

#### `i18n.t(key, fallback)`
Obtient une traduction pour une clé.

```javascript
const title = i18n.t('app_title', 'Disk2Fly');
```

#### `i18n.setLanguage(langCode)`
Change la langue de l'interface.

```javascript
i18n.setLanguage('en');
```

#### `i18n.getCurrentLanguage()`
Obtient la langue actuelle.

```javascript
const currentLang = i18n.getCurrentLanguage(); // 'fr', 'en', 'ar'
```

#### `i18n.getAvailableLanguages()`
Liste les langues disponibles.

```javascript
const languages = i18n.getAvailableLanguages(); // ['fr', 'en', 'ar']
```

#### `i18n.updateDOM()`
Met à jour tous les éléments avec `data-i18n`.

```javascript
i18n.updateDOM();
```

### Événement `languageChanged`

Écouter les changements de langue :

```javascript
window.addEventListener('languageChanged', (event) => {
  const newLang = event.detail.lang;
  console.log('Langue changée vers:', newLang);
  // Mettre à jour des éléments dynamiques
});
```

## Statistiques actuelles

- **Langues supportées** : 3 (FR, EN, AR)
- **Clés de traduction** : 170+
- **Couverture** : 100% pour les 3 langues
- **Support RTL** : Oui (AR)
- **Détection automatique** : Oui (basée sur le navigateur)
- **Persistence** : localStorage (`disk2fly_lang`)

## Maintenance

### Vérification de la cohérence

Pour vérifier que toutes les langues ont les mêmes clés :

```javascript
// Script de vérification (à exécuter dans la console)
const translations = /* charger translations.json */;
const keys = {
  fr: Object.keys(translations.fr),
  en: Object.keys(translations.en),
  ar: Object.keys(translations.ar)
};

// Vérifier les clés manquantes
keys.fr.forEach(key => {
  if (!keys.en.includes(key)) console.warn('EN manque:', key);
  if (!keys.ar.includes(key)) console.warn('AR manque:', key);
});
```

### Mise à jour des traductions

1. Identifier les nouvelles fonctionnalités
2. Ajouter les clés dans translations.json (3 langues)
3. Mettre à jour le HTML avec `data-i18n`
4. Tester dans les 3 langues
5. Commit et déploiement

## Dépannage

### Problème : Traductions non appliquées

**Solution :**
1. Vérifier que `i18n.js` est chargé avant les autres scripts
2. Vérifier que `translations.json` est accessible via l'API
3. Ouvrir la console et vérifier les erreurs

### Problème : RTL ne fonctionne pas

**Solution :**
1. Vérifier que `dir="rtl"` est appliqué sur `<html>`
2. Vérifier les styles CSS pour le support RTL
3. Tester dans un navigateur récent

### Problème : Clé non traduite

**Solution :**
1. Vérifier que la clé existe dans `translations.json`
2. Vérifier l'orthographe de la clé
3. Vérifier que `data-i18n="key"` est correctement défini
4. Recharger la page (Ctrl+F5)

## Ressources

- **Fichier de traductions** : `translations.json`
- **Module I18N** : `i18n.js`
- **Interface** : `index.html`
- **API Flask** : `/api/translations`

## Conclusion

Le système I18N de Disk2Fly est complet, robuste et facile à étendre. Avec 170+ clés traduites en 3 langues et un support RTL complet, l'application offre une expérience multilingue de qualité professionnelle.

Pour toute question ou amélioration, référez-vous à cette documentation ou consultez le code source des fichiers `i18n.js` et `translations.json`.
