import json, math, subprocess, sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
MED = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
GOLD = (242, 193, 78)
LIME = (198, 255, 61)
RED = (255, 64, 48)
WHITE = (255, 255, 255)
GREY = (160, 160, 170)
INK = (12, 12, 14)

_F = {}
def F(p, s):
    k = (p, s)
    if k not in _F:
        _F[k] = ImageFont.truetype(p, s)
    return _F[k]

def back_out(x):
    x = max(0.0, min(1.0, x))
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3

# ---------- sprites ----------
_S = {}
def text_sprite(s, font, fill, stroke=0, sfill=(0, 0, 0)):
    k = ("t", s, font.path, font.size, fill, stroke, sfill)
    if k in _S:
        return _S[k]
    l, t, r, b = font.getbbox(s, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - t), s, font=font, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    _S[k] = im
    return im

def pill_sprite(s, font, bg, fg, padx=40, pady=22, radius=None):
    k = ("p", s, font.size, bg, fg, padx, pady)
    if k in _S:
        return _S[k]
    l, t, r, b = font.getbbox(s)
    w, h = r - l + 2 * padx, b - t + 2 * pady
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=radius or h // 2, fill=bg)
    d.text((padx - l, pady - t), s, font=font, fill=fg)
    _S[k] = im
    return im

def card_sprite(path, h, border):
    k = ("c", path, h, border)
    if k in _S:
        return _S[k]
    src = Image.open(path).convert("RGB")
    s = h / src.height
    src = src.resize((int(src.width * s), h), Image.LANCZOS)
    pad = 22
    w2, h2 = src.width + 2 * pad, src.height + 2 * pad
    im = Image.new("RGBA", (w2 + 60, h2 + 60), (0, 0, 0, 0))
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((30, 30, 30 + w2, 30 + h2), radius=44, fill=border + (170,))
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    im.alpha_composite(glow)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, 30, 30 + w2, 30 + h2), radius=40, fill=(255, 255, 255, 255), outline=border + (255,), width=6)
    mask = Image.new("L", src.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, src.width - 1, src.height - 1), radius=26, fill=255)
    im.paste(src, (30 + pad, 30 + pad), mask)
    _S[k] = im
    return im

def paste(frame, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    if rot:
        spr = spr.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 0.004:
        w, h = max(1, int(spr.width * scale)), max(1, int(spr.height * scale))
        spr = spr.resize((w, h), Image.BILINEAR)
    if alpha < 0.999:
        a = spr.getchannel("A").point(lambda v: int(v * alpha))
        spr = spr.copy(); spr.putalpha(a)
    frame.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))

# ---------- background ----------
_BG = {}
def background(col, t):
    k = col
    if k not in _BG:
        w, h = W // 4, H // 4
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        base = np.zeros((h, w, 3), np.float32)
        base[:] = (10, 10, 13)
        g1 = np.exp(-(((xx - w * 0.5) / (w * 0.55)) ** 2 + ((yy - h * 0.42) / (h * 0.32)) ** 2))
        for i in range(3):
            base[..., i] += g1 * col[i] * 0.34
        img = cv2.resize(np.clip(base, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC)
        # thin diagonal lines texture
        lines = np.zeros((H, W), np.uint8)
        for x in range(-H, W, 46):
            cv2.line(lines, (x, 0), (x + H, H), 10, 2)
        img = cv2.add(img, cv2.merge([lines, lines, lines]))
        _BG[k] = Image.fromarray(img).convert("RGBA")
    return _BG[k].copy()

# ---------- elements ----------
def el_time(el):
    return el.get("t", 0.0)

def draw_el(fr, d, el, lt, t):
    a0 = el.get("t", 0.0)
    if lt < a0:
        return
    u = lt - a0
    kind = el["k"]
    pop = back_out(u / 0.45)
    fade = ease(u / 0.3)
    if kind == "txt":
        font = F(el.get("font", BLACK), el["size"])
        spr = text_sprite(el["s"], font, el.get("c", WHITE), el.get("stroke", 0))
        paste(fr, spr, el["x"], el["y"], scale=pop if el.get("pop", True) else 1.0, alpha=fade, rot=el.get("rot", 0))
    elif kind == "count":
        dur = el.get("dur", 0.7)
        v = el["v"] * ease(u / dur)
        s = el["fmt"](v)
        font = F(el.get("font", ANTON), el["size"])
        l, tt, r, b = font.getbbox(s, stroke_width=el.get("stroke", 0))
        im = Image.new("RGBA", (r - l + 8, b - tt + 8), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((4 - l, 4 - tt), s, font=font, fill=el.get("c", WHITE), stroke_width=el.get("stroke", 0), stroke_fill=(0, 0, 0))
        paste(fr, im, el["x"], el["y"], scale=pop, alpha=fade)
    elif kind == "pill":
        font = F(el.get("font", BLACK), el["size"])
        spr = pill_sprite(el["s"], font, el.get("bg", GOLD), el.get("fg", INK), el.get("padx", 40), el.get("pady", 22))
        paste(fr, spr, el["x"], el["y"], scale=pop, alpha=fade, rot=el.get("rot", 0))
    elif kind == "card":
        spr = card_sprite(el["path"], el["h"], el.get("border", GOLD))
        sc = pop
        bob = math.sin((t + el.get("ph", 0)) * 2.2) * 6
        dx = 0
        if el.get("shake") and lt >= el["shake"] and lt < el["shake"] + 0.45:
            dx = math.sin((lt - el["shake"]) * 60) * 14 * (1 - (lt - el["shake"]) / 0.45)
        paste(fr, spr, el["x"] + dx, el["y"] + bob, scale=sc * el.get("zoom", 1.0) * (1 + 0.02 * min(1, u / 4)), alpha=fade)
    elif kind == "ring":
        dur = el.get("dur", 1.0)
        p = el["frac"] * ease(u / dur)
        R_ = el["r"]
        S = 2
        sz = (R_ * 2 + 60) * S
        im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        box = (30 * S, 30 * S, sz - 30 * S, sz - 30 * S)
        dd.ellipse(box, outline=(60, 60, 70, 255), width=el.get("w", 34) * S)
        if p > 0.002:
            dd.arc(box, -90, -90 + 360 * p, fill=el.get("c", LIME) + (255,), width=el.get("w", 34) * S)
        im = im.resize((sz // S, sz // S), Image.LANCZOS)
        paste(fr, im, el["x"], el["y"], scale=min(1.0, 0.8 + 0.2 * ease(u / 0.25)), alpha=fade)
    elif kind == "bar":
        dur = el.get("dur", 0.9)
        p = el["frac"] * ease(u / dur)
        x0, y0, w, h = el["x0"], el["y0"], el["w"], el["h"]
        d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=h // 2, fill=(45, 45, 55))
        if p > 0.01:
            d.rounded_rectangle((x0, y0, x0 + max(h, int(w * p)), y0 + h), radius=h // 2, fill=el.get("c", GOLD))
    elif kind == "stamp":
        font = F(ANTON, el["size"])
        key = ("st", el["s"], el["size"], el.get("c", RED))
        if key not in _S:
            l, tt, r, b = font.getbbox(el["s"])
            w, h = r - l + 70, b - tt + 50
            im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            dd = ImageDraw.Draw(im)
            dd.rounded_rectangle((4, 4, w - 5, h - 5), radius=18, outline=el.get("c", RED) + (255,), width=9, fill=(0, 0, 0, 150))
            dd.text((35 - l, 25 - tt), el["s"], font=font, fill=el.get("c", RED))
            _S[key] = im
        sc = 1.0 + 1.6 * (1 - ease(u / 0.22))
        paste(fr, _S[key], el["x"], el["y"], scale=sc, alpha=ease(u / 0.12), rot=el.get("rot", -8))
    elif kind == "line":
        p = ease(u / el.get("dur", 0.4))
        x0, y0, x1, y1 = el["xy"]
        d.line((x0, y0, x0 + (x1 - x0) * p, y0 + (y1 - y0) * p), fill=el.get("c", WHITE), width=el.get("w", 6))

# ---------- captions ----------
def chunks(words, n=3):
    out = []; cur = []
    for i, (w, a, b) in words:
        cur.append((i, w, a, b))
        if len(cur) >= n or w[-1] in ".?!,":
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out

def captions(fr, d, t, CH, accent):
    for c in CH:
        if c[0][2] - 0.05 <= t <= c[-1][3] + 0.25:
            font = F(BLACK, 66)
            parts = [w.replace("i","İ").replace("ı","I").upper() for _, w, _, _ in c]
            widths = [font.getbbox(p, stroke_width=7)[2] for p in parts]
            gap = 22
            tot = sum(widths) + gap * (len(parts) - 1)
            x = W / 2 - tot / 2
            y = 1510
            for (i, w, a, b), p, wd in zip(c, parts, widths):
                on = a - 0.03 <= t
                cur = a - 0.03 <= t <= b + 0.08
                col = accent if cur else (WHITE if on else (200, 200, 205))
                d.text((x, y), p, font=font, fill=col, stroke_width=7, stroke_fill=(0, 0, 0), anchor="lm")
                x += wd + gap
            return

# ---------- main ----------
def make(cfg, stills=None):
    T = {int(k): v for k, v in json.load(open(cfg["words"])).items()}
    wt = lambda i: T[i][1]
    words = sorted((i, (v[0], v[1], v[2])) for i, v in T.items())
    for i, (w, a, b) in words:
        pass
    CH = chunks([(i, (cfg.get("fix", {}).get(i, w), a, b)) for i, (w, a, b) in words])
    scenes = cfg["scenes"]
    starts = [wt(s["at"]) if s["at"] else 0.0 for s in scenes]
    for s in scenes:
        for el in s["els"]:
            if "w" in el and el["k"] != "ring" and el["k"] != "line":
                pass
    dur = cfg["dur"]
    def frame(t):
        k = max(i for i in range(len(scenes)) if starts[i] <= t + 1e-6)
        s = scenes[k]
        lt = t - starts[k] + (0.4 if k == 0 else 0.0)
        fr = background(s["col"], t)
        d = ImageDraw.Draw(fr)
        for el in s["els"]:
            el2 = dict(el)
            if "at" in el:
                el2["t"] = wt(el["at"]) - starts[k] + (0.4 if k == 0 else 0.0)
            draw_el(fr, d, el2, lt, t)
        # top bar + tag
        d.rectangle((0, 0, int(W * t / dur), 10), fill=cfg["accent"])
        paste(fr, pill_sprite(cfg["tag"], F(BLACK, 34), cfg["accent"], INK, 30, 16), 60 + pill_sprite(cfg["tag"], F(BLACK, 34), cfg["accent"], INK, 30, 16).width / 2, 120)
        if not cfg.get("nocap"):
            captions(fr, d, t, CH, s.get("cap", cfg["accent"]))
        # flash on cut
        if k > 0 and t - starts[k] < 0.10:
            a = 0.35 * (1 - (t - starts[k]) / 0.10)
            fl = Image.new("RGBA", (W, H), (255, 255, 255, int(255 * a)))
            fr.alpha_composite(fl)
        return fr.convert("RGB")
    if stills:
        for ts in stills:
            frame(ts).save(f"s3_{cfg['id']}_{ts:05.2f}.jpg", quality=85)
        return
    tmp = cfg["out"] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", cfg["audio"], "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", tmp], stdin=subprocess.PIPE)
    n = int(dur * FPS)
    for i in range(n):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode == 0:
        os.replace(tmp, cfg["out"])
