#!/usr/bin/env python3
"""2026-12-08 (owner: "Ayetler, sureler kesinlikle eksik yazılamaz, yarım yazılamaz"):
Some of the 365 daily verses are only half a sentence (oath chains "İncir ve zeytine and olsun,", "Birbirlerine dönüp
sorarlar:", verses starting with "Ancak / Sonra / Ve" …). This script adds to every day of data/daily/ayetler.json the
COMPLETE passage (bolum_*) – the single verse fields stay as they are (old app versions read them).

Rule: go back while the verse is the continuation of the one before, go forward while the sentence is not finished.
"Not finished" = the English (Sahih International) or the Turkish (Diyanet) translation ends with , ; : – or the next
Turkish verse starts small / with a joining word. Maximum 14 verses; longer -> reported, single verse kept (check by hand).
Texts: alquran.cloud quran-uthmani, tr.vakfi (Diyanet Vakfı), de.bubenheim, en.sahih.
Run:  python tools/build_ayet_bolumleri.py <folder with quran-uthmani.json tr.vakfi.json de.bubenheim.json en.sahih.json>
      (files of https://api.alquran.cloud/v1/quran/<edition>)"""
import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
CACHE = sys.argv[1] if len(sys.argv) > 1 else '.'
F = 'data/daily/ayetler.json'
AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
MAXV = 20  # 2026-12-08: 14 was too short for 53:35-49 and 70:19-35


def load(n):
    d = json.load(open(f'{CACHE}/{n}.json', encoding='utf-8'))['data']['surahs']
    return {(s['number'], a['numberInSurah']): a['text'].replace('﻿', '') for s in d for a in s['ayahs']}, {s['number']: len(s['ayahs']) for s in d}


# 2026-12-08: Turkish = Diyanet VAKFI meali (tr.vakfi). tr.diyanet (Diyanet İşleri) gives the text of a whole verse GROUP to every
# verse of it (841 equal neighbours, 81:3 even missing) -> 83 of 365 days did not fit the Arabic verse. tr.vakfi = one text per verse.
AR, NUM = load('quran-uthmani'); TR, _ = load('tr.vakfi'); DE, _ = load('de.bubenheim'); EN, _ = load('en.sahih')
JOIN_TR = re.compile(r'^(Ve|Ki|Oysa|Çünkü|Yahut|Veya|Fakat|Ancak|Sonra|Yoksa|Hatta|Halbuki)\b|^[a-zçğıöşü"“(]')
CLOSED = re.compile(r'[.!?…]\s*["”’»)\]]*\s*$')
OPEN = re.compile(r'[,;:—–-]\s*["”’)]?\s*$')


def continues(s, a):
    """verse (s, a) does not finish the sentence"""
    # 2026-12-08 (owner "b) evet"): ONLY the Turkish (Diyanet Vakfı) sentence decides – German/English made passages too long
    # (82:13-16 instead of 82:13-14). A Turkish text without end mark is not finished either.
    t = TR[(s, a)]
    # "…öldürüldü? diye." ends with a dot but the main clause of the "when …" chain is still to come (81:9 -> 81:14)
    return bool(OPEN.search(t) or not CLOSED.search(t) or re.search(r'\bdiye[.!]?\s*$', t))


def starts_mid(s, a):
    """verse (s, a) is the continuation of verse a-1"""
    if a <= 1:
        return False
    # joining word at the start ("Ancak, …", "Sonra …", "Veya …") = it answers / goes on from the verse before
    return bool(JOIN_TR.match(TR[(s, a)].strip())) or continues(s, a - 1)


def numbered(T, s, rng):
    """'(13) text (14) text' - the same translation of 2 verses (Diyanet joins e.g. 37:134-135) only once: '(134-135) text'"""
    parts = []
    for i in rng:
        if parts and parts[-1][2] == T[(s, i)]:
            parts[-1][1] = i
        else:
            parts.append([i, i, T[(s, i)]])
    return ' '.join(f'({a}{"-" + str(b) if b != a else ""}) {t}' for a, b, t in parts)


doc = json.load(open(F, encoding='utf-8'))
changed, long_ = [], []
for o in doc['ayetler']:
    s, a = o['sure_no'], o['ayet_no']
    x = y = a
    while x > 1 and starts_mid(s, x) and y - x < MAXV:
        x -= 1
    while y < NUM[s] and continues(s, y) and y - x < MAXV:
        y += 1
    if y - x >= MAXV or continues(s, y):
        long_.append((o['gun'], o['referans'], f'{s}:{x}-{y}'))
        x = y = a
    ref = f'{s}:{x}' if x == y else f'{s}:{x}-{y}'
    rng = range(x, y + 1)
    o['bolum_referans'] = ref
    o['bolum_ayetler'] = [{'no': i, 'arapca': AR[(s, i)], 'turkce': TR[(s, i)], 'almanca': DE[(s, i)], 'ingilizce': EN[(s, i)]} for i in rng]
    # 2026-12-08: verse numbers in Arabic-Indic digits (Latin digits at a line start were drawn as boxes on the card)
    o['bolum_arapca'] = ' '.join(f'{AR[(s, i)]} ﴿{str(i).translate(AR_DIGITS)}﴾' for i in rng) if x != y else AR[(s, a)]
    o['bolum_turkce'] = numbered(TR, s, rng) if x != y else TR[(s, a)]
    o['bolum_almanca'] = numbered(DE, s, rng) if x != y else DE[(s, a)]
    # 2026-12-08: the German translation may go on with a comma where the Turkish sentence ends -> only the LAST mark becomes "."
    o['bolum_almanca'] = re.sub(r'[,;:]\s*$', '.', o['bolum_almanca'].rstrip())
    o['bolum_kaynak'] = 'alquran.cloud: quran-uthmani, tr.vakfi (Diyanet Vakfı meali), de.bubenheim; bölüm sınırı: cümle sonu (tr.vakfi + de.bubenheim + en.sahih)'
    o['bolum_meal'] = 'Diyanet Vakfı meali'
    if x != y:
        changed.append((o['gun'], o['referans'], ref))
doc['aciklama_bolum'] = ('2026-12-08: bolum_* = günün ayetinin TAM bölümü (cümle yarım kalmasın diye önceki/sonraki ayetler eklendi). '
                         'Tek ayet alanları (arapca, turkce_meal …) aynen duruyor.')
json.dump(doc, open(F, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('Bölüm (birden fazla ayet):', len(changed))
for c in changed:
    print('  gün', c[0], c[1], '->', c[2])
print('Çok uzun / el ile bak:', len(long_))
for c in long_:
    print('  gün', c[0], c[1], c[2])
