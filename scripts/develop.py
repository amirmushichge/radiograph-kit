"""Develop the rendered passes like a photograph of a backlit object.

    python scripts/develop.py --work <dir> --frames 0-119      -> <dir>/out/f_####.png
    python scripts/develop.py --work <dir> --stills 0,120,300  -> <dir>/stills/still_####.jpg
    python scripts/develop.py --views <dir>                    -> <dir>/views.jpg (modelling check sheet)

Order of work, all in linear light until the film curve:
  depth slabs -> transmittance -> lens blur per slab -> light model (neg / hot) -> red emitter
  -> shutter blur -> bloom, halation, veil -> uneven exposure -> film curve
  -> lens distortion, lateral colour, soft corners -> gate weave -> dust -> grain -> flash-cut faults
"""
import os, sys, json, argparse, math, glob
import numpy as np
import cv2

ap = argparse.ArgumentParser()
ap.add_argument('--work', default='')
ap.add_argument('--stills', default='')
ap.add_argument('--frames', default='')
ap.add_argument('--scale', type=float, default=1.0)
ap.add_argument('--views', default='')
args = ap.parse_args()

if args.views:
    ims = []
    for p in sorted(glob.glob(os.path.join(args.views, 'view_*.png'))):
        D = cv2.imread(p, cv2.IMREAD_UNCHANGED)[..., 2].astype(np.float32) / 65535.0 * 16.0
        neg = (1 - np.exp(-0.78 * D)) ** (1 / 1.4)
        im = (np.clip(neg, 0, 1) * 255).astype(np.uint8)
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
        cv2.putText(im, os.path.basename(p)[7:-4], (24, 52), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (60, 60, 255), 2, cv2.LINE_AA)
        sat = float((D > 15.5).mean())
        if sat > 0.002:
            cv2.putText(im, 'clipped %.1f%%' % (sat * 100), (24, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (60, 60, 255), 2, cv2.LINE_AA)
        ims.append(im)
    sheet = np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:4])])
    cv2.imwrite(os.path.join(args.views, 'views.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print('VIEWS_SHEET', os.path.join(args.views, 'views.jpg'))
    sys.exit(0)

WORK = os.path.abspath(args.work)
DSCALE = 16.0
W, H = int(round(1080 * args.scale)), int(round(1920 * args.scale))
T = json.load(open(os.path.join(WORK, 'track.json')))
FR, TOTAL = T['frames'], T['total']
CUTS = set(T['cuts'])
RED = np.array([1.0, 0.13, 0.05], np.float32)
COOL = np.array([0.80, 0.90, 1.0], np.float32)
WARM = np.array([1.0, 0.965, 0.91], np.float32)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
RN = np.sqrt(((XX - W / 2) ** 2 + (YY - H / 2) ** 2)) / math.hypot(W / 2, H / 2)      # 0 centre .. 1 corner


def noise1(f, seed):
    """Smooth value in -1..1 that closes over the loop."""
    ph = 2 * math.pi * f / TOTAL
    return (math.sin(ph * (3 + seed) + seed * 1.7) + 0.6 * math.sin(ph * (11 + 2 * seed) + seed) + 0.4 * math.sin(ph * (29 + seed) + 2.0 * seed)) / 2.0


def load(kind, f):
    p = os.path.join(WORK, kind, '%s_%04d.png' % (kind, f))
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(p)
    if im.shape[1] != W:
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    return im[..., ::-1].astype(np.float32) / 65535.0 * DSCALE          # R, G, B = near, mid, far slab


def gauss(x, s):
    if s < 0.3:
        return x
    if s > 9:                                    # wide blurs at reduced size: same look, a fraction of the time
        k = 4 if s > 30 else 2
        small = cv2.resize(x, (x.shape[1] // k, x.shape[0] // k), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), s / k)
        return cv2.resize(small, (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(x, (0, 0), s)


_disc = {}


def lens_blur(x, r):
    """Disc of confusion, not a Gaussian: out-of-focus edges keep a shape."""
    r = min(r, 34.0)
    if r < 0.7:
        return x
    if r < 2.0:
        return cv2.GaussianBlur(x, (0, 0), r * 0.6)
    k = 2 if r > 9 else 1
    rr = r / k
    key = round(rr * 2) / 2
    if key not in _disc:
        n = int(math.ceil(key)) * 2 + 1
        yy, xx = np.mgrid[0:n, 0:n] - n // 2
        d = np.clip(key + 0.5 - np.sqrt(xx * xx + yy * yy), 0, 1).astype(np.float32)
        d *= 1 + 0.25 * (np.sqrt(xx * xx + yy * yy) / max(key, 1)) ** 4          # slightly brighter rim, like a real lens
        _disc[key] = d / d.sum()
    src = cv2.resize(x, (x.shape[1] // k, x.shape[0] // k), interpolation=cv2.INTER_AREA) if k > 1 else x
    out = cv2.filter2D(src, -1, _disc[key], borderType=cv2.BORDER_REFLECT)
    return cv2.resize(out, (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR) if k > 1 else out


def shutter(img, length, ang):
    length = min(length, 70.0)
    if length < 2.0:
        return img
    n = int(length) | 1
    k = np.zeros((n, n), np.float32)
    c = n // 2
    dx, dy = math.cos(ang) * c, math.sin(ang) * c
    cv2.line(k, (int(round(c - dx)), int(round(c - dy))), (int(round(c + dx)), int(round(c + dy))), 1.0, 1)
    return cv2.filter2D(img, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)


# lens: barrel distortion plus lateral colour, sampled per channel
_maps = None


def lens_maps():
    global _maps
    if _maps is None:
        u, v = (XX - W / 2) / (H / 2), (YY - H / 2) / (H / 2)
        r2 = u * u + v * v
        _maps = []
        for ca in (-0.0030, 0.0, 0.0042):
            s = 0.972 * (1 + (0.030 + ca) * r2 + 0.012 * r2 * r2)
            _maps.append((W / 2 + u * s * (H / 2), H / 2 + v * s * (H / 2)))
    return _maps


def through_lens(img, f):
    ox, oy = 1.3 * noise1(f, 1), 1.1 * noise1(f, 2)                   # gate weave
    if f in CUTS:
        oy += 2.5
    out = np.empty_like(img)
    for c, (mx, my) in enumerate(lens_maps()):
        out[..., c] = cv2.remap(img[..., c], mx + ox, my + oy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    soft = cv2.GaussianBlur(out, (0, 0), 2.6)
    m = (np.clip(RN, 0, 1) ** 3.2 * 0.85)[..., None]                   # field curvature: corners go soft
    return out * (1 - m) + soft * m


def exposure_field(f, look):
    """No source lights a plate evenly: a hot spot that wanders, a gradient, a little flicker."""
    cx = W * (0.5 + 0.16 * noise1(f, 3))
    cy = H * (0.46 + 0.14 * noise1(f, 4))
    spot = np.exp(-(((XX - cx) / (W * 0.62)) ** 2 + ((YY - cy) / (H * 0.52)) ** 2))
    tilt = (YY / H - 0.5) * (0.16 if look == 'hot' else 0.10) + (XX / W - 0.5) * 0.08 * noise1(f, 5)
    flick = 1 + 0.03 * noise1(f * 7.3, 6) + 0.02 * math.sin(f * 2.1)
    return ((0.72 + 0.46 * spot + tilt) * flick)[..., None].astype(np.float32)


def dust(img, f):
    rng = np.random.default_rng(1000 + f)
    if rng.random() < 0.3:
        layer = np.zeros((H, W), np.float32)
        for _ in range(rng.integers(1, 4)):
            c = (int(rng.integers(0, W)), int(rng.integers(0, H)))
            cv2.ellipse(layer, c, (int(rng.integers(1, 4)), int(rng.integers(1, 3))), float(rng.uniform(0, 180)), 0, 360, 1.0, -1, cv2.LINE_AA)
        if rng.random() < 0.3:                                         # a hair
            p = np.cumsum(rng.normal(0, 14, (9, 2)), axis=0) + rng.uniform([0, 0], [W, H])
            cv2.polylines(layer, [p.astype(np.int32)], False, 1.0, 1, cv2.LINE_AA)
        layer = cv2.GaussianBlur(layer, (0, 0), 0.8)[..., None]
        img = img * (1 - 0.55 * layer)
    if (f // 5) % 13 == 3:                                             # a scratch that lives for a few frames
        x = int((f // 5 * 331) % W)
        img[:, x:x + 1] = img[:, x:x + 1] * 0.8 + 0.2
    return img


def grain(img, f):
    rng = np.random.default_rng(5000 + f)
    g = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.75)
    cg = cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2, 3)).astype(np.float32), (0, 0), 0.9)
    cg = cv2.resize(cg, (W, H), interpolation=cv2.INTER_LINEAR)
    lum = img.mean(axis=2, keepdims=True)
    amp = 0.016 + 0.11 * lum * (1 - lum)                               # film grain peaks in the mid-tones
    return img + g[..., None] * amp + cg * amp * 0.25


def fault(img, kind, f, linear):
    """Flash-cut faults. Half happen in the light (before the film curve), half in the transport."""
    rng = np.random.default_rng(77 + f)
    if linear:
        if kind == 'burn':
            return img * 2.4 + 0.25
        if kind == 'leak':
            side = (XX / W) if rng.random() < 0.5 else (1 - XX / W)
            return img + (np.clip(side * 1.4 - 0.35, 0, 1) ** 2)[..., None] * np.array([2.2, 0.55, 0.12], np.float32)
        if kind == 'blink':
            return img * 1.25
        return img
    if kind == 'rgb':
        d = int(rng.integers(8, 16))
        img = np.dstack([np.roll(img[..., 0], d, axis=1), img[..., 1], np.roll(img[..., 2], -d, axis=1)])
    elif kind == 'slip':
        off = int(rng.integers(260, 700))
        img = np.roll(img, off, axis=0)
        img[off - 14:off + 14] *= 0.08                                  # the frame line
    elif kind == 'tear':
        y0 = int(rng.integers(300, 1400)); hh = int(rng.integers(60, 240))
        img[y0:y0 + hh] = np.roll(img[y0:y0 + hh], int(rng.integers(30, 90)), axis=1)
        img[y0:y0 + 3] = 1.0
    return img


def frame(f):
    row = FR[f]
    look = row['look']
    flash = row['shot'].startswith('flash')
    D = load('xray', f)
    coc = [c * args.scale for c in row['coc']]
    g = 0.78 if look == 'neg' else 1.05
    # lens blur per slab in transmittance, then the slabs multiply: light spreads over dark
    Tm = np.ones((H, W), np.float32)
    for i in range(3):
        Tm *= np.clip(lens_blur(np.exp(-g * D[..., i]), coc[i]), 0, 1)
    k = row['engaged']
    a = None
    if k > 0.01:
        A = load('accent', f)
        keep = np.ones((H, W), np.float32)
        for i in range(3):
            keep *= 1 - lens_blur(1 - np.exp(-2.6 * A[..., i]), coc[i])
        a = np.clip((1 - keep) * k, 0, 1)[..., None]
    field = exposure_field(f, look)
    if look == 'neg':
        img = np.clip(1 - Tm[..., None], 0, 1) ** 1.75 * 1.75 * COOL * field + 0.003
        if a is not None:
            img = img * (1 - 0.8 * a) + RED * a * 2.6
    else:
        img = Tm[..., None] * 2.5 * WARM * field
        if a is not None:
            img = img * (1 - a) + RED * a * 1.7
    img = shutter(img, row['mb'][0] * 0.4 * args.scale, row['mb'][1])
    if row['glitch']:
        img = fault(img, row['glitch'], f, True)
    if f in CUTS and not flash:
        img = img * 1.5 + 0.05                                          # the exposure catches up after a cut
    elif (f - 1) in CUTS and not flash:
        img = img * 1.18
    # light that does not stay where it lands
    b1, b2, b3 = gauss(img, 4.5), gauss(img, 22), gauss(img, 85)
    amt = (0.16, 0.14, 0.10) if look == 'hot' else (0.14, 0.12, 0.09)
    img = img + amt[0] * b1 + amt[1] * b2 + amt[2] * b3
    img[..., 0] += 0.05 * b2.mean(axis=2)                               # halation leans red
    img += 0.012 * float(img.mean())                                    # veil
    # film curve
    if look == 'neg':
        out = (1 - np.exp(-1.15 * img)) ** 1.08
        out = 0.012 + 0.988 * out
    else:
        out = (1 - np.exp(-1.05 * img)) ** 1.9
    out = through_lens(out.astype(np.float32), f)
    out = out * (1 - 0.34 * np.clip(RN, 0, 1) ** 2.4)[..., None]
    out = dust(out, f)
    out = grain(out, f)
    if row['glitch']:
        out = fault(out, row['glitch'], f, False)
    return np.clip(out, 0, 1)


def to_bgr8(img):
    return (img[..., ::-1] * 255.0 + 0.5).astype(np.uint8)


def frames_arg(s):
    out = []
    for part in s.split(','):
        if '-' in part:
            a, b = part.split('-')
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


if args.stills:
    od = os.path.join(WORK, 'stills')
    os.makedirs(od, exist_ok=True)
    for f in frames_arg(args.stills):
        cv2.imwrite(os.path.join(od, 'still_%04d.jpg' % f), to_bgr8(frame(f)), [cv2.IMWRITE_JPEG_QUALITY, 93])
        print('still', f, flush=True)
else:
    od = os.path.join(WORK, 'out')
    os.makedirs(od, exist_ok=True)
    for f in frames_arg(args.frames):
        cv2.imwrite(os.path.join(od, 'f_%04d.png' % f), to_bgr8(frame(f)), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    print('POST_DONE', args.frames)
