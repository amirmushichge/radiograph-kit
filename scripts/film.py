"""The film: motion, camera, focus and render passes. Everything is a function of the frame.
The cut is fixed (16 s, 30 fps, 480 frames, loops); only the object and its anchors change.

    blender -b scene.blend -P scripts/film.py -- --views  --out <dir>          four flat views for modelling checks
    blender -b scene.blend -P scripts/film.py -- --calib  --out <dir>          exposure for this object
    blender -b scene.blend -P scripts/film.py -- --track  --out <dir>/track.json
    blender -b scene.blend -P scripts/film.py -- --pass xray|accent --frames 0-479 --out <dir> [--scale 50] [--samples 8]

The picture is exact optical depth per pixel: every surface emits density x (P . ray), negative on the way
into a solid and positive on the way out, so a camera ray sums density x thickness with no sampling noise.
It is split into three depth slabs (R, G, B) by each solid's distance from the camera, so that focus can be
pulled in post in the transmittance domain.
"""
import bpy, sys, os, json, argparse
from math import pi, tau, radians, sin, cos, sqrt, exp, atan2, asin
from mathutils import Vector, Quaternion

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--pass', dest='rpass', default='xray')
ap.add_argument('--frames', default='0')
ap.add_argument('--out', default='build/test')
ap.add_argument('--scale', type=int, default=100)
ap.add_argument('--samples', type=int, default=8)
ap.add_argument('--track', action='store_true')
ap.add_argument('--calib', action='store_true')
ap.add_argument('--views', action='store_true')
ap.add_argument('--exposure', type=float, default=None)
args = ap.parse_args(argv)

scene = bpy.context.scene
info = json.loads(scene['radiograph'])
O = bpy.data.objects
FPS, TOTAL = 30, 480
W, H, SENSOR, DSCALE = 1080, 1920, 24.0, 16.0
PLAY_HIT, STOP_HIT = 10, 414
SHELL_MIN_COS = 0.12           # caps a sheet seen edge-on at about 8x its face-on depth
EXP = 1.0
if args.exposure is not None:
    EXP = args.exposure
elif os.path.exists(os.path.join(os.path.dirname(bpy.data.filepath), 'calib.json')):
    EXP = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'calib.json')))['exposure']
EXP *= info.get('exposure_trim', 1.0)
REF_P97 = 2.87         # optical depth the 97th percentile of the object should sit at (ep. 001 tape player)


# ------------------------------------------------------------------ small maths
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def ring(t, w, z):
    """Unit step through an under-damped spring: overshoots, rings, settles. t in frames."""
    if t <= 0:
        return 0.0
    wd = w * sqrt(1 - z * z)
    return 1 - exp(-z * w * t) * (cos(wd * t) + z / sqrt(1 - z * z) * sin(wd * t))


# ------------------------------------------------------------------ drives
def trigger(f):
    """The thing that starts it: pressed 6-10, latched with a small bounce, let go at the stop."""
    if f < 6:
        return 0.0
    if f < PLAY_HIT:
        return smooth(6, PLAY_HIT, f)
    latched = 1 + 0.12 * exp(-(f - PLAY_HIT) / 2.4) * cos(1.9 * (f - PLAY_HIT))
    if f < STOP_HIT - 6:
        return latched
    if f < STOP_HIT:
        return latched + 0.15 * smooth(STOP_HIT - 6, STOP_HIT, f)        # pressed once more to stop
    return (latched + 0.15) * (1 - ring(f - STOP_HIT, 1.2, 0.35))


def engaged(f):
    return ring(f - PLAY_HIT + 1, 0.9, 0.5) * (1 - ring(f - STOP_HIT, 0.8, 0.5))


def speed(f):
    return ring(f - PLAY_HIT - 2, 0.2, 0.45) * (1 - smooth(STOP_HIT + 1, STOP_HIT + 30, f)) ** 1.6


DRIVE = dict(engaged=engaged, trigger=trigger, released=lambda f: 1 - clamp(engaged(f), 0, 1.2))
MASTER = [0.0]                  # turns of a shaft that runs at 1 turn per second at full speed
for f in range(1, TOTAL + 1):
    MASTER.append(MASTER[-1] + sum(speed(f - 1 + (s + 0.5) / 8) for s in range(8)) / 8 / FPS)

G = {k: O['G_' + k] for k in info['groups']}
for g in G.values():
    g.rotation_mode = 'QUATERNION'
BASE = {k: g.location.copy() for k, g in G.items()}
MOVERS = info['movers']
MESHES = [o for o in bpy.data.collections['object'].objects if o.type == 'MESH']
BLINKS = [(m, [o for o in MESHES if o.name.startswith(m['prefix'])]) for m in MOVERS if m['kind'] == 'blink']


def perp(a):
    a = Vector(a)
    p = a.cross(Vector((0, 0, 1)))
    if p.length < 1e-3:
        p = a.cross(Vector((1, 0, 0)))
    return p.normalized()


def apply_mechanism(f):
    loc = {k: BASE[k].copy() for k in G}
    rot = {k: Quaternion() for k in G}
    m = MASTER[f]
    for mv in MOVERS:
        k = mv['kind']
        if k == 'spin':
            ax = Vector(mv['axis'])
            q = Quaternion(ax, -tau * mv['rev'] * m)
            if mv['wobble']:
                q = q @ Quaternion(perp(ax), mv['wobble'])
            rot[mv['g']] = rot[mv['g']] @ q
        elif k == 'slide':
            loc[mv['g']] += Vector(mv['vec']) * DRIVE[mv['drive']](f)
        elif k == 'turn':
            rot[mv['g']] = rot[mv['g']] @ Quaternion(Vector(mv['axis']), radians(mv['deg']) * DRIVE[mv['drive']](f))
        elif k == 'crank':
            th = tau * mv['rev'] * m + mv['phase']
            r, l = mv['r'], mv['l']
            x = r * cos(th) + sqrt(max(0.0, l * l - (r * sin(th)) ** 2)) - (r + l)
            loc[mv['g']] += Vector(mv['line']) * x
            rot[mv['rod']] = rot[mv['rod']] @ Quaternion(Vector(mv['axle']), asin(clamp(r * sin(th) / l, -1, 1)))
    for k, g in G.items():
        g.location = loc[k]
        g.rotation_quaternion = rot[k]


def blink_level(f):
    """Per object brightness for blinking accents (spark plugs, LEDs), written to the object colour's alpha."""
    out = {}
    for mv, obs in BLINKS:
        ph = (mv['rev'] * MASTER[f] + mv['phase'] / tau) % 1.0
        v = 1.0 if ph < mv['duty'] else 0.06
        for o in obs:
            out[o.name] = v
    return out


# ------------------------------------------------------------------ camera
EXT = info['plate_extent']                       # object size in plate units (x, y, z), centred on the origin
FRONT_H = max(1.15 * EXT[2], 0.95 * EXT[0] * 16 / 9, 8.0)
PUSH = 0.03 * FRONT_H / 17.5
A = {k: Vector(v) for k, v in info['anchors'].items()}
CLOSE = [Vector(v) for v in info['close']]
TRAV = [Vector(v) for v in info['travel']]
INS = [Vector(v) for v in info['inside']]
T_ACC = [0.0]
for i in range(1, len(TRAV)):
    T_ACC.append(T_ACC[-1] + (TRAV[i] - TRAV[i - 1]).length)
T_LEN = max(T_ACC[-1], 1e-6)
U0 = 0.12
U1 = min(0.9, U0 + 7.5 / T_LEN)


def travel_at(u):
    s = clamp(u) * T_LEN
    for i in range(1, len(TRAV)):
        if T_ACC[i] >= s:
            t = (s - T_ACC[i - 1]) / max(1e-6, T_ACC[i] - T_ACC[i - 1])
            return TRAV[i - 1].lerp(TRAV[i], t)
    return TRAV[-1]


FLASH_SPEC = [  # frame, az, el, dist, h, roll, look, fault
    (72, -35, 40, 9, 2.3, 20, 'neg', 'rgb'), (75, 60, -30, 8, 2.7, -30, 'hot', 'burn'),
    (78, -60, 25, 10, 3.0, 75, 'neg', 'slip'), (81, 80, 50, 8, 2.5, -15, 'hot', 'leak'),
    (168, 25, -35, 8, 2.7, 40, 'hot', 'rgb'), (171, -50, 20, 9, 2.9, -60, 'neg', 'tear'),
    (174, 70, 15, 7, 2.1, 10, 'neg', 'burn'), (261, 10, 60, 9, 3.3, -25, 'neg', 'slip'),
    (264, -30, -40, 8, 2.5, 90, 'hot', 'rgb'), (267, 55, -20, 7, 2.3, -40, 'neg', 'leak')]
FLASH = {}
for i, (f0, az, el, dist, h, roll, look, glitch) in enumerate(FLASH_SPEC):
    FLASH[f0] = dict(t=CLOSE[i % len(CLOSE)], az=az, el=el, dist=dist, h=h, roll=roll, look=look, glitch=glitch)
HOT_BLINKS = {285, 286, 315, 316, 340, 341}
# Rough cuts of close-ups around the trigger: the key turning, then the parts it wakes (or puts to sleep).
# Hard cuts, no shake; each close-up keeps drifting until its cut. The opening one is the hook: a strobe of
# 7 shots, 2-7 frames each, two of them in the hot (inverted) look as flicker. The closing one is calmer.
# (f0, f1, target, az, el, dist, roll, daz, dh, look); the frame height comes from the model (frame_cm) or an eighth of the object
ROUGH_SPEC = [(0, 5, 1, -25, -20, 8, 20, 2.0, 0.02, 'neg'), (5, 11, 'trigger', -90, 18, 8, 8, 1.2, 0.015, 'neg'),
              (11, 15, 2, 40, 35, 8, 25, 2.2, 0.02, 'hot'), (15, 18, 6, -35, 10, 8, -20, 2.4, 0.02, 'neg'),
              (18, 21, 4, 60, 15, 8, 15, -2.4, 0.02, 'neg'), (21, 23, 'trigger', -100, 25, 8, -10, -2.0, 0.02, 'hot'),
              (23, 30, 0, 75, 30, 8, -18, -1.6, 0.015, 'neg'),
              (405, 417, 'trigger', 90, -18, 8, -8, -0.8, 0.012, 'neg'), (417, 427, 1, -25, -20, 8, 20, 1.3, 0.014, 'neg'),
              (427, 437, 0, 60, 25, 8, -28, -1.5, 0.014, 'neg'), (437, 447, 6, -35, 10, 8, 15, 1.2, 0.014, 'neg')]
FRAMES = info.get('frames', {})
ROUGH = []
for f0, f1, tg, az, el, dist, roll, daz, dh, look in ROUGH_SPEC:
    if isinstance(tg, str):
        t_, key = A[tg], 'a:' + tg
    else:
        t_, key = CLOSE[tg % len(CLOSE)], 'c:%d' % (tg % len(CLOSE))
    h = FRAMES.get(key) or FRONT_H / 8
    dist = max(dist, 6.0 * h)                        # a long lens, well outside the object, for any frame size
    ROUGH.append((f0, f1, dict(t=t_, az=az, el=el, dist=dist, h=h, roll=roll, daz=daz, dh=dh, look=look)))
PRESS0 = 30                      # the front view starts after the opening rough cut
ORBIT0, ORBIT_SWEEP, LAND = 270, 400.0, 405
FRONT_T = Vector((0, 0, 0))


def go(t):
    """0..1 that starts gently and is still moving at 1 (half smoothstep, half linear): a shot never stops before its cut."""
    t = clamp(t)
    return 0.5 * t + 0.5 * t * t * (3 - 2 * t)


def shot_of(f):
    for f0, f1, _ in ROUGH:
        if f0 <= f < f1:
            return 'rough%d' % f0
    for f0 in FLASH:
        if f0 <= f < f0 + 3:
            return 'flash%d' % f0
    if f < 72:
        return 'press'
    if f < 168:
        return 'travel'
    if f < 261:
        return 'inside'
    return 'orbit'


def cam(f):
    f = f % TOTAL
    sh = shot_of(int(f))
    look, glitch = 'neg', ''
    if sh.startswith('rough'):
        f0 = int(sh[5:])
        c = next(r[2] for r in ROUGH if r[0] == f0)
        k = f - f0
        tgt, az, el, dist, roll = c['t'], c['az'] + c['daz'] * k, c['el'] + 0.4 * k, c['dist'], c['roll'] + 0.6 * k
        h = c['h'] * (1 - c['dh'] * k)                # a slow push in, still moving on the cut
        focus, aperture = tgt, 0.04                  # tight frames magnify the blur: keep the part itself sharp
        look = c['look']
    elif sh.startswith('flash'):
        f0 = int(sh[5:])
        c = FLASH[f0]
        k = f - f0 - 1.0
        tgt, az, el, dist, h, roll = c['t'], c['az'] + 2.6 * k, c['el'] + 1.0 * k, c['dist'], c['h'] * (1 - 0.05 * k), c['roll'] + 3.0 * k
        focus, aperture, look, glitch = tgt, 0.4, c['look'], c['glitch']
    elif sh == 'press':
        tgt, az, el, dist, roll = FRONT_T, 0.0, 0.0, 34.0, 0.0
        h = FRONT_H - PUSH * f
        focus = A['trigger'].lerp(A['heart'], smooth(PRESS0, PRESS0 + 24, f))
        aperture = 0.5
    elif sh == 'travel':
        t = (f - 84) / 84
        tgt = travel_at(lerp(U0, U1, go(t)))
        az, el, dist, h = lerp(36, 10, t), lerp(-25, -14, t), 16.0, lerp(6.2, 6.8, t)
        roll = 7 * sin(t * pi * 1.5)
        focus, aperture = tgt, 0.8
    elif sh == 'inside':
        t = (f - 177) / 84
        e = go(t)                                    # eases in, still moving at the cut: no hold before the next shot
        tgt = INS[0].lerp(INS[1], e)
        az, el, dist, h, roll = lerp(78, 50, e), lerp(3, 11, e), lerp(21, 13.5, e), lerp(9.2, 6.6, e), lerp(4, -3, e)
        focus = INS[0].lerp(INS[1], smooth(40, 66, f - 177))
        aperture, look = 0.6, 'hot'
    else:
        dist = 34.0
        if f < LAND:
            t = (f - ORBIT0) / (LAND - ORBIT0)
            e = 1 - (1 - t) ** 3
            az = -ORBIT_SWEEP * (1 - e)
            el = 14 * sin(t * tau * 1.25) * (1 - t) ** 1.5
            land = smooth(0.55, 1.0, t)
            roll = 5 * sin(t * tau) * (1 - land)
            h = lerp(FRONT_H * 1.06, FRONT_H + PUSH * (TOTAL - LAND), land)
            tgt = Vector((0, 0, 0)).lerp(FRONT_T, land)
            aperture = lerp(1.3, 0.5, land)
        else:
            az, el, roll = 0.0, 0.0, 0.0
            h = FRONT_H + PUSH * (TOTAL - f)
            tgt, aperture = FRONT_T, 0.5
        focus = tgt
        if int(f) in HOT_BLINKS:
            look, glitch = 'hot', 'blink'
    ph = tau * f / TOTAL
    az += 0.22 * sin(7 * ph + 1.0) + 0.12 * sin(19 * ph)
    el += 0.18 * sin(5 * ph + 2.0) + 0.10 * sin(23 * ph + 0.5)
    roll += 0.16 * sin(3 * ph + 0.3) + 0.08 * sin(17 * ph)
    a, b = radians(az), radians(el)
    pos = tgt + dist * Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
    view = (tgt - pos).normalized()
    return dict(pos=pos, tgt=tgt, view=view, roll=radians(roll), lens=SENSOR * dist / h, dist=dist, h=h,
                zf=(focus - pos).dot(view), aperture=aperture, look=look, glitch=glitch, shot=sh)


def cam_quat(p):
    return p['view'].to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), p['roll'])


def project(p, pt):
    q = cam_quat(p).inverted() @ (pt - p['pos'])
    k = p['lens'] / SENSOR * H / max(1e-6, -q.z)
    return Vector((W / 2 + q.x * k, H / 2 - q.y * k))


CAM = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
scene.collection.objects.link(CAM)
CAM.data.sensor_fit, CAM.data.sensor_height = 'VERTICAL', SENSOR
CAM.data.clip_start, CAM.data.clip_end = 0.3, 400
CAM.rotation_mode = 'QUATERNION'
scene.camera = CAM
CENTER = {o.name: sum((Vector(c) for c in o.bound_box), Vector()) / 8 for o in MESHES}
CORNERS = [Vector((sx * EXT[0] / 2, sy * EXT[1] / 2, sz * EXT[2] / 2)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]


def apply(f, slabs=True):
    apply_mechanism(f)
    p = cam(f)
    CAM.location, CAM.rotation_quaternion, CAM.data.lens = p['pos'], cam_quat(p), p['lens']
    bpy.context.view_layer.update()
    depth = {o.name: (o.matrix_world @ CENTER[o.name] - p['pos']).dot(p['view']) for o in MESHES}
    zs = sorted(depth.values())
    z_lo, z_hi = zs[int(len(zs) * 0.02)], zs[int(len(zs) * 0.98)]
    span = max(0.5, z_hi - z_lo)
    cz = [z_lo + span * k for k in (1 / 6, 1 / 2, 5 / 6)]
    bl = blink_level(f)
    for o in MESHES:
        u = clamp((depth[o.name] - cz[0]) / (cz[2] - cz[0])) * 2
        w = (clamp(1 - u), 1 - abs(u - 1), clamp(u - 1)) if slabs else (1.0, 0.0, 0.0)
        o.color = (w[0], w[1], w[2], bl.get(o.name, 1.0))
    pxcm_f = H * p['lens'] / (SENSOR * p['zf'])
    coc = [0.5 * p['aperture'] * abs(z - p['zf']) / z * pxcm_f for z in cz]
    nxt = f + 1 if shot_of((f + 1) % TOTAL) == p['shot'] or f == TOTAL - 1 else f - 1
    q = cam(nxt)
    pts = CORNERS
    if p['shot'].startswith('rough'):                # a close-up: motion of what is in the frame, not of the whole object
        qr = cam_quat(p)
        rx, uy, vz = qr @ Vector((1, 0, 0)), qr @ Vector((0, 1, 0)), p['view']
        r_ = p['h'] / 2
        pts = [p['tgt'] + rx * (sx * r_ * 9 / 16) + uy * (sy * r_) + vz * (sz * r_) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    dv = [project(q, c) - project(p, c) for c in pts]
    sxx = sum(d.x * d.x for d in dv); syy = sum(d.y * d.y for d in dv); sxy = sum(d.x * d.y for d in dv)
    return dict(f=f, shot=p['shot'], look=p['look'], glitch=p['glitch'], coc=[round(c, 2) for c in coc],
                mb=[round(sqrt((sxx + syy) / len(dv)), 2), round(0.5 * atan2(2 * sxy, sxx - syy), 4)],
                engaged=round(clamp(engaged(f)), 4), speed=round(speed(f), 4), trigger=round(trigger(f), 3),
                master=round(MASTER[f], 4), pxcm=round(pxcm_f, 2))


# ------------------------------------------------------------------ materials and render
def materials(accent, dscale):
    for ob in MESHES:                      # pulse paths get their own material so the pulse stays on them
        if ob.get('pulse') and accent:
            m = ob.data.materials[0]
            if not m.get('pulse'):
                m2 = m.copy()
                m2['pulse'] = 1
                ob.data.materials[0] = m2
    for m in bpy.data.materials:
        if 'density' not in m:
            continue
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        N, L = nt.nodes.new, nt.links.new
        geo = N('ShaderNodeNewGeometry')
        dot = N('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
        sign = N('ShaderNodeMath'); sign.operation = 'MULTIPLY_ADD'
        sign.inputs[1].default_value, sign.inputs[2].default_value = -2.0, 1.0
        mul = N('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        gain = N('ShaderNodeMath'); gain.operation = 'MULTIPLY'
        gain.inputs[1].default_value = m['density'] * EXP / dscale * (info.get('accent_gain', 1.0) if accent else 1.0)
        oi = N('ShaderNodeObjectInfo')
        em = N('ShaderNodeEmission')
        tr = N('ShaderNodeBsdfTransparent')
        add = N('ShaderNodeAddShader')
        out = N('ShaderNodeOutputMaterial')
        if m.get('shell'):                 # an open sheet: thickness over the cosine of the crossing angle
            cdot = N('ShaderNodeVectorMath'); cdot.operation = 'DOT_PRODUCT'
            L(geo.outputs['True Normal'], cdot.inputs[0]); L(geo.outputs['Incoming'], cdot.inputs[1])
            ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'
            mx0 = N('ShaderNodeMath'); mx0.operation = 'MAXIMUM'; mx0.inputs[1].default_value = SHELL_MIN_COS
            dv = N('ShaderNodeMath'); dv.operation = 'DIVIDE'
            dv.inputs[0].default_value = m['shell'] * info['scale']
            L(cdot.outputs['Value'], ab.inputs[0]); L(ab.outputs[0], mx0.inputs[0]); L(mx0.outputs[0], dv.inputs[1])
            L(dv.outputs[0], gain.inputs[0])
        else:
            L(geo.outputs['Backfacing'], sign.inputs[0])
            L(geo.outputs['Position'], dot.inputs[0]); L(geo.outputs['Incoming'], dot.inputs[1])
            L(sign.outputs[0], mul.inputs[0]); L(dot.outputs['Value'], mul.inputs[1])
            L(mul.outputs[0], gain.inputs[0])
        strength = gain.outputs[0]
        if accent:
            al = N('ShaderNodeMath'); al.operation = 'MULTIPLY'
            L(strength, al.inputs[0]); L(oi.outputs['Alpha'], al.inputs[1])
            strength = al.outputs[0]
        if accent and m.get('pulse'):
            uv = N('ShaderNodeUVMap'); uv.uv_map = 'U'
            sep = N('ShaderNodeSeparateXYZ')
            ph = N('ShaderNodeValue'); ph.name = 'phase'
            sub = N('ShaderNodeMath'); sub.operation = 'SUBTRACT'
            k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = tau
            sn = N('ShaderNodeMath'); sn.operation = 'SINE'
            mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0.0
            pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0
            ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'
            ma.inputs[1].default_value, ma.inputs[2].default_value = 1.5, 0.22
            pm = N('ShaderNodeMath'); pm.operation = 'MULTIPLY'
            L(uv.outputs[0], sep.inputs[0]); L(sep.outputs['X'], sub.inputs[0]); L(ph.outputs[0], sub.inputs[1])
            L(sub.outputs[0], k.inputs[0]); L(k.outputs[0], sn.inputs[0]); L(sn.outputs[0], mx.inputs[0])
            L(mx.outputs[0], pw.inputs[0]); L(pw.outputs[0], ma.inputs[0]); L(ma.outputs[0], pm.inputs[0])
            L(strength, pm.inputs[1])
            strength = pm.outputs[0]
        L(strength, em.inputs['Strength']); L(oi.outputs['Color'], em.inputs['Color'])
        L(em.outputs[0], add.inputs[0]); L(tr.outputs[0], add.inputs[1]); L(add.outputs[0], out.inputs['Surface'])


def gpu():
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for dev_type in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
            try:
                prefs.compute_device_type = dev_type
            except Exception:
                continue
            prefs.get_devices()
            hit = False
            for d in prefs.devices:
                d.use = d.type == dev_type
                hit = hit or d.use
            if hit:
                scene.cycles.device = 'GPU'
                return dev_type
    except Exception as e:
        print('gpu setup failed', e)
    return 'CPU'


def setup(accent, dscale=DSCALE, scale=None, samples=None):
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, scale or args.scale
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '16'
    r.film_transparent = False
    scene.display_settings.display_device = 'sRGB'
    scene.view_settings.view_transform = 'Raw'
    scene.view_settings.look = 'None'
    w = bpy.data.worlds.new('W')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
    scene.world = w
    cy = scene.cycles
    cy.samples = samples or args.samples
    cy.use_denoising = False
    cy.use_adaptive_sampling = False
    cy.max_bounces = 0
    cy.diffuse_bounces = cy.glossy_bounces = cy.transmission_bounces = cy.volume_bounces = 0
    cy.transparent_max_bounces = 2048
    cy.sample_clamp_direct = cy.sample_clamp_indirect = 0.0
    cy.pixel_filter_type = 'BLACKMAN_HARRIS'
    cy.filter_width = 1.5
    materials(accent, dscale)
    for ob in MESHES:
        ob.hide_render = accent and not ob.get('accent')
    print('device', gpu())


def frames_arg(s):
    out = []
    for part in s.split(','):
        if '-' in part:
            a, b = part.split('-')
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def read_png(path):
    import numpy as np
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = 'Non-Color'
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return px


OUT = os.path.abspath(args.out)
if args.track:
    rows = [apply(f) for f in range(TOTAL)]
    cuts = [f for f in range(1, TOTAL) if rows[f]['shot'] != rows[f - 1]['shot']]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as fh:
        json.dump(dict(fps=FPS, total=TOTAL, size=[W, H], name=info['name'], sound=info['sound'], solids=info['solids'],
                       rough=sorted({r[0] for r in ROUGH} | {r[1] for r in ROUGH}), strobe=sorted({r[0] for r in ROUGH if 0 < r[0] < PRESS0} | {PRESS0}), play_hit=PLAY_HIT, stop_hit=STOP_HIT, cuts=cuts, flashes=sorted(FLASH),
                       hot_blinks=sorted(HOT_BLINKS), orbit=[ORBIT0, LAND], frames=rows), fh)
    print('TRACK_OK', OUT)
    sys.exit(0)

if args.calib:
    # one frontal frame and one three-quarter frame with headroom, then exposure so the dense end of this object
    # sits where ep. 001's did
    import numpy as np
    EXP = 1.0
    setup(False, dscale=256.0, scale=25, samples=4)
    vals = []
    os.makedirs(OUT, exist_ok=True)
    for f in (440, 300):
        apply(f, slabs=False)
        scene.render.filepath = os.path.join(OUT, 'calib_%d.png' % f)
        bpy.ops.render.render(write_still=True)
        D = read_png(scene.render.filepath)[..., 0] * 256.0
        vals.append(D[D > 0.02])
    v = np.concatenate(vals)
    p97 = float(np.percentile(v, 97)) if v.size else 1.0
    e = REF_P97 / max(p97, 1e-4)
    json.dump(dict(exposure=e, p97_raw=p97, p50_raw=float(np.percentile(v, 50)) if v.size else 0.0),
              open(os.path.join(os.path.dirname(bpy.data.filepath), 'calib.json'), 'w'), indent=1)
    print('CALIB_OK exposure=%.4f p97=%.3f' % (e, p97))
    sys.exit(0)

if args.views:
    # four flat views (front, right side, top, three-quarter) for checking the model while building it
    setup(False, scale=args.scale if args.scale != 100 else 40, samples=4)
    apply_mechanism(0)
    os.makedirs(OUT, exist_ok=True)
    VIEWS = [('front', 0, 0), ('side', 90, 0), ('top', 0, 89.0), ('three_quarter', -38, 22)]
    R = max(EXT) * 0.62
    for i, (nm, az, el) in enumerate(VIEWS):
        a, b = radians(az), radians(el)
        dist = 120.0
        pos = dist * Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
        view = (-pos).normalized()
        CAM.location = pos
        CAM.rotation_quaternion = view.to_track_quat('-Z', 'Y')
        CAM.data.lens = SENSOR * dist / (2 * R * 1.0)
        CAM.data.clip_start, CAM.data.clip_end = 1, 400
        bpy.context.view_layer.update()
        for o in MESHES:
            o.color = (1.0, 0.0, 0.0, 1.0)
        scene.render.resolution_x = scene.render.resolution_y = 1080
        scene.render.filepath = os.path.join(OUT, 'view_%d_%s.png' % (i, nm))
        bpy.ops.render.render(write_still=True)
    print('VIEWS_OK', OUT)
    sys.exit(0)

accent = args.rpass == 'accent'
setup(accent)
phase_nodes = [m.node_tree.nodes.get('phase') for m in bpy.data.materials if m.get('pulse') and m.use_nodes] if accent else []
phase_nodes = [n for n in phase_nodes if n]
os.makedirs(OUT, exist_ok=True)
for f in frames_arg(args.frames):
    path = os.path.join(OUT, '%s_%04d.png' % (args.rpass, f))
    if os.path.exists(path):
        continue
    apply(f)
    for n in phase_nodes:
        n.outputs[0].default_value = 1.8 * MASTER[f]
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAME_DONE', args.rpass, f, flush=True)
print('RENDER_DONE', args.rpass)
