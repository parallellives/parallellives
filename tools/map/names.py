# Everything in a city that has a name of its own, for the search on the map and for its lettering: parks, lakes, sights, schools, stations, technology parks, streets.
# Shops and companies are left out: they have invented names in the game (src/ui/search.js finds those around you).
# usage: names.py <file.osm.pbf> <folder with index.json and t/>     writes names.tile (gzip of json)
#   p: [[kind, x, z, name, english, other names, size 0..3], ...]    s: [[class, x, z, name, english, other names, length, direction in degrees], ...]
import sys, json, gzip, math, re, collections
import osmium
pbf, out = sys.argv[1], sys.argv[2]; ix = json.load(open(out + '/index.json')); lon0, lat0 = ix['origin']; kx = 111320 * math.cos(math.radians(lat0)); kz = 110990; have = {tuple(t) for t in ix['tiles']}
at = lambda lon, lat: ((lon - lon0) * kx, (lat0 - lat) * kz); inside = lambda x, z: (math.floor(x / 1000), math.floor(z / 1000)) in have
CLASS = {'motorway': 1, 'trunk': 2, 'primary': 3, 'secondary': 4, 'tertiary': 5, 'unclassified': 6, 'residential': 7, 'living_street': 8, 'pedestrian': 10}
PARKISH = re.compile(r'\b(tech|technology|it|software|business|industrial|knowledge|corporate|cyber|digital|science|innovation|info)\W*(park|village|cent(er|re)|hub|city|zone|estate|campus|area|layout|valley|complex)|\bsez\b|bagmane|eco ?space|ecoworld|embassy|market ?city|fortune city|단지|밸리', re.I); FIRM = re.compile(r'limited|\bltd|\bpvt|\binc\b|corporation|\(주\)|주식회사', re.I)
SIGHT = re.compile(r'palace|fort\b|tower|museum|temple|stadium|terminal|convention|exhibition|market|mall\b|plaza|dome|gate\b|hall\b|centre\b|center\b|bhavan|soudha|station|궁|타워|시장|박물관|체육관|경기장|문$', re.I)
PLAIN = re.compile(r'^(block|tower|wing|gate|building|entrance|exit|platform|parking|toilet|public toilet|hall|office|main|mlcp|canteen)?\s*[-\d\w]{0,3}$', re.I)
AMEN = {'university': 'uni', 'college': 'uni', 'school': 'school', 'hospital': 'hospital', 'library': 'library', 'theatre': 'theatre', 'arts_centre': 'theatre', 'cinema': 'theatre', 'townhall': 'office', 'courthouse': 'office', 'police': 'police', 'fire_station': 'police', 'marketplace': 'market', 'place_of_worship': 'faith', 'bus_station': 'station', 'community_centre': 'office', 'post_office': 'office', 'exhibition_centre': 'sight', 'conference_centre': 'sight', 'planetarium': 'museum', 'embassy': 'office', 'fountain': 'sight', 'grave_yard': 'park'}
def kind(t, area):
    g = t.get; n = g('name') or ''
    if g('aeroway') == 'aerodrome': return 'airport'
    if g('railway') in ('station', 'halt') and g('station') not in ('subway', 'light_rail') and g('subway') != 'yes': return 'station'
    if g('leisure') in ('park', 'garden', 'nature_reserve', 'common', 'playground') and (g('leisure') != 'playground' or area > 4000): return 'park'
    if g('leisure') in ('stadium', 'water_park', 'golf_course', 'ice_rink') or g('leisure') == 'sports_centre' and area > 3000: return 'sport'
    if g('natural') == 'water' or g('landuse') == 'reservoir' or g('water'): return 'lake'
    if g('natural') in ('peak', 'hill'): return 'hill'
    if g('natural') in ('wood', 'beach', 'island'): return 'park'
    if g('waterway') in ('river', 'stream', 'canal'): return 'river'
    if g('tourism') in ('museum', 'gallery'): return 'museum'
    if g('tourism') in ('attraction', 'zoo', 'theme_park', 'viewpoint', 'aquarium'): return 'sight'
    if g('historic') and g('historic') not in ('memorial', 'wayside_shrine', 'yes', 'boundary_stone', 'milestone'): return 'sight'
    if g('historic') in ('memorial', 'yes'): return 'memorial'
    if g('amenity') in AMEN: return AMEN[g('amenity')]
    if g('shop') == 'mall' or g('building') == 'mall': return 'mall'
    if g('office') == 'diplomatic': return 'office'
    if g('man_made') == 'bridge': return 'bridge'
    if g('landuse') in ('commercial', 'industrial', 'retail') and PARKISH.search(n + ' ' + (g('name:en') or '')) and not FIRM.search(n + ' ' + (g('name:en') or '')): return 'works'
    if g('junction') == 'yes' or g('highway') in ('motorway_junction',): return 'junction'
    if g('place') in ('square', 'island', 'islet', 'locality'): return 'spot'
    if g('landuse') in ('cemetery', 'forest', 'recreation_ground'): return 'park'
    if g('building') and not g('shop') and not g('office') and not g('tourism'):
        try: tall = float(re.sub(r'[^\d.]', '', g('height') or '') or 0) > 80 or int(re.sub(r'\D', '', g('building:levels') or '') or 0) >= 25
        except ValueError: tall = False
        if g('building') in ('train_station',): return 'station'
        if g('building') in ('temple', 'church', 'mosque', 'shrine', 'cathedral'): return 'faith'
        if g('building') == 'stadium': return 'sport'
        if (tall and g('building') not in ('apartments', 'residential', 'office', 'commercial', 'yes')) or SIGHT.search(n) and g('building') not in ('apartments', 'residential', 'house', 'office', 'commercial', 'hotel', 'industrial') and area > 700: return 'house'
    return None
def other(t, n, en):
    L = []
    for k in ('alt_name', 'alt_name:en', 'short_name', 'short_name:en', 'old_name', 'old_name:en', 'official_name:en', 'official_name', 'loc_name', 'name:ko-Latn', 'name:ko_rm', 'int_name'):
        for q in (t.get(k) or '').split(';'):
            q = q.strip()
            if q and len(q) < 60 and q not in (n, en) and q not in L: L.append(q)
    return '|'.join(L[:4])
GENERIC = re.compile(r'^(the )?(small |mini |new |old |private |public |govt\.? |government |primary |high |children.?s )*(temple|hospital|clinic|park|garden|school|college|church|mosque|masjid|library|lake|pond|tank|playground|ground|police station|police|office|market|bus stop|bus stand|nursery|stadium|theatre|theater|building|apartments?|cemetery|graveyard|swimming pool|parking|toilet|statue|fountain|hill|viewpoint|observation deck|공원|학교|교회|경로당|어린이집|놀이터)s?\W*\d*$', re.I)
def names(t):
    n = (t.get('name') or '').strip(); en = (t.get('name:en') or t.get('int_name') or '').strip(); return n or en, en if en != n else ''
rows = []; bits = collections.defaultdict(list)
def add(k, x, z, t, area):
    n, en = names(t)
    if not n or len(n) > 70 or not inside(x, z) or PLAIN.match(en or n) or GENERIC.match(en or n) or re.fullmatch(r'\d+동|본관|별관|신관|후문|정문|정자|화장실|주차장|경비실', n): return
    size = 3 if area > 250000 else 2 if area > 40000 else 1 if area > 6000 else 0
    if k in ('airport', 'uni') and size: size = min(3, size + 1)
    if t.get('wikidata') or t.get('wikipedia'): size = min(3, size + 1)
    rows.append([k, round(x), round(z), n, en, other(t, n, en), size])
for o in osmium.FileProcessor(pbf).with_areas().with_locations().with_filter(osmium.filter.KeyFilter('name', 'name:en')):
    t = o.tags
    if o.is_node():
        k = kind(t, 0)
        if k and k != 'river': add(k, *at(o.lon, o.lat), t, 0)
    elif o.is_way():
        c = CLASS.get((t.get('highway') or '').replace('_link', '')); river = kind(t, 0) == 'river'
        if not c and not river: continue
        try: p = [at(q.lon, q.lat) for q in o.nodes if q.location.valid()]
        except osmium.InvalidLocationError: continue
        n, en = names(t)
        if len(p) > 1 and n: bits[(river, n)].append((c or 0, p, en, other(t, n, en)))
    elif o.is_area():
        L = [[at(q.lon, q.lat) for q in r] for r in o.outer_rings()]
        if not L: continue
        def size(r): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1]))) / 2
        r = max(L, key=size); a = sum(size(q) for q in L); k = kind(t, a)
        if k and k != 'river': add(k, sum(q[0] for q in r) / len(r), sum(q[1] for q in r) / len(r), t, a)
# the same thing drawn twice (outline and point, or in parts): once, the biggest
rows.sort(key=lambda r: -r[6]); near = collections.defaultdict(list); P = []
for r in rows:
    key = (r[4] or r[3]).lower(); far = 1500 if r[0] in ('lake', 'park', 'uni', 'airport', 'station') else 400
    if any(math.hypot(q[1] - r[1], q[2] - r[2]) < far for q in near[key]): continue
    near[key].append(r); P.append(r)
# a street: the pieces of one name that hang together or lie close to each other; its lettering stands on the longest straight piece
S = []
for (river, n), L in bits.items():
    left = L[:]
    while left:
        G = [left.pop()]; grid = {(round(x / 300), round(z / 300)) for x, z in G[0][1]}; more = True
        while more:
            more = False; keep = []
            for q in left:
                if any((round(x / 300) + a, round(z / 300) + b) in grid for x, z in (q[1][0], q[1][-1], q[1][len(q[1]) // 2]) for a in (-1, 0, 1) for b in (-1, 0, 1)): G.append(q); grid |= {(round(x / 300), round(z / 300)) for x, z in q[1]}; more = True
                else: keep.append(q)
            left = keep
        ln = lambda p: sum(math.dist(a, b) for a, b in zip(p, p[1:])); T = sum(ln(q[1]) for q in G); best = max((q for q in G), key=lambda q: math.dist(q[1][0], q[1][-1])); p = best[1]
        # the middle of everything, moved onto the street
        cx = sum(a[0] for q in G for a in q[1]) / sum(len(q[1]) for q in G); cz = sum(a[1] for q in G for a in q[1]) / sum(len(q[1]) for q in G); m = min((a for q in G for a in q[1] if inside(*a)), key=lambda a: math.dist(a, (cx, cz)), default=None)
        if not m: continue
        en = next((q[2] for q in G if q[2]), ''); al = next((q[3] for q in G if q[3]), '')
        if river: P.append(['river', round(m[0]), round(m[1]), n, en, al, 2 if T > 6000 else 1]); continue
        a = math.degrees(math.atan2(p[-1][1] - p[0][1], p[-1][0] - p[0][0])); a = a + 180 if a < -90 else a - 180 if a > 90 else a; S.append([min(q[0] for q in G), round(m[0]), round(m[1]), n, en, al, round(T), round(a)])
S.sort(key=lambda s: (s[0], -s[6])); P.sort(key=lambda r: -r[6]); z = gzip.compress(json.dumps({'p': P, 's': S}, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0)
open(sys.argv[3] if len(sys.argv) > 3 else out + '/names.tile', 'wb').write(z); print(ix['id'], len(P), 'places', dict(collections.Counter(r[0] for r in P)), len(S), 'streets', len(z) >> 10, 'KB')
