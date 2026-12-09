#!/usr/bin/env python3
"""2026-12-09 (owner: "Koskoca Türkiye'de hiçbir olay olmadı mı bugün? … önceki versiyondaki olayları tekrar yükle"):
The proof rule (exact date in the linked article) left the Türkiye calendar empty on some days – big Turkish articles
("Türkiye", "TBMM", "Ankara") are not checked and many Turkish articles do not repeat the full date.
This script reads the "Olaylar" list of every tr.wikipedia day page ("9 Aralık" …) and keeps the events IN TÜRKİYE
(Turkish places / institutions). Source = the day page itself (like app version 1.3). They are added to takvim3.json
(after the proven ones) up to 7 per day; the raw list is kept in data/tarihte_bugun/tr_gun_sayfasi.json.
Run:  python tools/takvim3_tr_daypage.py   (then python tools/takvim3_fix.py is NOT needed again – run this last)"""
import json, os, re, sys, urllib.parse
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_takvim3 as T

sys.stdout.reconfigure(encoding='utf-8')
MAX = 7
TRX = re.compile(T.TR_RX.pattern + r"|TBMM|Meclis|Cumhurbaşkan|Başbakan|Bakanlığ|Bakanı|Genel Müdürlü|Üniversitesi|"
                 r"İzmir|Bursa|Adana|Konya|Antalya|Trabzon|Erzurum|Diyarbakır|Kayseri|Samsun|Eskişehir|Gaziantep|Mersin|"
                 r"Edirne|Çanakkale|Hatay|Van\b|Malatya|Sivas|Kocaeli|Zonguldak|Haliç|Boğaz|Galata|Beyoğlu|Kadıköy|Üsküdar|"
                 r"DSİ|TRT|YÖK|Diyanet|Türk\b|Türk |Türkçe", re.I)
CACHE = 'data/tarihte_bugun/tr_gun_sayfasi.json'
raw = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
d = date(2024, 1, 1)
while d.year == 2024:
    k = f'{d.month:02d}-{d.day:02d}'
    if k not in raw:
        try:
            title = T.DAYPAGE['tr'](d.month, d.day)
            url = 'https://tr.m.wikipedia.org/wiki/' + urllib.parse.quote(title.replace(' ', '_'))
            raw[k] = [{'year': str(c['year']), 'text': c['text'], 'src': title, 'url': url}
                      for c in T.daypage('tr', d.month, d.day) if TRX.search(c['hay'])]
        except Exception as e:
            print('HATA', k, e, flush=True)
        if len(raw) % 30 == 0:
            json.dump(raw, open(CACHE, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
    d += timedelta(days=1)
json.dump(dict(sorted(raw.items())), open(CACHE, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))

# 2026-12-09: stricter – only the TEXT counts (links led to Edison / Yeltsin) and no general words (Başbakan, Bakanlığı …
# are also used for other countries)
TR_TEXT = re.compile(r"Türkiye|Türk|Osmanlı|İstanbul|Ankara|İzmir|Bursa|Adana|Konya|Antalya|Trabzon|Erzurum|Diyarbakır|"
                     r"Kayseri|Samsun|Eskişehir|Gaziantep|Mersin|Edirne|Çanakkale|Hatay|Malatya|Sivas|Kocaeli|Zonguldak|Sincan|"
                     r"Haliç|Galata|Beyoğlu|Kadıköy|Üsküdar|Anadolu|Kıbrıs|Atatürk|Mustafa Kemal|İnönü|Menderes|Demirel|Ecevit|"
                     r"Özal|Erbakan|TBMM|Büyük Millet Meclisi|Danıştay|Yargıtay|Anayasa Mahkemesi|DSİ|TRT|YÖK|Diyanet|"
                     r"Selçuklu|padişah|Padişah|sadrazam|Sadrazam|Tanzimat|Kurtuluş Savaşı|Çerkez Ethem|CHP|MHP|DYP|ANAP|Refah Partisi")
OTHER = re.compile(r"^(Rusya|ABD|Amerika|Fransa|Almanya|İngiltere|Birleşik Krallık|Japonya|Çin|İtalya|İspanya|Yunanistan)")
for k in list(raw):
    raw[k] = [e for e in raw[k] if TR_TEXT.search(e['text']) and not OTHER.search(e['text'])]

F = 'data/tarihte_bugun/takvim3.json'
doc = json.load(open(F, encoding='utf-8'))
added = moved = 0
for k, v in doc['gunler'].items():
    # 2026-12-09: Turkish events that landed in WORLD (a hidden control sign broke the Turkey check of the big run) -> TR
    stay = []
    for e in v.get('WORLD', []):
        if TR_TEXT.search(e['text']) and not OTHER.search(e['text']):
            v.setdefault('TR', []).append(e); moved += 1
        else:
            stay.append(e)
    # and TR entries without a Turkey word in the TEXT (they came in through a link only, e.g. Zanzibar 1963) -> WORLD
    keep_tr = []
    for e in v.get('TR', []):
        if TR_TEXT.search(e['text']) and not OTHER.search(e['text']):
            keep_tr.append(e)
        else:
            stay.append(e); moved += 1
    v['TR'] = keep_tr
    v['WORLD'] = sorted(stay, key=lambda e: -int(e['year']) if str(e['year']).lstrip('-').isdigit() else 0)[:7]
    have = v.get('TR', [])
    for e in raw.get(k, []):
        if len(have) >= MAX:
            break
        if any(h['year'] == e['year'] for h in have):
            continue
        have.append(e)
        added += 1
    have.sort(key=lambda e: -int(e['year']) if str(e['year']).lstrip('-').isdigit() else 0)
    v['TR'] = have
doc['aciklama_tr'] = '2026-12-09: TR ergänzt aus der tr.wikipedia-Tagesseite (Olaylar, Ereignisse in der Türkei) – Quelle = Tagesseite.'
json.dump(doc, open(F, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
g = doc['gunler']
print('aus WORLD verschoben:', moved, '| Tagesseiten:', len(raw), '| TR ergänzt:', added, '| leer TR:', sum(1 for v in g.values() if not v.get('TR')),
      '| TR gesamt:', sum(len(v.get('TR', [])) for v in g.values()))
print('leere TR-Tage:', [k for k, v in g.items() if not v.get('TR')])
