"""Downloads the recordings that recordings.py cuts from, all of them from archive.org, and refuses anything that is not marked CC0 or public domain.
   recordings above 60 MB are taken as archive.org's MP3 copy.
   usage: python fetch.py <cache>          writes <cache>/raw/apo, <cache>/raw/usc and <cache>/meta
          python fetch.py <cache> sources  prints the table for assets/audio/SOURCES.md from the metadata"""
import sys, os, re, json, urllib.parse, concurrent.futures as cf, requests
C = sys.argv[1]; S = requests.Session(); S.headers['User-Agent'] = 'asset-fetch/1.0'
# what is made of it: archive.org item, file (None: the original recording of a radio aporee item)
USE = [('street', 'aporee_33756_38828', None), ('street (cars underneath)', 'aporee_27212_31361', None), ('crowd', 'aporee_33778_38858', None), ('park', 'aporee_40433_46173', None), ('sea (breakers, main layer)', 'aporee_72249_84369', None), ('sea (wide surf layer)', 'aporee_44160_50230', None),
  ('sea (gulls)', 'aporee_65021_75104', None), ('night', 'aporee_13544_15798', None), ('rain', 'aporee_61325_70532', None), ('cafe; people in arcade and club', 'aporee_39392_45021', None), ('tram_in', 'aporee_14257_16597', None), ('tram_run', 'aporee_73166_85435', None), ('fountain', 'aporee_13655_15925', None),
  ('horn, horn2', 'aporee_63719_73409', None), ('church', 'aporee_26388_30478', None), ('coffee (grinder)', 'aporee_66447_78829', None), ('coffee (knock, steam)', 'aporee_47702_55860', None), ('shutter', 'CameraShutterSound', None),
  ('car_door', 'SSE_Library_VEHICLES', 'VEHDoor_Car door movement'), ('wings', 'SSE_Library_BELLS', 'BIRDMisc-WINGS_Bird wings flapping quickly'), ('bounce', 'SSE_Library_SPORTS', 'SPRTCourt_Basketball being dropped'), ('door (handle)', 'Red_Library_Doors', 'R09-23'), ('door (closing)', 'Red_Library_Doors', 'R09-30'),
  ('bell_shop', 'Red_Library_Bells_Horns_Whistles', 'R04-62'), ('tram_bell', 'Red_Library_Bells_Horns_Whistles', 'R04-39'), ('applause', 'Red_Library_Crowds_Applause', 'R02-06'), ('coin', 'Red_Library_Foley_Props_1', 'R15-81'), ('bark', 'Red_Library_Animals_Dogs', 'R01-53'), ('crunch (chewing layer)', 'Red_Library_Voices_Mixed', 'R15-28'),
  ('step_stone', 'Red_Library_Footsteps_4', 'R11-37'), ('step_asphalt', 'Red_Library_Footsteps_4', 'R27-45'), ('step_wood', 'Red_Library_Footsteps_2', 'R10-51'), ('step_indoor', 'Red_Library_Footsteps_4', 'R30-17'), ('step_grass', 'Red_Library_Footsteps_2', 'R10-45'), ('step_sand', 'Red_Library_Footsteps_4', 'R19-19'),
  ('say_f', 'Red_Library_Voices_Women', 'R21-20'), ('say_m', 'Red_Library_Voices_Men_2', 'R18-48'), ('say_m', 'Red_Library_Voices_Men_1', 'R21-52')]
def meta(i):
    p = f'{C}/meta/ia_{i}.json'
    if not os.path.exists(p): os.makedirs(C + '/meta', exist_ok=True); json.dump(S.get('https://archive.org/metadata/' + i, timeout=60).json(), open(p, 'w'))
    m = json.load(open(p)); lic = m['metadata'].get('licenseurl', ''); assert re.search(r'creativecommons\.org/publicdomain/(zero|mark)/1\.0', lic), f'{i}: licence is {lic or "not given"}'; return m, lic
def pick(i, name):
    m, lic = meta(i); fs = [f for f in m['files'] if re.search(r'\.(mp3|wav|flac|ogg|aif+)$', f['name'], re.I)]
    if name: f = [f for f in fs if name in f['name'] and f['name'].lower().endswith('.wav')][0]; n = i.replace('SSE_Library_', 'SSE-').replace('Red_Library_', 'RED-') + '__' + f['name'].split('/')[-1]; return m, lic, f, 'raw/usc/' + re.sub(r'[^A-Za-z0-9._-]+', '_', n)
    f = min([f for f in fs if f.get('source') == 'original'] or fs, key=lambda f: int(f['size'])); f = min([g for g in fs if g['name'].lower().endswith('.mp3')], key=lambda g: int(g['size'])) if int(f['size']) > 60e6 else f; return m, lic, f, f"raw/apo/{i.replace('aporee_', '')}.{f['name'].rsplit('.', 1)[1].lower()}"
def get(u):
    _, i, name = u; m, lic, f, p = pick(i, name); p = f'{C}/{p}'
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True); r = S.get(f'https://archive.org/download/{i}/' + urllib.parse.quote(f['name']), timeout=100, stream=True); r.raise_for_status()
        with open(p + '.part', 'wb') as o: [o.write(c) for c in r.iter_content(1 << 18)]
        os.rename(p + '.part', p)
    return os.path.basename(p)
if __name__ == '__main__':
    if 'sources' in sys.argv:
        for what, i, name in USE:
            m, lic, f, p = pick(i, name); d = m['metadata']; who = d.get('creator') or 'not given'; who = ', '.join(who) if isinstance(who, list) else who; who = 'uploader named only by an e-mail address' if '@' in who else who; t = f['name'].split('/')[-1].rsplit('.', 1)[0] if name else d['title']
            print(f"| {what} | {re.sub(r'[|\s]+', ' ', t)} | {who} | {'CC0 1.0' if 'zero' in lic else 'Public Domain Mark 1.0'} | https://archive.org/details/{i} |")
    else:
        with cf.ThreadPoolExecutor(6) as ex: [print(x) for x in ex.map(get, USE)]
