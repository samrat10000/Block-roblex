import sys
from PIL import Image
fs = sys.argv[2:]
ims = [Image.open(f).convert('RGB') for f in fs]
w, h = ims[0].size
cols = min(len(ims), 5); rows = (len(ims) + cols - 1) // cols
S = Image.new('RGB', (w * cols, h * rows))
for i, im in enumerate(ims):
    S.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
S.save(sys.argv[1])
