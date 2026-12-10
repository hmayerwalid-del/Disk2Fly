# Disk2Fly — Analyseur de disque professionnel (version 2.1)

![Disk2Fly — Analyseur de disque](media/i1.png)

## 🌟 Nouveautés version 2.1

### ✨ Multilingue complet (FR/EN/AR)
- 🇫🇷 Français • 🇬🇧 English • 🇸🇦 العربية
- Détection automatique de la langue du navigateur
- Support RTL complet pour l'arabe
- Changement instantané sans rechargement

### 🔍 Filtres instantanés
- Recherche en temps réel dans les résultats
- Filtrage par type : PDF, Images, Vidéos, Audio, etc.
- Performance optimisée (filtrage client-side)
- Badge de comptage dynamique

### 📊 Dashboard graphique amélioré *(bientôt)*
- Graphique en anneau d'espace disque utilisé/libre
- Top 10 des dossiers volumineux avec barres colorées
- Visualisations modernes et animées

**📖 Voir [FEATURES.md](FEATURES.md) pour les détails complets**  
**🚀 Voir [quick-install.md](quick-install.md) pour installer en 3 minutes**

---

## 📋 À propos

Application web **locale** pour explorer un disque ou un dossier et voir ce qui occupe la place.
Python 3.10+ (bibliothèque standard uniquement, SQLite ≥ 3.25), aucune connexion Internet.

## Lancer

Sous Windows : **double-cliquez `Lancer-Disk2Fly.bat`** (démarre le serveur et ouvre le navigateur ; fermer la fenêtre l'arrête).
En ligne de commande :

```powershell
python app.py            # puis ouvrir http://127.0.0.1:8765
python app.py --open     # ouvre aussi le navigateur
python app.py --port 8766 --db D:\autre\index.sqlite3
```

## Apparence

Design repris du modèle de devoir : palette violet et or, cartes en relief avec barre gauche, bandeau d'en-tête en dégradé avec pastille « D2F », onglets en bandeau violet foncé (onglet actif sur fond or), en-têtes de tableau violets, indices à barre dorée, police **Inter** (si installée, sinon Segoe UI) et filigrane diagonal « by HW » en Audiowide (police intégrée à la page). Le design est dans le bloc `<style id="design-devoir">` de `index.html` ; le bloc `<style id="a11y-petit-ecran">` (dernier du `<head>`, il l'emporte sur les précédents) regroupe les jetons de contraste, les anneaux de focus et le tiroir de filtres ; le filigrane est le `<svg class="wm">` en bas de page (le supprimer pour l'enlever).

## Petit écran et clavier

- **Tiroir de filtres sous 1100 px** : le panneau Filtres devient un tiroir à gauche, ouvert par le bouton « Filtres » (un badge indique le nombre de filtres actifs). **Échap**, le fond assombri ou le bouton « Fermer » le referment ; le focus reste dans le tiroir tant qu'il est ouvert et revient au bouton à la fermeture. Au-delà de 1100 px, la disposition à deux colonnes est inchangée.
- **Onglets** : Tab entre dans la rangée d'onglets, puis **←** / **→** passent d'un onglet au suivant (en boucle), **Début** / **Fin** vont au premier / dernier, **Entrée** ou **Espace** ouvre l'onglet choisi. Les flèches ne déplacent pas le curseur de l'Explorateur.
- **Pastilles de filtres actifs** : sous les onglets, chaque filtre appliqué apparaît en pastille ; un clic (ou Entrée) la retire sans ouvrir le tiroir.
- **Barre d'outils sous 760 px** : « Ajouter aux favoris », « Exporter » et « Emplacement » passent dans un menu « Plus ⋯ » (Échap le ferme) ; « Supprimer » reste à part.
- **Onglet dans l'adresse** : l'onglet actif est écrit dans l'URL (`#top`, `#extensions`…) et rétabli au rechargement ; l'adresse l'emporte sur l'onglet mémorisé.
- **Tableau de l'Explorateur** : la case à cocher et la colonne « Nom » restent visibles au défilement horizontal. Barres de défilement aux couleurs du site.
- **Contrastes** : texte ≥ 4,5:1, bordures de champs et anneaux de focus ≥ 3:1 ; `prefers-reduced-motion` supprime les animations du tiroir.
- **Tests navigateur** : `python -m unittest tests.test_front_a11y -v`. Ils exigent Playwright (`pip install playwright && playwright install chromium`) ; sans lui, seuls les tests statiques (contrastes, structure) tournent et les autres sont ignorés.

## Utilisation

- **Nouveau scan** / **Mise à jour rapide** (met l'analyse à jour sur place, sans copie).
- **⏸ Pause / ▶ Reprendre** : met le scan en attente puis le relance.
- **⏹ Arrêter** : arrête définitivement le scan (thread terminé en ~0,1 s). Ce qui a déjà été parcouru est
  conservé et le scan reste **reprenable** (« Reprendre le scan »). Le dossier en cours d'analyse est affiché
  sous la barre de progression. Fermer le programme (Ctrl+C) arrête aussi proprement les scans en cours.
- **Tailles** : chaque champ (filtres min/max et exclusions) se saisit avec un nombre et une unité au choix
  — octets, Ko, Mo, Go, To (base 1024) ; la décimale est acceptée (`1.5` Mo).
- **Chemins mémorisés** : chaque chemin analysé est retenu (30 derniers, dans le navigateur) et fusionné avec
  les dossiers des analyses enregistrées ; ils sont proposés dans le champ de chemin (cliquer dans le champ
  ou taper quelques lettres). Le dernier chemin utilisé est pré-rempli.
- Recherche (`ext:pdf -chemin:cache taille:>10Mo date:2025`), filtres, tri multi-critères, doublons, export CSV,
  statistiques, couleurs, exclusions enregistrées, ouverture dans l'Explorateur, suppression.

## Explorateur (comme l'Explorateur Windows)

- **Gauche : l'arborescence** — uniquement des dossiers, chargés **à l'ouverture** (clic sur ▸, ou double-clic).
  Aucun sous-dossier n'est demandé tant qu'on ne déplie pas son parent (500 à la fois, bouton « Afficher plus »).
- **Droite : le contenu du dossier sélectionné**, paginé par le serveur (250 lignes par page). Les **filtres**
  (recherche, taille, date, type, catégorie, élément, masquer le système) et le **tri** s'appliquent à ce dossier.
  Double-clic (ou clic sur le nom) d'un sous-dossier pour l'ouvrir ; **↑** remonte au dossier parent.
- **Cache minimal** : seuls le dossier courant et le **précédent** restent en mémoire (pages déjà vues
  comprises). Revenir au précédent ou changer de page déjà visitée ne refait aucune requête. Changer un filtre
  ou le tri vide ce cache (les données ne correspondent plus).
- **Rien n'est recalculé inutilement** : les tailles de dossiers sont calculées une seule fois, à la fin du scan ;
  le volet droit ne compte pas les enfants de chaque ligne ; l'arbre ne demande que « y a-t-il un sous-dossier ? » ;
  la table id→chemin (utile seulement à `chemin:`) est construite à la demande ; une actualisation du scan
  conserve le dossier ouvert.
- **Pendant un scan** : seul le **dossier affiché** est actualisé (sa page de liste et ses sous-dossiers dans l'arbre,
  2 requêtes en parallèle), au plus toutes les 3 s et jamais plus souvent que 1 fois / (4 × la durée de la requête précédente)
  — sur un très gros scan la cadence ralentit d'elle-même. Rien n'est redessiné si rien n'a changé ; la position de défilement
  est conservée ; l'actualisation est suspendue si l'onglet est masqué ou si vous êtes en train d'ouvrir un dossier. Les autres
  dossiers ouverts de l'arbre ne sont plus rechargés (ils le sont au clic ou à la fin du scan).
- **Indicateur de chargement permanent** : pastille en haut à droite de la liste (« Actualisation du dossier… » avec roue
  + fine barre verte pendant une requête, puis « Scan en cours · liste à jour à hh:mm:ss »). Elle couvre aussi les changements
  de page, de tri ou de filtre (« Chargement… ») et le chargement final du scan. Elle n'apparaît qu'après 250 ms pour ne pas
  clignoter.
- **Chercher dans tout le scan** (case dans les filtres) et **doublons** : liste à plat sur toute l'analyse
  (2 000 premiers résultats), comme avant. Cliquer un dossier de l'arbre revient à la vue par dossier.

## Arborescence et tableau : repères visuels

- **Icône de dossier selon l'état** (arbre et liste) : pointillés gris = non encore analysé ; orange animé ↻ = analyse
  en cours ; demi-rempli ◐ = analyse incomplète (scan arrêté/en pause) ; brun = terminé ; rouge `!` = gros dossier
  (≥ 1 Go) ; pâle `∅` = vide ; bleu-gris ⚙ = dossier système. Le bouton **?** au-dessus de l'arbre affiche la légende.
  Les tailles de dossiers n'étant calculées qu'en fin de scan, le marquage « gros dossier » apparaît à ce moment.
- **Barre de proportion** (colonne « Part ») : chaque dossier ou fichier de la liste porte une fine barre et un pourcentage
  indiquant sa part de la taille du dossier ouvert (couleur de la ligne ; info-bulle avec les tailles exactes). Elle suit le
  tri et les filtres, mais reste calculée sur le dossier entier. Absente en liste à plat (recherche globale, doublons) et
  tant que la taille du dossier n'est pas connue (calculée à la fin du scan).
- **Un clic ouvre** un dossier, dans l'arbre comme dans la liste. Dans l'arbre, un seul dossier par niveau reste ouvert
  (ouvrir l'un referme ses frères).
- **Ouverture d'un dossier : rapide et visible** (clic ou double-clic, arbre ou liste).
  - *Retour immédiat* : dès l'action, la ligne et le nœud d'arbre se surlignent en orange avec une roue, le chemin
    (fil d'Ariane) change tout de suite, une barre de progression et le bandeau « Ouverture de « nom »… » s'affichent,
    le curseur passe en attente et la liste s'estompe légèrement. Tout disparaît dès que le contenu est affiché (ou en cas d'erreur).
  - *Plus rapide* : le contenu du dossier et ses sous-dossiers dans l'arbre sont demandés **en parallèle** (avant, l'un
    attendait l'autre). Au survol d'un dossier (≈ 90 ms) ou dès l'appui sur le bouton de la souris, sa première page est
    **préchargée** (un seul emplacement, pas de cache supplémentaire) : le clic l'affiche alors presque instantanément.
  - *Double-clic sûr* : le 2ᵉ clic d'un double-clic est ignoré, il ne peut plus ouvrir par erreur une ligne du dossier qui vient de s'afficher.
- **Clavier** — arbre : ↑ ↓ se déplacer, → ouvrir (puis aller au 1er sous-dossier), ← fermer (puis remonter), Entrée ouvrir,
  Retour arrière = dossier parent. Liste : ↑ ↓ choisir une ligne, Entrée ou → ouvrir le dossier, ← remonter.
- **Historique** : boutons ← / → à gauche du chemin (aussi Alt+← / Alt+→ et boutons souris précédent/suivant).
- **Chemin cliquable (fil d'Ariane)** : `C: › Users › PCS › .gradle` — chaque dossier est un bouton qui y mène.
- **Aller à…** : un clic dans la partie vide de la barre d'adresse (ou **Ctrl+L**, **F4**, **Alt+D**) la transforme en champ de
  saisie ; on y colle un chemin (guillemets, casse et `/` ou `\\` tolérés, un fichier mène à son dossier) puis **Entrée**.
  **Échap** annule. Le chemin doit se trouver dans l'analyse chargée, sinon un message l'indique.
- **Liste des adresses visitées** : bouton **▾** à droite de ← / → (ou clic droit sur ← / →) ; la position actuelle est cochée,
  un clic ou Entrée y retourne, ↑ ↓ pour se déplacer, Échap pour fermer.
- **Aucune sélection de texte** dans l'interface (seuls les champs de saisie restent éditables).
- **Repères de taille** (barre d'outils) : couleur, symbole ▁▂▃▅▇█ ou les deux, par tranches
  < 1 Mo · 1–10 Mo · 10–100 Mo · 100 Mo–1 Go · 1–10 Go · ≥ 10 Go. Appliqué à la colonne Taille et à l'arbre.
- **En-têtes de colonnes cliquables** : un clic trie (re-clic = sens inverse) ; **Maj/Ctrl + clic** ajoute un critère
  secondaire (le rang s'affiche à côté de la flèche). Synchronisé avec le « Tri multi-critère ».

## Onglet « Plus gros éléments »

Classement des 100 plus gros fichiers et dossiers de tout le scan (racine exclue), sans navigation : rang, taille, part du scan, type, date, chemin. Filtre fichiers / dossiers ; un clic ouvre l’élément dans l’Explorateur.

## Onglet « Treemap »

Le dossier ouvert est dessiné en **rectangles proportionnels à la taille** de leur contenu (disposition « squarified »,
les plus gros en haut à gauche). Un **clic sur un dossier** (bordure claire) y descend ; **↑ Parent**, le chemin cliquable
ou **Retour arrière** remontent ; **Ouvrir dans l’Explorateur** affiche le dossier courant dans l’onglet Explorateur.
Info-bulle au survol (taille, part du dossier, type, date) ; flèches + Entrée au clavier. Couleurs par type ou par taille
(les dossiers sont bruns). Seuls les 120 plus gros éléments sont dessinés : le reste est regroupé en un rectangle hachuré
« N autres éléments ». Les éléments de taille nulle ne sont pas dessinés. Respecte « Masquer le système ». Les tailles de
dossiers n’étant connues qu’à la fin du scan, un avertissement s’affiche tant qu’il n’est pas terminé.

## Colonne « Évolution » (comparaison avec l'analyse précédente)

- Dans l'Explorateur, la colonne **Évolution** montre, pour chaque dossier et fichier, ce qui a changé depuis l'analyse précédente
  du **même dossier racine** : `▲ +120 Mo` (a grossi, en orange ; plein à partir de +100 Mo), `▼ −3 Mo` (a rétréci, en vert),
  `nouveau` (absent avant), `=` (inchangé). Le survol donne « ancienne taille → nouvelle taille (± %) ».
- Un bandeau au-dessus du tableau indique la date de comparaison et l'évolution du dossier ouvert lui-même.
- **Tri** : clic sur l'en-tête « Évolution » (ou critère « Évolution » dans les tris) = ce qui a le plus grossi d'abord ;
  les éléments nouveaux comptent pour leur taille entière.
- D'où viennent les « tailles d'avant » : l'application ne garde qu'une analyse par dossier racine ; elle conserve donc à part
  (table `baseline`, ~12 octets par élément) les tailles de l'analyse précédente — au lancement d'une **Mise à jour rapide**
  (l'analyse est réécrite sur place), ou à la fin d'un **Nouveau scan** (éléments rapprochés par leur nom, niveau par niveau).
  Seule la comparaison la plus récente est gardée ; elle disparaît avec l'analyse.
- Disponible dès la 2ᵉ analyse d'un dossier et uniquement quand l'analyse est **terminée** (les tailles de dossiers ne sont
  calculées qu'à la fin). Les éléments supprimés depuis ne sont pas listés (seuls les éléments actuels le sont). Pas de colonne
  dans les listes « à plat » (recherche dans tout le scan, doublons).

## Menu clic droit et clavier (liste de l'Explorateur)

- **Clic droit sur une ligne** (ou touche **Menu** / **Maj+F10** sur la ligne du curseur) : ★ Ajouter / ☆ Retirer des favoris,
  ↗ **Ouvrir l'emplacement**, ⧉ **Copier le chemin**, ⇄ **Comparer les doublons** (fichiers seulement) et ✕ **Supprimer…**.
  Si la ligne cliquée fait partie d'une sélection de plusieurs éléments, favoris, copie des chemins (un par ligne) et suppression
  s'appliquent à toute la sélection ; sinon à la seule ligne cliquée (la sélection cochée n'est pas modifiée).
- **Comparer les doublons** ouvre le comparateur de l'onglet Doublons avec les copies de même nom et de même taille dans toute
  l'analyse ; s'il n'y en a pas, un message le dit.
- **Supprimer** passe par la même confirmation que le bouton « Supprimer » de la barre d'outils (corbeille, éléments système protégés).
- Dans le menu : ↑ ↓ pour se déplacer, Entrée pour valider, Échap pour fermer.
- **Espace** coche / décoche la ligne du curseur (↑ ↓ déplacent le curseur) ; le compteur « n sélectionné » suit.

## Onglet « Favoris »

- Ajouter : case(s) à cocher puis **★ Ajouter aux favoris** (ou touche **F**), **étoile** ☆ au début de chaque ligne, ou
  **clic droit sur une ligne** → « ★ Ajouter aux favoris » (s'applique à toute la sélection si la ligne cliquée en fait partie ;
  affiche « ☆ Retirer des favoris » si déjà présent). Seuls nom, chemin, taille, type, catégorie, date et groupe sont conservés.
- **Alerte douce** : au-delà de **500 favoris** une confirmation est demandée (une seule fois par session) et un bandeau
  d'avertissement s'affiche dans l'onglet. Rien n'est bloqué.
- **Exporter en JSON** : sauvegarde de la liste (`favoris-disque-AAAA-MM-JJ.json`). **Importer un JSON** : *fusionne* le fichier avec la
  liste actuelle (les chemins déjà présents sont conservés, seul un groupe manquant est complété) ; les entrées invalides sont
  ignorées et le fichier est limité à 10 Mo. Pour remplacer la liste, utilisez d'abord « Vider les favoris ».
- La liste elle-même reste stockée dans le navigateur (localStorage) ; le JSON sert à la sauvegarder ou à la reprendre sur une autre
  machine (les chemins doivent exister à l'identique sur la machine d'arrivée).

## Onglet « Nettoyage »

Quatre préréglages en un clic, chacun avec le **nombre d'éléments** et l'**espace récupérable** : fichiers de plus de 1 Go ·
fichiers non modifiés depuis plus d'un an · dossiers vides · dossiers `temp`, `cache` et `node_modules` (seul le dossier de plus
haut niveau est compté, pour ne pas additionner deux fois). Les 200 plus gros éléments du préréglage sont listés ; on coche, puis
**Mettre à la corbeille** (même confirmation que dans l'Explorateur). Un clic sur une ligne l'ouvre dans l'Explorateur.
Les éléments système sont toujours exclus ; les tailles de dossiers n'existent qu'à la fin du scan.

## Onglet « Doublons »

- Critères de regroupement au choix (nom, taille, dates de création/modification, type ; par défaut nom + taille).
- Liste des groupes : **nom**, **nombre de copies**, taille, espace gaspillé (tri par clic sur l'en-tête, « Afficher plus » par 200).
- **Filtre de la liste** : nom contient, extension, copies minimum, taille minimum (le filtre est appliqué côté serveur).
- Bouton **⇄ Comparer** : fenêtre qui met les copies côte à côte (adresse, nom, taille, création, modification) ;
  les colonnes différentes sont surlignées, la copie la plus ancienne/récente est signalée, et chaque copie peut être
  ouverte dans l'Explorateur Windows. Échap ferme la fenêtre.

## Barre de sélection

Sous la barre d'outils de l'Explorateur : **« 12 éléments · 3,4 Go · 7,2 % du dossier »**, le détail (fichiers / dossiers) et une
fine jauge. Le pourcentage se rapporte au dossier ouvert quand tous les éléments cochés en sont des enfants directs, sinon au scan
entier (« du scan »). Un dossier coché et un de ses éléments coché ne sont comptés qu'une fois.

- **Tout cocher dans la vue filtrée** coche tous les éléments qui correspondent aux filtres, **sur toutes les pages** (jusqu'à
  20 000 ; en liste à plat, les 2 000 lignes chargées). **Tout décocher** vide la sélection.
- La confirmation de suppression rappelle le volume : « Vous allez envoyer à la corbeille **12 éléments · 3,4 Go** (7,2 % du dossier) »,
  avec le nombre de fichiers et de dossiers, et le bouton affiche lui aussi « Supprimer 12 éléments · 3,4 Go ».

## Interface mémorisée

Rouvrir la page retrouve l'écran laissé : **onglet ouvert**, **tri** (multi-critère et tris des onglets Doublons, Nettoyage, Plus gros
éléments), **largeur du séparateur** arbre / liste, **mode de couleur** et repères de taille, **panneaux repliés** (exclusions, légende
des icônes). Tout reste dans le navigateur (`localStorage`, clés `disk2fly.ui.layout.v1` et `disk2fly.ui.preferences.v1`). Le bouton
**« Réinitialiser l'affichage »** (pied de page) oublie l'onglet, la largeur et les panneaux ; **« Tout réinitialiser »** efface filtres et tris.

## Filtres enregistrés

Dans le panneau Filtres : on règle recherche, taille min/max, dates, type, catégorie, élément (et, au besoin, « Chercher dans tout
le scan »), on saisit un nom (ex. `Vidéos > 500 Mo`) puis **Enregistrer**. La liste déroulante les rappelle d'un choix ; **✕** supprime
le filtre choisi. Même nom = mise à jour. 50 filtres au plus, stockés dans le navigateur (`disk2fly.filters.v1`). Pour un filtre qui doit
porter sur tout le disque, cochez « Chercher dans tout le scan » avant d'enregistrer : sinon il s'applique au dossier ouvert.

## Doublons par contenu (option)

Dans l'onglet **Doublons**, **« Comparer le contenu »** supprime les faux positifs « même nom, même taille ».

1. Seuls les fichiers de **même taille** sont retenus (les fichiers vides sont ignorés).
2. Étape 1 : empreinte des **64 premiers Ko** de chacun. Étape 2 : empreinte du **fichier entier**, uniquement pour ceux dont le début est
   identique et qui dépassent 64 Ko (BLAKE2b).
3. Le travail se fait dans un **thread** : barre de progression (fichiers puis octets), fichier en cours, durée, bouton **Arrêter**.
4. Les filtres de l'onglet (nom contient, extension, taille ≥) restreignent les fichiers lus. Impossible pendant un scan.
5. Un fichier illisible, ou dont la taille a changé depuis l'analyse, est ignoré et compté (« n illisible(s) »).

Résultat : groupes de fichiers **identiques octet pour octet** (quel que soit leur nom), triés par espace récupérable. Chaque copie a sa case
et un bouton « Emplacement » ; **Garder la plus ancienne / la plus récente** coche toutes les autres ; **Mettre à la corbeille** utilise la
confirmation habituelle. Un groupe dont toutes les copies sont cochées est refusé. Après suppression, la liste se met à jour sans relancer.
Un seul calcul à la fois ; on garde le dernier résultat (20 000 groupes au plus en mémoire).

## Sécurité

- Jeton propre à chaque lancement exigé par toutes les routes `/api` ; `Host` et `Origin` contrôlés ;
  `POST` en `application/json` uniquement ; corps limité à 1 Mo.
- Suppression **validée côté serveur** : l'élément doit figurer dans l'analyse ; éléments système, racines de
  lecteur, profil utilisateur, `Windows`, `Program Files`… refusés. Envoi à la **corbeille** (Windows :
  `SHFileOperationW`) ; suppression définitive seulement avec `DISK2FLY_PERMANENT=1`.
- Requêtes SQL toujours paramétrées (testé avec des tentatives d'injection).

## Base de données

Pas de chemin complet ni de JSON par ligne : `(parent, nom, taille, 2 dates)`. **Une analyse par dossier
racine** ; l'actualisation met à jour sur place ; tables de travail vidées en fin de scan ; `auto_vacuum`
incrémental et journal WAL tronqué. ~7× plus petite que la version 1 et elle ne grossit plus.

## API (JSON, jeton requis)

| Route | Rôle |
|---|---|
| `POST /api/scan`, `/api/refresh` | démarrer / actualiser |
| `POST /api/pause`, `/api/resume`, `/api/stop` | pause, reprise, arrêt |
| `GET /api/job/<id>`, `/api/summary/<id>`, `/api/scans`, `/api/state` | état et statistiques |
| `POST /api/children` | contenu d'un dossier (tri, pagination, filtres) ; `dirs_only` pour l'arborescence |
| `POST /api/trail` | chaîne d'ancêtres d'un dossier (pour déplier l'arbre jusqu'à lui) |
| `POST /api/cleanup` | préréglages de nettoyage : résumé (nombre, taille) + lignes du préréglage `key` (`big`, `old`, `empty`, `junk`) |
| `POST /api/resolve` | chemin collé (champ « aller à… ») → identifiant du dossier dans l'analyse |
| `POST /api/treemap` | enfants directs d'un dossier par taille décroissante + fil d'Ariane (treemap) |
| `POST /api/query`, `/api/duplicates` | recherche / doublons |
| `POST /api/dupcontent/start`, `/status`, `/results`, `/cancel` | doublons par contenu : lancer (`scan_id`, `q`, `type`, `min_size`, `hide_system`), progression, groupes paginés, arrêt |
| `POST /api/results` | export complet en flux (compatibilité) |
| `POST /api/delete`, `/api/open`, `/api/scans/delete` | actions |

## Limites connues
- Code spécifique Windows (corbeille, attributs système) **non testé sous Windows** ; essayez d'abord sur un
  dossier sans importance.
- Les tailles sont logiques (pas la taille sur disque, pas de dédoublonnage des liens physiques).
- Liste déroulante des extensions : les 30 plus fréquentes ; `ext:xyz` dans la recherche couvre les autres.
- Un disque réseau qui ne répond plus peut garder un thread bloqué jusqu'à sa réponse (le scan est quand
  même marqué arrêté).
- L'ancienne base `disk2fly.sqlite3` n'est pas reprise (la nouvelle s'appelle `disk2fly.sqlite3`).
- Si `disk2fly.sqlite3` vient d'une **ancienne version** (schéma différent), elle est mise de côté automatiquement
  (`disk2fly.sqlite3.ancienne-AAAAMMJJ-HHMMSS`, non supprimée) et une base neuve est créée au démarrage ;
  les analyses sont à refaire. Sans cela, `/api/scans` et `/api/scan` répondaient 500.

## Tests

```bash
python -m unittest discover -s tests -v
```
