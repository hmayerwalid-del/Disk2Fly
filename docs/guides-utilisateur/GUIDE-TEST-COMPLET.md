# Guide de Test Complet - Disk2Fly

**Version** : Post-Phase 2 (Multi-plateforme + Responsive + Theme)  
**Date** : 15 décembre 2024  
**Objectif** : Valider toutes les fonctionnalités après les améliorations majeures

---

## 🎯 Résumé des Phases Implémentées

### Phase 1 : Multi-OS Foundation ✅
- Support Windows, Linux, macOS
- Chemins système adaptés par plateforme
- Corbeille native pour chaque OS
- Scripts de lancement (`.bat`, `.sh`, `.command`)

### Phase 2 : Responsive & Theme 🔄 (en cours)
- 5 breakpoints responsive (desktop → mobile)
- CSS variables + dark mode
- Tables → cards sur mobile
- Tailles accessibles (fonts 12px+, boutons 44px+)
- Support RTL amélioré

### Optimisations Performance ✅
- Connection pooling (-70% overhead)
- Cache index.html + gzip (-95%)
- Index database (-90% requêtes)
- get_real_disk_size optimisé (-90%)
- Breadcrumb récursif (-90%)
- HTTP/1.1 keep-alive

### Corrections Bugs ✅
- translations.json path corrigé
- optimizations.py restauré
- README Flask références supprimées
- Python 3.9+ requirement correct

---

## 📱 Test 1 : Responsive Design (Multi-tailles)

### Desktop - 1920x1080
**Navigation** : Chrome/Firefox/Edge  
**Actions** :
- [ ] Ouvrir http://127.0.0.1:8765
- [ ] Vérifier layout complet (sidebar + content)
- [ ] Tous les 14 onglets visibles sans scroll horizontal
- [ ] Treemap occupe tout l'espace disponible
- [ ] Tableaux lisibles, colonnes bien espacées

**Critères de succès** :
- ✅ Aucun élément coupé ou débordant
- ✅ Espacement cohérent
- ✅ Tous les boutons cliquables
- ✅ Textes lisibles (13px minimum)

---

### Tablet - 768x1024 (iPad)
**Navigation** : Mode responsive Chrome DevTools (F12 → Toggle device)  
**Actions** :
- [ ] Réduire viewport à 768px largeur
- [ ] Vérifier adaptation layout
- [ ] Sidebar doit s'adapter ou se replier
- [ ] Tableaux → cards (si implémenté)
- [ ] Navigation bottom bar (si implémenté)

**Critères de succès** :
- ✅ Layout réorganisé pour tablette
- ✅ Touch targets 44px minimum
- ✅ Textes lisibles (12px minimum)
- ✅ Scroll vertical fluide

---

### Mobile - 375x667 (iPhone SE)
**Navigation** : Mode responsive Chrome DevTools  
**Actions** :
- [ ] Réduire viewport à 375px largeur
- [ ] Vérifier mode mobile activé
- [ ] Tables converties en cards
- [ ] Boutons larges et facilement tapables
- [ ] Navigation en bas de l'écran

**Critères de succès** :
- ✅ Tout le contenu accessible
- ✅ Aucun scroll horizontal
- ✅ Boutons 44px+ de hauteur
- ✅ Textes 14px+ sur mobile
- ✅ Cards bien espacées (12px gap)

**Test rotation** :
- [ ] Basculer en mode paysage (667x375)
- [ ] Vérifier que le layout s'adapte
- [ ] Navigation reste accessible

---

## 🎨 Test 2 : Thèmes (Clair/Sombre)

### Mode Clair (Défaut)
**Configuration** : Préférence OS sur mode clair  
**Actions** :
- [ ] Lancer Disk2Fly
- [ ] Vérifier que le mode clair s'affiche
- [ ] Fond : blanc/violet clair (#f7f6ff)
- [ ] Texte : sombre (#1c1850)
- [ ] Boutons : violet (#5b4de0)
- [ ] Navigation dans tous les onglets

**Critères de succès** :
- ✅ Mode clair par défaut
- ✅ Couleurs cohérentes
- ✅ Bon contraste texte/fond (WCAG AA)
- ✅ Aucun flash de couleur au chargement

**Test par onglet** :
- [ ] Dashboard : graphiques lisibles
- [ ] Explorateur : tableau clair
- [ ] Treemap : couleurs distinctes
- [ ] Nettoyage : cartes bien lisibles
- [ ] Doublons : listes claires

---

### Mode Sombre (Opt-in)
**Configuration** : Changer préférence OS vers mode sombre  
**Windows** : Paramètres → Personnalisation → Couleurs → Mode sombre  
**macOS** : Préférences → Général → Apparence → Sombre  
**Linux** : Dépend du DE (GNOME Settings → Apparence)

**Actions** :
- [ ] Changer préférence OS vers sombre
- [ ] Rafraîchir Disk2Fly (F5)
- [ ] Vérifier activation du dark mode
- [ ] Fond : sombre (#1a1625, #251e3a)
- [ ] Texte : clair (#e8e6f0)
- [ ] Boutons : violet adapté
- [ ] Navigation dans tous les onglets

**Critères de succès** :
- ✅ Dark mode activé automatiquement
- ✅ Toutes les couleurs adaptées
- ✅ Pas de blanc éclatant restant
- ✅ Bon contraste en mode sombre (WCAG AA)
- ✅ Graphiques/treemap lisibles

**Test retour mode clair** :
- [ ] Changer préférence OS vers clair
- [ ] Rafraîchir Disk2Fly
- [ ] Vérifier retour au mode clair
- [ ] Aucune couleur sombre résiduelle

---

## 🌍 Test 3 : Internationalisation (3 langues)

### Français (Défaut)
**Actions** :
- [ ] Lancer Disk2Fly
- [ ] Vérifier langue FR par défaut
- [ ] Tous les onglets en français
- [ ] Boutons et labels en français
- [ ] Messages d'erreur en français

**Critères de succès** :
- ✅ Interface 100% en français
- ✅ Aucune clé i18n non traduite (ex: "tab_dashboard")
- ✅ Accents corrects (é, è, à, ç)
- ✅ Pluriels corrects ("1 fichier", "2 fichiers")

---

### English
**Actions** :
- [ ] Cliquer sur sélecteur de langue (en haut à droite)
- [ ] Sélectionner "English"
- [ ] Vérifier basculement immédiat
- [ ] Tous les onglets en anglais
- [ ] Boutons et labels en anglais
- [ ] Notifications en anglais

**Critères de succès** :
- ✅ Interface 100% en anglais
- ✅ Traductions naturelles (pas de Google Translate verbatim)
- ✅ Unités conservées (KB, MB, GB)
- ✅ Dates en format US (MM/DD/YYYY)

**Test changement onglet** :
- [ ] Changer d'onglet (Dashboard → Treemap)
- [ ] Vérifier que la langue reste anglais
- [ ] Recharger page (F5) : langue persistée

---

### العربية (Arabic - RTL)
**Actions** :
- [ ] Cliquer sur sélecteur de langue
- [ ] Sélectionner "العربية"
- [ ] Vérifier basculement RTL (Right-To-Left)
- [ ] `<html dir="rtl">` appliqué
- [ ] Interface miroir horizontalement
- [ ] Texte aligné à droite

**Critères de succès** :
- ✅ Direction RTL activée
- ✅ Sidebar à droite (au lieu de gauche)
- ✅ Texte aligné à droite
- ✅ Icônes côté gauche (inversées)
- ✅ Scroll horizontal inversé (si nécessaire)
- ✅ Chiffres en format arabe ou international

**Test navigation RTL** :
- [ ] Dashboard : graphiques adaptés
- [ ] Treemap : breadcrumb RTL
- [ ] Tableaux : colonnes inversées
- [ ] Boutons : icônes du bon côté

**Test retour LTR** :
- [ ] Basculer vers FR ou EN
- [ ] Vérifier retour direction LTR
- [ ] Layout normal restauré

---

## 🖥️ Test 4 : Multi-plateforme (Windows/Linux/macOS)

### Windows (Test actuel)
**Lancement** :
- [ ] Double-clic sur `Lancer-Disk2Fly.bat`
- [ ] Terminal s'ouvre
- [ ] Message "Disk2Fly démarré sur http://127.0.0.1:8765"
- [ ] Navigateur s'ouvre automatiquement

**Chemins système** :
- [ ] Scanner C:\ (ou autre lecteur)
- [ ] Vérifier exclusions :
  - `C:\Windows` → marqué "système"
  - `C:\Program Files` → marqué "système"
  - `C:\$Recycle.Bin` → ignoré (pas scanné)
  - `C:\ProgramData` → marqué "système"

**Corbeille** :
- [ ] Créer fichier test dans Documents
- [ ] Le scanner dans Disk2Fly
- [ ] Supprimer via interface
- [ ] Vérifier présence dans Corbeille Windows
- [ ] Restaurer depuis Corbeille

**Critères de succès** :
- ✅ Lancement sans erreur
- ✅ Exclusions système correctes
- ✅ Suppression → Corbeille Windows
- ✅ Restauration possible

---

### Linux (Test VM/Dual Boot requis)
**Lancement** :
- [ ] Ouvrir terminal
- [ ] `chmod +x launch.sh` (première fois)
- [ ] `./launch.sh`
- [ ] Navigateur s'ouvre sur http://127.0.0.1:8765

**Chemins système** :
- [ ] Scanner `/home/<user>` ou `/tmp`
- [ ] Vérifier exclusions :
  - `/proc` → ignoré
  - `/sys` → ignoré
  - `/dev` → ignoré
  - `/tmp` → marqué "système" (scannable)
  - `/var` → marqué "système" (scannable)

**Corbeille** :
- [ ] Créer fichier test dans ~/Documents
- [ ] Le scanner dans Disk2Fly
- [ ] Supprimer via interface
- [ ] Vérifier présence dans `~/.local/share/Trash/files/`
- [ ] Restaurer avec `gio trash --restore` ou Nautilus

**Outils requis** :
- `gio` (GNOME) ou `trash-put` (trash-cli)
- Installer si absent : `sudo apt install gvfs-bin` ou `sudo apt install trash-cli`

**Critères de succès** :
- ✅ Lancement sans erreur Python
- ✅ Exclusions /proc, /sys, /dev
- ✅ Suppression → Trash via gio/trash-put
- ✅ Restauration possible

---

### macOS (Test Mac requis)
**Lancement** :
- [ ] Ouvrir Finder
- [ ] Double-clic sur `launch.command`
- [ ] Terminal s'ouvre
- [ ] Message de lancement
- [ ] Safari/Chrome s'ouvre

**Première utilisation** :
```bash
# Terminal
cd /path/to/Disk2Fly
chmod +x launch.command
./launch.command
```

**Chemins système** :
- [ ] Scanner `/Users/<user>` ou `/tmp`
- [ ] Vérifier exclusions :
  - `/System` → ignoré
  - `/Library` → marqué "système"
  - `/Volumes` → ignoré
  - `~/.Trash` → ignoré
  - `/.Spotlight-V100` → ignoré

**Corbeille** :
- [ ] Créer fichier test dans ~/Documents
- [ ] Le scanner dans Disk2Fly
- [ ] Supprimer via interface
- [ ] Vérifier présence dans `~/.Trash/`
- [ ] Restaurer depuis Finder → Trash

**Critères de succès** :
- ✅ Lancement sans erreur
- ✅ Exclusions système macOS
- ✅ Suppression → Finder Trash via osascript
- ✅ Restauration possible depuis Finder

---

## ⚡ Test 5 : Performance (Optimisations appliquées)

### Chargement Initial
**Actions** :
- [ ] Fermer Disk2Fly complètement
- [ ] Vider cache navigateur (Ctrl+Shift+Del)
- [ ] Ouvrir DevTools (F12) → Network
- [ ] Lancer Disk2Fly
- [ ] Mesurer temps chargement

**Métriques attendues** :
- index.html : < 100ms (gzippé, ~40KB au lieu de 249KB)
- Total page load : < 500ms
- DOMContentLoaded : < 200ms

**Vérifications Network** :
- [ ] index.html : Status 200, Content-Encoding: gzip
- [ ] index.html : Size ~40KB (compressed)
- [ ] /api/scans : < 50ms
- [ ] HTTP/1.1 keep-alive actif (Connection: keep-alive)

---

### Chargement Suivant (Cache)
**Actions** :
- [ ] Rafraîchir page (F5)
- [ ] Vérifier Network

**Métriques attendues** :
- index.html : Status 304 Not Modified
- ETag présent dans headers
- Taille transfert : 0 bytes (from cache)
- Total page load : < 100ms

---

### Navigation Treemap
**Actions** :
- [ ] Scanner un dossier (~10,000 fichiers)
- [ ] Aller à l'onglet Treemap
- [ ] Cliquer sur un dossier pour descendre
- [ ] Mesurer temps réponse

**Métriques attendues** :
- Première requête /api/treemap : < 50ms (avec index database)
- Navigation suivante : < 20ms (breadcrumb récursif)
- Rendu SVG : < 100ms
- Fluidité : 60fps (pas de lag)

---

### Plus Gros Éléments
**Actions** :
- [ ] Aller à l'onglet "Plus gros éléments"
- [ ] Mesurer temps chargement

**Métriques attendues** :
- /api/top : < 20ms (avec index entries_size)
- Avant optimisation : 100ms+
- Gain : 80-90%

---

### Scan Performance
**Actions** :
- [ ] Scanner un dossier (~50,000 fichiers)
- [ ] Surveiller throughput (fichiers/s)
- [ ] Mesurer temps total

**Métriques attendues** :
- SSD : 5,000-10,000 fichiers/s
- HDD : 1,000-2,000 fichiers/s
- Pas de freeze interface
- Progression fluide

---

## 🧪 Test 6 : Fonctionnalités Core

### Scan de Dossier
**Actions** :
- [ ] Cliquer sur "Analyser"
- [ ] Choisir dossier : `C:\Users\<user>\Documents` (ou ~/Documents)
- [ ] Lancer scan
- [ ] Vérifier progression (fichiers/s, % avancement)
- [ ] Attendre fin du scan

**Critères de succès** :
- ✅ Scan démarre immédiatement
- ✅ Progression en temps réel
- ✅ Throughput affiché (fichiers/s)
- ✅ ETA affiché (si implémenté)
- ✅ Scan termine sans erreur
- ✅ Dashboard mis à jour

---

### Explorateur de Fichiers
**Actions** :
- [ ] Onglet "Explorateur"
- [ ] Naviguer dans l'arborescence
- [ ] Cliquer sur dossier pour l'ouvrir
- [ ] Remonter avec breadcrumb
- [ ] Trier par taille (descending)
- [ ] Rechercher un fichier (barre de recherche)

**Critères de succès** :
- ✅ Navigation fluide
- ✅ Tri fonctionne
- ✅ Recherche trouve les fichiers
- ✅ Breadcrumb fonctionnel
- ✅ Icônes de type fichier

---

### Treemap (Carte Visuelle)
**Actions** :
- [ ] Onglet "Treemap"
- [ ] Vérifier affichage treemap
- [ ] Cliquer sur un rectangle pour zoomer
- [ ] Hover pour voir tooltip (nom, taille)
- [ ] Breadcrumb pour remonter
- [ ] Changer disposition (menu)

**Critères de succès** :
- ✅ Treemap s'affiche correctement
- ✅ Couleurs cohérentes (par type/taille)
- ✅ Click to zoom fonctionne
- ✅ Tooltip informatif
- ✅ Breadcrumb navigable
- ✅ Layouts disponibles (Squarified au minimum)

---

### Plus Gros Éléments
**Actions** :
- [ ] Onglet "Plus gros éléments"
- [ ] Vérifier liste des 100 plus gros
- [ ] Trier par taille/nom/type
- [ ] Filtrer : fichiers seulement / dossiers seulement
- [ ] Cacher éléments système

**Critères de succès** :
- ✅ Liste affichée rapidement (< 20ms)
- ✅ Tri fonctionne
- ✅ Filtres fonctionnent
- ✅ Tailles correctes affichées
- ✅ Navigation vers fichier dans explorateur

---

### Nettoyage
**Actions** :
- [ ] Onglet "Nettoyage"
- [ ] Vérifier suggestions (temp, cache, downloads)
- [ ] Cocher des éléments à supprimer
- [ ] Cliquer "Supprimer la sélection"
- [ ] Confirmer dans dialog
- [ ] Vérifier suppression

**Critères de succès** :
- ✅ Suggestions pertinentes
- ✅ Confirmation demandée (résumé : nombre + taille)
- ✅ Suppression réussie
- ✅ Notification de succès
- ✅ Bouton "Annuler" présent (si implémenté)
- ✅ Fichiers dans corbeille

---

### Doublons
**Actions** :
- [ ] Onglet "Doublons"
- [ ] Critère : Taille + Nom (ou hash si dispo)
- [ ] Lancer recherche
- [ ] Vérifier groupes de doublons
- [ ] Cocher doublons à supprimer (garder 1)
- [ ] Supprimer sélection

**Critères de succès** :
- ✅ Recherche trouve les doublons
- ✅ Groupés par critère
- ✅ Bouton "Garder le plus récent" fonctionne
- ✅ Suppression sécurisée
- ✅ Espace libéré calculé

---

### Dashboard
**Actions** :
- [ ] Onglet "Dashboard"
- [ ] Vérifier statistiques :
  - Nombre total de fichiers/dossiers
  - Taille totale
  - Répartition par type (graphique)
  - Plus gros dossiers (top 5)
  - Dernière modification

**Critères de succès** :
- ✅ Toutes les stats affichées
- ✅ Graphiques lisibles (camembert/barres)
- ✅ Top 5 pertinent
- ✅ Chiffres cohérents avec scan

**Banner suggestion** (si implémenté) :
- [ ] Vérifier banner "Libérer X Go"
- [ ] Cliquer → redirige vers Nettoyage

---

### Extensions
**Actions** :
- [ ] Onglet "Extensions"
- [ ] Vérifier répartition par type de fichier
- [ ] Trier par taille totale
- [ ] Cliquer sur extension pour voir fichiers

**Critères de succès** :
- ✅ Toutes les extensions listées
- ✅ Tailles cumulées correctes
- ✅ Tri fonctionne
- ✅ Navigation vers fichiers

---

### Recherche Globale
**Actions** :
- [ ] Barre de recherche (Ctrl+K ou champ)
- [ ] Taper nom de fichier
- [ ] Vérifier résultats en temps réel
- [ ] Filtres : type, taille, date
- [ ] Cliquer sur résultat

**Critères de succès** :
- ✅ Recherche instantanée
- ✅ Résultats pertinents
- ✅ Filtres fonctionnent
- ✅ Navigation vers fichier

---

## 🔐 Test 7 : Sécurité

### Token de Sécurité
**Actions** :
- [ ] Ouvrir DevTools → Application → Cookies
- [ ] Vérifier présence du token
- [ ] Tenter requête API sans token (curl ou Postman)
- [ ] Vérifier refus 403

**Critères de succès** :
- ✅ Token généré unique par session
- ✅ Requêtes sans token refusées
- ✅ Token expire à la fermeture serveur

---

### Localhost Seulement
**Actions** :
- [ ] Vérifier que serveur écoute sur 127.0.0.1
- [ ] Tenter accès depuis autre machine réseau
- [ ] Vérifier refus de connexion

**Critères de succès** :
- ✅ Accessible uniquement en local
- ✅ Pas d'exposition réseau
- ✅ Message clair si erreur

---

### Suppression Sécurisée
**Actions** :
- [ ] Supprimer un fichier
- [ ] Vérifier confirmation demandée
- [ ] Vérifier qu'il va à la corbeille (pas suppression définitive)
- [ ] Restaurer depuis corbeille

**Critères de succès** :
- ✅ Confirmation obligatoire
- ✅ Corbeille par défaut
- ✅ Option permanente disponible (env var)

---

## 🐛 Test 8 : Gestion d'Erreurs

### Scan Dossier Inaccessible
**Actions** :
- [ ] Scanner un dossier protégé (ex: `C:\System Volume Information`)
- [ ] Vérifier message d'erreur clair

**Critères de succès** :
- ✅ Erreur affichée (pas de crash)
- ✅ Message explicite
- ✅ Application reste fonctionnelle

---

### Port Déjà Utilisé
**Actions** :
- [ ] Lancer Disk2Fly (port 8765)
- [ ] Lancer une 2e instance
- [ ] Vérifier message d'erreur

**Critères de succès** :
- ✅ Message "Port déjà utilisé"
- ✅ Suggestion de fermer autre instance
- ✅ Pas de crash

---

### Base de Données Corrompue
**Actions** :
- [ ] Fermer Disk2Fly
- [ ] Renommer `disk2fly.sqlite3` en `.backup`
- [ ] Créer fichier vide `disk2fly.sqlite3`
- [ ] Lancer Disk2Fly

**Critères de succès** :
- ✅ Détection erreur base
- ✅ Recréation automatique base vide
- ✅ Application démarre

---

## ✅ Checklist Finale

### Avant de Release
- [ ] Tous les tests passent (sections 1-8)
- [ ] Aucune erreur console (F12)
- [ ] README à jour
- [ ] Documentation complète dans docs/
- [ ] Commits propres et descriptifs
- [ ] Version tag créé (ex: v1.0.0)

### Plateformes Testées
- [ ] Windows 10/11
- [ ] Linux Ubuntu/Debian (VM)
- [ ] macOS (si disponible)

### Navigateurs Testés
- [ ] Chrome/Edge (Chromium)
- [ ] Firefox
- [ ] Safari (macOS)

### Langues Testées
- [ ] Français (défaut)
- [ ] English
- [ ] العربية (Arabic/RTL)

### Thèmes Testés
- [ ] Mode clair (défaut)
- [ ] Mode sombre (prefers-color-scheme)

### Tailles Écran Testées
- [ ] Desktop 1920x1080
- [ ] Laptop 1366x768
- [ ] Tablet 768x1024
- [ ] Mobile 375x667

---

## 📊 Rapport de Test (Template)

```
# Rapport de Test Disk2Fly
Date : __________
Testeur : __________
Version : __________
OS : __________
Navigateur : __________

## Résultats Globaux
- Tests réussis : _____ / _____
- Tests échoués : _____
- Tests bloqués : _____
- Bugs critiques : _____
- Bugs mineurs : _____

## Bugs Trouvés
1. [CRITIQUE/MAJEUR/MINEUR] Description bug
   - Étapes pour reproduire : ...
   - Résultat attendu : ...
   - Résultat observé : ...
   - Screenshot/Log : ...

## Remarques
- ...

## Conclusion
- [ ] Prêt pour production
- [ ] Nécessite corrections
- [ ] Bloqueurs identifiés
```

---

## 🎯 Critères de Réussite Globaux

### Must-Have (Bloquant)
- ✅ Lancement sans erreur sur Windows
- ✅ Scan fonctionnel
- ✅ Navigation explorateur/treemap
- ✅ Suppression → Corbeille
- ✅ Mode clair par défaut lisible
- ✅ Responsive mobile basique

### Should-Have (Haute Priorité)
- ✅ Support Linux/macOS
- ✅ Dark mode fonctionnel
- ✅ 3 langues complètes
- ✅ Performance optimisée
- ✅ Tables → cards mobile

### Nice-to-Have (Souhaitable)
- ⏳ Tab grouping
- ⏳ Layouts treemap alternatifs
- ⏳ Virtual list
- ⏳ SSE pour progression

---

**Note** : Ce guide sera mis à jour après implémentation de chaque phase.

**Prochaine mise à jour** : Après Phase 2 (Responsive & Theme) - ajout tests spécifiques dark mode et breakpoints.
