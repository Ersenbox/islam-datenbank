#!/usr/bin/env python3
"""İslam "Tarihte Bugün" – BOŞ GÜNLER için 2. kaynak: İngilizce Vikipedi (2026-12-02, kullanıcı kararı "1. seçenek").

Sadece islam_tr.json içinde BOŞ olan günler doldurulur; dolu günlere ve tr.json'a dokunulmaz.
Kural (tr ile aynı mantık): sadece dini kayıt, şiddet/terör/siyaset yok, kayıt bağlı en.wikipedia makalesinde
tam tarih ("May 3, 1957" / "3 May 1957") geçmiyorsa YAZILMAZ.
Çeviri: makine çevirisi YOK. Adaylar tools/islam_en_adaylar.tsv'ye yazılır, Türkçe metin elle
tools/islam_en_ceviri.tsv'ye girilir (anahtar  MM-DD|yıl|kaynak  ->  Türkçe metin, "-" = alınmaz + neden).
Türkçe makale varsa (langlink) link tr.wikipedia'ya, yoksa en.wikipedia'ya gider.
Aufruf:  --part 1 3   |   --candidates   |   --merge
"""
import json, os, re, sys, time, urllib.parse
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(__file__))
import build_tarihte_bugun as B

sys.stdout.reconfigure(encoding='utf-8')
I = re.I
TB = 'data/tarihte_bugun'
PARTS = TB + '/parts_islam'
CORE = re.compile(r"\bislam(?!abad)|islamic|\bmuslim|mosque|masjid|caliph|mecca|medina|\bhajj|kaaba|ka'ba|qur'?an|\bkoran|hijra|hijri|prophet muhammad|companion of (the prophet|muhammad)|sahaba|umayyad|abbasid|al-andalus|saladin|ayyubid|mamluk|fatimid|shaykh al-islam|sheikh ul-islam|şeyhülislam|mufti|ulama|ulema|\bsufi|sufism|madrasa|madrasah|hadith|muhaddith|\bfiqh|mufassir|exegete of the qur|\brumi\b|ghazali|ghazzali|bukhari|ramadan|mawlid|\bimam\b|islamic scholar|religious scholar", I)
WEAK = re.compile(r"theologian|jurist|mystic|dervish|calligrapher|\bqadi\b|\bkadi\b|preacher|scholar", I)
CTX = re.compile(r"ottoman|turkish|\barab|persian|iranian|tatar|bosnian|seljuk|azerbaijani|kazakh|uzbek|afghan|pakistani|egyptian|syrian|iraqi|moroccan|maghreb|kurdish|andalusi|mughal|yemeni|tunisian|algerian|bengali muslim|indonesian|malay|daghestani|chechen|albanian muslim|somali|senegalese|malian|nigerian muslim", I)
CHRIST = re.compile(r"christian|catholic|protestant|bishop|priest|\bnun\b|\bmonk|\bpope|jesuit|franciscan|dominican|calvinist|presbyterian|luther|church|jewish|judaism|rabbi|orthodox|anglican|\bsaint\b|\bst\. |archbishop|cardinal|abbot|evangelical|hindu|buddhist|sikh|zoroastrian|coptic|maronite|crusade", I)
SECT = re.compile(r"ahmadi|baha'i|bahá'í|bahai|nation of islam|druze|ismaili imam|aga khan", I)
VIOLENCE = re.compile(r"attack|massacre|bomb|terror|\bisis\b|\bisil\b|islamic state|al-qaeda|al-qaida|assassinat|execut|suicide|explosi|hostage|genocide|stampede|burn|zawahiri|bin laden|baghdadi|taliban|\bshot\b|killed|\bkill|murder|riot|rebellion|revolt|uprising|coup|hamas|hezbollah|muslim brotherhood|jihad|israel|palestin|cartoon|\bfire\b|earthquake|crash|insurgen|militant|extremis|massacr|persecut|ban(s|ned)? ", I)
POLITICS = re.compile(r"politician|president|prime minister|revolutionary|activist|supreme leader|political|ayatollah|minister of|member of parliament|diplomat|general\b|military|army|governor|king of|emperor|shah\b", I)
NOISE = B.RULES['en'][2]
MODERN_OK = re.compile(r"mosque|masjid|diyanet|\bhajj|qur'?an|hagia sophia|islamic cooperation|islamic conference|islamic development|mufti|theolog|\bimam\b|ulema|ulama|shaykh al-islam|islamic scholar|religious scholar|kaaba|\bsufi|islamic university|hadith|reciter|qari", I)
MANUAL_OUT = set()  # elle çıkarılanlar islam_en_ceviri.tsv'de "-" ile işaretlenir


def religious(text, year):
    if CHRIST.search(text) or SECT.search(text) or VIOLENCE.search(text) or NOISE.search(text) or POLITICS.search(text):
        return False
    if not (CORE.search(text) or (WEAK.search(text) and CTX.search(text))):
        return False
    if isinstance(year, int) and year >= 1900 and not MODERN_OK.search(text):
        return False
    return True


def empty_days():
    cur = json.load(open(TB + '/islam_tr.json', encoding='utf-8'))
    return {k for k, v in cur.items() if not v}


def langlinks_tr(titles):
    out = {}
    for i in range(0, len(titles), 50):
        r = B.api('en', {'action': 'query', 'prop': 'langlinks', 'lllang': 'tr', 'lllimit': 'max', 'redirects': 1,
                         'titles': '|'.join(titles[i:i + 50])})
        q = r.get('query', {})
        back = {x['to']: x['from'] for x in q.get('redirects', [])}
        for p in q.get('pages', []):
            for ll in p.get('langlinks', []):
                out[back.get(p['title'], p['title'])] = ll.get('title')
    return out


def build_day(m, d):
    base = f'https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/%s/{m:02d}/{d:02d}'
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
    lens = B.page_info('en', titles) if titles else {}
    small = {t for t in titles if 0 < lens.get(t, 0) <= B.MAX_LEN}
    texts, out = {}, []
    for c in cands:
        need = sorted([p for p in c['pages'] if p in small and p not in texts], key=lambda t: lens.get(t, 0))[:4]
        if need:
            texts.update(B.page_text('en', need))
            for p in need: texts.setdefault(p, '')
        ph = B.phrases('en', d, m, abs(c['year']) if isinstance(c['year'], int) else c['year'])
        src = next((p for p in c['pages'] if p in texts and any(f in texts[p] for f in ph)), None)
        if not src: continue  # kanıt yok -> yazılmaz
        if any(o['year'] == str(c['year']) and o['src'] == src for o in out): continue
        out.append({'year': str(c['year']), 'en_text': c['text'], 'type': c['type'], 'src': src})
    if out:
        ll = langlinks_tr(sorted({o['src'] for o in out}))
        for o in out: o['tr_src'] = ll.get(o['src'])
    return out


def part(sm, em):
    os.makedirs(PARTS, exist_ok=True)
    path = f'{PARTS}/en_{sm}_{em}.json'
    res = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    todo = empty_days()
    day = date(2024, sm, 1)
    while day.year == 2024 and day.month <= em:
        k = f'{day.month:02d}-{day.day:02d}'
        if k in todo and k not in res:
            try: res[k] = build_day(day.month, day.day)
            except Exception as e: print('HATA', k, e, flush=True)
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(dict(sorted(res.items())), f, ensure_ascii=False, separators=(',', ':'))
            print(k, len(res.get(k, [])), flush=True)
        day += timedelta(days=1)
    print('FERTIG-PART', sm, em, flush=True)


def load_parts():
    res = {}
    for fn in sorted(os.listdir(PARTS)):
        if fn.startswith('en_'): res.update(json.load(open(os.path.join(PARTS, fn), encoding='utf-8')))
    return res


def key(k, e): return f"{k}|{e['year']}|{e['src']}"


def load_tr():
    p = 'tools/islam_en_ceviri.tsv'
    out = {}
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            line = line.rstrip('\n')
            if not line or line.startswith('#') or '\t' not in line: continue
            a, b = line.split('\t', 1)
            out[a] = b
    return out


def candidates():
    res, tr = load_parts(), load_tr()
    rows = [f"{key(k, e)}\t{e['type']}\t{e.get('tr_src') or ''}\t{e['en_text']}" for k, v in sorted(res.items()) for e in v]
    with open('tools/islam_en_adaylar.tsv', 'w', encoding='utf-8', newline='\n') as f:
        f.write('# anahtar\ttür\ttr makale\tİngilizce metin\n' + '\n'.join(rows) + '\n')
    miss = [r for r in rows if r.split('\t')[0] not in tr]
    print('aday', len(rows), 'çevirisi eksik', len(miss))


def merge():
    res, tr = load_parts(), load_tr()
    cur = json.load(open(TB + '/islam_tr.json', encoding='utf-8'))
    for v in cur.values():
        for e in v: e.setdefault('kaynak', 'tr.wikipedia')
    todo = empty_days()
    added, out_manual, missing = [], [], []
    for k, v in sorted(res.items()):
        if k not in todo: continue
        for e in v:
            t = tr.get(key(k, e))
            if t is None: missing.append(key(k, e)); continue
            if t.startswith('-'): out_manual.append((k, e, t[1:].strip())); continue
            if e.get('tr_src'):
                src, url = e['tr_src'], 'https://tr.m.wikipedia.org/wiki/' + urllib.parse.quote(e['tr_src'].replace(' ', '_'))
            else:
                src, url = e['src'], 'https://en.m.wikipedia.org/wiki/' + urllib.parse.quote(e['src'].replace(' ', '_'))
            cur[k].append({'year': e['year'], 'text': t, 'type': e['type'], 'src': src, 'url': url,
                           'kaynak': 'en.wikipedia', 'kanit': e['src'], 'en_text': e['en_text']})
            added.append((k, e, t))
    if missing:
        print('ÇEVİRİ EKSİK, yazılmadı:', len(missing)); print('\n'.join(missing[:20])); return
    order = {'olay': 0, 'vefat': 1, 'dogum': 2}
    for k in cur:
        cur[k].sort(key=lambda e: (order[e['type']], int(e['year']) if e['year'].lstrip('-').isdigit() else 0))
    with open(TB + '/islam_tr.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(cur, f, ensure_ascii=False, separators=(',', ':'))
    empty = [k for k, v in cur.items() if not v]
    total = sum(len(v) for v in cur.values())
    types = {}
    for v in cur.values():
        for e in v: types[e['type']] = types.get(e['type'], 0) + 1
    L = ['', '---', '', '# 2. kaynak: İngilizce Vikipedi (02.12.2026)', '',
         f'- Eklenen: **{len(added)}** kayıt (sadece boş günlere), elle çıkarılan aday: {len(out_manual)}',
         f'- Toplam şimdi: **{total}** (olay {types.get("olay",0)}, vefat {types.get("vefat",0)}, doğum {types.get("dogum",0)})',
         f'- Dolu gün: **{366 - len(empty)} / 366**, hâlâ boş: **{len(empty)}**',
         '- Her eklenen kayıtta: `kaynak: en.wikipedia`, kanıt makalesi (`kanit`) ve İngilizce orijinal metin (`en_text`).',
         '- Hassas 4 kayıt kullanıcı kararıyla KALDI (1924 halifelik, 1932 ezan, 1934 Ayasofya, 1981 Beheşti).', '',
         '## Eklenenler', '']
    L += [f'- {k} {e["year"]} ({e["type"]}): {t}  ← _{e["en_text"][:100]}_' for k, e, t in added]
    L += ['', '## Elle çıkarılan adaylar (kelime eşleşti ama uygun değil)', '']
    L += [f'- {k} {e["year"]}: {e["en_text"][:100]} — **{why}**' for k, e, why in out_manual]
    L += ['', '## Hâlâ boş günler (iki kaynakta da kanıtlı dini kayıt yok)', '', ', '.join(empty), '']
    with open(TB + '/islam_tr_rapor.md', 'a', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L))
    print('MERGE eklendi', len(added), 'toplam', total, 'dolu', 366 - len(empty), 'boş', len(empty))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--part': part(int(a[1]), int(a[2]))
    elif a and a[0] == '--candidates': candidates()
    elif a and a[0] == '--merge': merge()
    elif a and a[0] == '--day':
        m, d = map(int, a[1].split('-'))
        for e in build_day(m, d): print(e)
