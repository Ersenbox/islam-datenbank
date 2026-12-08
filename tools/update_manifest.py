#!/usr/bin/env python3
"""2026-12-08: updates bytes + sha256 of changed files in manifest.json (and adds new files) WITHOUT rebuilding everything
(tools/build.py rebuilds from the originals – not needed for small data changes). The app (IslamDatenbank.kt) downloads
a file when the manifest version is newer and checks its sha256.
Run:  python tools/update_manifest.py data/daily/ayetler.json data/tarihte_bugun/takvim3.json"""
import hashlib, json, sys
from datetime import date

M = 'manifest.json'
man = json.load(open(M, encoding='utf-8'))
for rel in sys.argv[1:]:
    b = open(rel, 'rb').read()
    e = next((f for f in man['files'] if f['path'] == rel), None)
    if e is None:
        e = {'path': rel}
        man['files'].append(e)
    try:
        d = json.loads(b.decode('utf-8'))
        if isinstance(d, dict) and 'ayetler' in d:
            e['count'] = len(d['ayetler'])
        elif isinstance(d, dict) and 'gunler' in d:
            e['count'] = len(d['gunler'])
    except Exception:
        pass
    e['bytes'] = len(b)
    e['sha256'] = hashlib.sha256(b).hexdigest()
    print(rel, e.get('count'), e['bytes'], e['sha256'][:12])
man['version'] = int(man.get('version', 0)) + 1
man['updated'] = date.today().isoformat()
json.dump(man, open(M, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('manifest version', man['version'])
