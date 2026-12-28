# icon.ico and the installer pictures from big.png (icon, 512) and title.png (title drawing, 1600x900). Run: python make.py <dir with both>
import sys, os
from PIL import Image
S = sys.argv[1]; O = os.path.dirname(os.path.abspath(__file__)); i = Image.open(f'{S}/big.png').convert('RGBA'); t = Image.open(f'{S}/title.png').convert('RGB')
i.save(f'{O}/icon.ico', sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
w = int(t.height * 164 / 314); x = int(t.width * .60); s = t.crop((x, 0, x + w, t.height)).resize((164, 314), Image.LANCZOS); s.save(f'{O}/side.bmp')
h = Image.new('RGB', (150, 57), (255, 255, 255)); k = i.resize((45, 45), Image.LANCZOS); h.paste(k, (99, 6), k); h.save(f'{O}/head.bmp'); print('ok')
