# Correction de l'alignement des statistiques

## Problème résolu
Les trois cartes principales (FICHIERS, DOSSIERS, ESPACE TOTAL) sont alignées sur la même ligne, tandis que "DANS LA VUE" est placée seule sur la ligne suivante.

## Modifications apportées

### 1. Grille à 3 colonnes (`.stats`)
**Fichier :** `index.html`

```css
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:16px 0}
```

### 2. Positionnement de la 4ème carte (`.accent-d`)
```css
.accent-d{border-top:3px solid #9b85be;grid-column:1}
```

## Disposition finale

**Ligne 1 :**
- 🗂️ FICHIERS (486 260)
- 📁 DOSSIERS (185 122)
- 💾 ESPACE TOTAL (65,9 Go)

**Ligne 2 :**
- 👁️ DANS LA VUE (0)

## Résultat
✅ Les 3 cartes principales sont alignées horizontalement sur la même ligne
✅ La carte "DANS LA VUE" est isolée sur la ligne suivante
✅ Design cohérent et équilibré

## Pour voir les changements
Rechargez la page avec **Ctrl+F5**

---
**Date :** 2024
**Interface :** Disk2Fly - Analyseur de disque
