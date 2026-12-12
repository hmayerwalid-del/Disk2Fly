# Guide de Design - Disk2Fly Interface

## 🎨 Philosophie de Design

Cette interface suit les principes de **Material Design** et **Glassmorphism**, avec une touche de **Neumorphism** pour les cartes.

## 📐 Anatomie de l'Interface

### 1. Hero Section Unifiée

```
┌─────────────────────────────────────────────┐
│ [Hero Unifié - Dégradé violet/rouge]       │
├─────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────┐ │
│ │ Header (semi-transparent + flou)        │ │
│ │ [Logo] [Titre] [Badge] [Langue]        │ │
│ └─────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────┐ │
│ │ Contenu Principal                       │ │
│ │ [Titre] [Description] [Actions]        │ │
│ └─────────────────────────────────────────┘ │
└─────────────────────────────────────────────┘
```

**Caractéristiques :**
- Dégradé : 112° (violet → rouge)
- Header : backdrop-filter blur(10px)
- Border-radius : 16px
- Box-shadow : profonde

### 2. Scan Card

```
┌─────────────────────────────────────────────┐
│ [Input Path] [Nouveau scan] [Update] [Pause]│
└─────────────────────────────────────────────┘
```

**Caractéristiques :**
- Border-top : 4px solid primary
- Background : dégradé léger
- Grid : 1fr auto auto auto

### 3. Stats Cards

```
┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐
│Files │ │Folder│ │Space │ │ View │
│1.3M  │ │364K  │ │203Go │ │  0   │
└──────┘ └──────┘ └──────┘ └──────┘
```

**Caractéristiques :**
- Dégradés distincts par type
- Pseudo-élément ::after (cercle décoratif)
- Hover : translateY(-2px)

### 4. Layout Principal

```
┌────────┬───────────────────────────────┐
│Sidebar │ Content Area                  │
│        ├───────────┬───────────────────┤
│Filtres │ Fichiers  │ Dossiers         │
│        │           │                   │
└────────┴───────────┴───────────────────┘
```

**Caractéristiques :**
- Grid : 280px 1fr
- Border-left : 5px solid primary
- Splitter redimensionnable

## 🎨 Système de Couleurs

### Palette Principale

```css
/* Rouge/Violet (Thème principal) */
--primary: #a4373a       /* Actions principales */
--primary-dark: #7c2d65  /* Hover states */
--primary-light: #cf5e58 /* Accents légers */
--secondary: #682b79     /* Éléments secondaires */

/* Vert (Accent) */
--accent: #17795b        /* État de succès */

/* Neutres */
--white: #ffffff
--bg-light: #f2edff      /* Fond général */
--text-dark: #17152b     /* Texte principal */
--text-muted: #60647a    /* Texte secondaire */
--border: #d5d0e7        /* Bordures */
```

### Dégradés Stats

```css
/* Fichiers - Vert menthe */
background: linear-gradient(130deg, #dcf8ec, #bcebd7);

/* Dossiers - Bleu ciel */
background: linear-gradient(130deg, #e3f2ff, #c5e2ff);

/* Espace - Orange doux */
background: linear-gradient(130deg, #fff1d9, #ffdda9);

/* Vue - Violet pâle */
background: linear-gradient(130deg, #f2e9ff, #ddcbff);
```

### Suggestions de Modernisation

**Option 1 : Palette Monochrome Bleue**
```css
--primary: #2563eb       /* Bleu moderne */
--primary-dark: #1e40af
--primary-light: #60a5fa
--accent: #10b981        /* Vert émeraude */
--bg: #f8fafc
```

**Option 2 : Palette Dark Mode**
```css
--primary: #818cf8       /* Indigo clair */
--bg-dark: #0f172a       /* Fond sombre */
--surface: #1e293b       /* Surfaces */
--text-light: #f1f5f9    /* Texte clair */
```

**Option 3 : Palette Gradient Moderne**
```css
--gradient-1: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
--gradient-2: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
--gradient-3: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
```

## 📏 Typographie

### Hiérarchie Actuelle

```css
/* Titres */
H1 : 16px / 800 (Brand)
H2 : 28px / 800 (Hero)
H3 : 14px / 800 (Sections)

/* Corps */
Body : 14px / 400
Label : 10-11px / 700 (uppercase)
Badge : 11px / 700

/* Monospace */
Values : 12-24px / 800
```

### Suggestions d'Amélioration

**Option 1 : Google Fonts**
```css
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
font-family: 'Inter', sans-serif;
```

**Option 2 : System Fonts**
```css
font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', 'Cantarell', sans-serif;
```

**Option 3 : Pairing**
```css
/* Titres */
font-family: 'Montserrat', sans-serif;
/* Corps */
font-family: 'Open Sans', sans-serif;
```

## 📐 Espacements

### Système Actuel (8px base)

```css
/* Gaps */
gap: 12px;  /* Éléments liés */
gap: 16px;  /* Sections */
gap: 20px;  /* Blocs majeurs */

/* Padding */
padding: 10px;   /* Compact */
padding: 16px;   /* Standard */
padding: 24px;   /* Généreux */

/* Margin */
margin: 12px;    /* Séparation légère */
margin: 20px;    /* Séparation claire */
```

### Suggestions d'Amélioration

**Option : Scale 4px (plus précis)**
```css
--space-1: 4px;
--space-2: 8px;
--space-3: 12px;
--space-4: 16px;
--space-5: 20px;
--space-6: 24px;
--space-8: 32px;
--space-10: 40px;
```

## 🎭 Effets Visuels

### Ombres Actuelles

```css
/* Principale */
--shadow: 0 10px 28px rgba(48, 32, 87, 0.18);

/* Variantes */
box-shadow: 0 4px 16px rgba(48, 32, 87, 0.1);  /* Légère */
box-shadow: 0 7px 20px rgba(48, 32, 87, 0.12); /* Moyenne */
box-shadow: 0 8px 24px rgba(120, 48, 92, 0.25); /* Forte */
```

### Suggestions d'Amélioration

**Ombres Modernes (inspirées Material)**
```css
--shadow-sm: 0 1px 3px rgba(0,0,0,0.12), 0 1px 2px rgba(0,0,0,0.24);
--shadow-md: 0 3px 6px rgba(0,0,0,0.15), 0 2px 4px rgba(0,0,0,0.12);
--shadow-lg: 0 10px 20px rgba(0,0,0,0.15), 0 3px 6px rgba(0,0,0,0.10);
--shadow-xl: 0 15px 25px rgba(0,0,0,0.15), 0 5px 10px rgba(0,0,0,0.05);
```

### Effets Glassmorphism

```css
/* Header Hero */
background: rgba(255, 255, 255, 0.1);
backdrop-filter: blur(10px);
border: 1px solid rgba(255, 255, 255, 0.15);
```

**Variantes**
```css
/* Verre léger */
backdrop-filter: blur(5px) saturate(150%);

/* Verre intense */
backdrop-filter: blur(20px) saturate(180%);
```

## 🎬 Animations

### Transitions Actuelles

```css
/* Standard */
transition: all 0.2s ease;

/* Hover Cards */
transform: translateY(-2px);
box-shadow: enhanced;
```

### Suggestions d'Amélioration

**Courbes d'accélération**
```css
/* Material Design */
transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

/* iOS Native */
transition: all 0.3s cubic-bezier(0.36, 0.66, 0.04, 1);

/* Bounce */
transition: all 0.4s cubic-bezier(0.68, -0.55, 0.265, 1.55);
```

**Animations avancées**
```css
/* Entrée en fondu */
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(20px); }
    to { opacity: 1; transform: translateY(0); }
}

/* Pulsation */
@keyframes pulse {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.05); }
}
```

## 📱 Responsive Design

### Breakpoints Actuels

```css
/* Desktop : par défaut */
/* Tablette */
@media (max-width: 900px) { ... }
/* Mobile */
@media (max-width: 580px) { ... }
```

### Suggestions d'Amélioration

**Breakpoints Standard**
```css
/* Mobile S */
@media (max-width: 375px) { ... }
/* Mobile M */
@media (max-width: 425px) { ... }
/* Mobile L */
@media (max-width: 768px) { ... }
/* Tablette */
@media (max-width: 1024px) { ... }
/* Desktop */
@media (min-width: 1025px) { ... }
```

## 🎯 Checklist de Redesign

### Niveau 1 : Rapide (1-2h)
- [ ] Changer la palette de couleurs
- [ ] Ajuster les espacements
- [ ] Modifier les border-radius
- [ ] Améliorer les ombres

### Niveau 2 : Moyen (3-5h)
- [ ] Implémenter une nouvelle typographie
- [ ] Créer des animations fluides
- [ ] Améliorer le responsive
- [ ] Ajouter des micro-interactions

### Niveau 3 : Avancé (6-10h)
- [ ] Créer un mode sombre
- [ ] Implémenter des thèmes
- [ ] Ajouter des illustrations SVG
- [ ] Créer des transitions de page

## 💡 Inspirations

### Sites de Référence
- **Dribbble** : https://dribbble.com/tags/dashboard
- **Behance** : https://www.behance.net/search/projects?search=file+manager
- **Awwwards** : https://www.awwwards.com/websites/dashboard/

### Design Systems
- **Material Design 3** : https://m3.material.io/
- **Fluent 2** : https://fluent2.microsoft.design/
- **Carbon Design** : https://carbondesignsystem.com/

### Palettes
- **Coolors** : https://coolors.co/
- **Adobe Color** : https://color.adobe.com/
- **Paletton** : https://paletton.com/

---

**Bon redesign ! 🎨✨**
