#!/usr/bin/env python3
"""Hicri takvimde bugün (2026-12-02, kullanıcı "UYGULA 1"): İslam tarihinin önemli günleri HİCRİ tarihe göre.
Her aday için tr.wikipedia makalesi indirilir; makalede gün + Hicri ay (yazım farkları dahil) geçmiyorsa YAZILMAZ.
Çıktı: data/hicri/hicri_gunler.json  [{"hm": ay(1-12), "hd": gün, "year": hicri yıl|null, "text", "type", "src", "url", "kanit"}]
Rapor: data/hicri/hicri_rapor.md (alınan + kanıt cümlesi, alınmayanlar)
"""
import json, re, sys, unicodedata, urllib.parse
sys.path.insert(0, __import__('os').path.dirname(__file__))
import build_tarihte_bugun as B
sys.stdout.reconfigure(encoding='utf-8')
AY = {1: ['muharrem'], 2: ['safer'], 3: ['rebiülevvel', 'rebiulevvel', 'rebî‘ülevvel'], 4: ['rebiülahir', 'rebiulahir', 'rebiülâhir'],
      5: ['cemaziyelevvel', 'cemâziyelevvel'], 6: ['cemaziyelahir', 'cemâziyelâhir', 'cemaziyelâhir', 'cemâziyelahir'], 7: ['recep', 'receb'],
      8: ['şaban', 'şâban'], 9: ['ramazan'], 10: ['şevval', 'şevvâl'], 11: ['zilkade', 'zilkâde', 'zilkaade'], 12: ['zilhicce']}
def norm(s): return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn').replace('ı', 'i')
# (hicri ay, gün, hicri yıl veya None, metin, tür, makale)
C = [
 (1, 1, None, 'Hicri yılbaşı: Hicri yılın ilk günü.', 'gun', 'Muharrem'),
 (1, 10, None, 'Aşure Günü.', 'gun', 'Aşure Günü'),
 (1, 10, 61, 'Kerbela Olayı: Hz. Hüseyin ve yakınları Kerbela\'da şehit edildi.', 'olay', 'Kerbela Muharebesi'),
 (3, 12, None, 'Mevlid Kandili: Hz. Muhammed\'in doğumunun yıldönümü.', 'gun', 'Mevlid Kandili'),
 (3, 12, 11, 'Hz. Muhammed vefat etti.', 'vefat', 'Muhammed'),
 (6, 22, 13, 'Hz. Ebû Bekir vefat etti.', 'vefat', 'Ebu Bekir'),
 (7, 27, None, 'Miraç Kandili.', 'gun', 'Miraç Kandili'),
 (8, 15, None, 'Berat Kandili.', 'gun', 'Berat Kandili'),
 (9, 1, None, 'Ramazan ayının ilk günü.', 'gun', 'Ramazan'),
 (9, 17, 2, 'Bedir Savaşı yapıldı.', 'olay', 'Bedir Muharebesi'),
 (9, 20, 8, 'Mekke\'nin Fethi.', 'olay', "Mekke'nin Fethi"),
 (9, 21, 40, 'Hz. Ali vefat etti.', 'vefat', 'Ali bin Ebu Talib'),
 (9, 27, None, 'Kadir Gecesi.', 'gun', 'Kadir Gecesi'),
 (10, 1, None, 'Ramazan Bayramı.', 'gun', 'Ramazan Bayramı'),
 (10, 7, 3, 'Uhud Savaşı yapıldı.', 'olay', 'Uhud Muharebesi'),
 (10, 15, 3, 'Uhud Savaşı yapıldı.', 'olay', 'Uhud Muharebesi'),
 (12, 9, None, 'Arefe Günü.', 'gun', 'Arefe'),
 (12, 9, 10, 'Veda Hutbesi okundu.', 'olay', 'Veda Hutbesi'),
 (12, 10, None, 'Kurban Bayramı.', 'gun', 'Kurban Bayramı'),
 (12, 18, 35, 'Hz. Osman şehit edildi.', 'vefat', 'Osman bin Affan'),
 (12, 26, 23, 'Hz. Ömer yaralandı.', 'olay', 'Ömer bin Hattab'),
 (11, 1, 6, 'Hudeybiye Antlaşması.', 'olay', 'Hudeybiye Antlaşması'),
 (3, 8, 1, 'Hicret: Hz. Muhammed Kuba\'ya ulaştı.', 'olay', 'Hicret'),
 (3, 12, 1, 'Hicret: Hz. Muhammed Kuba\'ya ulaştı.', 'olay', 'Hicret'),
 (7, 1, None, 'Üç aylar başladı (Recep ayı).', 'gun', 'Üç aylar'),
 (1, 1, 24, 'Hz. Ömer vefat etti.', 'vefat', 'Ömer bin Hattab'),
 (9, 10, None, 'Hz. Hatice vefat etti.', 'vefat', 'Hatice bint Hüveylid'),
 (5, 15, 3, 'Hz. Hasan doğdu.', 'dogum', 'Hasan bin Ali'),
 (8, 3, 4, 'Hz. Hüseyin doğdu.', 'dogum', 'Hüseyin bin Ali'),
]
titles = sorted({c[5] for c in C})
red = {}
r = B.api('tr', {'action': 'query', 'redirects': 1, 'titles': '|'.join(titles)})
for x in r.get('query', {}).get('redirects', []): red[x['from']] = x['to']
real = sorted({red.get(t, t) for t in titles})
texts = B.page_text('tr', real[:10]); texts.update(B.page_text('tr', real[10:20])); texts.update(B.page_text('tr', real[20:]))
ok, no = [], []
for hm, hd, hy, text, typ, art in C:
    a = red.get(art, art); t = texts.get(a, '')
    nt = norm(t)
    hit = None
    for ay in AY[hm]:
        for pat in (rf'\b{hd}\s+{norm(ay)}', rf'{norm(ay)}\s+ay[ıi]n[ıi]n\s+{hd}\.?\s'):
            m = re.search(pat, nt)
            if m: hit = m; break
        if hit: break
    if hit and (hy is None or str(hy) in nt[max(0, hit.start() - 200):hit.end() + 200]):
        ok.append({'hm': hm, 'hd': hd, 'year': hy, 'text': text, 'type': typ, 'src': a,
                   'url': 'https://tr.m.wikipedia.org/wiki/' + urllib.parse.quote(a.replace(' ', '_')),
                   'kanit': re.sub(r'\s+', ' ', t[max(0, hit.start() - 90):hit.end() + 90])})
    else:
        no.append((hm, hd, hy, text, a, 'makale yok' if not t else 'tarih makalede yok'))
json.dump(ok, open('data/hicri/hicri_gunler_aday.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for o in ok: print('OK', o['hd'], o['hm'], o['year'], o['text'], '||', o['kanit'][:200])
for n in no: print('NO', n)
