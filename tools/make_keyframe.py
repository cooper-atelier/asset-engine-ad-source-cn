#!/usr/bin/env python3
"""Build the composite 'new asset' that the agent creates in the film."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'assets', 'library')
FONTS = os.path.join(ROOT, 'assets', 'fonts')
OUT = os.path.join(ROOT, 'output')
os.makedirs(OUT, exist_ok=True)

W, H = 1600, 900


def font(name, size, weight=None):
    path = os.path.join(FONTS, name)
    f = ImageFont.truetype(path, size)
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def cover(im, w, h):
    im = im.convert('RGB')
    s = max(w / im.width, h / im.height)
    nw, nh = int(im.width * s + 0.5), int(im.height * s + 0.5)
    im = im.resize((nw, nh), Image.LANCZOS)
    x = (nw - w) // 2
    y = (nh - h) // 2
    return im.crop((x, y, x + w, y + h))


# Base: Caxton painting (asset #93) full bleed, cooled and darkened to fit the cyber palette.
caxton = cover(Image.open(os.path.join(LIB, 'caxton.jpg')), W, H)
cyan = Image.new('RGB', (W, H), (4, 26, 38))
caxton = Image.blend(caxton, cyan, 0.22)
canvas = caxton.convert('RGBA')

# Dark gradient from the left, plus bottom vignette.
grad = Image.new('L', (1, H))
for y in range(H):
    u = y / (H - 1)
    grad.putpixel((0, y), int(90 + 95 * u))
grad = grad.resize((W, H))
shade = Image.new('RGBA', (W, H), (2, 6, 12, 255))
left_alpha = Image.new('L', (W, H), 0)
d = ImageDraw.Draw(left_alpha)
for x in range(W):
    u = x / (W - 1)
    a = int(238 * max(0.0, 1.0 - u / 0.62) ** 1.35)
    if a:
        d.line([(x, 0), (x, H)], fill=a)
shade.putalpha(left_alpha)
canvas = Image.alpha_composite(canvas, shade)

# Top/right subtle cyan grid
grid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(grid)
for x in range(0, W, 80):
    gd.line([(x, 0), (x, H)], fill=(110, 236, 255, 12), width=1)
for y in range(0, H, 80):
    gd.line([(0, y), (W, y)], fill=(110, 236, 255, 12), width=1)
canvas = Image.alpha_composite(canvas, grid)

# Inset: Meeting of doctors at the University of Paris (#54)
inset = cover(Image.open(os.path.join(LIB, 'paris_doctors.jpg')), 470, 290)
ix, iy = 1042, 106
canvas.paste(inset, (ix, iy))
dr = ImageDraw.Draw(canvas)
dr.rectangle([ix - 1, iy - 1, ix + 471, iy + 291], outline=(95, 244, 255, 220), width=2)
dr.rectangle([ix, iy, ix + 180, iy + 32], fill=(2, 7, 12, 220))
dr.text((ix + 12, iy + 6), '#54 · ÉTIENNE COLAUD · PD', font=font('JetBrainsMono.ttf', 14), fill=(160, 245, 255, 255))

# Seal watermark bottom right (#1292)
seal = Image.open(os.path.join(LIB, 'seal_universitas.png')).convert('RGBA')
seal.thumbnail((360, 360), Image.LANCZOS)
seal_tinted = Image.new('RGBA', seal.size, (95, 244, 255, 0))
seal_tinted.putalpha(seal.split()[3].point(lambda v: int(v * 0.28)))
canvas.alpha_composite(seal_tinted, (W - seal.width - 40, H - seal.height - 36))

# Top label
draw = ImageDraw.Draw(canvas)
mono14 = font('JetBrainsMono.ttf', 14)
mono17 = font('JetBrainsMono.ttf', 17)
mono20 = font('JetBrainsMono.ttf', 20)
sans = font('NotoSansSC.ttf', 30, 700)
serif = font('NotoSerifSC-VF.ttf', 42, 800)

draw.text((66, 52), 'ASSET-ENGINE // AGENT BUILD // OUTPUT 07', font=mono17, fill=(125, 238, 255, 235))
draw.line([(66, 84), (500, 84)], fill=(95, 244, 255, 130), width=1)

# Big title: GOTHIC / UNIVERSITAS
big = font('SpaceGrotesk.ttf', 152, 700)
draw.text((58, 128), 'GOTHIC', font=big, fill=(242, 251, 255, 255))
big2 = font('SpaceGrotesk.ttf', 132, 700)
draw.text((60, 286), 'UNIVERSITAS', font=big2, fill=(126, 245, 255, 255), stroke_width=0)

# Chinese subtitle & rule
draw.line([(66, 456), (736, 456)], fill=(95, 244, 255, 170), width=2)
draw.text((64, 476), '哥特 · 大学 · 手稿', font=serif, fill=(238, 251, 255, 245))
draw.text((68, 542), '一份由 agent 检索、配对、取用并重新生成的视觉素材', font=font('NotoSansSC.ttf', 25, 500), fill=(186, 228, 240, 235))

# Metadata row
labels = [
    ('SEARCH', 'asset-engine'),
    ('PICK', '#93 · #54 · #30'),
    ('CREDIT', 'PD / Daniel Maclise · Étienne Colaud'),
    ('DEPOSIT', 'new asset · local corpus'),
]
y = 660
for k, v in labels:
    draw.text((66, y), k, font=mono14, fill=(255, 184, 92, 240))
    draw.text((186, y - 2), v, font=mono17, fill=(202, 240, 250, 225))
    y += 36

# Footer bar
draw.rectangle([0, H - 50, W, H], fill=(1, 5, 10, 235))
draw.line([(0, H - 50), (W, H - 50)], fill=(95, 244, 255, 80), width=1)
draw.text((66, H - 35), 'IMAGE #93 DANIEL MACLISE · PD    /    IMAGE #54 ÉTIENNE COLAUD · PD    /    SEAL 1292 · PD', font=mono14, fill=(140, 205, 225, 195))
draw.text((W - 282, H - 35), 'BUILT FROM LOCAL CORPUS', font=mono14, fill=(125, 238, 255, 180))

out = canvas.convert('RGB')
out.save(os.path.join(OUT, 'gothic_keyframe.png'))
print('wrote', os.path.join(OUT, 'gothic_keyframe.png'), out.size)
