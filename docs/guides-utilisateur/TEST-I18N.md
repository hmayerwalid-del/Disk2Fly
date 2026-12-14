# Test d'internationalisation Disk2Fly

## Instructions de test

1. **Lancer l'application** : Double-cliquer sur `Lancer-Disk2Fly.bat`
2. **Ouvrir dans le navigateur** : http://127.0.0.1:8765
3. **Basculer entre les langues** : Utiliser le sélecteur en haut à droite

## Checklist de vérification

### Éléments principaux
- [ ] Titre application
- [ ] Sous-titre hero
- [ ] Bouton "Lancer l'analyse"
- [ ] Boutons Pause/Reprendre/Arrêter

### Barre d'outils
- [ ] Bouton "Affichage" (show_menu_header)
- [ ] Bouton "Colonnes" (columns_menu_header)
- [ ] Input recherche placeholder

### Filtres (sidebar)
- [ ] Titre "Filtres"
- [ ] Labels des champs (Nom, Taille min/max, Type, etc.)
- [ ] Bouton "Appliquer"
- [ ] Bouton "Réinitialiser"

### Exclusions
- [ ] Titre "Exclusions"
- [ ] Labels (Chemins à ignorer, Extensions, etc.)
- [ ] Checkbox "Ignorer le système"

### Tabs/Onglets (13 vues)
- [ ] Dashboard
- [ ] Doublons
- [ ] Nettoyage
- [ ] Plus gros éléments
- [ ] Changements
- [ ] Treemap
- [ ] Extensions
- [ ] Système/utilisateur
- [ ] Par période
- [ ] Par taille
- [ ] Favoris
- [ ] Heatmap
- [ ] (13ème tab si existant)

### Menu saved-scans (#m-saved)
- [ ] Titre menu
- [ ] Boutons actions (Charger, Supprimer, Partager)
- [ ] Labels colonnes (Date, Fichiers, Taille, etc.)
- [ ] Bouton "Nettoyer anciennes (>7j)"

### Modales/Dialogues
- [ ] Dialogue confirmation suppression
- [ ] Dialogue comparaison
- [ ] Dialogue refresh summary
- [ ] Boutons Annuler/Confirmer/Fermer

### Messages dynamiques
- [ ] Messages toast (succès, erreur, warning)
- [ ] Messages status (#ptxt, #stxt)
- [ ] Indicateur "Disque X/Y"

## Langues à tester

### Français (fr)
- Langue par défaut
- Tous les libellés doivent être en français

### English (en)
- Basculer vers EN
- Vérifier que TOUS les libellés passent en anglais
- **Problèmes potentiels** : libellés hardcodés restent en français

### العربية (ar)
- Basculer vers AR
- Vérifier traduction arabe
- Vérifier direction RTL si applicable

## Problèmes connus potentiels

Les libellés suivants POURRAIENT ne pas être traduits (à vérifier) :
- Tri multi-critère
- Certains labels de filtres générés dynamiquement
- Messages d'erreur hardcodés
- Tooltips générés en JS

## Résultats attendus

**État actuel selon l'audit** :
- ✅ 29 data-i18n dans index.html
- ✅ 51 t() calls dans saved-scans-list.js  
- ✅ 260+ clés disponibles dans translations.json (fr/en/ar)
- ✅ createModal helper unifié
- ✅ Responsive <900px et <560px

**Résultat test** :
- Si > 90% des libellés sont traduits → i18n considérée complète
- Si < 90% → liste des libellés manquants à corriger

## Comment signaler un problème

Format :
```
Element: [description de l'élément]
Location: [où dans l'UI]
FR: [texte français]
EN: [ce qui apparaît en anglais - si différent de FR, problème]
AR: [ce qui apparaît en arabe - si différent de FR, problème]
```

Exemple de problème :
```
Element: Bouton dans toolbar
Location: Barre d'outils, à côté de "Affichage"
FR: "Tri multi-critère"
EN: "Tri multi-critère" (❌ NON TRADUIT)
AR: "Tri multi-critère" (❌ NON TRADUIT)
```
