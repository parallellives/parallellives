"""Small invented graphics used on the props (labels, posters, products). Everything here is made up for the game's Miami Beach."""
import os, math, random, io
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = os.path.expanduser('~/.cache/city-src/props/'); D = H + 'gfx/'; F = H + 'fonts/'; os.makedirs(D, exist_ok=True)
SY = {'lato': '/usr/share/fonts/truetype/lato/Lato-%s.ttf'}
def font(n, s):
    p = F+n+'.ttf'
    if not os.path.exists(p): p = SY['lato'] % (n if os.path.exists(SY['lato'] % n) else 'Black')
    return ImageFont.truetype(p, s)
def new(w, h, c): im = Image.new('RGB', (w, h), c); return im, ImageDraw.Draw(im)
def text(d, xy, s, f, fill, anchor='mm', **k): d.text(xy, s, font=f, fill=fill, anchor=anchor, **k)
def fit(d, s, name, w, h):
    z = h
    while z > 6 and d.textlength(s, font=font(name, z)) > w: z -= 1
    return font(name, z)
def save(im, n): p = f'{D}{n}_{os.getpid()}.png'; im.save(p); return p
def jpg(im, q=82): b = io.BytesIO(); im.convert('RGB').save(b, 'JPEG', quality=q, optimize=True); return b.getvalue()
def hexc(c): c = c.lstrip('#'); return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))

def push():
    im, d = new(128, 128, '#1b4f9c'); d.rounded_rectangle((4, 4, 123, 123), 10, outline='white', width=4)
    d.ellipse((54, 16, 74, 36), fill='white'); d.line((64, 38, 64, 72), fill='white', width=12); d.line((64, 70, 48, 104), fill='white', width=9); d.line((64, 70, 82, 104), fill='white', width=9); d.line((64, 46, 44, 62), fill='white', width=7); d.line((64, 46, 84, 60), fill='white', width=7); return save(im, 'push')
def lens(c):
    s = 64; im = Image.new('RGB', (s, s)); r, g, b = hexc(c); px = im.load()
    for y in range(s):
        for x in range(s):
            q = math.hypot(x-31.5, y-31.5)/32; k = max(0, 1-.45*q*q); k *= .82+.18*(((x//4)+(y//4)) % 2); w = max(0, .25-q*.4); px[x, y] = tuple(int(min(255, v*k+255*w*.4)) for v in (r, g, b))
    return jpg(im, 85)
def man(kind, c):
    s = 128; im, d = new(s, s, '#070707'); c = hexc(c)
    d.ellipse((54, 12, 74, 32), fill=c)
    if kind == 'dont': d.rounded_rectangle((50, 36, 78, 76), 8, fill=c); d.rectangle((52, 70, 62, 114), fill=c); d.rectangle((66, 70, 76, 114), fill=c); d.rounded_rectangle((42, 38, 49, 76), 3, fill=c); d.rounded_rectangle((79, 38, 86, 76), 3, fill=c)
    else:
        L = lambda p, w: (d.line(p, fill=c, width=w, joint='curve'), [d.ellipse((x-w/2, y-w/2, x+w/2, y+w/2), fill=c) for x, y in p])
        L([(64, 42), (62, 70)], 18); L([(62, 70), (78, 88), (84, 112)], 9); L([(62, 70), (54, 92), (38, 110)], 9); L([(64, 42), (80, 56), (92, 60)], 7); L([(62, 42), (46, 54), (42, 70)], 7)
    im = im.resize((64, 64), Image.LANCZOS); return jpg(im, 88)
def binlabel():
    im, d = new(120, 256, '#e8ebe6'); d.rectangle((0, 0, 120, 60), fill='#2f6b4f'); text(d, (60, 30), 'LITTER', fit(d, 'LITTER', 'Black', 104, 40), 'white')
    d.ellipse((46, 80, 66, 100), fill='#2f6b4f'); d.line((56, 100, 56, 150), fill='#2f6b4f', width=14); d.line((56, 112, 84, 128), fill='#2f6b4f', width=8); d.line((52, 150, 46, 192), fill='#2f6b4f', width=8); d.line((60, 150, 66, 192), fill='#2f6b4f', width=8); d.rectangle((80, 150, 104, 192), outline='#2f6b4f', width=5); d.rectangle((86, 132, 92, 138), fill='#2f6b4f')
    text(d, (60, 218), 'City of', font('Bold', 18), '#33403a'); text(d, (60, 238), 'Miami Beach', font('Bold', 18), '#33403a'); return save(im, 'bin')
def postlabel():
    im, d = new(512, 512, '#f1efe6'); d.rectangle((0, 0, 512, 256), fill='#1f6f73'); text(d, (256, 100), 'CALDER POST', fit(d, 'CALDER POST', 'Black', 470, 110), '#f3d98a'); d.line((40, 170, 472, 170), fill='#f3d98a', width=5); text(d, (256, 208), 'LETTERS & CARDS', font('Bold', 40), '#f1efe6')
    d.rectangle((4, 260, 226, 508), outline='#1f6f73', width=6); text(d, (115, 292), 'COLLECTIONS', font('Black', 28), '#1f6f73')
    for i, (a, b) in enumerate((('Mon - Fri', '09.00'), ('', '17.30'), ('Saturday', '12.00'), ('Sunday', 'none'))): text(d, (18, 338+i*36), a, font('Medium', 24), '#222', 'lm'); text(d, (212, 338+i*36), b, font('Bold', 24), '#222', 'rm')
    d.rectangle((236, 256, 512, 512), fill='#1f6f73'); return save(im, 'post')
def lines(d, x0, y0, x1, y1, step, c, r):
    y = y0
    while y < y1: d.line((x0, y, x1-(r.random()*.35*(x1-x0) if r.random() < .15 else 0), y), fill=c, width=max(1, step//3)); y += step
def scene(w, h, seed, pal=('#9fc3d8', '#e9d9b4', '#3b6f8c', '#d8b98a')):
    """tiny painted harbour picture"""
    r = random.Random(seed); im, d = new(w, h, pal[0]); 
    for y in range(h//2): t = y/(h/2); a, b = hexc(pal[0]), hexc(pal[1]); d.line((0, y, w, y), fill=tuple(int(a[i]*(1-t)+b[i]*t) for i in range(3)))
    (d.ellipse((w*.68, h*.1, w*.68+h*.16, h*.26), fill='#fff3d0') if seed != 21 else None); x = 0
    while x < w: b = r.randint(w//24, w//10); t = r.randint(h//8, h//3); d.rectangle((x, h*.55-t, x+b, h*.56), fill=r.choice(['#8d6f63', '#b98d6c', '#6c7d8c', '#a5a295', '#55687a'])); x += b
    d.rectangle((0, h*.55, w, h*.78), fill=pal[2]); 
    for _ in range(60): a, b = r.randint(0, w), r.randint(int(h*.56), int(h*.77)); d.line((a, b, a+w//20, b), fill='#7fa9bd')
    d.rectangle((0, h*.78, w, h), fill=pal[3]); d.polygon([(w*.2, h*.66), (w*.45, h*.66), (w*.42, h*.72), (w*.23, h*.72)], fill='#f1ece0'); d.polygon([(w*.32, h*.3), (w*.32, h*.64), (w*.45, h*.64)], fill='#f8f5ec'); return im
def newspaper():
    im, d = new(512, 512, '#e9e5d8'); r = random.Random(3); text(d, (256, 38), 'The Calder Courier', fit(d, 'The Calder Courier', 'AbrilFatface', 480, 60), '#161616'); d.line((16, 74, 496, 74), fill='#222', width=3); text(d, (256, 86), 'Miami Beach  -  morning edition  -  1.20', font('Medium', 15), '#333'); d.line((16, 98, 496, 98), fill='#222', width=2)
    text(d, (256, 130), 'TRAMS RUN ON TIME', fit(d, 'TRAMS RUN ON TIME', 'Black', 470, 58), '#111'); text(d, (256, 172), 'Nobody can explain it', font('Bold', 28), '#333')
    im.paste(scene(300, 220, 5).convert('L').convert('RGB'), (16, 196)); 
    for x0 in (330, 416): lines(d, x0, 200, x0+80, 500, 9, '#77746c', r)
    for x0 in (16, 118, 220): lines(d, x0, 428, x0+94, 500, 9, '#77746c', r)
    return save(im, 'news')
def newslabel():
    im, d = new(512, 340, '#c8472b'); text(d, (256, 110), 'The Courier', fit(d, 'The Courier', 'AbrilFatface', 470, 110), '#fbf3df'); d.line((40, 180, 472, 180), fill='#fbf3df', width=5); text(d, (256, 235), 'EVERY MORNING', font('Black', 50), '#fbf3df'); text(d, (256, 296), 'insert 1.20', font('Bold', 34), '#f3cdbb'); return save(im, 'newsl')
def stripes():
    im, d = new(1024, 108, '#ece9e2')
    for i in range(-1, 12): x = i*170; d.polygon([(x, 108), (x+85, 108), (x+170, 0), (x+85, 0)], fill='#c9281e')
    return save(im, 'str')

def grain(im, s=6, seed=1):
    import numpy as np
    a = np.asarray(im.convert('RGB'), float)+np.random.RandomState(seed).normal(0, s, (im.height, im.width, 1)); return Image.fromarray(np.clip(a, 0, 255).astype('u1'))
def tramsign():
    im, d = new(1024, 78, '#14506e'); d.rounded_rectangle((12, 9, 72, 69), 12, fill='#f3c74a'); text(d, (42, 38), 'T', font('Black', 52), '#14506e'); text(d, (96, 38), 'Fishmarket', font('Black', 50), 'white', 'lm'); text(d, (1000, 38), 'Lines 1 - 4 - 7', font('Bold', 38), '#f3c74a', 'rm'); return save(im, 'tsign')
def trammap():
    im, d = new(400, 608, '#f4f3ee'); d.rectangle((0, 0, 400, 70), fill='#14506e'); text(d, (200, 35), 'Miami Beach Trams', fit(d, 'Miami Beach Trams', 'Black', 360, 40), 'white'); r = random.Random(4)
    for c, p in (('#d8452e', [(40, 140), (150, 200), (150, 330), (300, 420), (360, 420)]), ('#2f7fb8', [(60, 420), (150, 330), (260, 220), (360, 200)]), ('#4b9a55', [(200, 110), (260, 220), (300, 420), (240, 500)])):
        d.line(p, fill=c, width=11, joint='curve')
        for a, b in zip(p, p[1:]):
            for t in (0, .33, .66, 1): x, y = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t; d.ellipse((x-7, y-7, x+7, y+7), fill='white', outline='#333', width=3); lines(d, x+12, y-4, x+44, y+2, 7, '#777', r)
    for i in range(3): d.rectangle((24, 526+i*24, 44, 542+i*24), fill=('#d8452e', '#2f7fb8', '#4b9a55')[i]); text(d, (54, 534+i*24), ('Fishmarket - University', 'Harbour - Upper Town', 'Lighthouse Loop')[i], font('Medium', 17), '#333', 'lm')
    return save(im, 'tmap')
def poster():
    im = scene(320, 534, 11, ('#f2b277', '#f7e3b5', '#2f6f86', '#d0a878')); d = ImageDraw.Draw(im); d.polygon([(232, 420), (240, 200), (268, 200), (276, 420)], fill='#f5efe2'); 
    for y in (240, 310, 380): d.polygon([(238.5-(y-240)*.02, y), (269.5+(y-240)*.02, y), (271+(y-240)*.02, y+34), (237-(y-240)*.02, y+34)], fill='#c5412f')
    d.rectangle((238, 176, 270, 200), fill='#30434c'); d.polygon([(234, 176), (254, 152), (274, 176)], fill='#c5412f'); text(d, (24, 40), 'Go and look', font('Pacifico', 44), '#7a2f22', 'lm'); text(d, (24, 92), 'at the sea.', font('Pacifico', 44), '#7a2f22', 'lm'); d.rectangle((0, 474, 320, 534), fill='#1d4759'); text(d, (160, 495), 'CALDER LIGHTHOUSE', fit(d, 'CALDER LIGHTHOUSE', 'Black', 290, 30), 'white'); text(d, (160, 519), 'open every day, wind permitting', font('Medium', 15), '#d9e6ea'); return jpg(im.resize((256, 426), Image.LANCZOS), 82)
def chalk():
    im, d = new(512, 860, '#262a29'); r = random.Random(2); c = '#ece9e0'
    for _ in range(40): x, y = r.randint(0, 512), r.randint(0, 860); d.line((x, y, x+r.randint(-160, 160), y+r.randint(-60, 60)), fill='#2e3332', width=r.randint(10, 40))
    im = im.filter(ImageFilter.GaussianBlur(12)); d = ImageDraw.Draw(im); H = lambda s: font('Caveat', s); text(d, (256, 80), 'TODAY', font('PermanentMarker-Regular', 96), c); d.line((90, 142, 420, 136), fill='#e8c25a', width=6)
    for i, (a, b) in enumerate((('flat white', '3.2'), ('filter, bottomless', '3.0'), ('cardamom bun', '2.8'), ('tomato soup', '6.5'), ('cheese toastie', '7.0'))): text(d, (40, 212+i*82), a, H(64), c, 'lm'); text(d, (474, 212+i*82), b, H(64), '#e8c25a', 'rm')
    d.line((60, 612, 450, 618), fill=c, width=4); text(d, (256, 676), 'Dogs welcome.', H(76), '#8fd0c4'); text(d, (256, 756), 'Humans too, mostly.', H(60), '#8fd0c4'); return save(grain(im.filter(ImageFilter.GaussianBlur(.8)), 5), 'chalk')
def backboard():
    im, d = new(1024, 597, '#eceeec'); d.rectangle((0, 0, 1023, 596), outline='#c63a22', width=26); x0 = 512-168; d.rectangle((x0, 170, x0+336, 170+256), outline='#c63a22', width=26); return save(im, 'bb')
def net():
    s = 128; im = Image.new('RGBA', (s, s*3), (232, 230, 222, 0)); d = ImageDraw.Draw(im); w = 11
    for k in range(6):
        y0, y1 = k*64, k*64+64
        for a, b in (((0, y0), (s//2, y1)), ((s, y0), (s//2, y1))) if k % 2 == 0 else (((s//2, y0), (0, y1)), ((s//2, y0), (s, y1))): d.line((a, b), fill=(232, 230, 222, 255), width=w)
    im = im.resize((64, 192), Image.LANCZOS); a = im.split()[3]; im = Image.new('RGBA', im.size, (232, 230, 222, 0)); im.putalpha(a); b = io.BytesIO(); im.quantize(16, method=Image.Quantize.FASTOCTREE).save(b, 'PNG', optimize=True); return b.getvalue()
def awning():
    im, d = new(560, 256, '#efe9da')
    for i in range(0, 14, 2): d.rectangle((i*40, 0, i*40+39, 256), fill='#b5402c')
    return save(im, 'awn')
def cartsign():
    im, d = new(1024, 287, '#b5402c'); d.rounded_rectangle((8, 8, 1015, 278), 26, outline='#f3e2bd', width=6); text(d, (512, 108), 'Harbour Buns', fit(d, 'Harbour Buns', 'Pacifico-Regular', 760, 140), '#f8ecd0'); text(d, (512, 226), 'HOT  -  SOFT  -  SLIGHTLY MESSY', font('Black', 38), '#f0c765'); return save(im, 'cart')
def cartmenu():
    im, d = new(352, 448, '#25292a'); c = '#efe9da'; text(d, (176, 44), 'BUNS', font('PermanentMarker-Regular', 54), c)
    for i, (a, b) in enumerate((('crispy fish', '7'), ('smoked pork', '7'), ('halloumi', '6'), ('the big one', '9'), ('chips', '3'), ('pickles', '1'))): text(d, (30, 108+i*46), a, font('Caveat', 44), c, 'lm'); text(d, (322, 108+i*46), b, font('Caveat', 44), '#f0c765', 'rm')
    text(d, (176, 410), 'cash, card, a good story', font('Caveat', 32), '#8fd0c4'); return save(grain(im, 4), 'cmenu')
def gauge():
    im, d = new(128, 128, '#111111'); d.ellipse((2, 2, 125, 125), fill='#f4f2ea', outline='#777', width=4)
    for i in range(11): a = math.radians(135+27*i); d.line((64+math.cos(a)*50, 64+math.sin(a)*50, 64+math.cos(a)*40, 64+math.sin(a)*40), fill='#222', width=4)
    d.arc((22, 22, 106, 106), 300, 360, fill='#c5301f', width=8); d.line((64, 64, 92, 38), fill='#c5301f', width=5); d.ellipse((57, 57, 71, 71), fill='#222'); text(d, (64, 92), 'bar', font('Bold', 20), '#222'); return save(im, 'gauge')
def machine(): im, d = new(512, 128, '#1b1c1d'); text(d, (256, 62), 'Marea Due', fit(d, 'Marea Due', 'Pacifico-Regular', 420, 84), '#e9d3a2'); return save(im, 'mach')
def tags():
    im, d = new(600, 360, '#f4efe2')
    for i, (a, b) in enumerate((('strawberry gateau', '5.5'), ('ham croissant', '4.0'), ('carrot cake', '4.8'), ('croissant', '2.4'), ('milk bun', '2.2'), ('jam tart', '2.6'), ('lemon tart', '2.6'), ('choc muffin', '3.0'), ('baguette', '1.9'))):
        x, y = (i % 3)*200, (i//3)*120; d.rectangle((x+2, y+2, x+197, y+117), outline='#2b2b2b', width=3); text(d, (x+100, y+42), a, fit(d, a, 'Caveat', 180, 50), '#222'); text(d, (x+100, y+88), b, font('Black', 34), '#a63a28')
    return save(im, 'tags')
def notes():
    im, d = new(384, 384, '#c4c8ca'); r = random.Random(1)
    im.paste(scene(150, 110, 8), (20, 24)); d.rectangle((16, 20, 172, 138), outline='#f6f4ee', width=8); d.rectangle((210, 30, 340, 160), fill='#f3dc6a'); text(d, (275, 66), 'milk', font('Caveat', 46), '#333'); text(d, (275, 104), 'eggs', font('Caveat', 46), '#333'); text(d, (275, 140), 'call mum', font('Caveat', 36), '#333')
    d.rectangle((60, 190, 250, 350), fill='#f7f5ef'); 
    for i, c in enumerate(('#d8452e', '#2f7fb8', '#4b9a55', '#f0b429')): d.ellipse((80+i*36, 215+(i % 2)*30, 116+i*36, 251+(i % 2)*30), outline=c, width=5)
    d.line((90, 320, 150, 280, 220, 325), fill='#4b9a55', width=6); 
    for x, y, c in ((94, 24, '#d8452e'), (275, 34, '#2f7fb8'), (155, 194, '#4b9a55'), (310, 230, '#f0b429')): d.ellipse((x-9, y-9, x+9, y+9), fill=c)
    return save(im, 'notes')

def shade(c, k): r = hexc(c) if isinstance(c, str) else c; return tuple(int(min(255, max(0, v*k))) for v in r)
def products():
    """24 made-up grocery packs, 6 x 4 cells: 0-7 and 18-21 boxes/bags, 8-13 cans, 14-17 22-23 bottles"""
    S = 1024; cw, ch = S/6, S/4; im, d = new(S, S, '#cccccc')
    L = [('Morning Gulls', 'corn flakes', '#e9b83c', '#b5402c', 'bowl'), ('OatHarbour', 'rolled oats', '#3f7d8c', '#f2ead4', 'wheat'), ('Brackwater', 'sea crackers', '#d9e4e6', '#1d4d6b', 'wave'), ('Pip & Plum', 'fruit bars', '#8a2f5b', '#f5d9a8', 'fruit'), ('Low Tide', 'black tea', '#2b3a35', '#d8b45a', 'leaf'), ('Calm', 'camomile tea', '#e6dc9c', '#5b7a3a', 'flower'), ('Nonna Bea', 'penne', '#2458a0', '#f4efe2', 'wheat'), ('Nonna Bea', 'fusilli', '#a02c2c', '#f4efe2', 'wheat'),
         ('Old Quay', 'tomatoes', '#c9301f', '#f8f1dc', 'fruit'), ('Old Quay', 'butter beans', '#2f7a4a', '#f8f1dc', 'leaf'), ('Old Quay', 'chickpeas', '#e0a92e', '#4a3218', 'fruit'), ('Tinny', 'sardines', '#1f5e86', '#f5d35c', 'wave'), ('Tinny', 'tuna', '#e6e2d6', '#c2412d', 'wave'), ('Supper', 'pea soup', '#6c9a3d', '#fdf8e6', 'bowl'),
         ('Oliva', 'olive oil', '#6f7d22', '#f3e9c2', 'leaf'), ('Rosso', 'chilli sauce', '#b3261c', '#f9e2b0', 'flame'), ('Dark Bay', 'soy sauce', '#2a1b14', '#d9b36b', 'wave'), ('Orchard', 'cider vinegar', '#d08a34', '#fff5dc', 'fruit'), ('Kettle Row', 'sea salt crisps', '#2a6fb0', '#ffffff', 'wave'), ('Kettle Row', 'smoky crisps', '#7a2d22', '#f7c765', 'flame'), ('Dockside', 'coffee beans', '#3a2a22', '#e8c79a', 'bean'), ('Dockside', 'decaf beans', '#d5c4a8', '#4d3426', 'bean'), ('Suds', 'dish soap', '#36a07a', '#f6f7ef', 'bubble'), ('Suds', 'laundry', '#d95f7c', '#fdf3ef', 'bubble')]
    for i, (a, b, c, e, g) in enumerate(L):
        x0, y0 = (i % 6)*cw, (i//6)*ch; x1, y1 = x0+cw, y0+ch; r = random.Random(i); d.rectangle((x0, y0, x1, y1), fill=c); cx = (x0+x1)/2
        if i in range(8, 14): d.rectangle((x0, y0, x1, y0+9), fill='#b9bdbf'); d.rectangle((x0, y1-8, x1, y1), fill='#a5a9ab')
        if i in (14, 15, 16, 17, 22, 23): d.rectangle((x0, y0, x1, y0+26), fill=e); d.rectangle((x0, y0+26, x1, y0+60), fill=shade(c, .8)); y0 += 58
        h = y1-y0; d.rectangle((x0, y0+h*.60, x1, y0+h*.94), fill=e); cy = y0+h*.76; q = cw*.2; k = c
        if g == 'bowl': d.pieslice((cx-q*1.4, cy-q*1.2, cx+q*1.4, cy+q), 0, 180, fill=k); [d.ellipse((cx+t-9, cy-14, cx+t+9, cy+2), fill='#e9a93a') for t in (-26, -8, 10, 26)]
        elif g == 'wheat': [d.ellipse((cx-7+s*10, cy-28+t*12, cx+7+s*10, cy-12+t*12), fill=k) for t in range(5) for s in (-1, 1)]; d.line((cx, cy-30, cx, cy+36), fill=k, width=4)
        elif g == 'wave': [d.arc((cx-60+t*30, cy-22+u*16, cx-20+t*30, cy+10+u*16), 180, 360, fill=k, width=6) for t in range(4) for u in range(3)]
        elif g == 'fruit': d.ellipse((cx-34, cy-20, cx+6, cy+22), fill=k); d.ellipse((cx-4, cy-26, cx+36, cy+16), fill=shade(k, .8)); d.line((cx, cy-18, cx+12, cy-38), fill='#3f6b2f', width=5)
        elif g == 'leaf': d.polygon([(cx, cy-36), (cx+30, cy), (cx, cy+34), (cx-30, cy)], fill=k); d.line((cx, cy-36, cx, cy+38), fill=e, width=4)
        elif g == 'flower': [d.ellipse((cx+22*math.cos(t)-13, cy+22*math.sin(t)-13, cx+22*math.cos(t)+13, cy+22*math.sin(t)+13), fill='#ffffff') for t in [j*math.pi/3 for j in range(6)]]; d.ellipse((cx-12, cy-12, cx+12, cy+12), fill='#e7a92c')
        elif g == 'flame': d.polygon([(cx-26, cy+32), (cx-30, cy), (cx-8, cy-38), (cx+2, cy-10), (cx+18, cy-24), (cx+28, cy+8), (cx+20, cy+32)], fill=k); d.polygon([(cx-10, cy+32), (cx-10, cy+10), (cx+4, cy-8), (cx+12, cy+14), (cx+8, cy+32)], fill='#f3a92f')
        elif g == 'bean': [(d.ellipse((cx+u-15, cy+v-10, cx+u+15, cy+v+10), fill=k), d.line((cx+u-12, cy+v+2, cx+u+12, cy+v-2), fill=e, width=3)) for u, v in ((-28, -14), (10, -20), (30, 6), (-8, 10), (-34, 22), (14, 30))]
        elif g == 'bubble': [d.ellipse((cx+u-s, cy+v-s, cx+u+s, cy+v+s), outline=k, width=5) for u, v, s in ((-22, 6, 20), (18, -14, 14), (24, 20, 11), (-6, -26, 8))]
        f = fit(d, a, r.choice(('AbrilFatface-Regular', 'Black', 'PermanentMarker-Regular', 'ArchivoBlack-Regular')), cw*.86, 44); text(d, (cx, y0+h*.25), a, f, e); text(d, (cx, y0+h*.45), b, fit(d, b, 'Bold', cw*.8, 22), e); d.line((x0+cw*.2, y0+h*.36, x1-cw*.2, y0+h*.36), fill=e, width=2)
        d.line((x0, y0, x0, y1), fill=shade(c, .75), width=3); d.line((x1-1, y0, x1-1, y1), fill=shade(c, .75), width=3); d.line((x0, y1-1, x1, y1-1), fill=shade(c, .7), width=4)
    return save(im, 'prod')
def pricestrip():
    im, d = new(1024, 30, '#e9ebe8'); r = random.Random(4)
    for i in range(11): x = 20+i*92; d.rectangle((x, 2, x+52, 28), fill='#fdf6c8' if i % 4 else '#e7432f'); text(d, (x+26, 15), f'{r.randint(0, 6)}.{r.choice((20, 49, 80, 95))}', font('Black', 20), '#222' if i % 4 else 'white')
    return save(im, 'price')
def bottles():
    """12 drinks, 6 x 2 cells"""
    im, d = new(1200, 900, '#ccc'); L = [('SPRING', 'still water', '#cfe6ee', '#2c7fb0', '#2c7fb0'), ('SPRING', 'sparkling', '#bfe3d6', '#2a8a6a', '#2a8a6a'), ('Zuma', 'orange', '#ef8a1d', '#fff3d6', '#f6f1e2'), ('Zuma', 'lime', '#8dbf2f', '#fff8dc', '#f6f1e2'), ('Zuma', 'cherry', '#b81f3a', '#ffe9e3', '#f6f1e2'), ('FIZZ 9', 'cola', '#7a1420', '#f4e7d3', '#c8ccce'), ('FIZZ 9', 'light', '#d5dadd', '#7a1420', '#c8ccce'), ('Gull', 'ginger beer', '#c98f2a', '#2d2417', '#c8ccce'), ('Tea Tide', 'peach', '#c8743a', '#fff1df', '#2f4a3a'), ('Tea Tide', 'green', '#7f9a3a', '#fffbe6', '#2f4a3a'), ('VOLT', 'energy', '#1c1f24', '#c7f03a', '#c8ccce'), ('Pale Pier', 'lager 0.0', '#e6d9b2', '#214a63', '#c8ccce')]
    for i, (a, b, c, e, cap) in enumerate(L):
        x0, y0 = (i % 6)*200, (i//6)*450; bot = i in (0, 1, 2, 3, 4, 8, 9)
        d.rectangle((x0, y0, x0+200, y0+450), fill=shade(c, .95)); 
        for q in range(200): 
            k = .72+.5*math.exp(-((q-62)/22)**2)+.12*math.sin(q/200*math.pi)
            d.line((x0+q, y0, x0+q, y0+450), fill=shade(c, k))
        if bot: d.rectangle((x0, y0, x0+200, y0+34), fill=cap); ly0, ly1 = y0+180, y0+400
        else: d.rectangle((x0, y0, x0+200, y0+14), fill='#c4c8ca'); d.rectangle((x0, y0+436, x0+200, y0+450), fill='#aeb2b4'); ly0, ly1 = y0+30, y0+425
        if bot: d.rectangle((x0, ly0, x0+200, ly1), fill=e); fg = shade(c, .75) if i > 1 else e
        else: fg = e
        if i < 2: d.rectangle((x0, ly0, x0+200, ly1), fill=c); fg = e; d.polygon([(x0+30, ly1-10), (x0+80, ly1-90), (x0+110, ly1-50), (x0+140, ly1-100), (x0+180, ly1-10)], fill=e)
        else:
            cy = ly1-75
            if bot: d.ellipse((x0+62, cy-38, x0+138, cy+38), fill=shade(c, 1.0)); d.ellipse((x0+78, cy-24, x0+122, cy+20), fill=shade(c, 1.25))
            else: [d.polygon([(x0, cy-20+t*34), (x0+200, cy-80+t*34), (x0+200, cy-64+t*34), (x0, cy-4+t*34)], fill=fg) for t in range(3)]
        text(d, (x0+100, ly0+56), a, fit(d, a, 'ArchivoBlack-Regular', 176, 64), fg); text(d, (x0+100, ly0+108), b, font('Bold', 28), fg)
    return save(im, 'bott')
def fridgehead(): im, d = new(1024, 336, '#123a4c'); [d.ellipse((x, y, x+s, y+s), outline='#3f8aa6', width=5) for x, y, s in ((60, 200, 70), (150, 60, 40), (860, 40, 90), (930, 210, 50), (760, 250, 30), (250, 260, 26))]; text(d, (512, 150), 'ice cold', fit(d, 'ice cold', 'Pacifico-Regular', 620, 190), '#f2f8fa'); text(d, (512, 284), 'AND MOSTLY SENSIBLE', font('Black', 42), '#8fd3ea'); return save(im, 'fh')
def pos(k=0):
    if k: im, d = new(256, 192, '#0f2b36'); text(d, (128, 60), 'TOTAL', font('Bold', 36), '#9ccfe0'); text(d, (128, 126), '11.40', font('Black', 66), 'white'); return save(im, 'pos2')
    im, d = new(640, 400, '#eef1f2'); d.rectangle((0, 0, 640, 44), fill='#1d4759'); text(d, (16, 22), 'Table 4', font('Bold', 26), 'white', 'lm'); text(d, (624, 22), '10:42', font('Bold', 26), 'white', 'rm'); C = ('#e58b4a', '#5aa0b8', '#7cae5a', '#d9a53a', '#c4617a', '#8a7bb8')
    for i in range(16): x, y = 12+(i % 4)*98, 56+(i//4)*84; d.rounded_rectangle((x, y, x+90, y+76), 8, fill=C[(i//4+i % 2) % 6]); text(d, (x+45, y+38), ('latte', 'flat w.', 'filter', 'tea', 'bun', 'tart', 'toast', 'cake', 'soup', 'salad', 'juice', 'water', 'extra', 'oat', 'to go', 'gift')[i], font('Bold', 21), 'white')
    d.rectangle((412, 44, 640, 400), fill='white')
    for i, (a, b) in enumerate((('2 flat white', '6.40'), ('1 cardamom', '2.80'), ('1 water', '2.20'))): text(d, (424, 80+i*36), a, font('Medium', 21), '#222', 'lm'); text(d, (628, 80+i*36), b, font('Medium', 21), '#222', 'rm')
    d.line((424, 270, 628, 270), fill='#999', width=2); text(d, (424, 298), 'Total', font('Black', 28), '#222', 'lm'); text(d, (628, 298), '11.40', font('Black', 28), '#222', 'rm'); d.rounded_rectangle((424, 326, 628, 388), 8, fill='#3a9a5b'); text(d, (526, 357), 'PAY', font('Black', 34), 'white'); return save(im, 'pos')
def keypad():
    im, d = new(200, 236, '#26292b')
    for i in range(15): x, y = 10+(i % 3)*62, 8+(i//3)*45; c = '#e6e8e8' if i < 12 else ('#c8372b', '#e0b23a', '#3a9a5b')[i-12]; d.rounded_rectangle((x, y, x+56, y+38), 7, fill=c); (text(d, (x+28, y+19), '123456789*0#'[i], font('Black', 24), '#222') if i < 12 else None)
    return save(im, 'key')
def marquee():
    im, d = new(1024, 330, '#120b2e'); r = random.Random(6)
    for _ in range(120): x, y = r.randint(0, 1023), r.randint(0, 329); s = r.randint(1, 4); d.ellipse((x, y, x+s, y+s), fill='#ffffff')
    for i in range(7): d.line((0, 330-i*12, 1024, 250-i*18), fill=('#ff4d6d', '#ff8a3d', '#ffd23f')[i % 3], width=5)
    f = fit(d, 'COMET CRAB', 'ArchivoBlack-Regular', 900, 170); text(d, (520, 140), 'COMET CRAB', f, '#ff4d6d'); text(d, (512, 132), 'COMET CRAB', f, '#ffe9a8', stroke_width=5, stroke_fill='#7a1b52'); return save(im, 'marq')
def arcside():
    im, d = new(400, 900, '#17123a')
    for i in range(16): d.polygon([(0, 700-i*34), (400, 380-i*60), (400, 400-i*60), (0, 716-i*34)], fill=('#ff4d6d', '#ff8a3d', '#ffd23f', '#2bb3c0')[i % 4])
    cx, cy = 200, 610; d.ellipse((cx-95, cy-60, cx+95, cy+60), fill='#ff5a3c', outline='#7a1b2a', width=8)
    for s in (-1, 1): d.ellipse((cx+s*45-16, cy-100, cx+s*45+16, cy-68), fill='white', outline='#222', width=4); d.ellipse((cx+s*45-6, cy-90, cx+s*45+6, cy-78), fill='#222'); d.line((cx+s*45, cy-68, cx+s*40, cy-48), fill='#7a1b2a', width=8); d.line((cx+s*90, cy-10, cx+s*140, cy-60), fill='#ff5a3c', width=18); d.pieslice((cx+s*140-40, cy-120, cx+s*140+40, cy-40), 300 if s > 0 else 150, 640 if s > 0 else 480, fill='#ff5a3c'); [d.line((cx+s*(50+t*18), cy+45, cx+s*(76+t*24), cy+92), fill='#ff5a3c', width=11) for t in range(3)]
    d.arc((cx-40, cy-20, cx+40, cy+35), 20, 160, fill='#7a1b2a', width=8); r = random.Random(2)
    for _ in range(70): x, y, s = r.randint(0, 399), r.randint(0, 899), r.randint(1, 4); d.ellipse((x, y, x+s, y+s), fill='#fff')
    return save(im, 'aside')
def arcpanel():
    im, d = new(640, 240, '#1b1640'); [d.line((0, 240-i*26, 640, 200-i*38), fill=('#ff4d6d', '#ff8a3d', '#2bb3c0')[i % 3], width=4) for i in range(6)]; text(d, (120, 215), 'PLAYER 1', font('Black', 24), '#ffe9a8'); text(d, (430, 215), 'PLAYER 2', font('Black', 24), '#ffe9a8'); return save(im, 'apan')
def coindoor():
    im, d = new(300, 400, '#2a2c30'); d.rectangle((6, 6, 293, 393), outline='#55585c', width=6)
    for x in (50, 170): d.rounded_rectangle((x, 60, x+80, 170), 8, fill='#141517', outline='#777b80', width=4); d.rectangle((x+36, 84, x+44, 130), fill='#d8392c'); d.rounded_rectangle((x+8, 240, x+72, 320), 6, fill='#0b0b0c', outline='#777b80', width=4)
    text(d, (150, 208), '1 COIN  1 PLAY', font('Black', 24), '#e8d9a0'); return save(im, 'coin')
def spines():
    N = 30; W = 1600; im, d = new(W, 800, '#444'); r = random.Random(9); A = ['The Quiet Tide', 'Salt', 'A Year of Trams', 'Bread', 'Collected Weather', 'Harbour Birds', 'Maps of Nowhere', 'How to Wait', 'The Lamp Keeper', 'Small Hours', 'Soup', 'On Walking', 'Brick & Mortar', 'The Third Pier', 'Letters Home', 'Knots', 'Yesterday Again', 'Gardens', 'Night Ferry', 'The Atlas Room', 'Minor Planets', 'Rain', 'Tomato', 'A Short Fall', 'Glass Towns', 'Old Quay', 'Cloud Study', 'Mending', 'North Wall', 'The Good Chair']
    C = ['#7a2e2a', '#23485e', '#d8c79c', '#3d5a40', '#1f2430', '#c4793a', '#e7e0d0', '#6a4a6e', '#a33b2e', '#2f6f73', '#b9a06a', '#4b3a2e', '#8aa1a8', '#d5a73b', '#54636b']
    for i in range(N):
        c = r.choice(C); x = i*W/N; w = W/N; d.rectangle((x, 0, x+w, 800), fill=c); lum = sum(hexc(c)); e = '#2a2620' if lum > 420 else r.choice(['#efe3c0', '#e2b95a', '#f3f0e8']); 
        if r.random() < .6: [d.rectangle((x, y, x+w, y+8), fill=e) for y in (r.choice([(60, 740), (90, 110, 700), (40, 56, 744, 760)]))]
        t = r.choice(A); f = fit(d, t, r.choice(['Black', 'AbrilFatface-Regular', 'Bold', 'BebasNeue-Regular']), 500, 30); q = Image.new('L', (560, 40), 0); ImageDraw.Draw(q).text((280, 20), t, font=f, fill=255, anchor='mm'); q = q.rotate(-90, expand=True); im.paste(Image.new('RGB', q.size, e), (int(x), 120), q); d.ellipse((x+12, 700, x+28, 716), fill=e)
        d.line((x+1, 0, x+1, 800), fill=shade(c, .6), width=3); d.line((x+w-2, 0, x+w-2, 800), fill=shade(c, .6), width=3)
    return save(im, 'spine')

def rug():
    im, d = new(1050, 700, '#7d2f2a'); cr, nv, go = '#e6d6b4', '#22364a', '#c98b3f'
    def dia(cx, cy, a, b, c): d.polygon([(cx-a, cy), (cx, cy-b), (cx+a, cy), (cx, cy+b)], fill=c)
    d.rectangle((0, 0, 1049, 699), outline=nv, width=26); d.rectangle((26, 26, 1023, 673), outline=cr, width=8)
    for x in range(70, 1010, 50): 
        for y in (58, 641): dia(x, y, 17, 17, cr); dia(x, y, 8, 8, nv)
    for y in range(110, 620, 50):
        for x in (58, 991): dia(x, y, 17, 17, cr); dia(x, y, 8, 8, nv)
    d.rectangle((86, 86, 963, 613), outline=go, width=7); d.rectangle((93, 93, 956, 606), fill=nv)
    for i, c in enumerate(('#7d2f2a', cr, go, '#2f6466', cr, '#7d2f2a')): k = 1-i*.155; dia(525, 350, 400*k, 240*k, c)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i, c in enumerate((go, '#7d2f2a', cr)): k = 1-i*.3; dia(525+sx*345, 350+sy*185, 62*k, 50*k, c)
    for x in range(330, 730, 40): dia(x, 350, 9, 14, nv)
    import numpy as np
    a = np.asarray(im, float); r = np.random.RandomState(2); a = a*(1+.10*r.normal(size=(1, 1050, 1))+.05*r.normal(size=(700, 1, 1))+.06*r.normal(size=(700, 1050, 1))); return save(Image.fromarray(np.clip(a, 0, 255).astype('u1')).filter(ImageFilter.GaussianBlur(.7)), 'rug')
def sleeve():
    im, d = new(1024, 200, '#b98a5c'); 
    for i in range(0, 1024, 8): d.line((i, 0, i, 200), fill='#b08153', width=3)
    for k in range(2): x = 256+k*512; d.ellipse((x-190, 34, x-60, 164), fill='#2d2622'); d.arc((x-165, 70, x-125, 110), 180, 360, fill='#f0e2c8', width=9); d.arc((x-125, 70, x-85, 110), 180, 360, fill='#f0e2c8', width=9); d.arc((x-165, 100, x-125, 140), 180, 360, fill='#f0e2c8', width=9); d.arc((x-125, 100, x-85, 140), 180, 360, fill='#f0e2c8', width=9); text(d, (x+75, 78), 'Dockside', font('Pacifico-Regular', 62), '#2d2622'); text(d, (x+75, 146), 'COFFEE', font('Black', 34), '#2d2622')
    return save(im, 'slv')
def lock():
    im = scene(270, 584, 21, ('#33406b', '#f0a878', '#28506b', '#5b4a55')); d = ImageDraw.Draw(im); d.rounded_rectangle((95, 12, 175, 30), 9, fill='#000'); text(d, (135, 110), '10:42', font('Bold', 78), 'white'); text(d, (135, 165), 'Tuesday 4 May', font('Medium', 24), 'white')
    for i, (a, b) in enumerate((('Mina', 'are you on the tram?'), ('Trams', 'Line 4 is early'))): d.rounded_rectangle((14, 380+i*66, 256, 436+i*66), 14, fill='#e9ebef'); text(d, (28, 398+i*66), a, font('Black', 18), '#222', 'lm'); text(d, (28, 420+i*66), b, font('Medium', 18), '#444', 'lm')
    return save(im, 'lock')
def frets():
    im, d = new(106, 916, '#2c1c14'); L = 916/.46*.72; z0 = 0
    for i in range(1, 19):
        y = L*(1-2**(-i/12)); d.rectangle((0, y-1, 106, y+2), fill='#cfc6a8'); yp = L*(1-2**(-(i-1)/12)); m = (y+yp)/2
        if i in (3, 5, 7, 9, 15): d.ellipse((46, m-7, 60, m+7), fill='#ece4cf')
        if i == 12: d.ellipse((22, m-7, 36, m+7), fill='#ece4cf'); d.ellipse((70, m-7, 84, m+7), fill='#ece4cf')
    return save(im, 'frets')

def feather(d, x, y, l, w, a, c, edge, shaft=None):
    """one rounded feather pointing along angle a"""
    pts = []; ca, sa = math.cos(a), math.sin(a)
    for i in range(15):
        t = i/14*math.pi; u = l*(1-.32*(1-math.sin(t))) if 0 < i < 14 else 0; v = w/2*math.cos(t)*(1 if 0 < i < 14 else .8); pts.append((x+u*ca-v*sa, y+u*sa+v*ca))
    d.polygon(pts, fill=c, outline=edge); d.line((x, y, x+l*.9*ca, y+l*.9*sa), fill=shaft or edge, width=2)
def wing_folded(kind):
    """side view of a closed wing: shoulder left, tip right, back at the top"""
    W, H = 640, 256; r = random.Random(3); base = {'pigeon': '#a3aab4', 'gull': '#aab4bf'}[kind]; im, d = new(W, H, base); dk = {'pigeon': '#5e646e', 'gull': '#1b1d20'}[kind]
    for i in range(9): c = shade(dk, 1.0+.05*i); feather(d, 250+i*14, 40+i*17, 390-i*22, 44, .02-.012*i, c, shade(dk, .6))
    for i in range(12): c = shade(base, r.uniform(.94, 1.04)); feather(d, 180+i*8, 22+i*19, 230-i*4, 40, .03, c, shade(base, .72) if kind == 'pigeon' else '#f3f5f6')
    for row in range(5, -1, -1):
        for i in range(11): c = shade(base, r.uniform(.95, 1.07)); feather(d, 8+row*36, 8+i*24+(row % 2)*12, 74, 30, .04, c, shade(base, .82))
    if kind == 'pigeon':
        for x, w in ((232, 26), (322, 28)): d.polygon([(x-10, 40), (x+w-10, 40), (x+w+22, 246), (x+16, 246)], fill='#23262c')
    im = im.filter(ImageFilter.GaussianBlur(.8)); return save(grain(im, 5), 'wf_'+kind)
def wing_open(kind):
    """open wing from above: root left, tip right, leading edge at the top"""
    W, H = 768, 300; r = random.Random(5); base = {'pigeon': '#a3aab4', 'gull': '#a9b3be'}[kind]; im, d = new(W, H, shade(base, .8)); dk = {'pigeon': '#6a707b', 'gull': '#17191c'}[kind]
    for i in range(20):
        x = 20+i*38; tip = i/20; c = shade(base, .95) if tip < .55 else shade(dk, r.uniform(.95, 1.1)) if (kind == 'gull' and tip > .72) or kind == 'pigeon' else shade(base, .95); feather(d, x, 96, 210, 52, math.pi/2-.25*tip, c, shade(c, .7) if kind == 'pigeon' or tip > .72 else '#eef1f3')
    for row in range(3, -1, -1):
        for i in range(24): c = shade(base, r.uniform(.95, 1.06)); feather(d, 4+i*33+(row % 2)*16, 2+row*30, 60, 40, math.pi/2-.12, c, shade(base, .84))
    if kind == 'pigeon': d.polygon([(0, 188), (330, 178), (330, 200), (0, 212)], fill='#23262c'); d.polygon([(0, 128), (240, 126), (240, 146), (0, 150)], fill='#23262c')
    else: d.rectangle((600, 0, 768, 300), fill=None); [d.ellipse((x, y, x+26, y+20), fill='#f4f5f5') for x, y in ((726, 200), (690, 236))]
    im = im.filter(ImageFilter.GaussianBlur(.8)); return save(grain(im, 5), 'wo_'+kind)
def tailpic(kind):
    im, d = new(200, 256, '#8f97a2' if kind == 'pigeon' else '#f1f2f1')
    for i in range(6): c = shade('#8f97a2', .95+.03*(i % 2)) if kind == 'pigeon' else shade('#f1f2f1', .98); feather(d, 18+i*33, 250, 250, 40, -math.pi/2, c, shade(c, .8))
    if kind == 'pigeon': d.rectangle((0, 12, 200, 66), fill='#25282e'); d.rectangle((0, 0, 200, 12), fill='#6d737c')
    return save(im.filter(ImageFilter.GaussianBlur(.8)), 'tl_'+kind)
