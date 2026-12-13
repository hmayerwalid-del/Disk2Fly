import json

with open('translations.json', encoding='utf-8') as f:
    t = json.load(f)

keys = ['move_column_left', 'move_column_right', 'reset_columns', 'column_resize_hint', 'saved_filters_dropdown', 'columns_menu_header', 'show_menu_header']

print('\nFrench keys:')
for k in keys:
    print(f'  {k}: {t["fr"][k]}')

print('\nEnglish keys:')
for k in keys:
    print(f'  {k}: {t["en"][k]}')

print('\n✓ All new translation keys are present')
