#!/usr/bin/env python3
"""İslam "Tarihte Bugün" – hâlâ BOŞ günler için Osmanlı + İslam tarihi (2026-12-02, kullanıcı kararı).

Sadece islam_tr.json içinde BOŞ olan günlere ekler (dolu günlere dokunmaz, tr.json'a dokunmaz).
Kaynaklar (hepsi kanıtlı):
  A) tr.json "TR" kayıtları (zaten tr.wikipedia'da tarihle doğrulanmış), yıl <= 1922, Osmanlı/Selçuklu konulu
  B) Wikidata: Osmanlı padişahları (Q15315411) doğum / vefat / tahta çıkış (gün hassasiyetli)
  C) Wikidata: Osmanlı Devleti'nin (Q12560) katıldığı muharebe/kuşatma + imzaladığı antlaşmalar
     B ve C: tr.wikipedia makalesi olmalı VE makalede tam tarih ("26 Ağustos 1071") geçmeli, yoksa YAZILMAZ.
  D) en.wikipedia adaylarından önceden "savaş" diye çıkarılan İslam tarihi savaşları (kullanıcı: "hepsini ekle")
     -> çeviri tools/islam_en_ceviri_savas.tsv (elle)
Her kayıtta "konu": "osmanli" | "islam".
Aufruf: --fetch (önbellek data/tarihte_bugun/parts_islam/osm_*.json)  |  --merge
"""
import json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
import build_tarihte_bugun as B
import build_islam_tarihte_bugun_en as E

sys.stdout.reconfigure(encoding='utf-8')
TB = 'data/tarihte_bugun'
P = TB + '/parts_islam'
OSM = re.compile(r"osmanlı|padişah|\bsultan|fetih|fethi|fethetti|kuşatma|muharebe|savaş|antlaşma|sadrazam|yeniçeri|selçuklu|tahta çıktı|şehzade|kanuni|yavuz|fatih", re.I)
BAD = re.compile(r"atatürk|cumhuriyet|tbmm|mustafa kemal|izmir'in kurtuluşu|kurtuluş savaşı|ermeni|soykırım|katliam|tehcir|türkiye|isyan|ayaklanma|baskın|imha|manastırı", re.I)
MON = B.MON['tr']


def sparql(q):
    url = 'https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': q, 'format': 'json'})
    time.sleep(1)
    return B.http(url).get('results', {}).get('bindings', [])


def v(b, k): return b[k]['value'] if k in b else None


def day_of(iso):  # "+1453-05-29T00:00:00Z" -> ("05-29", "1453")
    m = re.match(r'([+-]?)(\d+)-(\d\d)-(\d\d)', iso)
    if not m or m.group(3) == '00' or m.group(4) == '00': return None
    y = int(m.group(2)); y = -y if m.group(1) == '-' else y
    return f'{m.group(3)}-{m.group(4)}', y


Q_SULTAN = """SELECT DISTINCT ?p ?tr ?b ?bp ?d ?dp ?s ?sp WHERE {
 ?p p:P39 ?st . ?st ps:P39 wd:Q15315411 .
 OPTIONAL { ?st pqv:P580 [ wikibase:timeValue ?s ; wikibase:timePrecision ?sp ] }
 OPTIONAL { ?p p:P569/psv:P569 [ wikibase:timeValue ?b ; wikibase:timePrecision ?bp ] }
 OPTIONAL { ?p p:P570/psv:P570 [ wikibase:timeValue ?d ; wikibase:timePrecision ?dp ] }
 ?a schema:about ?p ; schema:isPartOf <https://tr.wikipedia.org/> ; schema:name ?tr . }"""
Q_BATTLE = """SELECT DISTINCT ?e ?tr ?k ?t ?tp ?s ?sp ?x ?xp WHERE {
 VALUES ?k { wd:Q178561 wd:Q188055 wd:Q1261499 wd:Q625298 wd:Q131569 }
 ?e wdt:P31 ?k .
 { ?e wdt:P710 wd:Q12560 } UNION { ?e wdt:P1891 wd:Q12560 } UNION { ?e wdt:P361 ?w . ?w wdt:P710 wd:Q12560 } UNION { ?e wdt:P1340 wd:Q12560 }
 OPTIONAL { ?e p:P585/psv:P585 [ wikibase:timeValue ?t ; wikibase:timePrecision ?tp ] }
 OPTIONAL { ?e p:P580/psv:P580 [ wikibase:timeValue ?s ; wikibase:timePrecision ?sp ] }
 OPTIONAL { ?e p:P582/psv:P582 [ wikibase:timeValue ?x ; wikibase:timePrecision ?xp ] }
 ?a schema:about ?e ; schema:isPartOf <https://tr.wikipedia.org/> ; schema:name ?tr . }"""
KIND = {'Q178561': 'muharebe', 'Q188055': 'kusatma', 'Q1261499': 'muharebe', 'Q625298': 'antlasma', 'Q131569': 'antlasma'}


def fetch():
    os.makedirs(P, exist_ok=True)
    cands = []  # {"day","year","type","text","src"}
    for b in sparql(Q_SULTAN):
        tr = v(b, 'tr')
        for key, prec, typ in (('b', 'bp', 'dogum'), ('d', 'dp', 'vefat'), ('s', 'sp', 'olay')):
            if v(b, key) and v(b, prec) == '11' and day_of(v(b, key)):
                day, y = day_of(v(b, key))
                cands.append({'day': day, 'year': y, 'type': typ, 'src': tr, 'kind': 'sultan'})
    print('padişah adayı', len(cands), flush=True)
    n0 = len(cands)
    for b in sparql(Q_BATTLE):
        tr, k = v(b, 'tr'), KIND[v(b, 'k').rsplit('/', 1)[1]]
        for key, prec, part in (('t', 'tp', ''), ('s', 'sp', 'bas'), ('x', 'xp', 'son')):
            if v(b, key) and v(b, prec) == '11' and day_of(v(b, key)):
                day, y = day_of(v(b, key))
                if y > 1922: continue
                cands.append({'day': day, 'year': y, 'type': 'olay', 'src': tr, 'kind': k, 'part': part})
    print('savaş/antlaşma adayı', len(cands) - n0, flush=True)
    # tekrarları at
    seen, uniq = set(), []
    for c in cands:
        t = (c['day'], c['year'], c['src'], c['type'], c.get('part', ''))
        if t not in seen: seen.add(t); uniq.append(c)
    titles = sorted({c['src'] for c in uniq})
    lens = B.page_info('tr', titles)
    texts = {}
    small = [t for t in titles if 0 < lens.get(t, 0) <= B.MAX_LEN]
    for i in range(0, len(small), 10):
        texts.update(B.page_text('tr', small[i:i + 10]))
        print('makale', min(i + 10, len(small)), '/', len(small), flush=True)
    ok = []
    for c in uniq:
        m, d = map(int, c['day'].split('-'))
        ph = B.phrases('tr', d, m, abs(c['year']))
        t = texts.get(c['src'], '')
        if not any(f in t for f in ph): continue
        if c['kind'] != 'sultan' and ('Osmanlı' not in t or c['year'] > 1920 or BAD.search(c['src'])): continue  # Osmanlı'yla ilgili değil
        ok.append(c)
    json.dump(ok, open(P + '/osm_wikidata.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('KANITLI', len(ok), 'aday', len(uniq), flush=True)


def text_of(c):
    s = c['src']
    if c['kind'] == 'sultan':
        name = re.sub(r'\s*\(.*\)$', '', s)
        return {'dogum': f'{name}, Osmanlı padişahı', 'vefat': f'{name}, Osmanlı padişahı',
                'olay': f'{name} Osmanlı tahtına çıktı.'}[c['type']]
    s = re.sub(r'\s*\((\d{3,4})\)$', r' (\1)', s)
    if c['kind'] == 'antlasma': return f'{s} imzalandı.'
    if c.get('part') == 'bas': return f'{s} başladı.'
    if c.get('part') == 'son': return f'{s} sona erdi.'
    return f'{s} yapıldı.'


def merge():
    cur = json.load(open(TB + '/islam_tr.json', encoding='utf-8'))
    empty = {k for k, v in cur.items() if not v}
    add = {}
    # A) tr.json TR kayıtları
    old = json.load(open(TB + '/tr.json', encoding='utf-8'))
    for k in empty:
        for e in old.get(k, []):
            y = int(e['year']) if e['year'].lstrip('-').isdigit() else 9999
            if e.get('cat') == 'TR' and y <= 1922 and OSM.search(e['text']) and not BAD.search(e['text']):
                add.setdefault(k, []).append({'year': e['year'], 'text': e['text'], 'type': 'olay', 'src': e['src'], 'url': e['url'],
                                             'kaynak': 'tr.wikipedia', 'konu': 'osmanli'})
    nA = sum(len(x) for x in add.values())
    # B + C) Wikidata, tr makalesinde kanıtlı
    nB = 0
    for c in json.load(open(P + '/osm_wikidata.json', encoding='utf-8')):
        k = c['day']
        if k not in empty or (c['kind'] != 'sultan' and BAD.search(c['src'])): continue
        lst = add.setdefault(k, [])
        if any(o['year'] == str(c['year']) and (o['src'] == c['src'] or c['src'] in o['text']) for o in lst): continue
        lst.append({'year': str(c['year']), 'text': text_of(c), 'type': c['type'], 'src': c['src'],
                    'url': 'https://tr.m.wikipedia.org/wiki/' + urllib.parse.quote(c['src'].replace(' ', '_')),
                    'kaynak': 'wikidata + tr.wikipedia', 'konu': 'osmanli'})
        nB += 1
    # D) geri eklenen İslam tarihi savaşları (en.wikipedia, elle çeviri)
    res = E.load_parts()
    tr = {}
    for line in open('tools/islam_en_ceviri_savas.tsv', encoding='utf-8'):
        if line.strip() and not line.startswith('#'):
            a, b = line.rstrip('\n').split('\t', 1); tr[a] = b
    nD = 0
    for k, arr in res.items():
        for e in arr:
            t = tr.get(E.key(k, e))
            if not t: continue
            src = e.get('tr_src') or e['src']
            url = ('https://tr.m.wikipedia.org/wiki/' if e.get('tr_src') else 'https://en.m.wikipedia.org/wiki/') + urllib.parse.quote(src.replace(' ', '_'))
            target = cur[k] if k not in empty else add.setdefault(k, [])
            if any(o['year'] == e['year'] and o.get('kanit', o['src']) in (e['src'], src) for o in target): continue
            target.append({'year': e['year'], 'text': t, 'type': e['type'], 'src': src, 'url': url, 'kaynak': 'en.wikipedia',
                           'kanit': e['src'], 'en_text': e['en_text'], 'konu': 'osmanli' if 'Osmanlı' in t else 'islam'})
            nD += 1
    for v_ in cur.values():
        for e in v_: e.setdefault('konu', 'islam')
    for k, lst in add.items(): cur[k].extend(lst)
    order = {'olay': 0, 'vefat': 1, 'dogum': 2}
    for k in cur:
        cur[k].sort(key=lambda e: (order[e['type']], int(e['year']) if e['year'].lstrip('-').isdigit() else 0))
    with open(TB + '/islam_tr.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(cur, f, ensure_ascii=False, separators=(',', ':'))
    emp = [k for k, v_ in cur.items() if not v_]
    total = sum(len(v_) for v_ in cur.values())
    L = ['', '---', '', '# 3. adım: Osmanlı + İslam tarihi (02.12.2026)', '',
         f'- tr.json Osmanlı kayıtları (zaten kanıtlı): **{nA}**',
         f'- Wikidata padişah / savaş / antlaşma (tr.wikipedia makalesinde tarih kanıtlı): **{nB}**',
         f'- Geri eklenen İslam tarihi savaşları (kullanıcı: "hepsini ekle"): **{nD}**',
         f'- Toplam: **{total}**, dolu gün **{366 - len(emp)} / 366**, boş **{len(emp)}**', '',
         '## Hâlâ boş günler', '', ', '.join(emp), '']
    with open(TB + '/islam_tr_rapor.md', 'a', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L))
    print('MERGE A', nA, 'B/C', nB, 'D', nD, 'toplam', total, 'dolu', 366 - len(emp), 'boş', len(emp))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--fetch': fetch()
    elif a and a[0] == '--merge': merge()


# 2026-12-02 (owner: "dolu günlere de ekle"): Osmanlı kayıtları (A + B/C) DOLU günlere de; zaten olan / elle silinen tekrar eklenmez
SKIP = {('02-19', '1915', 'Çanakkale Savaşı deniz harekâtları başladı.'), ('07-14', '1683', 'Kahlenberg Muharebesi başladı.'),
        ('08-05', '1916', 'Romani Muharebesi sona erdi.')}
SKIP |= set([('01-20', '1918', 'İmroz Deniz Muharebesi (1918) yapıldı.'), ('01-21', '1774', 'I. Abdülhamid Osmanlı padişahı ve İslam halifesi oldu.'), ('02-09', '1640', 'İbrahim Osmanlı tahtına çıktı.'), ('05-29', '1453', "İstanbul'un Fethi sona erdi."), ('08-29', '1526', 'Mohaç Muharebesi yapıldı.'), ('09-12', '1683', 'Kahlenberg Muharebesi sona erdi.')])  # 02.12. ikinci elle tekrar temizliği


def merge_dolu():
    cur = json.load(open(TB + '/islam_tr.json', encoding='utf-8'))
    def has(k, y, src, text):
        return (k, y, text) in SKIP or any(o['year'] == y and (o['src'] == src or o['text'] == text or src in o['text']) for o in cur[k])
    n = 0
    old = json.load(open(TB + '/tr.json', encoding='utf-8'))
    for k, arr in old.items():
        for e in arr:
            y = int(e['year']) if e['year'].lstrip('-').isdigit() else 9999
            if e.get('cat') == 'TR' and y <= 1922 and OSM.search(e['text']) and not BAD.search(e['text']) and not has(k, e['year'], e['src'], e['text']):
                cur[k].append({'year': e['year'], 'text': e['text'], 'type': 'olay', 'src': e['src'], 'url': e['url'], 'kaynak': 'tr.wikipedia', 'konu': 'osmanli'}); n += 1
    for c in json.load(open(P + '/osm_wikidata.json', encoding='utf-8')):
        k, y, t = c['day'], str(c['year']), text_of(c)
        if (c['kind'] != 'sultan' and BAD.search(c['src'])) or has(k, y, c['src'], t): continue
        cur[k].append({'year': y, 'text': t, 'type': c['type'], 'src': c['src'],
                       'url': 'https://tr.m.wikipedia.org/wiki/' + urllib.parse.quote(c['src'].replace(' ', '_')),
                       'kaynak': 'wikidata + tr.wikipedia', 'konu': 'osmanli'}); n += 1
    order = {'olay': 0, 'vefat': 1, 'dogum': 2}
    for k in cur:
        cur[k].sort(key=lambda e: (order[e['type']], int(e['year']) if e['year'].lstrip('-').isdigit() else 0))
    with open(TB + '/islam_tr.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(cur, f, ensure_ascii=False, separators=(',', ':'))
    emp = [k for k, v_ in cur.items() if not v_]; total = sum(len(v_) for v_ in cur.values())
    with open(TB + '/islam_tr_rapor.md', 'a', encoding='utf-8', newline='\n') as f:
        f.write(f'\n# 4. adım: Osmanlı kayıtları dolu günlere de (02.12.2026)\n\n- Eklenen: **{n}**, toplam **{total}**, dolu gün **{366 - len(emp)} / 366**, boş **{len(emp)}**\n')
    print('DOLU eklendi', n, 'toplam', total, 'dolu', 366 - len(emp), 'boş', len(emp))


if __name__ == '__main__' and sys.argv[1:2] == ['--dolu']:
    merge_dolu()


# 2026-12-02 (owner: "2 Aralık'tan başlamalısın"): kalan BOŞ günler – tr.wikipedia "Tarihte bugün" içinden Osmanlı dönemi
# (yıl <= 1922, metinde Osmanlı/Türk/İstanbul … geçen) olay, doğum, vefat; bağlı makalede tam tarih yoksa YAZILMAZ.
CTX_OSM = re.compile(r"osmanlı|\btürk|istanbul|dersaadet|padişah|\bsultan|sadrazam|\bpaşa|şeyhülislam|kırım hanı|tatar|boşnak|arnavut", re.I)


def resolve(titles):  # yönlendirme sayfası -> asıl makale ("Namık Kemal" bir yönlendirme)
    out = {}
    for i in range(0, len(titles), 50):
        r = B.api('tr', {'action': 'query', 'redirects': 1, 'titles': '|'.join(titles[i:i + 50])})
        for x in r.get('query', {}).get('redirects', []): out[x['from']] = x['to']
    return out


def fill_rest():
    cur = json.load(open(TB + '/islam_tr.json', encoding='utf-8'))
    import subprocess  # hedef: 4. adımdan sonra (git HEAD~?) boş olan 50 gün = dosyadaki ilk "boş" listesi
    base = json.loads(subprocess.run(['git', 'show', 'be5cbe7:' + TB + '/islam_tr.json'], capture_output=True, text=True, encoding='utf-8').stdout)
    empty = sorted(k for k, v_ in base.items() if not v_)
    noise = B.RULES['tr'][2]
    n = 0
    for k in empty:
        m, d = map(int, k.split('-'))
        cands = []
        for kind, typ in (('events', 'olay'), ('births', 'dogum'), ('deaths', 'vefat')):
            for x in B.http(f'https://api.wikimedia.org/feed/v1/wikipedia/tr/onthisday/{kind}/{m:02d}/{d:02d}').get(kind, []):
                text, y = (x.get('text') or '').strip(), x.get('year')
                if not isinstance(y, int) or y > 1922 or not CTX_OSM.search(text) or BAD.search(text) or noise.search(text): continue
                if typ != 'olay':
                    mm = re.search(r'\((?:d|ö)\.\s*(\d{3,4})', text)  # kişi Osmanlı döneminde yaşamış olmalı
                    if typ == 'dogum' and y > 1900: continue
                pages = [p['titles']['normalized'] for p in x.get('pages', []) if p.get('titles')]
                cands.append({'year': y, 'text': text, 'type': typ, 'pages': pages})
        titles = sorted({p for c in cands for p in c['pages']})
        red = resolve(titles) if titles else {}
        for c in cands: c['pages'] = [red.get(p, p) for p in c['pages']]
        titles = sorted({p for c in cands for p in c['pages']})
        lens = B.page_info('tr', titles) if titles else {}
        texts = {}
        small = [t for t in titles if 0 < lens.get(t, 0) <= B.MAX_LEN]
        for i in range(0, len(small), 10): texts.update(B.page_text('tr', small[i:i + 10]))
        for c in cands:
            ph = B.phrases('tr', d, m, c['year'])
            src = next((p for p in c['pages'] if any(f in texts.get(p, '') for f in ph)), None)
            if not src or any(o['year'] == str(c['year']) and o['src'] == src for o in cur[k]): continue
            cur[k].append({'year': str(c['year']), 'text': c['text'], 'type': c['type'], 'src': src,
                           'url': 'https://tr.m.wikipedia.org/wiki/' + urllib.parse.quote(src.replace(' ', '_')),
                           'kaynak': 'tr.wikipedia', 'konu': 'osmanli'}); n += 1
        print(k, len(cur[k]), flush=True)
    order = {'olay': 0, 'vefat': 1, 'dogum': 2}
    for k in cur:
        cur[k].sort(key=lambda e: (order[e['type']], int(e['year']) if e['year'].lstrip('-').isdigit() else 0))
    with open(TB + '/islam_tr.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(cur, f, ensure_ascii=False, separators=(',', ':'))
    emp = [k for k, v_ in cur.items() if not v_]; total = sum(len(v_) for v_ in cur.values())
    with open(TB + '/islam_tr_rapor.md', 'a', encoding='utf-8', newline='\n') as f:
        f.write(f'\n# 5. adım: kalan boş günler – tr.wikipedia Osmanlı dönemi kayıtları (02.12.2026)\n\n- Eklenen: **{n}**, toplam **{total}**, dolu gün **{366 - len(emp)} / 366**, boş **{len(emp)}**\n\n## Hâlâ boş\n\n{", ".join(emp)}\n')
    print('REST eklendi', n, 'toplam', total, 'dolu', 366 - len(emp), 'boş', len(emp), emp)


if __name__ == '__main__' and sys.argv[1:2] == ['--rest']:
    fill_rest()
