#!/usr/bin/env python3
"""Update translations.json with symlink-related translations."""

import json

# Read the translations file
with open("translations.json", "r", encoding="utf-8") as f:
    translations = json.load(f)

# Add new translations
new_translations = {
    "symlink": {
        "fr": "Lien symbolique",
        "en": "Symbolic link",
        "ar": "الرابط الرمزي"
    },
    "junction": {
        "fr": "Jonction",
        "en": "Junction",
        "ar": "التقاطع"
    },
    "include_symlinks": {
        "fr": "Inclure les liens symboliques et jonctions",
        "en": "Include symbolic links and junctions",
        "ar": "تضمين الروابط الرمزية والتقاطعات"
    },
    "symlink_target": {
        "fr": "Cible du lien",
        "en": "Link target",
        "ar": "هدف الرابط"
    }
}

# Update each language
for key, values in new_translations.items():
    for lang, translation in values.items():
        if lang in translations:
            translations[lang][key] = translation

# Write back
with open("translations.json", "w", encoding="utf-8") as f:
    json.dump(translations, f, ensure_ascii=False, indent=2)

print("✓ Translations updated successfully!")
