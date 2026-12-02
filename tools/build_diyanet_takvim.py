#!/usr/bin/env python3
"""Diyanet "Dini Günler Listesi" (vakithesaplama.diyanet.gov.tr, 2025-2035) -> data/hicri/diyanet_takvim.json
 months: [["YYYY-MM-DD", hicri_ay(1-12), hicri_yil]]  (her Hicri ayın 1. günü, Diyanet'e göre)
 days:   [["YYYY-MM-DD", "MİRAC KANDİLİ" ...]]       (dini günler, Diyanet'in yazdığı miladi tarihte)
2026-12-02 (owner "UYGULA 1"): Hicri tarih tahmin edilmez, Diyanet'in ay başlarından hesaplanır."""
import html, json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
AY = {'MUHARREM': 1, 'SAFER': 2, 'R.EVVEL': 3, 'R.VVEL': 3, 'R.AHİR': 4, 'C.EVVEL': 5, 'C.AHİR': 6, 'REBİÜLEVVEL': 3, 'REBİÜLAHİR': 4, 'CEMAZİYELEVVEL': 5, 'CEMAZİYELAHİR': 6, 'ZİLKADE': 11, 'RECEB': 7, 'RECEP': 7, 'ŞABAN': 8,
      'RAMAZAN': 9, 'ŞEVVAL': 10, 'ZİLKADE': 11, 'ZİLHİCCE': 12}
MI = {'OCAK': 1, 'ŞUBAT': 2, 'MART': 3, 'NİSAN': 4, 'MAYIS': 5, 'HAZİRAN': 6, 'TEMMUZ': 7, 'AĞUSTOS': 8, 'EYLÜL': 9, 'EKİM': 10, 'KASIM': 11, 'ARALIK': 12}
months, days, bad = {}, {}, []
for y in range(2025, 2036):
    t = open(f'data/hicri/diyanet/{y}.html', encoding='utf-8', errors='ignore').read()
    for r in re.findall(r'<tr.*?</tr>', t, re.S):
        c = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, re.S)]
        if len(c) >= 7:  # 2028+: kandil gecesi "14/15", "11/12 OCAK" -> Diyanet'in ilk günü (kandil akşamı) alınır
            c = [c[0].split('/')[0].strip(), c[1].split('/')[0].strip()] + c[2:3] + [c[3].split('/')[0].strip()] + [re.sub(r'/[A-ZÇĞİÖŞÜ]+', '', c[4])] + c[5:]
        if len(c) < 7 or not c[0].isdigit() or not c[3].isdigit(): continue
        hd, ha, hy, gd = int(c[0]), c[1].replace(' ', '').upper(), int(c[2]) if c[2].isdigit() else None, int(c[3])
        m = re.match(r'([A-ZÇĞİÖŞÜ]+)\s*-?\s*(\d{4})', c[4].replace(' ', '').upper().replace('-', ' ').strip()) or re.match(r'([A-ZÇĞİÖŞÜ]+)\s*(\d{4})', c[4].upper().replace('-', ' ').replace('  ', ' '))
        if not m or ha not in AY or m.group(1) not in MI: bad.append(c); continue
        iso = f'{int(m.group(2)):04d}-{MI[m.group(1)]:02d}-{gd:02d}'
        if hd == 1: months[iso] = [iso, AY[ha], hy]
        name = c[6].strip('. ')
        if name: days.setdefault(iso, [])
        if name and name not in days[iso]: days[iso].append(name)
ms = sorted(months.values())
for a, b in zip(ms, ms[1:]):  # ay sırası kontrolü
    exp = (a[1] % 12) + 1
    if b[1] != exp: print('UYARI ay sırası', a, b)
json.dump({'kaynak': 'https://vakithesaplama.diyanet.gov.tr/ (Dini Günler Listesi 2025-2035)', 'months': ms,
           'days': sorted([k] + v for k, v in days.items())}, open('data/hicri/diyanet_takvim.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('ay başı', len(ms), 'ilk', ms[0], 'son', ms[-1], 'dini gün', len(days), 'okunamayan', len(bad))
for b in bad[:8]: print('BAD', b)
