#!/usr/bin/env python3
"""2026-12-08 (owner: "Türkiye'de olmuş olaylar, Almanya'da olmuş olaylar ve dünyada olmuş olaylar – 3 ayrı takvim,
gerçek kaynaklarla, 7'den 4-5'i paylaşılsın"): Tarihte Bugün in THREE calendars, only PROVEN events.

  TR    – Türkiye / Osmanlı / Selçuklu …   text from tr.wikipedia (Turkish)
  DE    – Deutschland / German states / Berlin  text from de.wikipedia (German)
  WORLD – the rest of the world           text from tr.wikipedia (Turkish)

Source: Wikimedia "On this day" feed (selected + events) of tr and de Wikipedia. Proof (same rule as build_tarihte_bugun.py):
one of the linked articles must contain the exact date ("8 Aralık 1953" / "8. Dezember 1971"); without proof the event is
NOT written. Max 5 per calendar and day. Link = the article with the proof.
Output: data/tarihte_bugun/takvim3.json  {"MM-DD": {"TR": [...], "DE": [...], "WORLD": [...]}}  item = {year, text, src, url}
Run (parallel parts, then merge):
  python tools/build_takvim3.py --part 1 3   (months 1-3)  …  python tools/build_takvim3.py --merge
"""
import json, os, re, sys, time, urllib.parse
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_tarihte_bugun as B  # http, api, page_info, page_text, phrases, RULES, MAX_LEN

sys.stdout.reconfigure(encoding='utf-8')
MAX = 5
TR_RX = B.RULES['tr'][0]
TR_RX_DE = B.RULES['de'][0]
DE_RX = re.compile(r"deutsch|Deutschland|\bBerlin|Preuß|Bayern|bayerisch|Sachsen|sächsisch|Hamburg|München|Köln|Frankfurt|Dresden|"
                   r"Leipzig|Stuttgart|\bBonn\b|\bDDR\b|\bBRD\b|Bundesrepublik|Bundestag|Bundesrat|Bundeskanzler|Bundespräsident|"
                   r"Reichstag|Reichskanzler|Weimarer|Wehrmacht|Bundeswehr|Hessen|hessisch|Hannover|Württemberg|\bBaden\b|Rheinland|"
                   r"Westfalen|Brandenburg|Mecklenburg|Thüringen|Holstein|Bremen|Nürnberg|Mainz|Heiligen Römischen Reich|"
                   r"Kaiserreich|NSDAP|Bismarck|Adenauer|Helmut Kohl|Merkel|Olaf Scholz|Schröder|Willy Brandt|Mauer|Wiedervereinigung")
MON_TR = B.MON['tr']


def feed(lang, m, d):
    base = f'https://api.wikimedia.org/feed/v1/wikipedia/{lang}/onthisday/%s/{m:02d}/{d:02d}'
    time.sleep(0.25); sel = B.http(base % 'selected').get('selected', [])
    time.sleep(0.25); evs = B.http(base % 'events').get('events', [])
    out, seen = [], set()
    for arr in (sel, evs):
        for x in arr:
            text = (x.get('text') or '').strip(); y = x.get('year')
            if not text or y is None or text in seen or not isinstance(y, int) or y < 1:
                continue
            seen.add(text)
            pages = [p['titles']['normalized'] for p in x.get('pages', []) if p.get('titles')]
            out.append({'year': y, 'text': text, 'pages': pages, 'hay': text + ' ' + ' '.join(pages[:3])})
    return out


DAYPAGE = {'tr': lambda m, d: f"{d} {B.MON['tr'][m - 1]}", 'de': lambda m, d: f"{d}. {B.MON['de'][m - 1]}"}
STOP = {'tr': re.compile(r'^==\s*(Doğumlar|Ölümler|Tatiller)', re.M), 'de': re.compile(r'^==\s*(Geboren|Gestorben|Feier)', re.M)}
START = {'tr': re.compile(r'^==\s*Olaylar\s*==', re.M), 'de': re.compile(r'^==\s*Ereignisse\s*==', re.M)}
WIKILINK = re.compile(r'\[\[([^|\]#]+)(?:#[^|\]]*)?(?:\|[^\]]*)?\]\]')


def daypage(lang, m, d):
    """2026-12-08: events of the Wikipedia day page ("8 Aralık" / "8. Dezember") – the feed has few Turkish events"""
    title = DAYPAGE[lang](m, d)
    r = B.api(lang, {'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main', 'titles': title, 'redirects': 1})
    try:
        raw = r['query']['pages'][0]['revisions'][0]['slots']['main']['content']
    except Exception:
        return []
    st = START[lang].search(raw)
    if not st:
        return []
    raw = raw[st.end():]
    en = STOP[lang].search(raw)
    if en:
        raw = raw[:en.start()]
    out, year = [], None
    for line in raw.split(chr(10)):
        if not line.startswith('*'):
            continue
        body = line.lstrip('*').strip()
        mm = re.match(r'^\[\[(\d{1,4})\]\]\s*[-–:]?\s*(.*)$', body) or re.match(r'^(\d{1,4})\s*[-–:]\s*(.*)$', body)
        if mm:
            year, body = int(mm.group(1)), mm.group(2)
        elif not line.startswith('**') or year is None:
            continue  # sub-item "** text" belongs to the year above
        if not body.strip():
            continue
        links = [t.strip() for t in WIKILINK.findall(body) if not re.fullmatch(r'\d{1,4}', t.strip())]
        text = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>', '', body)
        text = re.sub(r'\{\{[^}]*\}\}', '', B.norm(text)).strip(' -–:')
        if len(text) < 15 or not links:
            continue
        out.append({'year': year, 'text': text, 'pages': links, 'hay': text + ' ' + ' '.join(links[:3])})
    return out


def prove(lang, m, d, cands, limit, stop=None):
    """keeps the first `limit` candidates whose date is in one of their articles"""
    titles = sorted({p for c in cands for p in c['pages']})
    lens = B.page_info(lang, titles) if titles else {}
    small = {t for t in titles if 0 < lens.get(t, 0) <= B.MAX_LEN}
    texts, out = {}, []
    for c in cands:
        if len(out) >= limit or (stop and stop(out)):
            break  # 2026-12-08: stop early when every calendar is full
        need = sorted([p for p in c['pages'] if p in small and p not in texts], key=lambda t: lens.get(t, 0))[:4]
        if need:
            texts.update(B.page_text(lang, need))
            for p in need:
                texts.setdefault(p, '')
        ph = B.phrases(lang, d, m, c['year'])
        src = next((p for p in c['pages'] if p in texts and any(f in texts[p] for f in ph)), None)
        if not src or any(o['year'] == str(c['year']) and o['src'] == src for o in out):
            continue
        out.append({'year': str(c['year']), 'text': c['text'], 'src': src,
                    'url': f'https://{lang}.m.wikipedia.org/wiki/' + urllib.parse.quote(src.replace(' ', '_')),
                    '_lead': texts.get(src, '')[:2500], '_hay': c['hay']})
    if limit < 999:
        out.sort(key=lambda e: -int(e['year']))
    return out


def build_day(m, d):
    tr = feed('tr', m, d)
    de = feed('de', m, d)
    # 2026-12-08: + the list of the day page (feed first, no doubles)
    for lst, lang in ((tr, 'tr'), (de, 'de')):
        have = {(c['year'], c['text'][:40]) for c in lst}
        for c in daypage(lang, m, d):
            if (c['year'], c['text'][:40]) not in have and not any(c['year'] == x['year'] and set(c['pages'][:2]) & set(x['pages']) for x in lst):
                lst.append(c)
    EX_DE = B.RULES['de'][2]
    de_c = [c for c in de if DE_RX.search(c['hay']) and not TR_RX_DE.search(c['hay']) and not EX_DE.search(c['hay'])]  # no film/music trivia
    # 2026-12-08: Turkish events rarely name "Türkiye" (e.g. "TBMM … kararlaştırdı") -> prove ALL Turkish candidates first,
    # then TR = text or the start of the proof article names Türkiye / Osmanlı …, the rest = WORLD
    lead = lambda e: re.sub(r'\{\{[^{}]*\}\}|\[\[(Dosya|File|Kategori):[^\]]*\]\]|<[^>]+>', '', e['_lead'])[:400]  # first words of the article
    is_tr = lambda e: bool(TR_RX.search(e['_hay']) or re.search(r'Türk|Türkiye|Osmanlı', lead(e)))
    EX_TR = re.compile(B.RULES['tr'][2].pattern + r'|konser|gitarist', re.I)
    full = lambda out: sum(1 for e in out if is_tr(e)) >= MAX + 2 and sum(1 for e in out if not is_tr(e) and not EX_TR.search(e['_hay'])) >= MAX + 3
    proven = prove('tr', m, d, tr, 999, full)

    def first(L, ex=None):
        out = []
        for e in L:
            if ex and ex.search(e['_hay']):
                continue
            words = set(re.findall(r'[A-ZÇĞİÖŞÜ][\wçğıöşü]{3,}', e['text']))
            if any(o['year'] == e['year'] and words & set(re.findall(r'[A-ZÇĞİÖŞÜ][\wçğıöşü]{3,}', o['text'])) for o in out):
                continue  # the same event twice (feed + day page)
            out.append(e)
            if len(out) >= MAX:
                break
        return sorted(out, key=lambda e: -int(e['year']))
    clean = lambda L: [{k: v for k, v in e.items() if not k.startswith('_')} for e in L]
    order = {id(e): i for i, e in enumerate(proven)}
    proven.sort(key=lambda e: order[id(e)])
    return {'TR': clean(first([e for e in proven if is_tr(e)])), 'DE': clean(prove('de', m, d, de_c, MAX)),
            'WORLD': clean(first([e for e in proven if not is_tr(e)], EX_TR))}


def main_part(sm, em):
    os.makedirs('data/tarihte_bugun/parts3', exist_ok=True)
    path = f'data/tarihte_bugun/parts3/t3_{sm}_{em}.json'
    res = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    day = date(2024, sm, 1)
    while day.year == 2024 and day.month <= em:
        k = f'{day.month:02d}-{day.day:02d}'
        if k not in res:
            try:
                res[k] = build_day(day.month, day.day)
            except Exception as e:
                print('HATA', k, e, flush=True)
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(dict(sorted(res.items())), f, ensure_ascii=False, separators=(',', ':'))
            v = res.get(k, {})
            print(k, 'TR', len(v.get('TR', [])), 'DE', len(v.get('DE', [])), 'WORLD', len(v.get('WORLD', [])), flush=True)
        day += timedelta(days=1)
    print('FERTIG-PART', sm, em, len(res), flush=True)


def merge():
    res, d = {}, 'data/tarihte_bugun/parts3'
    for fn in sorted(os.listdir(d)):
        res.update(json.load(open(os.path.join(d, fn), encoding='utf-8')))
    doc = {'aciklama': '3 takvim (TR / DE / WORLD), sadece kanıtlı olaylar: bağlı Vikipedi makalesinde tam tarih geçiyor. '
                       'Kaynak: Wikimedia On this day (tr + de). tools/build_takvim3.py, 2026-12-08.',
           'gunler': dict(sorted(res.items()))}
    with open('data/tarihte_bugun/takvim3.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    n = {c: sum(len(v.get(c, [])) for v in res.values()) for c in ('TR', 'DE', 'WORLD')}
    print('merge', len(res), 'gün', n, 'boş TR/DE/WORLD:', [sum(1 for v in res.values() if not v.get(c)) for c in ('TR', 'DE', 'WORLD')])


if __name__ == '__main__':
    if sys.argv[1:2] == ['--part']:
        main_part(int(sys.argv[2]), int(sys.argv[3]))
    elif sys.argv[1:2] == ['--merge']:
        merge()
    elif sys.argv[1:2] == ['--day']:
        m, d = map(int, sys.argv[2].split('-'))
        print(json.dumps(build_day(m, d), ensure_ascii=False, indent=1))
