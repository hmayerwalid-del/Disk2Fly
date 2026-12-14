#!/usr/bin/env python3
"""Patch script to add symlink/junction detection to Disk2Fly."""

import re

# Read the app.py file
with open("app.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Modify scan_dir function to detect and track symlinks
old_scan_code = '''                    mode = st.st_mode
                    attrs = getattr(st, "st_file_attributes", 0)
                    is_dir = stat.S_ISDIR(mode)
                    name = entry.name
                    if not name.isascii():
                        name = name.encode("utf-8", "replace").decode("utf-8")   # surrogats isolés (Windows)
                    
                    # Vérification étendue des dossiers à skip (optimisation #1)
                    if stat.S_ISLNK(mode):
                        continue
                    if is_dir and (attrs & 0x400 or name.casefold() in SKIP_NAMES):
                        continue'''

new_scan_code = '''                    mode = st.st_mode
                    attrs = getattr(st, "st_file_attributes", 0)
                    is_dir = stat.S_ISDIR(mode)
                    name = entry.name
                    if not name.isascii():
                        name = name.encode("utf-8", "replace").decode("utf-8")   # surrogats isolés (Windows)
                    
                    # Détection des liens symboliques et jonctions NTFS (Windows)
                    is_symlink = False
                    symlink_target = None
                    include_symlinks = getattr(job, 'include_symlinks', False)
                    
                    # Détection de lien symbolique Unix/Linux
                    if stat.S_ISLNK(mode):
                        is_symlink = True
                        try:
                            symlink_target = os.readlink(entry.path)
                        except (OSError, ValueError):
                            symlink_target = "[Lien symbolique]"
                        if not include_symlinks:
                            continue
                    
                    # Détection de jonction/reparse point NTFS (Windows)
                    # FILE_ATTRIBUTE_REPARSE_POINT = 0x400
                    if os.name == 'nt' and (attrs & 0x400) and not is_symlink:
                        is_symlink = True
                        try:
                            symlink_target = os.readlink(entry.path)
                        except (OSError, ValueError, NotImplementedError):
                            symlink_target = "[Jonction NTFS]"
                        if not include_symlinks:
                            continue
                    
                    # Vérification étendue des dossiers à skip (optimisation #1)
                    if is_dir and name.casefold() in SKIP_NAMES:
                        continue'''

if old_scan_code in content:
    content = content.replace(old_scan_code, new_scan_code)
    print("✓ Modified symlink detection in scan_dir")
else:
    print("✗ Could not find symlink detection code to replace")

# 2. Modify the rows.append line to include symlink info
old_append = '''                    ct = int(getattr(st, "st_birthtime", st.st_ctime))
                    rows.append((name, (FL_DIR if is_dir else 0) | (FL_SYS if sys_flag else 0), size, ct, mt))'''

new_append = '''                    ct = int(getattr(st, "st_birthtime", st.st_ctime))
                    
                    # Construire la ligne avec les informations de lien symbolique
                    fl = (FL_DIR if is_dir else 0) | (FL_SYS if sys_flag else 0) | (FL_SYMLINK if is_symlink else 0)
                    rows.append((name, fl, size, ct, mt, is_symlink, symlink_target))'''

if old_append in content:
    content = content.replace(old_append, new_append)
    print("✓ Modified rows.append to include symlink info")
else:
    print("✗ Could not find rows.append to replace")

# 3. Modify apply_result to handle symlink columns
old_apply = '''    for name, fl, size, ct, mt in res["rows"]:'''
new_apply = '''    for row_data in res["rows"]:
        if len(row_data) == 7:
            name, fl, size, ct, mt, is_symlink, symlink_target = row_data
        else:
            name, fl, size, ct, mt = row_data
            is_symlink, symlink_target = False, None'''

if old_apply in content:
    content = content.replace(old_apply, new_apply)
    print("✓ Modified apply_result to handle symlink columns")
else:
    print("✗ Could not find apply_result code to replace")

# 4. Modify inserts to include symlink columns
old_insert = '''            inserts.append((sid, child, dir_id, name, fl, size, ct, mt))'''
new_insert = '''            inserts.append((sid, child, dir_id, name, fl, size, ct, mt, None, is_symlink, symlink_target))'''

if old_insert in content:
    content = content.replace(old_insert, new_insert)
    print("✓ Modified inserts to include symlink columns")
else:
    print("✗ Could not find inserts to replace")

# 5. Modify INSERT statement
old_insert_sql = '''    db.executemany("INSERT INTO entries VALUES(?,?,?,?,?,?,?,?)", inserts)'''
new_insert_sql = '''    db.executemany("INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?,?,?)", inserts)'''

if old_insert_sql in content:
    content = content.replace(old_insert_sql, new_insert_sql)
    print("✓ Modified INSERT INTO entries statement")
else:
    print("✗ Could not find INSERT INTO entries statement")

# 6. Add include_symlinks parameter to Job class
old_job_init = '''class Job:
    def __init__(self, sid: int, root: str, rules: dict, refresh: bool):
        self.sid, self.root, self.refresh = sid, root, refresh
        self.excluder = make_excluder(rules, root)'''

new_job_init = '''class Job:
    def __init__(self, sid: int, root: str, rules: dict, refresh: bool, include_symlinks: bool = False):
        self.sid, self.root, self.refresh = sid, root, refresh
        self.include_symlinks = include_symlinks
        self.excluder = make_excluder(rules, root)'''

if old_job_init in content:
    content = content.replace(old_job_init, new_job_init)
    print("✓ Added include_symlinks parameter to Job class")
else:
    print("✗ Could not find Job class __init__")

# Write the modified content back
with open("app.py", "w", encoding="utf-8") as f:
    f.write(content)

print("\nPatching complete!")
