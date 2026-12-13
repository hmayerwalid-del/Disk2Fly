# 🔧 Dépannage Disk2Fly

## Problèmes courants et solutions

### 🔴 Erreur 404 sur `/api/delete-scan`, `/api/clean-scans`, `/api/open-folder`

**Symptôme** :
```
Failed to load resource: the server responded with a status of 404 (Not Found)
[SavedScansList] Erreur suppression: Error: Route inconnue
```

**Cause** : Le serveur Python n'a pas été redémarré après les modifications de `app.py`

**Solution** :
```bash
# 1. Arrêter le serveur (Ctrl+C dans le terminal)
# 2. Relancer
python app.py --open
```

---

### 🔴 Erreur `Identifier '$' has already been declared`

**Symptôme** :
```
Uncaught SyntaxError: Identifier '$' has already been declared (at corrections.js:1:1)
```

**Cause** : Les deux scripts (`corrections.js` et `saved-scans-list.js`) déclarent la même variable `$`

**Solution** : ✅ **DÉJÀ CORRIGÉ** - `corrections.js` a été enveloppé dans un IIFE

---

### 🔴 Content Security Policy (Google Fonts)

**Symptôme** :
```
Loading the stylesheet 'https://fonts.googleapis.com/css2?family=Inter...' violates the following Content Security Policy directive
```

**Cause** : Le CSP dans `app.py` ne permet pas Google Fonts

**Solution** : ✅ **DÉJÀ CORRIGÉ** - Le CSP a été mis à jour pour autoriser `fonts.googleapis.com` et `fonts.gstatic.com`

---

### 🔴 La liste des analyses ne s'affiche pas

**Symptôme** : Le menu "Analyses enregistrées" ne se transforme pas en liste personnalisée

**Causes possibles** :
1. Le script `saved-scans-list.js` n'est pas chargé
2. L'élément `.menu#m-saved` n'existe pas dans le HTML

**Solutions** :

**1. Vérifier que le script est chargé**
```javascript
// Dans la console du navigateur
console.log(window.SavedScansList); // Devrait afficher : {reload, setCurrentScan, toggleDetail}
```

Si `undefined`, vérifier que cette ligne est dans `index.html` avant `</body>` :
```html
<script src="media/saved-scans-list.js"></script>
```

**2. Vérifier que l'élément existe**
```javascript
// Dans la console
document.querySelector('.menu#m-saved'); // Devrait retourner un élément
```

---

### 🔴 Les analyses ne se chargent pas

**Symptôme** : Le menu s'affiche mais reste vide avec "0 analyse"

**Cause** : L'endpoint `/api/scans` ne répond pas ou retourne une erreur

**Solution** :

**1. Tester l'endpoint manuellement**
```javascript
// Dans la console
fetch('/api/scans')
  .then(r => r.json())
  .then(data => console.log(data));
// Devrait afficher un tableau d'analyses
```

**2. Vérifier les erreurs réseau**
- Ouvrir l'onglet Network (Réseau) des DevTools
- Chercher la requête `/api/scans`
- Vérifier le status code et la réponse

---

### 🔴 Le bouton de suppression ne fonctionne pas

**Symptôme** : Clic sur 🗑️ ne fait rien ou affiche une erreur

**Solutions** :

**1. Vérifier que le serveur est redémarré** (voir premier point)

**2. Vérifier dans la console**
```
[SavedScansList] Erreur suppression: ...
```

**3. Tester l'endpoint manuellement**
```javascript
// Dans la console (remplacer 123 par un vrai ID)
fetch('/api/delete-scan', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ scanId: '123' })
})
.then(r => r.json())
.then(data => console.log(data));
```

---

### 🔴 Le toggle détail ne fonctionne pas

**Symptôme** : Clic sur ℹ️ ne change rien

**Solution** :

**1. Vérifier dans la console**
```javascript
// Tester manuellement
SavedScansList.toggleDetail();
```

**2. Si ça fonctionne en console mais pas au clic**
- C'est un problème d'événement
- Recharger la page (Ctrl+Shift+R pour vider le cache)

---

### 🔴 Le menu ne se ferme pas au clic extérieur

**Symptôme** : Le menu reste ouvert même après avoir cliqué ailleurs

**Solution** : Recharger la page (Ctrl+Shift+R)

Si le problème persiste, ouvrir la console et chercher des erreurs JavaScript.

---

## 🧪 Tests de validation

### 1. Test complet du cycle de vie

```bash
# 1. Redémarrer le serveur
python app.py --open

# 2. Scanner 2-3 dossiers différents

# 3. Ouvrir "Analyses enregistrées"
# ✅ Devrait afficher la liste avec 2-3 items

# 4. Cliquer sur ℹ️
# ✅ Devrait afficher/cacher les détails (taille, fichiers)

# 5. Cliquer sur 🗑️ d'une analyse
# ✅ Devrait afficher une confirmation
# ✅ Après confirmation, l'analyse disparaît

# 6. Cliquer sur "🧹 Nettoyer"
# ✅ Devrait afficher une confirmation avec le nombre
# ✅ Après confirmation, les analyses terminées disparaissent
```

### 2. Test console

```javascript
// Ouvrir la console (F12) et exécuter :

// 1. Vérifier que le composant est chargé
console.log(window.SavedScansList); 
// Attendu: {reload: ƒ, setCurrentScan: ƒ, toggleDetail: ƒ}

// 2. Recharger les analyses
await SavedScansList.reload();
// Attendu: La liste se met à jour

// 3. Basculer le détail
SavedScansList.toggleDetail();
// Attendu: Toast "📊 Infos détaillées" ou "📋 Infos basiques"

// 4. Marquer une analyse comme active
SavedScansList.setCurrentScan('123'); // Remplacer 123 par un vrai ID
// Attendu: L'analyse 123 est mise en évidence
```

---

## 🔍 Debugging avancé

### Activer les logs détaillés

Modifier temporairement `saved-scans-list.js` :

```javascript
// À la fin de loadScans()
async function loadScans() {
  try {
    console.log('[DEBUG] Fetching /api/scans...');
    const res = await fetch('/api/scans');
    console.log('[DEBUG] Response status:', res.status);
    const data = await res.json();
    console.log('[DEBUG] Data received:', data);
    
    scans = data || [];
    renderScans();
  } catch (err) {
    console.error('[DEBUG] Error:', err);
    // ...
  }
}
```

### Vérifier les headers de requête

```javascript
// Dans la console
const originalFetch = window.fetch;
window.fetch = function(...args) {
  console.log('[FETCH]', args[0], args[1]);
  return originalFetch.apply(this, arguments);
};

// Maintenant toutes les requêtes seront loguées
```

---

## 📝 Checklist de redémarrage

Après chaque modification du code :

- [ ] **1. Arrêter le serveur** (Ctrl+C)
- [ ] **2. Relancer le serveur** (`python app.py --open`)
- [ ] **3. Vider le cache du navigateur** (Ctrl+Shift+R)
- [ ] **4. Vérifier la console** (F12) pour les erreurs
- [ ] **5. Tester la fonctionnalité**

---

## 🆘 Problème non résolu ?

**1. Vérifier les fichiers modifiés**
```bash
# S'assurer que les modifications sont bien sauvegardées
# corrections.js : doit commencer par (function() {
# app.py : doit contenir elif route == "/api/delete-scan"
# index.html : doit contenir <script src="media/saved-scans-list.js"></script>
```

**2. Logs du serveur Python**
```bash
# Dans le terminal où tourne app.py, chercher :
[Disk2Fly] Serveur lancé sur http://127.0.0.1:8765
```

**3. Reset complet**
```bash
# 1. Fermer le navigateur complètement
# 2. Arrêter le serveur (Ctrl+C)
# 3. Relancer python app.py --open
# 4. Ouvrir un nouvel onglet de navigation privée
```

---

✅ **Si tout est OK, vous devriez voir dans la console** :

```
✓ Boutons analyses enregistrées initialisés
✓ Liste personnalisée des analyses enregistrées initialisée
✅ Toutes les corrections ont été appliquées
```

