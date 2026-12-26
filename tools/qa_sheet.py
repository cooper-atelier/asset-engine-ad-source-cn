#!/usr/bin/env python3
"""Build a QA contact sheet and poster from the final ad mp4."""
import argparse, os, subprocess, tempfile
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FFMPEG = '/opt/homebrew/bin/ffmpeg'
DEFAULT_TIMES = [1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25, 28, 31, 33, 35.5, 38, 40.5, 42.5, 44.5, 46.5, 49, 51, 52.5, 54.5, 56.5, 58.5, 61, 63, 64.5, 66, 68, 70, 72, 74.5, 76.5, 78.5, 81, 84, 86, 88, 90.5, 92.5, 94, 96, 98, 99.2]
BOUNDARY_TIMES = [12.1, 12.4, 12.7, 22.9, 23.2, 23.5, 33.7, 34.0, 34.3, 37.6, 40.4, 41.4, 41.9, 43.9, 46.9, 47.2, 47.5, 47.8, 50.2, 53.8, 54.5, 55.9, 59.7, 60.0, 60.3, 62.2, 64.1, 66.5, 67.5, 72.2, 72.5, 72.8, 74.8, 79.0, 86.2, 86.5, 86.8, 91.9, 92.1, 92.5, 93.9, 99.2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', default=os.path.join(ROOT, 'out', 'asset-engine_ad_1080p.mp4'))
    ap.add_argument('--sheet', default=os.path.join(ROOT, 'build', 'qa_contact_sheet.jpg'))
    ap.add_argument('--boundaries', default=os.path.join(ROOT, 'build', 'qa_boundaries.jpg'))
    ap.add_argument('--poster', default=os.path.join(ROOT, 'out', 'asset-engine_ad_poster.jpg'))
    ap.add_argument('--poster-time', type=float, default=99.2)
    ap.add_argument('--cols', type=int, default=5)
    args = ap.parse_args()
    tmp = tempfile.mkdtemp()

    def grab(t, path, q=2):
        subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-ss', f'{t:.3f}', '-i', args.video,
                        '-frames:v', '1', '-q:v', str(q), path], check=True)

    grab(args.poster_time, args.poster, 2)
    print('poster ->', args.poster)

    times = DEFAULT_TIMES
    cols = args.cols
    tw, th = 384, 216
    rows = (len(times) + cols - 1) // cols
    sh = Image.new('RGB', (cols * tw, rows * th), (10, 10, 14))
    d = ImageDraw.Draw(sh)
    for i, t in enumerate(times):
        p = os.path.join(tmp, f'{i}.jpg')
        grab(t, p, 3)
        im = Image.open(p).convert('RGB').resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * th
        sh.paste(im, (x, y))
        d.rectangle([x, y, x + 58, y + 17], fill=(0, 0, 0))
        d.text((x + 4, y + 3), f'{t:.1f}s', fill=(255, 235, 180))
    sh.save(args.sheet, quality=88)
    print('sheet ->', args.sheet, sh.size)

    btimes = BOUNDARY_TIMES
    bcols = 6
    btw, bth = 320, 180
    brows = (len(btimes) + bcols - 1) // bcols
    bsh = Image.new('RGB', (bcols * btw, brows * bth), (10, 10, 14))
    bd = ImageDraw.Draw(bsh)
    for i, t in enumerate(btimes):
        p = os.path.join(tmp, f'b{i}.jpg')
        grab(t, p, 3)
        im = Image.open(p).convert('RGB').resize((btw, bth), Image.LANCZOS)
        x, y = (i % bcols) * btw, (i // bcols) * bth
        bsh.paste(im, (x, y))
        bd.rectangle([x, y, x + 58, y + 17], fill=(0, 0, 0))
        bd.text((x + 4, y + 3), f'{t:.1f}s', fill=(255, 235, 180))
    bsh.save(args.boundaries, quality=88)
    print('boundaries ->', args.boundaries, bsh.size)


if __name__ == '__main__':
    main()
