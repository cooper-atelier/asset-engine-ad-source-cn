#!/usr/bin/env python3
"""Render the deterministic ad at 1920x1080 / 30fps with Playwright CDP + ffmpeg."""
import argparse, base64, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'src', 'index.html')
FFMPEG = '/opt/homebrew/bin/ffmpeg'
DUR = 100.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'asset_engine_ad_visual.mp4'))
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--start', type=float, default=0.0)
    ap.add_argument('--end', type=float, default=DUR)
    ap.add_argument('--crf', type=int, default=19)
    ap.add_argument('--preset', default='slow')
    ap.add_argument('--scale', type=float, default=1.0, help='supersample/scale factor (1 = 1920x1080)')
    ap.add_argument('--audio', default='', help='optional WAV/audio file to mux into the mp4')
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args()
    fps = args.fps
    n = int(round((args.end - args.start) * fps))
    W, H = int(1920 * args.scale), int(1080 * args.scale)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    cmd = [FFMPEG, '-y', '-loglevel', 'error', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-framerate', str(fps),
           '-i', '-']
    audio = args.audio if args.audio and os.path.exists(args.audio) else ''
    if audio:
        cmd += ['-i', audio]
    cmd += ['-vf', 'scale=in_color_matrix=bt709:in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv',
            '-c:v', 'libx264', '-preset', args.preset, '-crf', str(args.crf), '-pix_fmt', 'yuv420p',
            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv']
    if audio:
        cmd += ['-map', '0:v:0', '-map', '1:a:0', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
                '-t', f'{DUR:.3f}']
    else:
        cmd += ['-an']
    cmd += ['-movflags', '+faststart', args.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel='chrome', headless=True,
            args=['--allow-file-access-from-files', '--force-color-profile=srgb',
                  '--use-gl=angle', '--enable-webgl', '--ignore-gpu-blocklist',
                  '--disable-features=CalculateNativeWinOcclusion', '--hide-scrollbars'])
        ctx = browser.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1)
        page = ctx.new_page()
        logs = []
        page.on('pageerror', lambda e: logs.append(f'[pageerror] {e}'))
        page.goto(URL, wait_until='load')
        page.wait_for_function('window.FILM_READY === true', timeout=45000)
        cdp = ctx.new_cdp_session(page)
        t0 = time.time()
        for i in range(n):
            t = args.start + i / fps
            page.evaluate('(t) => window.seek(t)', t)
            data = cdp.send('Page.captureScreenshot', {'format': 'jpeg', 'quality': 93, 'optimizeForSpeed': True})
            ff.stdin.write(base64.b64decode(data['data']))
            if not args.quiet and (i % 150 == 0 or i == n - 1):
                el = time.time() - t0
                eta = el / max(1, i + 1) * (n - i - 1)
                print(f'[{i}/{n}] {t:6.1f}s  elapsed {el:5.0f}s  eta {eta:5.0f}s', flush=True)
        browser.close()
    ff.stdin.close()
    rc = ff.wait()
    if logs:
        print('\n'.join(logs[-20:]), file=sys.stderr)
    if rc != 0:
        raise SystemExit(f'ffmpeg failed rc={rc}')
    print('[done]', args.out)


if __name__ == '__main__':
    main()
