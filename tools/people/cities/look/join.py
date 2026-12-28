import sys
from PIL import Image
o, cols = sys.argv[1], int(sys.argv[2]); a = [Image.open(p).convert('RGB') for p in sys.argv[3:]]; w, h = a[0].size; im = Image.new('RGB', (w * cols, h * -(-len(a) // cols)))
[im.paste(x, (i % cols * w, i // cols * h)) for i, x in enumerate(a)]
m = 1990 / max(im.size)
if m < 1: im = im.resize((int(im.width * m), int(im.height * m)), Image.LANCZOS)
im.save(o, quality=90)
