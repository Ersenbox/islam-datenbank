#!/usr/bin/env python3
"""İslam "Tarihte Bugün" story kartları (1080x1920) – 2026-12-02.
Girdi : data/tarihte_bugun/islam_tr.json
Çıktı : <out>/tarih-MM-DD.webp  (+ <out>/index.json: hangi günün kartı var, başlık, kayıt sayısı)
Arka plan: 3 kendi desenimiz (koyu yeşil + altın) + istenirse <bgdir> içindeki kullanıcı resimleri (jpg/png/webp),
           gün sırasına göre dönüşümlü kullanılır.
Aufruf: python tools/render_tarih_kartlari.py <out> <logo.png> [bgdir] [--only MM-DD]
"""
import json, math, os, sys
from datetime import date, timedelta
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.stdout.reconfigure(encoding='utf-8')
W, H = 1080, 1920
GOLD = (212, 175, 55); GOLD2 = (240, 214, 130); WHITE = (250, 247, 238); SOFT = (214, 226, 218)
F = 'C:/Windows/Fonts/'
def font(n, s): return ImageFont.truetype(F + n, s)
MON = ['Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık']
TYP = {'olay': 'OLAY', 'dogum': 'DOĞUM', 'vefat': 'VEFAT'}


def gradient(top, bottom):
    im = Image.new('RGB', (W, H), top); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return im


def star(d, cx, cy, r, col, w=2):
    pts = []
    for i in range(16):
        a = math.pi / 8 * i - math.pi / 2; rr = r if i % 2 == 0 else r * 0.62
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.line(pts + [pts[0]], fill=col, width=w)


def frame(im):
    d = ImageDraw.Draw(im)
    for m, w in ((34, 4), (50, 2)):
        d.rounded_rectangle([m, m, W - m, H - m], radius=40, outline=GOLD, width=w)
    for cx, cy in ((50, 50), (W - 50, 50), (50, H - 50), (W - 50, H - 50)):
        star(d, cx, cy, 30, GOLD2, 3)
    return im


def bg1():  # sekiz köşeli yıldız deseni
    im = gradient((10, 64, 46), (4, 30, 22)); ov = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(ov)
    for y in range(0, H + 120, 120):
        for x in range(0, W + 120, 120):
            star(d, x + (60 if (y // 120) % 2 else 0), y, 42, (212, 175, 55, 38), 2)
    im.paste(ov, (0, 0), ov); return frame(im)


def bg2():  # mihrap kemeri
    im = gradient((7, 48, 52), (3, 24, 30)); ov = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(ov)
    for k, a in ((0, 70), (26, 40), (52, 22)):
        x0, x1, top = 120 + k, W - 120 - k, 300 + k
        d.arc([x0, top, x1, top + (x1 - x0)], 180, 360, fill=(212, 175, 55, a), width=4)
        d.line([(x0, top + (x1 - x0) // 2), (x0, H - 160)], fill=(212, 175, 55, a), width=4)
        d.line([(x1, top + (x1 - x0) // 2), (x1, H - 160)], fill=(212, 175, 55, a), width=4)
    im.paste(ov, (0, 0), ov); return frame(im)


def bg3():  # köşe rozetleri + ince çizgiler
    im = gradient((22, 70, 40), (6, 34, 20)); ov = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(ov)
    for y in range(0, H, 48): d.line([(0, y), (W, y + 120)], fill=(212, 175, 55, 14), width=2)
    for cx, cy in ((W // 2, 250), (W // 2, H - 250)):
        for r in (150, 110, 70): star(d, cx, cy, r, (212, 175, 55, 46), 3)
    im.paste(ov, (0, 0), ov); return frame(im)


def user_bg(path):
    im = Image.open(path).convert('RGB'); s = max(W / im.width, H / im.height)
    im = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)))
    l, t = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((l, t, l + W, t + H))


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def pick(entries):
    pr = {'olay': 0, 'vefat': 1, 'dogum': 2}
    # 2026-12-02: dini (konu islam) kayıtlar önce, sonra Osmanlı olayları
    sel = sorted(entries, key=lambda e: (0 if e.get('konu') == 'islam' else 1, pr[e['type']]))[:4]
    return sorted(sel, key=lambda e: int(e['year']) if e['year'].lstrip('-').isdigit() else 0)


def card(bg, logo, m, d, entries):
    im = bg.copy()
    dr = ImageDraw.Draw(im)
    dr.ellipse([W // 2 - 92, 88, W // 2 + 92, 272], fill=(250, 246, 232), outline=GOLD, width=5)
    lg = logo.resize((150, 150)); im.paste(lg, ((W - 150) // 2, 105), lg)
    def center(y, t, f, col):
        dr.text(((W - dr.textlength(t, font=f)) / 2, y), t, font=f, fill=col)
    center(300, 'TARİHTE BUGÜN', font('georgiab.ttf', 74), GOLD2)
    center(395, f'{d} {MON[m - 1]}', font('georgia.ttf', 86), WHITE)
    star(dr, W // 2, 515, 18, GOLD, 3); dr.line([(260, 515), (W // 2 - 34, 515)], fill=GOLD, width=2); dr.line([(W // 2 + 34, 515), (W - 260, 515)], fill=GOLD, width=2)
    sel = pick(entries)
    area_top, area_bot, maxw = 610, H - 290, W - 2 * 130
    for size in (54, 50, 46, 42, 38, 34, 31, 28):
        fy, ft, fl = font('georgiab.ttf', int(size * 1.35)), font('georgia.ttf', size), font('segoeuib.ttf', int(size * 0.6))
        blocks = [(e, wrap(dr, e['text'], ft, maxw)) for e in sel]
        need = sum(int(size * 1.35) + 14 + len(ls) * int(size * 1.28) for e, ls in blocks) + 48 * (len(blocks) - 1)
        if need <= area_bot - area_top: break
    y = area_top + max(0, (area_bot - area_top - need) // 2)
    ov = Image.new('RGBA', (W, H)); od = ImageDraw.Draw(ov)  # okunurluk paneli, yazı kadar
    od.rounded_rectangle([86, y - 50, W - 86, y + need + 50], radius=36, fill=(0, 0, 0, 125), outline=(212, 175, 55, 90), width=2)
    im.paste(ov, (0, 0), ov); dr = ImageDraw.Draw(im)
    for i, (e, ls) in enumerate(blocks):
        yr = e['year'] if not e['year'].startswith('-') else 'MÖ ' + e['year'][1:]
        dr.text((130, y), yr, font=fy, fill=GOLD2)
        lx = 130 + dr.textlength(yr, font=fy) + 22
        tag = TYP[e['type']]
        tw = dr.textlength(tag, font=fl)
        dr.rounded_rectangle([lx, y + int(size * 0.42), lx + tw + 24, y + int(size * 0.42) + int(size * 0.6) + 14], radius=12, outline=GOLD, width=2)
        dr.text((lx + 12, y + int(size * 0.42) + 4), tag, font=fl, fill=GOLD2)
        y += int(size * 1.35) + 14
        for l in ls:
            dr.text((130, y), l, font=ft, fill=WHITE); y += int(size * 1.28)
        if i < len(blocks) - 1:
            y += 20; dr.line([(W // 2 - 90, y), (W // 2 + 90, y)], fill=(212, 175, 55), width=1); y += 28
    if len(entries) > len(sel):
        center(H - 270, f'+{len(entries) - len(sel)} kayıt daha', font('segoeui.ttf', 30), SOFT)
    center(H - 190, 'Kaynak: Vikipedi', font('segoeui.ttf', 32), SOFT)
    center(H - 140, 'mykiezberlin.com · İslam', font('segoeuib.ttf', 34), GOLD2)
    return im


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    out, logo_p = a[0], a[1]; bgdir = a[2] if len(a) > 2 else None
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
    os.makedirs(out, exist_ok=True)
    data = json.load(open('data/tarihte_bugun/islam_tr.json', encoding='utf-8'))
    logo = Image.open(logo_p).convert('RGBA')
    bgs = [bg1(), bg2(), bg3()]
    if bgdir and os.path.isdir(bgdir):
        bgs += [user_bg(os.path.join(bgdir, f)) for f in sorted(os.listdir(bgdir)) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
    index = {}
    day = date(2024, 1, 1)
    for n in range(366):
        k = f'{day.month:02d}-{day.day:02d}'
        if data.get(k) and (not only or k == only):
            im = card(bgs[n % len(bgs)], logo, day.month, day.day, data[k])
            im.save(f'{out}/tarih-{k}.webp', 'WEBP', quality=80, method=6)
            sel = pick(data[k])
            index[k] = {'n': len(data[k]), 'first': f"{sel[0]['year']}: {sel[0]['text']}"}
        day += timedelta(days=1)
    if not only:
        json.dump(index, open(f'{out}/index.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('kart', len(index), 'klasör', out)


if __name__ == '__main__':
    main()
