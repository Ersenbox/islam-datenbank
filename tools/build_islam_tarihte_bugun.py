#!/usr/bin/env python3
"""İslam penceresi için "Tarihte Bugün" – SADECE dini/İslami ve KANITLI kayıtlar (2026-12-01, kullanıcı isteği).

Neden: data/tarihte_bugun/tr.json içindeki "ISLAM" etiketi gevşek kelime kuralından geliyor ("arap", "cami"
-> "Camilla", "Camilo", "Burc el-Arab oteli" bile ISLAM sayılmış). Bu araç o dosyaya DOKUNMAZ, yeni dosya yazar:
  data/tarihte_bugun/islam_tr.json  {"MM-DD": [{"year","text","type","src","url"}]}   type = olay | dogum | vefat
  data/tarihte_bugun/islam_tr_rapor.md  (çıkarılan eski kayıtlar + neden, eklenenler, boş günler)

Kaynak: Wikimedia "On this day" (tr: selected, events, births, deaths). Her kayıt için bağlı Vikipedi makalesi
indirilir; makalede tam tarih (ör. "3 Kasım 1957") geçmiyorsa kayıt YAZILMAZ (kafadan bilgi yok).
Şiddet/terör/siyaset kayıtları dini pencereye alınmaz (sade, huzurlu içerik).
Aufruf: python tools/build_islam_tarihte_bugun.py --part 1 3   (aylar 1..3)   |   --merge   |   --day 12-01
"""
import json, os, re, sys, time, urllib.parse
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(__file__))
import build_tarihte_bugun as B  # http, api, page_info, page_text, phrases, MAX_LEN

sys.stdout.reconfigure(encoding='utf-8')
LANG = 'tr'
I = re.I
# güçlü dini kelimeler (sadece kayıt METNİNDE aranır, makale başlığında değil -> "Camilla" hatası olmaz)
CORE = re.compile(r"islam(?!abad)|İslam|müslüman|camii?|camii|camisi|mescid|halife|hilafet|mekke|medine|hac|hac[ıi]|hacı aday|kâbe|kabe|kur'an|kuran-ı|hicret|hicri|peygamber|hz\.|sahabe|emevi|abbasi|abbâsî|endülüs|selahaddin|eyyubi|memlük|fatımi|fatimi|şeyhülislam|müftü|müftüsü|diyanet|ulema|mutasavvıf|tasavvuf|medrese|hadis|fıkıh|fakih|müfessir|muhaddis|mevlana|mevlânâ|yunus emre|gazali|gazzâlî|buhari|buhârî|ramazan|kandil|bedir|uhud|hendek|ezan|kelâm|kelam alim|tefsir|kıraat|imam|âlim|alim", I)
# tek başına belirsiz kelimeler: sadece İslami/Türk bağlamıyla
WEAK = re.compile(r"ilahiyat|tarikat|vaiz|sufi|sûfî|dergâh|tekke|zaviye|kadı|hattat|din bilgini|din adamı", I)
CTX = re.compile(r"osmanlı|türk|arap|fars|iran|tatar|boşnak|selçuklu|azerbaycan|kazak|özbek|afgan|pakistan|mısır|suriye|ırak|mağrib|faslı|kürt", I)
CHRIST = re.compile(r"hristiyan|katolik|protestan|piskopos|rahip|rahibe|keşiş|papa|cizvit|fransisken|dominikan|kalvinist|presbiteryen|luther|kilise|yahudi|haham|ortodoks|anglikan|skolastik|evanjelik|bekennende", I)
def STRONG_search(text):
    if CHRIST.search(text): return False
    return bool(CORE.search(text) or (WEAK.search(text) and CTX.search(text)))
# bunlar dini pencereye alınmaz
VIOLENCE = re.compile(r"saldır|katliam|bomba|terör|\bışid|\bişid|ıŞİD|el-kaide|suikast|idam|intihar|patlama|rehine|soykırım|izdiham|ateşe|zevahiri|bin ladin|bin laden|bağdadi|taliban|kurşun|öldürül|katledil|isyan|darbe|hamas|müslüman kardeşler|cihat|\bisrail|filistin|karikatür|yangın|deprem|kaza", I)
NOISE = B.RULES['tr'][2]  # spor, film, müzik ...
MODERN_OK = re.compile(r"camii?|camisi|diyanet|\bhac\b|kur'an|ayasofya|islam işbirliği|islam konferansı|islam kalkınma|müftü|ilahiyat|imam hatip|kâbe|mescid|\bimam\b|âlim|ulema|şeyhülislam", I)

# elle kontrol (2026-12-01): kelime eşleşti ama dini değil / uygun değil
MANUAL_OUT = {("01-09","1982"), ("05-19","1927"), ("06-03","1870"), ("03-05","2020"), ("12-01","1083"), ("10-31","644"), ("11-19","1935")}
# gerçek ama hassas (siyasi) – dosyada kalır, raporda kullanıcı kararına sunulur
SENSITIVE = {("03-03","1924"), ("07-18","1932"), ("11-24","1934"), ("06-28","1981")}

def religious(text, year):
    if not STRONG_search(text) or VIOLENCE.search(text) or NOISE.search(text): return False
    if isinstance(year, int) and year >= 1900 and not MODERN_OK.search(text): return False  # modern siyaset değil
    return True

def build_day(m, d):
    base = f'https://api.wikimedia.org/feed/v1/wikipedia/{LANG}/onthisday/%s/{m:02d}/{d:02d}'
    cands, seen = [], set()
    for kind, typ in (('selected', 'olay'), ('events', 'olay'), ('births', 'dogum'), ('deaths', 'vefat')):
        time.sleep(0.25)
        for x in B.http(base % kind).get(kind, []):
            text = (x.get('text') or '').strip(); y = x.get('year')
            if not text or y is None or text in seen or not religious(text, y): continue
            seen.add(text)
            pages = [p['titles']['normalized'] for p in x.get('pages', []) if p.get('titles')]
            cands.append({'year': y, 'text': text, 'type': typ, 'pages': pages})
    titles = sorted({p for c in cands for p in c['pages']})
    lens = B.page_info(LANG, titles) if titles else {}
    small = {t for t in titles if 0 < lens.get(t, 0) <= B.MAX_LEN}
    texts, out = {}, []
    for c in cands:
        need = sorted([p for p in c['pages'] if p in small and p not in texts], key=lambda t: lens.get(t, 0))[:4]
        if need:
            texts.update(B.page_text(LANG, need))
            for p in need: texts.setdefault(p, '')
        ph = B.phrases(LANG, d, m, abs(c['year']) if isinstance(c['year'], int) else c['year'])
        src = next((p for p in c['pages'] if p in texts and any(f in texts[p] for f in ph)), None)
        if not src: continue  # kanıt yok -> yazılmaz
        if any(o['year'] == str(c['year']) and o['src'] == src for o in out): continue
        out.append({'year': str(c['year']), 'text': c['text'], 'type': c['type'], 'src': src,
                    'url': f'https://{LANG}.m.wikipedia.org/wiki/' + urllib.parse.quote(src.replace(' ', '_'))})
    order = {'olay': 0, 'vefat': 1, 'dogum': 2}
    out.sort(key=lambda e: (order[e['type']], int(e['year']) if e['year'].lstrip('-').isdigit() else 0))
    return out

def part(sm, em):
    os.makedirs('data/tarihte_bugun/parts_islam', exist_ok=True)
    path = f'data/tarihte_bugun/parts_islam/{LANG}_{sm}_{em}.json'
    res = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    day = date(2024, sm, 1)
    while day.year == 2024 and day.month <= em:
        k = f'{day.month:02d}-{day.day:02d}'
        if k not in res:
            try: res[k] = build_day(day.month, day.day)
            except Exception as e: print('HATA', k, e, flush=True)
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(dict(sorted(res.items())), f, ensure_ascii=False, separators=(',', ':'))
            print(k, len(res.get(k, [])), flush=True)
        day += timedelta(days=1)
    print('FERTIG-PART', sm, em, flush=True)

def merge():
    new = {}
    d = 'data/tarihte_bugun/parts_islam'
    for fn in sorted(os.listdir(d)):
        if fn.startswith(LANG + '_'): new.update(json.load(open(os.path.join(d, fn), encoding='utf-8')))
    new = {k: [e for e in v if (k, e['year']) not in MANUAL_OUT and religious(e['text'], int(e['year']) if e['year'].lstrip('-').isdigit() else e['year'])] for k, v in new.items()}
    # eski "ISLAM" kayıtları: yeni kurala uyan ve kanıtlı olanlar kalır, diğerleri rapora
    old = json.load(open(f'data/tarihte_bugun/{LANG}.json', encoding='utf-8'))
    kept, removed = [], []
    for k, arr in old.items():
        for e in arr:
            if e.get('cat') != 'ISLAM': continue
            y = int(e['year']) if e['year'].lstrip('-').isdigit() else e['year']
            if religious(e['text'], y):
                lst = new.setdefault(k, [])
                if not any(o['year'] == e['year'] and (o['src'] == e['src'] or o['text'] == e['text']) for o in lst):
                    lst.insert(0, {'year': e['year'], 'text': e['text'], 'type': 'olay', 'src': e['src'], 'url': e['url']})
                kept.append((k, e))
            else:
                why = 'şiddet/siyaset' if VIOLENCE.search(e['text']) else 'modern siyaset' if isinstance(y, int) and y >= 1900 and STRONG_search(e['text']) else 'dini değil (yanlış etiket)'
                removed.append((k, e, why))
    allk = [f'{x.month:02d}-{x.day:02d}' for x in (date(2024, 1, 1) + timedelta(n) for n in range(366))]
    res = {k: new.get(k, []) for k in allk}
    with open(f'data/tarihte_bugun/{LANG}_islam.json'.replace(f'{LANG}_islam', f'islam_{LANG}'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'))
    full = [k for k in allk if res[k]]; empty = [k for k in allk if not res[k]]
    total = sum(len(v) for v in res.values())
    types = {}
    for v in res.values():
        for e in v: types[e['type']] = types.get(e['type'], 0) + 1
    L = [f'# İslam – Tarihte Bugün ({LANG}) – rapor', '',
         f'- Kayıt: **{total}** (olay {types.get("olay",0)}, vefat {types.get("vefat",0)}, doğum {types.get("dogum",0)})',
         f'- Dolu gün: **{len(full)} / 366**, boş gün: **{len(empty)}**',
         f'- Eski ISLAM etiketinden kalan: {len(kept)}, çıkarılan: {len(removed)}', '',
         '## Çıkarılan eski kayıtlar (tr.json\'a dokunulmadı, sadece yeni dosyada yok)', '']
    L += [f'- {k} {e["year"]}: {e["text"][:120]} — **{why}**' for k, e, why in removed]
    L += ['', '## Hassas kayıtlar (gerçek ve kaynaklı, ama siyasi – kalsın mı? kullanıcı karar verecek)', '']
    L += [f'- {k} {e["year"]}: {e["text"][:140]}' for k, v in res.items() for e in v if (k, e['year']) in SENSITIVE]
    L += ['', '## Elle çıkarılanlar (isim benzerliği, dini değil)', '', ', '.join(f'{k} {y}' for k, y in sorted(MANUAL_OUT))]
    L += ['', '## Boş günler (güvenilir kaynakta kanıtlı dini kayıt bulunamadı)', '', ', '.join(empty), '']
    with open(f'data/tarihte_bugun/islam_{LANG}_rapor.md', 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L))
    print('MERGE', total, 'kayıt,', len(full), 'dolu gün,', len(empty), 'boş, çıkarılan', len(removed), flush=True)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--part': part(int(a[1]), int(a[2]))
    elif a and a[0] == '--merge': merge()
    elif a and a[0] == '--day':
        m, d = map(int, a[1].split('-'))
        for e in build_day(m, d): print(e['type'], e['year'], e['text'][:100], '| kanıt:', e['src'])
