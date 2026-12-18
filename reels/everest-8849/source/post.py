"""Everest previews: bloom, warm/cool grade, grain, vignette, shot caption; title on S01, end-card line on S12; contact sheet."""
import sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920
FX = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FM = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
FL = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
SHOTS = [
    ('P1', '01-summit-top', 'S01', 'THE TOP', '0:00'),
    ('P2', '02-heli-twin-lines', 'S04', 'HELI · TWIN LINES', '0:05'),
    ('P3', '03-fpv-chase', 'S05', 'FPV CHASE · CARVE', '0:08'),
    ('P4', '04-toeside-slash', 'S06', 'TOESIDE SLASH · HAND DRAG', '0:10'),
    ('P5', '05-kicker-method', 'S07', 'KICKER · METHOD', '0:12'),
    ('P6', '06-yellow-band-flip', 'S09', 'YELLOW BAND · FRONT FLIP', '0:17'),
    ('P7', '07-crevasse-gap', 'S10', 'THE GAP · FROM BELOW', '0:20'),
    ('P8', '08-the-cross', 'S12', 'THE CROSS', '0:26'),
]


def tracked(d, xy, t, f, fill, tr=0.0, right=False, center=False):
    x, y = xy
    ws = [d.textlength(c, font=f) for c in t]
    tot = sum(ws) + tr * (len(t) - 1)
    if right: x -= tot
    if center: x -= tot / 2
    for c, w in zip(t, ws):
        d.text((x, y), c, font=f, fill=fill); x += w + tr
    return tot


def grade(im):
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255.0
    # bloom from highlights
    lum = a.mean(2, keepdims=True)
    hi = np.clip((lum - 0.9) / 0.1, 0, 1) * a
    hb = Image.fromarray((hi * 255).astype(np.uint8))
    b1 = np.asarray(hb.filter(ImageFilter.GaussianBlur(18))).astype(np.float32) / 255
    b2 = np.asarray(hb.filter(ImageFilter.GaussianBlur(70))).astype(np.float32) / 255
    a = a + b1 * 0.18 + b2 * 0.22 * np.array([1.0, 0.9, 0.75])
    # split tone: cool shadows, warm highlights, a touch more contrast
    a = np.clip(a, 0, 1)
    s = a * a * (3 - 2 * a)
    a = a * 0.6 + s * 0.4
    sh = (1 - lum) ** 2
    a = a + sh * np.array([-0.015, 0.0, 0.03]) + (lum ** 3) * np.array([0.03, 0.012, -0.02])
    # vignette
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot((xx - W / 2) / (W * 0.75), (yy - H / 2) / (H * 0.62))
    a = a * (1 - 0.32 * np.clip(r - 0.45, 0, 1)[..., None])
    # grain
    g = np.random.default_rng(3).normal(0, 0.018, (H, W, 1))
    a = np.clip(a + g, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8))


def shade(lay, box, strength=150, top=True):
    x0, y0, x1, y1 = box
    g = np.zeros((H, W, 4), np.uint8)
    n = y1 - y0
    ramp = np.linspace(1, 0, n) if top else np.linspace(0, 1, n)
    g[y0:y1, :, 3] = (ramp ** 1.4 * strength).astype(np.uint8)[:, None]
    return Image.alpha_composite(lay, Image.fromarray(g, 'RGBA'))


def overlay(im, code, label, tc, key):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lay = shade(lay, (0, 0, W, 420), 120, True)
    lay = shade(lay, (0, H - 520, W, H), 150, False)
    d = ImageDraw.Draw(lay)
    white = (255, 255, 255, 255)
    soft = (255, 255, 255, 190)
    f = ImageFont.truetype(FM, 30)
    tracked(d, (64, 70), 'BLOCK-ROBLEX', f, white, 7)
    tracked(d, (W - 64, 70), 'PREVIEW', f, soft, 7, right=True)
    d.rectangle([64, 118, W - 64, 120], fill=(255, 255, 255, 150))
    if key == 'P1':
        fx = ImageFont.truetype(FX, 250)
        tracked(d, (W / 2, 210), '8,849', fx, white, -6, center=True)
        tracked(d, (W / 2, 470), 'METRES  ·  THE ONLY WAY IS DOWN', ImageFont.truetype(FM, 30), white, 6, center=True)
    if key == 'P8':
        tracked(d, (W / 2, 220), 'TWO RIDERS. ONE MOUNTAIN.', ImageFont.truetype(FX, 62), white, 0, center=True)
    fc = ImageFont.truetype(FX, 72)
    tracked(d, (64, H - 300), code, fc, white, 2)
    tracked(d, (64, H - 215), label, ImageFont.truetype(FM, 36), white, 6)
    tracked(d, (64, H - 160), 'EVEREST  ·  ' + tc, ImageFont.truetype(FL, 26), soft, 6)
    return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


src, dst = sys.argv[1], sys.argv[2]
outs = []
for key, fname, code, label, tc in SHOTS:
    im = Image.open(f'{src}/{key}.png').convert('RGB').resize((W, H), Image.LANCZOS)
    im = overlay(grade(im), code, label, tc, key)
    p = f'{dst}/{fname}.jpg'
    im.save(p, quality=92)
    outs.append(im)
tw, th = 270, 480
sheet = Image.new('RGB', (tw * 4 + 50, th * 2 + 30), (12, 14, 18))
for i, im in enumerate(outs):
    sheet.paste(im.resize((tw, th), Image.LANCZOS), (10 + (i % 4) * (tw + 10), 10 + (i // 4) * (th + 10)))
sheet.save(f'{dst}/preview-sheet.jpg', quality=90)
print('ok')
