"""Make the Google Play store graphics for Block Bazaar.

Usage: python store_assets.py <site_root> <out_dir> <bold_font.ttf>
Serves <site_root> locally, screenshots block-bazaar/index.html with
Playwright, and writes icon-512.png, feature-graphic-1024x500.png and
four framed 1080x1920 screenshots into <out_dir>.
"""
import functools
import http.server
import os
import sys
import threading

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

ROOT, OUT, FONT = sys.argv[1], sys.argv[2], sys.argv[3]
NAVY, NAVY_DARK = (36, 47, 121), (28, 38, 104)
CREAM, SAFFRON = (255, 244, 220), (245, 169, 10)
os.makedirs(OUT, exist_ok=True)


def font(size):
    return ImageFont.truetype(FONT, size)


def striped(w, h):
    im = Image.new("RGB", (w, h), NAVY)
    d = ImageDraw.Draw(im)
    for i in range(-h, w + h, 56):
        d.line([(i, 0), (i + h, h)], fill=NAVY_DARK, width=18)
    return im


def block(d, x, y, s, base, dark, light):
    r = s * 0.17
    d.rounded_rectangle([x, y, x + s, y + s], r, fill=dark)
    d.rounded_rectangle([x, y, x + s, y + s * 0.92], r, fill=base)
    d.rounded_rectangle([x + s * .12, y + s * .08, x + s * .88, y + s * .24], s * .08, fill=light)
    cx, cy, k = x + s / 2, y + s * .5, s * .15
    d.polygon([(cx, cy - k), (cx + k, cy), (cx, cy + k), (cx - k, cy)], fill=light)


PAL = {
    "o": ((245, 169, 10), (185, 122, 0), (255, 211, 107)),
    "p": ((226, 54, 111), (157, 28, 71), (255, 134, 173)),
    "c": ((19, 181, 200), (10, 125, 139), (134, 236, 247)),
    "g": ((14, 159, 110), (8, 107, 74), (111, 227, 181)),
    "v": ((139, 92, 246), (90, 50, 184), (201, 178, 255)),
}


def make_icon():
    im = striped(512, 512)
    d = ImageDraw.Draw(im)
    for (x, y), k in zip([(67, 67), (263, 67), (67, 263), (263, 263)], "opcg"):
        block(d, x, y, 183, *PAL[k])
    im.save(f"{OUT}/icon-512.png")


def make_feature():
    im = striped(1024, 500)
    d = ImageDraw.Draw(im)
    d.text((70, 120), "Block", font=font(118), fill=CREAM)
    d.text((70, 240), "Bazaar", font=font(118), fill=CREAM)
    d.text((74, 385), "Colourful block puzzle", font=font(40), fill=SAFFRON)
    grid = ["oop", "c.p", "cgg", ".vv"]
    s, gap, x0, y0 = 92, 8, 640, 40
    for r, row in enumerate(grid):
        for c, k in enumerate(row):
            if k != ".":
                block(d, x0 + c * (s + gap), y0 + r * (s + gap) + 10, s, *PAL[k])
    im.save(f"{OUT}/feature-graphic-1024x500.png")


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


SHOTS = [
    ("1-play", "Drag, drop,", "fill the line",
     "window.__demo(2480); window.__dragDemo(1,6,1);"),
    ("2-clear", "Clear lines for", "big combos",
     "window.__demo(3163);"
     "document.getElementById('toast').textContent='Combo ×3';"
     "document.getElementById('toast').style.cssText='opacity:1;transform:translate(-50%,-50%) scale(1)';"),
    ("3-over", "Beat your", "best score",
     "window.__demo(3163);"
     "document.getElementById('finalScore').textContent='4,860';"
     "document.getElementById('newBest').style.display='inline-block';"
     "document.getElementById('overBest').textContent='Best: 4860';"
     "document.getElementById('over').classList.add('show');"),
    ("4-menu", "Daily challenge", "& offline play", ""),
]


def frame(shot, top, bottom):
    W, H = 1080, 1920
    im = striped(W, H)
    d = ImageDraw.Draw(im)
    f = font(84)
    for i, (txt, col) in enumerate([(top, (255, 255, 255)), (bottom, SAFFRON)]):
        w = d.textlength(txt, font=f)
        d.text(((W - w) / 2, 110 + i * 104), txt, font=f, fill=col)
    pw = 820
    ph = int(shot.height * pw / shot.width)
    shot = shot.resize((pw, ph), Image.LANCZOS)
    x, y = (W - pw) // 2, 380
    shadow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shadow).rounded_rectangle([x + 10, y + 26, x + pw + 10, y + ph + 26], 48, fill=150)
    im.paste((10, 14, 50), (0, 0), shadow.filter(ImageFilter.GaussianBlur(24)))
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], 44, fill=255)
    im.paste(shot, (x, y), mask)
    ImageDraw.Draw(im).rounded_rectangle([x - 6, y - 6, x + pw + 6, y + ph + 6], 50, outline=(13, 20, 64), width=12)
    return im


def make_screens():
    httpd = serve()
    with sync_playwright() as p:
        kw = {}
        if os.environ.get("CHROME_PATH"):
            kw["executable_path"] = os.environ["CHROME_PATH"]
        browser = p.chromium.launch(**kw)
        page = browser.new_page(viewport={"width": 400, "height": 760}, device_scale_factor=3)
        for name, top, bottom, js in SHOTS:
            page.goto("http://127.0.0.1:8765/block-bazaar/index.html")
            page.wait_for_timeout(1500)
            page.evaluate("localStorage.clear()")
            page.reload()
            page.wait_for_timeout(1500)
            if js:
                page.evaluate(js)
            page.wait_for_timeout(600)
            page.screenshot(path=f"{OUT}/raw-{name}.png")
            shot = Image.open(f"{OUT}/raw-{name}.png").convert("RGB")
            frame(shot, top, bottom).save(f"{OUT}/screenshot-{name}.png")
            os.remove(f"{OUT}/raw-{name}.png")
        browser.close()
    httpd.shutdown()


if __name__ == "__main__":
    make_icon()
    make_feature()
    make_screens()
    print("Store graphics written to", OUT)
