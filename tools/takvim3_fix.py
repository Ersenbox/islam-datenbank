#!/usr/bin/env python3
"""2026-12-08 (owner: "Türkiye / Almanya / Dünya / İslam – hepsi olmalı"): cleans data/tarihte_bugun/takvim3.json after the merge.
 1) DE: events of Switzerland / Austria are NOT Germany (the filter reacted to "deutsch": "Bundesbrief in deutscher Sprache",
    Bern, Ruth Dreifuss …) -> removed.
 2) TR: filled up to 5 with already PROVEN Turkey / Ottoman entries of tr.json (cat TR) and islam_tr.json (konu osman) –
    same proof rule (the date is in the linked Wikipedia article). Nothing is invented: a day without proof stays empty.
The raw results stay in data/tarihte_bugun/parts3/ (build_takvim3.py --merge makes takvim3.json again, then run this).
Run:  python tools/takvim3_fix.py"""
import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
F = 'data/tarihte_bugun/takvim3.json'
doc = json.load(open(F, encoding='utf-8'))
tr = json.load(open('data/tarihte_bugun/tr.json', encoding='utf-8'))
it = json.load(open('data/tarihte_bugun/islam_tr.json', encoding='utf-8'))
NOT_DE = re.compile(r'Schweiz|Schweizer|\bBern\b|Eidgenoss|Urkanton|Österreich|österreich|\bWien\b|Liechtenstein', re.I)
dropped = added = 0
for md, v in doc['gunler'].items():
    de = v.get('DE', [])
    keep = [e for e in de if not NOT_DE.search(e['text'])]
    dropped += len(de) - len(keep)
    v['DE'] = keep
    have = v.get('TR', [])
    if len(have) < 5:
        extra = [{'year': str(e['year']), 'text': e['text'], 'src': e.get('src', ''), 'url': e['url']} for e in tr.get(md, []) if e.get('cat') == 'TR']
        extra += [{'year': str(e['year']), 'text': e['text'], 'src': e.get('src', ''), 'url': e['url']} for e in it.get(md, []) if e.get('konu') == 'osman']
        for e in extra:
            if len(have) >= 5:
                break
            if any(h['year'] == e['year'] for h in have):
                continue  # same year already there (mostly the same event)
            have.append(e)
            added += 1
        have.sort(key=lambda e: -int(e['year']) if str(e['year']).lstrip('-').isdigit() else 0)
        v['TR'] = have
# 3) the same event twice in one calendar (feed + day page, e.g. 1961 Tanzanya / Tanganika): same year + a shared name
CAP = re.compile(r"[A-ZÇĞİÖŞÜ][\wçğıöşüäöüß]{4,}")
dups = 0
for v in doc['gunler'].values():
    for c in ('TR', 'DE', 'WORLD'):
        out = []
        for e in v.get(c, []):
            w = set(x.split("'")[0] for x in CAP.findall(e['text']))
            if any(o['year'] == e['year'] and w & set(x.split("'")[0] for x in CAP.findall(o['text'])) for o in out):
                dups += 1
                continue
            out.append(e)
        v[c] = out
print('Dubletten entfernt:', dups)
doc['aciklama_fix'] = '2026-12-08: DE ohne Schweiz/Österreich; TR ergänzt aus tr.json (TR) + islam_tr.json (osman), alle belegt (tools/takvim3_fix.py).'
json.dump(doc, open(F, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
g = doc['gunler']
print('DE entfernt:', dropped, '| TR ergänzt:', added)
print('leer TR/DE/WORLD:', [sum(1 for v in g.values() if not v.get(c)) for c in ('TR', 'DE', 'WORLD')])
print('Einträge TR/DE/WORLD:', [sum(len(v.get(c, [])) for v in g.values()) for c in ('TR', 'DE', 'WORLD')])
print('leere TR-Tage:', [k for k, v in g.items() if not v.get('TR')])
