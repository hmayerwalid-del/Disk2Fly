# 📋 Actions à Faire (Roadmap)

## Vue d'ensemble

Ce document liste **toutes les fonctionnalités planifiées, en cours de développement ou en réflexion** pour les prochaines versions de Clair.

---

## 🎨 Version 2.1 - Thèmes et Personnalisation

### Statut : 🚧 EN COURS

### Fonctionnalités prévues

#### 1. Mode sombre
- [ ] Toggle mode clair/sombre
- [ ] Détection automatique préférence système
- [ ] Transition fluide entre modes
- [ ] Stockage de la préférence
- [ ] Ajustement des graphiques et treemap

#### 2. Thèmes personnalisables
- [ ] Thème par défaut (actuel)
- [ ] Thème sombre professionnel
- [ ] Thème haut contraste (accessibilité)
- [ ] Thème coloré/fun
- [ ] Éditeur de thème personnalisé

#### 3. Configuration interface
- [ ] Taille de police ajustable
- [ ] Densité d'affichage (compact/normal/aéré)
- [ ] Position des panneaux
- [ ] Widgets personnalisables sur le dashboard

**Priorité** : Haute  
**Effort estimé** : 2-3 semaines  
**Date cible** : Q2 2025

---

## 📊 Version 2.2 - Export et Rapports

### Statut : 📅 PLANIFIÉ

### Fonctionnalités prévues

#### 1. Export des données
- [ ] Export CSV (liste de fichiers)
- [ ] Export JSON (structure complète)
- [ ] Export Excel (avec graphiques)
- [ ] Export des statistiques

#### 2. Génération de rapports
- [ ] Rapport PDF avec graphiques
- [ ] Template personnalisable
- [ ] Logo et branding
- [ ] Rapport automatique périodique

#### 3. Partage
- [ ] Génération de lien partageable (snapshot)
- [ ] Export vers cloud (optionnel)
- [ ] Intégration email

**Priorité** : Moyenne  
**Effort estimé** : 3-4 semaines  
**Date cible** : Q3 2025

---

## 🔔 Version 2.3 - Notifications et Alertes

### Statut : 💡 IDÉE

### Fonctionnalités prévues

#### 1. Alertes intelligentes
- [ ] Alerte si disque >90% plein
- [ ] Alerte fichiers volumineux créés
- [ ] Alerte doublons détectés
- [ ] Alerte fichiers non modifiés >1 an

#### 2. Monitoring en arrière-plan
- [ ] Scan automatique périodique
- [ ] Détection changements en temps réel
- [ ] Notifications système (Windows/macOS/Linux)
- [ ] Icône système tray

#### 3. Historique
- [ ] Graphique évolution dans le temps
- [ ] Comparaison multi-scans
- [ ] Tendances (croissance/décroissance)

**Priorité** : Basse  
**Effort estimé** : 4-5 semaines  
**Date cible** : Q4 2025

---

## 💻 Version 3.0 - Application Standalone

### Statut : 💡 IDÉE

### Fonctionnalités prévues

#### 1. Version Electron
- [ ] Exécutable unique (pas de Python requis)
- [ ] Interface native
- [ ] Installation simplifiée
- [ ] Auto-mise à jour
- [ ] Intégration menu contextuel

#### 2. Version Native (PyQt/Tkinter)
- [ ] Application légère (<20 Mo)
- [ ] Pas de navigateur requis
- [ ] Performance optimale
- [ ] Intégration OS profonde

#### 3. Distribution
- [ ] Windows installer (MSI/EXE)
- [ ] macOS DMG
- [ ] Linux AppImage/Snap
- [ ] Signature de code
- [ ] Store distributions (optionnel)

**Priorité** : Moyenne  
**Effort estimé** : 8-10 semaines  
**Date cible** : 2026

---

## 🌐 Version 3.1 - Mode Réseau (Optionnel)

### Statut : 💡 CONCEPT

### Fonctionnalités envisagées

#### 1. Scan distant
- [ ] Scanner des partages réseau
- [ ] Support SMB/NFS
- [ ] Authentification
- [ ] Multi-machines

#### 2. Mode serveur
- [ ] Service Windows/Linux
- [ ] API REST publique
- [ ] Multi-utilisateurs
- [ ] Droits et permissions

**Priorité** : Basse  
**Effort estimé** : 12+ semaines  
**Date cible** : TBD

---

## 🔧 Améliorations Techniques

### Priorité : Continue

#### Performance
- [ ] Optimiser scan pour disques HDD
- [ ] Cache intelligent des requêtes
- [ ] Index plein-texte (FTS5) pour recherche
- [ ] Compression de la base de données

#### Sécurité
- [ ] Support HTTPS (certificat auto-signé)
- [ ] Chiffrement de la base de données (optionnel)
- [ ] Logs d'audit
- [ ] 2FA (si mode réseau)

#### Qualité du code
- [ ] Type hints complets (Python)
- [ ] Refactoring modularisation
- [ ] Plus de tests (couverture >95%)
- [ ] Documentation API complète

---

## 🎯 Fonctionnalités Demandées

### Issues GitHub / Retours utilisateurs

#### Haute priorité
- [ ] Support des archives (ZIP, RAR) - voir dans le contenu
- [ ] Comparaison de deux dossiers
- [ ] Détection fichiers en double avec tolérance (images similaires)
- [ ] Plugin system pour extensions

#### Moyenne priorité
- [ ] Timeline des modifications (git-like)
- [ ] Tags et catégories personnalisées
- [ ] Favoris synchronisés entre machines
- [ ] Import/export configuration

#### Basse priorité
- [ ] Mode "Photographe" (détection photos en double par contenu)
- [ ] Mode "Développeur" (analyse dépendances, node_modules, etc.)
- [ ] Intégration avec gestionnaires de fichiers
- [ ] Raccourcis clavier personnalisables

---

## 🐛 Bugs Connus à Corriger

### Critique
- Aucun bug critique identifié ✅

### Majeur
- [ ] Freeze interface sur très gros scans (>5M fichiers) - WIP
- [ ] Mémoire non libérée après scan sur certains systèmes

### Mineur
- [ ] Tooltip treemap ne suit pas toujours la souris
- [ ] Bouton "Retour" parfois désactivé à tort
- [ ] Accent circonflexe dans les noms de fichiers (edge case)

### Cosmétique
- [ ] Animation modal parfois saccadée
- [ ] Alignement icônes dans certaines résolutions
- [ ] Barre de scroll personnalisée (optionnel)

---

## 📈 Métriques à Implémenter

### Analytics (optionnel, anonyme, local only)
- [ ] Temps moyen de scan
- [ ] Fonctionnalités les plus utilisées
- [ ] Erreurs fréquentes
- [ ] Types de fichiers les plus courants

### KPIs
- [ ] Espace récupéré via nettoyage
- [ ] Nombre de doublons détectés
- [ ] Taux d'utilisation refresh vs scan complet

---

## 🔮 Fonctionnalités Futures (Brainstorm)

### Intelligence Artificielle
- 💡 Suggestions nettoyage intelligentes basées sur patterns
- 💡 Détection automatique fichiers inutiles
- 💡 Prédiction croissance disque
- 💡 Classification automatique par type de projet

### Collaboration
- 💡 Partage de configuration entre équipes
- 💡 Politiques de rétention partagées
- 💡 Rapports consolidés multi-machines

### Intégrations
- 💡 Google Drive / OneDrive / Dropbox
- 💡 Services de sauvegarde
- 💡 CI/CD (analyse projets)
- 💡 Webhooks

---

## 📅 Timeline Globale

```
2025 Q2  │ v2.1 - Thèmes
         │
2025 Q3  │ v2.2 - Export et Rapports
         │
2025 Q4  │ v2.3 - Notifications
         │
2026     │ v3.0 - Application Standalone
         │
TBD      │ v3.1+ - Fonctionnalités avancées
```

---

## 🤝 Comment Contribuer

### Vous voulez aider ?

1. **Choisissez une fonctionnalité** dans cette liste
2. **Ouvrez une issue** GitHub pour discuter de l'approche
3. **Forkez le projet** et créez une branche
4. **Développez** avec tests
5. **Soumettez une PR** avec documentation

### Ou proposez une nouvelle fonctionnalité !

Ouvrez une issue avec :
- **Titre** : Description courte
- **Description** : Cas d'usage détaillé
- **Maquettes** : Si possible
- **Priorité** : Votre avis (Haute/Moyenne/Basse)

---

## 📊 Statistiques Roadmap

| Statut | Nombre | % |
|--------|--------|---|
| 🚧 En cours | 1 version | 25% |
| 📅 Planifié | 2 versions | 50% |
| 💡 Idée | 2 versions | 25% |
| **Total** | **5 versions** | **100%** |

---

**Dernière mise à jour** : 2025  
**Prochaine révision** : Q2 2025  
**Contributeurs** : Open to community input
