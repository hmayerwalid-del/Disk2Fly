# Navigation button reactivity fix

This change fixes non-reactive navigation buttons (Explorateur, Dashboard, Doublons, etc.) caused by a JavaScript syntax error that prevented event handler initialization. The fix corrects improper quote escaping in an HTML string literal within the `renderSmartCleanup` function and removes duplicate script tags that could cause initialization conflicts. The root cause was nested double quotes in inline `style` attributes inside a double-quoted string literal, creating an unterminated string that broke the entire script block at line 3272.

**Watch for:** None; the fix is minimal and directly addresses the syntax error (confirmed).

**Verdict**: APPROVED

## High-level view

Navigation button event listeners registered later in the script never attached because the parse error at line 3272 prevented subsequent code from executing. Two cleanup fixes remove duplicate script tags: `dashboard.js` was loaded twice (head and body), and `multi-disk.js` + `security.js` appeared twice at the end of the body, risking double initialization and duplicate event handler registration.

<details>
<summary>Issues (0)</summary>

No issues found.

</details>

<details>
<summary>Details</summary>

## Quote escaping syntax error at line 3272

The `renderSmartCleanup` function contained a JavaScript syntax error that prevented the entire script block from parsing. The function builds HTML strings using template literals and assigns them via `innerHTML`. One assignment used a double-quoted string literal containing an HTML `<p>` element with a `style` attribute, itself delimited by double quotes:

```javascript
// Before (line 3272, origin/main):
$(\"smartCleanupList\").innerHTML = \"<p style=\"color:#666;font-size:13px\">Aucune recommandation trouvée</p>\";
```

The inner double quotes around `color:#666;font-size:13px` terminated the outer string literal prematurely, creating unterminated strings and an invalid token sequence. JavaScript parsers reported `Uncaught SyntaxError: Invalid or unexpected token` at this line. Because this error occurred early in a large inline `<script>` block (line 3272 of a ~5000-line document), all subsequent JavaScript — including navigation button event listener registration around lines 3258-4968 — never executed. The tabs rendered but had no click handlers attached, leaving them unresponsive.

The fix changes the inline `style` attribute to use single quotes:

```javascript
// After (line 3272, HEAD):
$(\"smartCleanupList\").innerHTML = \"<p style='color:#666;font-size:13px'>Aucune recommandation trouvée</p>\";
```

This eliminates the nesting conflict. The same fix applies to other inline style attributes in the same function (the `<label>` elements in the template literal).

## Duplicate dashboard.js script tag

The `dashboard.js` module was loaded twice: once in the `<head>` section (line 611, origin/main) and once near the end of `<body>` (line 4996). The fix removes the `<head>` instance, leaving the single load in `<body>` where other module scripts appear. Double loading risks duplicate widget initialization, duplicate event listener registration (causing handlers to fire twice per interaction), and state conflicts if the module maintains singletons.

## Duplicate multi-disk.js and security.js script tags

Both `multi-disk.js` and `security.js` appeared twice at the end of the `<body>`, adjacent to each other (lines 5002-5005, origin/main). The fix removes the second pair (lines 5004-5005), leaving one instance of each (lines 5002-5003 in HEAD). The same risks apply: double initialization, duplicate handlers, and state corruption.

</details>

<details>
<summary>File map</summary>

**index.html** (3 changes)
- Line 611: removed duplicate `dashboard.js` script tag from `<head>`
- Line 3272: changed `style="..."` to `style='...'` in `renderSmartCleanup` to fix quote escaping
- Lines 5004-5005: removed duplicate `multi-disk.js` and `security.js` script tags from end of `<body>`

[View full diff](command:git.openDiff?%5B%22origin%2Fmain..HEAD%22%5D)

</details>
