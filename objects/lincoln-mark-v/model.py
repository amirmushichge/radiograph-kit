"""Lincoln Continental Mark V, 1977: a two-door personal luxury coupe, 6.6 L (400 cu in) V8 mounted along the car,
three-speed automatic, a drive shaft to a live rear axle, body on a perimeter frame.

The body is the game model "Lincoln Continental Mark V" by Barbo (CC-BY 4.0, credit in PARTS.md), used as thin sheets
(rg.shells): its paint, chrome, trim, glass and wheels. Its simple stand-in parts (engine block, seat cushions,
floor plate) are left out; everything under the skin below is built here, part by part.

Coordinates: centimetres at real size. x along the car (0 = rear bumper, +x = forward, the nose is at 587), z up
(0 = ground), d across (0 = centreline, +d = the car's right side, which faces the viewer; the driver sits at -d).
The film stands the car on its tail (stand='x'), so the side profile fills the vertical frame.
Positions follow the published size (5850 mm long, 3058 mm wheelbase) and the body model; the mechanical layout is
typical of Ford's big cars of the time, not taken from factory drawings.
"""
import os
from rg import *

HERE = os.path.dirname(os.path.abspath(__file__))
meta('Lincoln Continental Mark V 1977', stand='x', sound='engine:8', size_hint_cm=587, exposure=1.0, accent_gain=6.0)
MAT('skin', 12.0)         # body sheet: real steel is far too thin to read face-on at car scale, so it is denser here
MAT('fuelline', 9.0)
MAT('spark', 40.0)
MAT('cordierite', 0.45)
MAT('seatfoam', 0.35)
MAT('trim', 2.4)

# ================================================================== 1. the body from the game model, as sheets
L = 587.0
XF, XR, RW = 457.0, 151.0, 33.5            # front and rear axle, wheel radius
TRK = {'f': 83.0, 'r': 83.5}               # wheel centre plane, each side
SIDES = (1, -1)
WO = {1: ALONG_D, -1: Matrix.Rotation(-pi / 2, 4, 'X')}     # wheel-local z points outward on each side
WHEEL_REV = 0.8
CRANK_REV = 1.5                             # a slow-motion idle: each piston stroke reads at 30 fps

for wn in ('f', 'r'):
    for s in SIDES:
        group('wheel_%s%d' % (wn, s), XF if wn == 'f' else XR, RW, s * TRK[wn])
SHEETS = {'Paint__Paint': ('skin', 0.35), 'Popups__Paint': ('skin', 0.35), 'Body__Body': ('skin', 0.3),
          'Body__Badges': ('skin', 0.2), 'Badges__Badges': ('skin', 0.2), 'Badges_IOR__Badges_IOR': ('skin', 0.1),
          'Glass__Glass': ('glass', 2.0), 'Glass_IOR__Glass_IOR': ('glass', 2.0)}
for src, g in {'wheel_fl': 'wheel_f1', 'wheel_fr': 'wheel_f-1', 'wheel_rl': 'wheel_r1', 'wheel_rr': 'wheel_r-1'}.items():
    SHEETS[src] = ('tyre', 1.2, g, ('ext',))
shells(os.path.join(HERE, 'shell.blend'), SHEETS)


# ================================================================== 2. helpers
def P(pts):
    return [V(*p) for p in pts]


def BV(v):
    return Vector((v[0], -v[2], v[1]))


def frame3(ax, ay, az):
    """Orient matrix from three model directions (x, z, d) for local x, y, z."""
    a, b, c = BV(ax), BV(ay), BV(az)
    return Matrix(((a.x, b.x, c.x, 0), (a.y, b.y, c.y, 0), (a.z, b.z, c.z, 0), (0, 0, 0, 1)))


def add(a, b, k=1.0):
    return tuple(a[i] + b[i] * k for i in range(3))


def unit(v):
    n = sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def shell_lathe(pts, t, segs=48):
    return lathe(strip(pts, t), segs)


def box_ring(name, outline, inner, length, mat, z0, orient, x=0, z=0, d=0, ends=True, parent=None):
    emit(name, extrude(outline, length, holes=[inner], z0=z0), mat, x, z, d, orient, parent)
    if ends:
        emit(name + '_e0', extrude(inner, 0.25, z0=z0), mat, x, z, d, orient, parent)
        emit(name + '_e1', extrude(inner, 0.25, z0=z0 + length - 0.25), mat, x, z, d, orient, parent)


def rod(name, a, b, r, mat='steel', parent=None, n=10):
    return emit(name, sweep(P([a, b]), round_section(r, n)), mat, orient='up', parent=parent)


def zigzag(p0, p1, amp, n, side_vec):
    out = []
    for k in range(n * 4 + 1):
        f = k / (n * 4)
        w = amp * sin(f * n * tau)
        out.append(tuple(p0[i] + (p1[i] - p0[i]) * f + side_vec[i] * w for i in range(3)))
    return out


ELL = lambda a, b, n=48: [(a * cos(tau * k / n), b * sin(tau * k / n)) for k in range(n)]

# ================================================================== 3. frame: a perimeter frame under the body
for s in SIDES:
    rail = [(552, 33, s * 38), (500, 32, s * 39), (430, 27, s * 42), (380, 24, s * 58), (330, 22, s * 66), (215, 22, s * 66),
            (190, 30, s * 62), (172, 52, s * 58), (128, 54, s * 56), (108, 40, s * 54), (70, 34, s * 52), (22, 35, s * 50)]
    emit('frail_%d' % s, pipe(catmull(P(rail), 6), 5.2, 4.7, 18), 'sheet', orient='up')
    for k, (mx, mz) in enumerate(((520, 38), (400, 30), (300, 27), (225, 27), (100, 45), (35, 40))):
        md = [r for r in rail if r[0] <= mx][0][2]
        emit('bodymount_%d%d' % (s, k), tube(3.2, 0.8, 3.0, 24, z0=0), 'rubber', mx, mz + 4, md + s * 4.5, 'up')
        emit('mountbolt_%d%d' % (s, k), cyl(0.6, 9.0, 12, z0=-2.0), 'steel', mx, mz + 2, md + s * 4.5, 'up')
for nm, x, z, half, r in (('xm_rad', 540, 34, 38, 3.4), ('xm_k', 452, 17, 42, 3.6), ('xm_trans', 336, 27, 62, 3.6),
                          ('xm_mid', 262, 30, 64, 3.0), ('xm_axle', 150, 56, 56, 3.4), ('xm_tail', 24, 36, 50, 3.0)):
    emit(nm, pipe(P([(x, z, -half), (x, z, half)]), r, r - 0.35, 18), 'sheet', orient='up')

# ================================================================== 4. engine: Ford 400 V8, 90 degree vee, along the car
EZ = 44.0                                    # crank centre height
X1, BS = 471.0, 11.13                        # first crank pin, bore spacing
CR, ROD, BORE, DECK = 5.08, 16.71, 5.08, 26.2   # crank radius (101.6 mm stroke), rod, bore radius, deck height
PIN_UP = CR + ROD
PINS = [X1 - k * BS for k in range(4)]
PIN_ANG = [135, 45, 225, 315]                # crank pin angles, cross-plane crank (degrees about +x)
BANK = {'R': (135, 1, 1.1), 'L': (45, -1, -1.1)}     # bank angle, side (+d is the right bank), offset along the pin
ORDER = [1, 3, 7, 2, 6, 5, 4, 8]             # firing order
CYLS = []                                    # (number, bank, x, u, w, pin)
for k in range(4):
    for bk, (gam, side, off) in BANK.items():
        u = (0.0, sin(radians(gam)), -cos(radians(gam)))          # bank axis, model (x, z, d)
        w = (0.0, -cos(radians(45)), side * sin(radians(45)))     # outward across the bank, away from the valley
        CYLS.append((k + 1 if bk == 'R' else k + 5, bk, PINS[k] + off, u, w, k))


def bank_frame(u, w):
    return frame3((1, 0, 0), w, u)


def at(x, u, w, lz, ly=0.0):
    """Point in a bank: lz along the bore axis from the crank, ly outward."""
    return (x + 0.0, EZ + u[1] * lz + w[1] * ly, u[2] * lz + w[2] * ly)


# crankcase and oil pan, hollow, with main webs and caps
XB0, XB1 = PINS[3] - 9.5, PINS[0] + 9.5      # block ends
box_ring('crankcase', rrect(44, 22, 4, 0, EZ + 3), rrect(41, 19, 3.5, 0, EZ + 3), XB1 - XB0, 'castiron', XB0, ALONG_X)
WEBS = [PINS[0] + 5.6] + [PINS[k] - 5.6 for k in range(4)]
for k, wx in enumerate(WEBS):
    emit('web_%d' % k, extrude(rrect(41, 19, 3.5, 0, EZ + 3), 1.6, holes=[circle(3.6, 40, 0, EZ)], z0=wx - 0.8), 'castiron', orient=ALONG_X)
    emit('maincap_%d' % k, extrude(rrect(14, 5.0, 1, 0, EZ - 5.2), 1.6, holes=[circle(3.6, 40, 0, EZ)], z0=wx - 0.8), 'steel', orient=ALONG_X)
    for q in (-1, 1):
        emit('mainbolt_%d%d' % (k, q), cyl(0.55, 9.0, 12, z0=-4.0), 'steel', wx, EZ - 4.0, q * 5.2, 'up')
box_ring('oilpan', rrect(36, 16, 3, 0, EZ - 15), rrect(35.2, 15.2, 2.6, 0, EZ - 15), XB1 - XB0 + 4, 'sheet', XB0 - 2, ALONG_X)
emit('oil', extrude(rrect(34.6, 5.5, 2.0, 0, EZ - 19.6), XB1 - XB0 + 2, z0=XB0 - 1), 'oil', orient=ALONG_X)
emit('oil_pickup', pipe(P([(PINS[2], EZ - 20, 0), (PINS[2], EZ - 12, 4), (PINS[1] + 4, EZ - 7, 8)]), 0.9, 0.7, 10), 'steel', orient='up')
emit('oil_pump', cyl(2.6, 7.0, 28, 0.3, z0=-3.5), 'castiron', PINS[1] + 4, EZ - 7, 8, 'up')

# banks: cylinder barrels in a water jacket, liners, heads, rocker shafts, valve covers, exhaust manifolds
for bk, (gam, side, off) in BANK.items():
    u = (0.0, sin(radians(gam)), -cos(radians(gam)))
    w = (0.0, -cos(radians(45)), side * sin(radians(45)))
    BF = bank_frame(u, w)
    xs = [c[2] for c in CYLS if c[1] == bk]
    xm = (max(xs) + min(xs)) / 2
    xc = (XB1 + XB0) / 2
    bolts = [(x - xm + 5.56, sy * 7.4) for x in xs + [min(xs) - BS] for sy in (-1, 1)]
    emit('barrel_' + bk, extrude(rrect(XB1 - XB0, 17, 2.5, xc - xm, 0), DECK - 9.0,
                                 holes=[circle(5.5, 56, x - xm, 0) for x in xs] + [circle(0.7, 12, *b) for b in bolts], z0=9.0),
         'castiron', *at(xm, u, w, 0), BF)
    for x in xs:
        emit('liner_%s%d' % (bk, int(x)), tube(5.42, BORE, DECK - 9.5, 56, z0=9.3), 'castiron', *at(x, u, w, 0), BF)
    box_ring('head_' + bk, rrect(XB1 - XB0 - 2, 19, 3, xc - xm, 0), rrect(XB1 - XB0 - 4.6, 16.4, 2.6, xc - xm, 0), 10.2,
             'alu', DECK, BF, *at(xm, u, w, 0))
    emit('gasket_' + bk, extrude(rrect(XB1 - XB0 - 1, 18, 2.5, xc - xm, 0), 0.15, holes=[circle(5.3, 56, x - xm, 0) for x in xs], z0=DECK),
         'steel', *at(xm, u, w, 0), BF)
    for k, b in enumerate(bolts):
        emit('headbolt_%s%d' % (bk, k), lathe([(0, 0), (0.55, 0), (0.55, 17), (1.0, 17), (1.0, 18.0), (0, 18.0)], 12), 'steel',
             *at(xm + b[0], u, w, DECK - 7, b[1]), BF)
    emit('valvecover_' + bk, extrude(strip([(-8.5, 0), (-8.0, 3.8), (-5.0, 5.4), (5.0, 5.4), (8.0, 3.8), (8.5, 0)], 0.25), XB1 - XB0 - 3,
                                     z0=-(XB1 - XB0 - 3) / 2), 'sheet', *at(xc, u, w, DECK + 10.2), frame3(w, u, (-1, 0, 0)))
    emit('rocker_shaft_' + bk, cyl(0.9, XB1 - XB0 - 6, 16, z0=-(XB1 - XB0 - 6) / 2), 'steel', *at(xc, u, w, DECK + 12.0, -3.2), ALONG_X)
    emit('exh_log_' + bk, pipe(P([at(XB1 - 2, u, w, DECK + 4.0, 13.5), at(XB0 + 2, u, w, DECK + 4.0, 13.5)]), 2.6, 2.1, 20), 'castiron', orient='up')
    for x in xs:
        emit('exh_port_%s%d' % (bk, int(x)), pipe(P([at(x + 2.6, u, w, DECK + 4.0, 8.0), at(x + 2.6, u, w, DECK + 4.0, 12.0)]), 1.7, 1.3, 14),
             'castiron', orient='up')

# valves with springs and retainers, rockers, pushrods and lifters, spark plugs
CAMZ = EZ + 14.0
PLUG_TOP = {}
for num, bk, x, u, w, k in CYLS:
    BF = bank_frame(u, w)
    tag = '%d' % num
    for vn, dx in (('in', -2.6 if num in (1, 2, 5, 6) else 2.6), ('ex', 2.6 if num in (1, 2, 5, 6) else -2.6)):
        base = at(x + dx, u, w, DECK + 0.5, 0.6)
        r_head = 2.05 if vn == 'in' else 1.65
        emit('valve_%s%s' % (vn, tag), lathe([(0, 0), (r_head, 0), (r_head, 0.25), (0.7, 1.2), (0.42, 1.9), (0.42, 12.0), (0, 12.0)], 16), 'steel', *base, BF)
        emit('vspring_%s%s' % (vn, tag), xf(sweep(helix(1.6, 1.6, 4.6, 6.0), round_section(0.22, 6)), loc=(0, 0, 6.4)), 'steel', *base, BF)
        emit('retainer_%s%s' % (vn, tag), xf(tube(1.8, 0.42, 0.5, 20), loc=(0, 0, 11.0)), 'steel', *base, BF)
        tip = at(x + dx, u, w, DECK + 12.6, 0.6)
        piv = at(x + dx, u, w, DECK + 12.6, -3.2)
        pend = at(x + dx, u, w, DECK + 12.0, -6.6)
        emit('rocker_%s%s' % (vn, tag), sweep(P([tip, piv, pend]), rect_section(1.0, 1.5), up=BV(u)), 'steel', orient='up')
        lift = (x + dx, CAMZ + 5.0, u[2] * 4.6)
        emit('lifter_%s%s' % (vn, tag), cyl(1.1, 4.2, 16, z0=-2.1), 'steel', *lift, orient=aim(add(pend, lift, -1)))
        rod('pushrod_%s%s' % (vn, tag), add(lift, add(pend, lift, -1), 0.08), pend, 0.42)
    pd = tuple(u[i] * 0.5 + w[i] * 0.866 for i in range(3))          # plug axis, leaning outward
    pb = at(x, u, w, DECK + 1.2, 4.5)
    PO = aim(pd)
    emit('plug_shell_' + tag, lathe([(0.7, 0), (0.75, 0), (0.75, 1.9), (1.15, 1.9), (1.15, 3.2), (0.95, 3.4), (0.7, 3.4)], 20), 'steel', *pb, PO)
    emit('plug_ins_' + tag, lathe([(0, 0.2), (0.6, 0.2), (0.65, 3.4), (0.66, 9.8), (0.38, 10.6), (0, 10.6)], 20), 'ceramic', *pb, PO)
    emit('plug_boot_' + tag, tube(1.05, 0.68, 5.5, 20, z0=9.0), 'rubber', *pb, PO)
    emit('spark_' + tag, dome(0.36, 0.55, 14, 4, z0=-0.55), 'spark', *pb, PO, tags=('accent',))
    PLUG_TOP[num] = add(pb, pd, 14.0)

# crankshaft, flexplate and torque converter turn together
CRANK_FRAME = frame3((0, 0, -1), (0, 1, 0), (1, 0, 0))     # local x = -d, y = z, z = along the crank
group('crank', XB0, EZ, 0)
for k, wx in enumerate(WEBS):
    emit('journal_%d' % k, cyl(3.4, 2.2, 36, z0=-1.1), 'steel', wx, EZ, 0, ALONG_X, parent='crank')
for k, px in enumerate(PINS):
    a = radians(PIN_ANG[k])
    emit('crankpin_%d' % k, cyl(2.9, 4.6, 32, z0=-2.3), 'steel', px, EZ + CR * sin(a), -CR * cos(a), ALONG_X, parent='crank')
    for j, dx in enumerate((-2.9, 2.9)):
        web = extrude(slot(CR, 3.9, 0, 0, 0), 1.4, z0=-0.7)
        xf(web, loc=(CR / 2, 0, 0))
        xf(web, rot=Matrix.Rotation(a, 4, 'Z'))
        emit('cweb_%d%d' % (k, j), web, 'steel', px + dx, EZ, 0, CRANK_FRAME, parent='crank')
        emit('cweight_%d%d' % (k, j), extrude(sector(2.4, 8.6, a + pi - 0.8, a + pi + 0.8, 14), 1.4, z0=-0.7), 'steel', px + dx, EZ, 0, CRANK_FRAME, parent='crank')
emit('crank_snout', cyl(2.0, 9.0, 24, z0=0), 'steel', XB1, EZ, 0, ALONG_X, parent='crank')
emit('balancer', lathe([(2.0, 0), (9.6, 0), (9.6, 3.6), (8.8, 3.9), (8.8, 4.4), (9.6, 4.7), (9.6, 5.6), (2.0, 5.6)], 72), 'castiron', XB1 + 4.0, EZ, 0, ALONG_X, parent='crank')
emit('crank_sprocket', extrude(gear_outline(21, 3.4), 1.8, holes=[circle(1.9, 20)], z0=0), 'steel', XB1 + 1.2, EZ, 0, ALONG_X, parent='crank')
emit('flexplate', extrude(gear_outline(164, 17.2, 0.45), 0.45, holes=[circle(2.6, 24)] + [circle(1.6, 16, 10 * cos(tau * k / 6), 10 * sin(tau * k / 6)) for k in range(6)],
                          z0=0), 'steel', XB0 - 2.5, EZ, 0, ALONG_X, parent='crank')
emit('torque_conv', shell_lathe([(3.0, 0), (13.5, 0), (15.6, -1.8), (16.0, -5.0), (14.2, -8.6), (8.0, -10.0), (3.0, -10.0)], 0.4, 96),
     'steel', XB0 - 3.2, EZ, 0, ALONG_X, parent='crank')
for k in range(28):
    emit('tc_blade_%d' % k, xf(box(6.2, 0.14, 3.0, c=(10.6, 0, -4.6)), rot=Matrix.Rotation(tau * k / 28, 4, 'Z')), 'steel', XB0 - 3.2, EZ, 0, ALONG_X, parent='crank')
spin('crank', -CRANK_REV, 'x')

# pistons and connecting rods, built at top dead centre and moved by the crank
for num, bk, x, u, w, k in CYLS:
    gam = BANK[bk][0]
    BF = bank_frame(u, w)
    pg, rg_ = 'piston_%d' % num, 'conrod_%d' % num
    pin = at(x, u, w, PIN_UP)
    group(pg, *pin)
    emit(pg + '_crown', cyl(5.05, 1.0, 56, z0=2.6), 'alu', *pin, BF, parent=pg)
    emit(pg + '_skirt', tube(5.05, 4.55, 7.2, 56, z0=-4.6), 'alu', *pin, BF, parent=pg)
    for j, zz in enumerate((2.1, 1.4, 0.7)):
        emit(pg + '_ring%d' % j, tube(5.1, 4.65, 0.16, 56, z0=zz), 'steel', *pin, BF, parent=pg)
    emit(pg + '_pin', tube(1.2, 0.7, 8.4, 24, z0=-4.2), 'steel', *pin, ALONG_X, parent=pg)
    group(rg_, *pin, parent=pg)
    emit(rg_ + '_small', tube(1.75, 1.22, 2.1, 24, z0=-1.05), 'steel', *pin, ALONG_X, parent=rg_)
    emit(rg_ + '_big', tube(4.1, 2.95, 2.1, 40, z0=-1.05), 'steel', *at(x, u, w, PIN_UP - ROD), ALONG_X, parent=rg_)
    emit(rg_ + '_beam', extrude(rrect(ROD - 5.0, 2.0, 0.4, 0, 0), 1.6, holes=[rrect(ROD - 8.0, 0.8, 0.3, 0, 0)], z0=-0.8),
         'steel', *at(x, u, w, PIN_UP - ROD / 2), frame3(u, w, (1, 0, 0)), parent=rg_)
    for q in (-1, 1):
        emit(rg_ + '_bolt%d' % (q > 0), cyl(0.42, 6.6, 10, z0=-3.3), 'steel', *at(x, u, w, PIN_UP - ROD - 0.6, q * 3.2), BF, parent=rg_)
    crank(pg, rg_, CR, ROD, -CRANK_REV, PIN_ANG[k] - gam, line=u, axle=(-1, 0, 0))
for i, num in enumerate(ORDER):                      # each plug fires at its cylinder's compression top dead centre, 90 degrees apart
    blink('spark_%d' % num, CRANK_REV / 2, (-i * 45) % 360)

# camshaft in the valley, timing chain, distributor, coil, plug wires
group('cam', XB0, CAMZ, 0)
emit('cam_shaft', cyl(1.6, XB1 - XB0 + 4, 24, z0=0), 'steel', XB0 - 2, CAMZ, 0, ALONG_X, parent='cam')
for num, bk, x, u, w, k in CYLS:
    for j, dx in enumerate((-2.6, 2.6)):
        a0 = radians(num * 77 + j * 105)
        pts = [((2.3 + 1.0 * max(0.0, cos(tau * q / 48 - a0)) ** 3) * cos(tau * q / 48), (2.3 + 1.0 * max(0.0, cos(tau * q / 48 - a0)) ** 3) * sin(tau * q / 48))
               for q in range(48)]
        emit('cam_lobe_%d%d' % (num, j), extrude(pts, 1.3, z0=-0.65), 'steel', x + dx, CAMZ, 0, ALONG_X, parent='cam')
emit('cam_sprocket', extrude(gear_outline(42, 6.8), 1.8, holes=[circle(1.6, 20)] + [circle(1.2, 16, 4.2 * cos(tau * q / 3), 4.2 * sin(tau * q / 3)) for q in range(3)],
                             z0=0), 'steel', XB1 + 1.2, CAMZ, 0, ALONG_X, parent='cam')
emit('dist_gear', extrude(gear_outline(14, 1.9), 2.2, holes=[circle(0.6, 12)], z0=0), 'brass', XB1 - 1.0, CAMZ, 0, ALONG_X, parent='cam')
spin('cam', -CRANK_REV / 2, 'x')
chain = wrap_path([((EZ, 0.0), 3.6, 1), ((CAMZ, 0.0), 7.0, 1)], closed=True, per_rad=14, straight_step=0.5)
emit('timing_chain', sweep([V(XB1 + 2.1, zz, dd) for zz, dd in chain], rect_section(0.9, 1.6), closed=True, up=(1, 0, 0)), 'steel', orient='up')
emit('timing_cover', extrude(strip([(-12, EZ - 6), (-13, EZ + 6), (-10, CAMZ + 9), (0, CAMZ + 11), (10, CAMZ + 9), (13, EZ + 6), (12, EZ - 6)], 0.3), 4.0, z0=XB1 + 0.2),
     'alu', orient=ALONG_X)
DIST = (XB1 + 1.0, CAMZ + 13.0, -7.0)
DAX = unit((0.25, 1.0, -0.15))
DO = aim(DAX)
emit('dist_body', shell_lathe([(2.2, -8), (2.6, -3), (3.6, 0), (3.6, 4)], 0.3, 40), 'alu', *DIST, DO)
emit('dist_shaft', cyl(0.6, 22, 12, z0=-17), 'steel', *DIST, DO)
emit('dist_cap', shell_lathe([(4.6, 4), (4.8, 8), (3.4, 10.5)], 0.35, 48), 'plastic', *DIST, DO)
for q in range(8):
    a = tau * q / 8
    emit('dist_term_%d' % q, cyl(0.35, 2.6, 10, z0=7.8), 'brass', *DIST, DO @ Matrix.Translation((3.6 * cos(a), 3.6 * sin(a), 0)))
group('rotor', *DIST)
emit('dist_rotor', extrude(rrect(3.6, 1.2, 0.4, 1.3, 0), 0.6, z0=6.4), 'plastic', *DIST, DO, parent='rotor')
emit('dist_rotor_tip', box(0.9, 0.5, 0.2, c=(3.0, 0, 7.0)), 'brass', *DIST, DO, parent='rotor')
for q in range(8):                            # the reluctor wheel: one tooth per cylinder
    emit('reluctor_%d' % q, xf(box(0.5, 0.5, 1.2, c=(1.6, 0, 1.2)), rot=Matrix.Rotation(tau * q / 8, 4, 'Z')), 'steel', *DIST, DO, parent='rotor')
spin('rotor', -CRANK_REV / 2, DAX)
emit('pickup_coil', tube(1.0, 0.4, 1.4, 20, z0=0.4), 'copper', DIST[0], DIST[1], DIST[2] + 2.6, DO)
COIL = (XB1 - 4, EZ + 30, -24.0)
emit('coil_can', shell_lathe([(2.6, 0), (2.6, 13), (1.2, 14.5)], 0.25, 32), 'alu', *COIL, ALONG_X)
emit('coil_core', cyl(0.8, 12, 16, z0=1), 'lam', *COIL, ALONG_X)
emit('coil_wind', tube(2.1, 1.0, 10, 28, z0=1.5), 'copper', *COIL, ALONG_X)
DTOP = add(DIST, DAX, 10.5)
wire('coil_lead', [add(COIL, (14.5, 0, 0)), (XB1 + 6, CAMZ + 22, -10), DTOP], core=0.14, sheath=0.38)
for num, bk, x, u, w, k in CYLS:                  # plug wires from the cap round to each plug
    sd = 1 if bk == 'R' else -1
    wire('plugwire_%d' % num, [add(DTOP, (0, 0, sd * 2.5)), (XB1 - 2, CAMZ + 20, sd * 14), (x, EZ + 31, sd * 25), PLUG_TOP[num]], core=0.12, sheath=0.4)

# intake: manifold in the vee, carburettor, air cleaner; fuel pump on the front of the block
XC = (PINS[1] + PINS[2]) / 2
emit('intake_plenum', extrude(rrect(16, 8, 2.5, 0, EZ + 30.5), XB1 - XB0 - 8, holes=[rrect(14.6, 6.6, 2.0, 0, EZ + 30.5)], z0=XB0 + 4), 'castiron', orient=ALONG_X)
for num, bk, x, u, w, k in CYLS:
    port = at(x - 2.6 if num in (1, 2, 5, 6) else x + 2.6, u, w, DECK + 5.0, -6.5)
    emit('runner_%d' % num, pipe(catmull(P([(x, EZ + 29, 0), (x, EZ + 28, port[2] * 0.6), port]), 6), 2.2, 1.8, 16), 'castiron', orient='up')
CARB = (XC, EZ + 31.0, 0.0)
box_ring('carb', rrect(15, 12, 1.5, 0, 0), rrect(14, 11, 1.2, 0, 0), 8.5, 'alu', 0, 'up', *CARB)
for q, dx in enumerate((-3.6, 3.6)):
    emit('venturi_%d' % q, shell_lathe([(2.6, 0), (1.9, 3.0), (1.6, 4.4), (2.0, 6.4), (2.7, 8.4)], 0.25, 32), 'alu', CARB[0] + dx, CARB[1], 1.5, 'up')
    emit('throttle_plate_%d' % q, extrude(circle(2.4, 32), 0.15, z0=0), 'brass', CARB[0] + dx, CARB[1] + 0.8, 1.5, aim((0.5, 1, 0.0)))
    emit('booster_%d' % q, tube(0.7, 0.55, 1.6, 16, z0=-0.8), 'brass', CARB[0] + dx, CARB[1] + 5.0, 1.5, ALONG_D)
emit('float_bowl', extrude(rrect(13, 4.4, 1.0, 0, 0), 6.0, holes=[rrect(12.4, 3.8, 0.8, 0, 0)], z0=0), 'alu', CARB[0], CARB[1] + 0.5, -6.0, 'up')
emit('carb_float', extrude(rrect(5.0, 2.8, 1.0, 0, 0), 2.4, z0=0), 'brass', CARB[0] - 2.5, CARB[1] + 2.0, -6.0, 'up')
emit('choke_plate', extrude(rrect(13, 6.4, 0.5, 0, 0), 0.12, z0=0), 'brass', CARB[0], CARB[1] + 8.0, 1.5, aim((0.2, 1, 0)))
AC = (XC, EZ + 41.1, 0.0)
emit('aircleaner_pan', extrude(circle(21.5, 120), 0.3, holes=[circle(6.2, 48)], z0=0), 'sheet', AC[0], AC[1] - 1.6, AC[2], 'up')
emit('aircleaner_wall', tube(21.5, 21.2, 7.0, 120, z0=-1.6), 'sheet', *AC, 'up')
emit('aircleaner_lid', dome(21.5, 1.6, 120, 4, z0=5.4), 'sheet', *AC, 'up')
emit('aircleaner_wingnut', lathe([(0, 0), (0.8, 0), (0.8, 1.6), (0, 1.6)], 6), 'steel', AC[0], AC[1] + 7.0, AC[2], 'up')
for q in range(64):                            # the pleated paper ring
    emit('filter_pleat_%d' % q, xf(box(3.4, 0.12, 5.6, c=(16.2, 0, 1.9)), rot=Matrix.Rotation(tau * q / 64, 4, 'Z')), 'insul', *AC, 'up')
emit('snorkel', pipe(catmull(P([(AC[0] + 21, AC[1] + 1.5, 0), (AC[0] + 40, AC[1] - 2, 0), (AC[0] + 58, AC[1] - 14, 0)]), 8), 4.8, 4.5, 24), 'plastic', orient='up')
FP = (XB1 + 2.0, EZ + 2.0, -18.0)
emit('fuelpump_body', shell_lathe([(3.4, 0), (3.6, 1.2), (3.6, 4.0), (2.0, 5.0)], 0.35, 40), 'alu', *FP, aim((0.4, 0, -1)))
emit('fuelpump_diaph', extrude(circle(3.3, 40), 0.12, z0=2.2), 'rubber', *FP, aim((0.4, 0, -1)))
emit('fuelpump_lever', sweep(P([FP, add(FP, (-6.5, 1.0, 4.5))]), rect_section(0.6, 1.4)), 'steel', orient='up')
FFIL = (XC + 9, CARB[1] + 2.5, -9.0)
emit('fuel_filter', cyl(1.5, 6.0, 20, 0.3, z0=-3.0), 'brass', *FFIL, ALONG_X)

# front of the engine: water pump, fan, belts, alternator, power steering pump, A/C compressor, starter
WP = (XB1 + 5.0, EZ + 13.0, 0.0)
FANX = XB1 + 14.0
emit('wp_housing', shell_lathe([(6.4, 0), (6.4, 3), (3.0, 7.0)], 0.4, 48), 'castiron', *WP, ALONG_X)
group('fan', FANX, EZ + 13.0, 0)
emit('fan_hub', cyl(4.6, 3.2, 40, 0.4, z0=-1.6), 'alu', FANX, EZ + 13.0, 0, ALONG_X, parent='fan')
emit('fan_clutch', lathe([(1.0, -5.6), (6.4, -5.6), (6.4, -1.8), (1.0, -1.8)], 56), 'alu', FANX, EZ + 13.0, 0, ALONG_X, parent='fan')
for q in range(7):
    bm = extrude([(5.0, -2.6), (11.0, -4.2), (21.5, -3.4), (22.4, -0.8), (21.6, 2.2), (11.0, 3.0), (5.0, 1.9)], 0.35, z0=-0.17)
    xf(bm, rot=Matrix.Rotation(radians(26), 4, 'X'))
    xf(bm, rot=Matrix.Rotation(tau * q / 7, 4, 'Z'))
    emit('fan_blade_%d' % q, bm, 'steel', FANX, EZ + 13.0, 0, ALONG_X, parent='fan')
emit('wp_pulley', lathe([(1.0, -1.0), (7.4, -1.0), (7.4, -0.6), (6.4, 0), (7.4, 0.6), (7.4, 1.0), (1.0, 1.0)], 56), 'steel', XB1 + 6.0, EZ + 13.0, 0, ALONG_X, parent='fan')
emit('fan_spacer', cyl(2.0, FANX - XB1 - 6.0, 24, z0=0), 'alu', XB1 + 6.0, EZ + 13.0, 0, ALONG_X, parent='fan')
spin('fan', -CRANK_REV * 0.9, 'x')
ALT = (XB1 + 2.0, EZ + 24.0, 21.0)
emit('alt_body', shell_lathe([(5.2, 0), (7.0, 1.2), (7.0, 12.0), (5.2, 13.0)], 0.4, 48), 'alu', ALT[0] - 13, ALT[1], ALT[2], ALONG_X)
emit('alt_stator', tube(6.6, 5.2, 4.6, 48, z0=4.2), 'lam', ALT[0] - 13, ALT[1], ALT[2], ALONG_X)
group('alt', *ALT)
emit('alt_rotor', tube(5.0, 1.0, 4.2, 36, z0=-8.6), 'copper', *ALT, ALONG_X, parent='alt')
emit('alt_fan', extrude(gear_outline(10, 5.0, 1.6), 0.3, holes=[circle(1.0, 16)], z0=1.0), 'steel', *ALT, ALONG_X, parent='alt')
emit('alt_pulley', lathe([(1.0, 2.6), (3.4, 2.6), (3.4, 3.0), (2.8, 3.6), (3.4, 4.2), (3.4, 4.6), (1.0, 4.6)], 32), 'steel', *ALT, ALONG_X, parent='alt')
spin('alt', -CRANK_REV * 2.4, 'x')
PS = (XB1 + 2.0, EZ + 20.0, -22.0)
emit('ps_pump', shell_lathe([(4.6, -10), (5.2, -8), (5.2, 0), (4.0, 1)], 0.4, 40), 'castiron', *PS, ALONG_X)
emit('ps_reservoir', shell_lathe([(5.4, -10), (5.6, -2), (4.6, 0.5)], 0.25, 40), 'sheet', PS[0], PS[1] + 1.5, PS[2], ALONG_X)
emit('ps_pulley', lathe([(1.0, 2.6), (6.0, 2.6), (6.0, 3.0), (5.4, 3.6), (6.0, 4.2), (6.0, 4.6), (1.0, 4.6)], 48), 'steel', *PS, ALONG_X)
ACC = (XB1 + 2.4, EZ + 2.0, 26.0)
emit('ac_comp', shell_lathe([(6.8, -14), (7.4, -12), (7.4, 0), (6.0, 1.5)], 0.45, 48), 'alu', *ACC, ALONG_X)
for q in range(6):                             # swash-plate compressor: six pistons round the shaft
    emit('ac_piston_%d' % q, cyl(1.3, 4.0, 16, z0=-10), 'alu', ACC[0], ACC[1] + 4.0 * sin(tau * q / 6), ACC[2] + 4.0 * cos(tau * q / 6), ALONG_X)
emit('ac_clutch', lathe([(1.0, 1.6), (7.0, 1.6), (7.0, 5.2), (1.0, 5.2)], 48), 'steel', *ACC, ALONG_X)
emit('ac_coil', tube(5.6, 3.6, 2.0, 40, z0=1.8), 'copper', *ACC, ALONG_X)
belt = wrap_path([((EZ, 0.0), 9.6, 1), ((ALT[1], ALT[2]), 3.4, 1), ((EZ + 13.0, 0.0), 7.4, 1), ((PS[1], PS[2]), 6.0, 1)], closed=True, per_rad=12)
emit('vbelt_a', sweep([V(XB1 + 6.0, zz, dd) for zz, dd in belt], rect_section(1.2, 0.9), closed=True, up=(1, 0, 0)), 'rubber', orient='up')
belt = wrap_path([((EZ, 0.0), 9.6, 1), ((ACC[1], ACC[2]), 7.0, 1)], closed=True, per_rad=12)
emit('vbelt_b', sweep([V(XB1 + 7.8, zz, dd) for zz, dd in belt], rect_section(1.2, 0.9), closed=True, up=(1, 0, 0)), 'rubber', orient='up')
ST = (XB0 + 2.0, EZ - 10.0, 17.0)
emit('starter', shell_lathe([(4.4, -16), (4.8, -15), (4.8, -2), (3.6, 0)], 0.35, 40), 'steel', *ST, ALONG_X)
emit('starter_wind', tube(4.2, 2.4, 9.0, 32, z0=-13.0), 'copper', *ST, ALONG_X)
emit('starter_sol', cyl(2.1, 10.0, 28, 0.3, z0=-12.0), 'steel', ST[0], ST[1] + 6.4, ST[2], ALONG_X)

# radiator, shroud, hoses
RX = 528.0
for q, dd in enumerate((-37.0, 37.0)):
    box_ring('rad_tank_%d' % q, rrect(4.6, 40, 1.2, 0, 0), rrect(3.9, 39.3, 1.0, 0, 0), 4.0, 'brass', -2.0, ALONG_D, RX, 52, dd)
for q in range(26):
    emit('rad_tube_%d' % q, box(2.8, 72, 0.22, c=(RX, 0, 33.5 + q * 1.45)), 'brass', orient='up')
for q in range(48):
    emit('rad_fin_%d' % q, box(2.6, 0.06, 38, c=(RX, -34.5 + q * 1.47, 52)), 'copper', orient='up')
emit('rad_cap', lathe([(0, 0), (2.2, 0), (2.2, 1.2), (0, 1.6)], 24), 'brass', RX, 72.5, 30.0, 'up')
emit('shroud', extrude(rrect(50, 42, 5, 0, 0), 0.4, holes=[circle(23.6, 96)], z0=0), 'plastic', RX - 8, EZ + 13.0, 0, ALONG_X)
emit('shroud_ring', tube(24.0, 23.6, 6.0, 96, z0=-6), 'plastic', RX - 8, EZ + 13.0, 0, ALONG_X)
emit('rad_hose_up', pipe(catmull(P([(RX - 2, 69, 30), (510, 70, 16), (XB1 + 4, EZ + 24, 4)]), 8), 2.4, 2.0, 16), 'rubber', orient='up')
emit('rad_hose_low', pipe(catmull(P([(RX - 2, 36, -32), (514, 38, -20), (XB1 + 7, EZ + 9, -4)]), 8), 2.6, 2.2, 16), 'rubber', orient='up')

# ================================================================== 5. transmission, drive shaft, rear axle
TXZ = EZ
emit('bellhousing', shell_lathe([(18.0, 0), (17.6, -4.0), (15.0, -12.0), (12.6, -18.0), (12.6, -21.0)], 0.5, 96), 'alu', XB0 - 1.0, TXZ, 0, ALONG_X)
emit('tx_case', shell_lathe([(12.6, 0), (12.6, -40), (11.2, -46), (7.0, -48)], 0.5, 96), 'alu', XB0 - 22.0, TXZ, 0, ALONG_X)
emit('tx_tail', shell_lathe([(7.0, 0), (5.2, -6), (5.0, -30), (5.6, -32)], 0.4, 56), 'alu', XB0 - 70.0, TXZ, 0, ALONG_X)
emit('tx_pan', extrude(rrect(22, 5, 1.5, 0, TXZ - 15.0), 36, holes=[rrect(21.4, 4.4, 1.2, 0, TXZ - 15.0)], z0=XB0 - 62), 'sheet', orient=ALONG_X)
emit('valve_body', extrude(rrect(18, 3.0, 0.6, 0, TXZ - 12.0), 26, z0=XB0 - 56), 'alu', orient=ALONG_X)
XP = XB0 - 38.0
group('planets', XP, TXZ, 0)
for q, dx in enumerate((-8.0, 4.0)):
    emit('ring_gear_%d' % q, extrude(circle(10.4, 96), 2.4, holes=[gear_outline(66, 9.4)], z0=dx), 'steel', XP, TXZ, 0, ALONG_X, parent='planets')
    emit('sun_%d' % q, extrude(gear_outline(24, 3.4), 2.4, holes=[circle(1.0, 16)], z0=dx), 'steel', XP, TXZ, 0, ALONG_X, parent='planets')
    for j in range(4):
        a = tau * j / 4 + q * 0.4
        emit('planet_%d%d' % (q, j), extrude(gear_outline(20, 2.8, cx=6.3 * cos(a), cy=6.3 * sin(a), a0=pi / 20), 2.4,
                                            holes=[circle(0.6, 12, 6.3 * cos(a), 6.3 * sin(a))], z0=dx), 'steel', XP, TXZ, 0, ALONG_X, parent='planets')
    emit('carrier_%d' % q, extrude(circle(8.0, 64), 0.4, holes=[circle(1.0, 16)] + [circle(0.65, 12, 6.3 * cos(tau * j / 4 + q * 0.4), 6.3 * sin(tau * j / 4 + q * 0.4))
                                                                                    for j in range(4)], z0=dx + 2.5), 'steel', XP, TXZ, 0, ALONG_X, parent='planets')
emit('tx_input', cyl(1.2, 34, 16, z0=-14), 'steel', XP, TXZ, 0, ALONG_X, parent='planets')
spin('planets', -CRANK_REV * 0.6, 'x')
for q, dx in enumerate((10.0, 12.0, 14.0, -14.0, -16.0)):
    emit('clutch_plate_%d' % q, tube(9.4, 6.4, 0.9, 64, z0=dx), 'steel', XP, TXZ, 0, ALONG_X)
emit('band_drum', tube(9.0, 8.4, 6.0, 72, z0=16.0), 'steel', XP, TXZ, 0, ALONG_X)
emit('band', tube(9.6, 9.2, 4.0, 72, z0=17.0), 'steel', XP, TXZ, 0, ALONG_X)
emit('tx_mount', extrude(rrect(14, 5, 1.5, 0, 0), 6.0, z0=-3.0), 'rubber', XB0 - 92.0, TXZ - 7.0, 0, ALONG_D)
# drive shaft with a slip yoke and two universal joints, turning at the axle ratio
PROP_REV = WHEEL_REV * 2.75
PA, PB = (XB0 - 102.0, TXZ - 1.0, 0.0), (XR + 24.0, 37.0, 0.0)
PDIR = unit((PB[0] - PA[0], PB[1] - PA[1], 0.0))
plen = Vector((PB[0] - PA[0], PB[1] - PA[1])).length
group('prop', *PA)
emit('prop_tube', pipe(P([add(PA, PDIR, 8), add(PA, PDIR, plen - 8)]), 4.4, 4.1, 36), 'steel', orient='up', parent='prop')
for q, (pt, sg) in enumerate(((PA, 1), (PB, -1))):
    o = aim(PDIR)
    jc = add(pt, PDIR, sg * 4.0)
    emit('ujoint_cross_%d' % q, join(cyl(0.9, 7.6, 12, z0=-3.8), xf(cyl(0.9, 7.6, 12, z0=-3.8), rot=Matrix.Rotation(pi / 2, 4, 'X'))), 'steel',
         *jc, o @ Matrix.Rotation(pi / 2, 4, 'Y'), parent='prop')
    for j in range(2):
        a = j * pi
        emit('yoke_%d%d' % (q, j), box(1.6, 2.4, 5.2, 0.3, c=(3.7 * cos(a), 3.7 * sin(a), sg * 1.5)), 'steel', *jc, o, parent='prop')
emit('slip_yoke', tube(3.2, 2.2, 9.0, 32, z0=-4.0), 'steel', *PA, aim(PDIR), parent='prop')
spin('prop', -PROP_REV, PDIR)
# rear axle: banjo housing, ring and pinion, differential, axle tubes and shafts
DIFF = (XR, RW, 0.0)
emit('diff_housing', shell_lathe([(4.0, -12), (11.0, -9), (13.6, -4), (13.6, 4), (11.0, 8), (6.0, 10)], 0.6, 72), 'castiron', *DIFF, ALONG_D)
emit('diff_cover', dome(12.0, 4.0, 72, 6, z0=0), 'sheet', XR - 12.0, RW, 0, aim((-1, 0, 0)))
emit('pinion_nose', shell_lathe([(4.6, 0), (5.4, 6), (3.6, 16)], 0.5, 40), 'castiron', XR + 9.0, RW + 0.5, 0, ALONG_X)
group('diff', *DIFF)
emit('ring_gear', extrude(gear_outline(37, 11.2, 1.0), 2.4, holes=[circle(6.0, 48)] + [circle(0.6, 12, 8.4 * cos(tau * q / 10), 8.4 * sin(tau * q / 10)) for q in range(10)],
                          z0=-6.4), 'steel', *DIFF, ALONG_D, parent='diff')
emit('carrier', shell_lathe([(3.0, -6), (7.6, -4), (7.6, 4), (3.0, 6)], 0.45, 56), 'castiron', *DIFF, ALONG_D, parent='diff')
for q in range(2):
    emit('spider_%d' % q, xf(lathe([(0, 0), (2.0, 0), (1.3, 2.0), (0, 2.0)], 20), rot=Matrix.Rotation(pi / 2 + q * pi, 4, 'X')),
         'steel', DIFF[0], DIFF[1] + (2.8 if q else -2.8), DIFF[2], 'up', parent='diff')
for s in SIDES:
    emit('side_gear_%d' % s, extrude(gear_outline(16, 2.6), 1.8, holes=[circle(1.4, 16)], z0=-0.9), 'steel', DIFF[0], DIFF[1], s * 4.4, ALONG_D, parent='diff')
spin('diff', -WHEEL_REV, 'd')
group('pinion', XR + 9.0, RW + 0.5, 0)
emit('pinion', extrude(gear_outline(11, 2.6, 0.9), 4.0, holes=[circle(0.8, 12)], z0=-1.0), 'steel', XR + 9.0, RW + 0.5, 0, ALONG_X, parent='pinion')
emit('pinion_shaft', cyl(1.4, 16, 20, z0=2.0), 'steel', XR + 9.0, RW + 0.5, 0, ALONG_X, parent='pinion')
spin('pinion', -PROP_REV, 'x')
for s in SIDES:
    emit('axle_tube_%d' % s, pipe(P([(XR, RW, s * 12), (XR, RW, s * 70)]), 3.8, 3.3, 28), 'steel', orient='up')
    emit('spring_pad_%d' % s, box(14, 10, 1.0, 0.2, c=(XR, -s * 50, RW + 4.2)), 'steel', orient='up')
    emit('axle_shaft_%d' % s, cyl(1.6, 70, 20, z0=-TRK['r'] + 4.4), 'steel', XR, RW, s * TRK['r'], WO[s], parent='wheel_r%d' % s)

# ================================================================== 6. wheels, brakes, suspension, steering
TYRE_BELT, BEAD_R = 32.0, 19.3
for wn, wx in (('f', XF), ('r', XR)):
    for s in SIDES:
        g = 'wheel_%s%d' % (wn, s)
        wd = s * TRK[wn]
        o = WO[s]
        for k, r in enumerate((TYRE_BELT, TYRE_BELT - 0.4)):
            emit(g + '_belt%d' % k, tube(r, r - 0.14, 17.0, 112, z0=-8.5), 'belt', wx, RW, wd, o, parent=g)
        for h in (-9.4, 9.4):
            emit(g + '_bead%d' % (h > 0), lathe([(BEAD_R, h - 0.5), (BEAD_R + 1.0, h - 0.5), (BEAD_R + 1.0, h + 0.5), (BEAD_R, h + 0.5)], 112), 'steel', wx, RW, wd, o, parent=g)
        emit(g + '_hub', lathe([(2.4, -10.0), (4.6, -10.0), (4.6, -4.0), (8.6, -3.6), (8.6, -1.0), (2.4, -1.0)], 40), 'steel', wx, RW, wd, o, parent=g)
        for k in range(5):
            a = tau * k / 5 + 0.3
            emit(g + '_stud%d' % k, xf(cyl(0.65, 5.0, 10, z0=-3.6), loc=(6.0 * cos(a), 6.0 * sin(a), 0)), 'steel', wx, RW, wd, o, parent=g)
            emit(g + '_nut%d' % k, xf(lathe([(0, 0), (1.1, 0), (1.1, 1.7), (0.8, 2.4), (0, 2.5)], 6), loc=(6.0 * cos(a), 6.0 * sin(a), 0.6)), 'steel',
                 wx, RW, wd, o, parent=g)
        if wn == 'f':
            for k, h in enumerate((-8.4, -5.8)):
                emit(g + '_rotor%d' % k, tube(14.9, 8.0, 0.9, 96, z0=h), 'castiron', wx, RW, wd, o, parent=g)
            for k in range(30):
                emit(g + '_vane%d' % k, xf(box(6.4, 0.5, 1.7, c=(11.4, 0, -6.6)), rot=Matrix.Rotation(tau * k / 30, 4, 'Z')), 'castiron', wx, RW, wd, o, parent=g)
            emit(g + '_hat', tube(8.2, 4.6, 4.4, 48, z0=-8.4), 'castiron', wx, RW, wd, o, parent=g)
            emit('caliper_%d' % s, extrude(sector(10.4, 16.4, 0.58 * pi, 0.92 * pi, 12), 7.2, z0=-10.6), 'castiron', wx, RW, wd, o)
            emit('cal_piston_%d' % s, xf(tube(2.9, 2.3, 2.4, 28, z0=-10.4), loc=(13.4 * cos(0.75 * pi), 13.4 * sin(0.75 * pi), 0)), 'steel', wx, RW, wd, o)
            for k, h in enumerate((-9.6, -4.5)):
                emit('cal_pad_%d%d' % (s, k), extrude(sector(10.8, 15.0, 0.62 * pi, 0.88 * pi, 10), 0.8, z0=h), 'steel', wx, RW, wd, o)
            emit('spindle_%d' % s, extrude(rrect(9, 30, 3, 0, 4), 3.2, holes=[circle(4.6, 32)], z0=-14.6), 'castiron', wx, RW, wd, o)
        else:
            emit(g + '_drum', tube(14.6, 14.0, 6.4, 96, z0=-10.2), 'castiron', wx, RW, wd, o, parent=g)
            emit(g + '_drumface', extrude(circle(14.6, 96), 0.6, holes=[circle(4.6, 28)], z0=-3.8), 'castiron', wx, RW, wd, o, parent=g)
            emit('backing_%d' % s, extrude(circle(15.0, 96), 0.3, holes=[circle(3.6, 24)], z0=-10.6), 'steel', wx, RW, wd, o)
            for k, a0 in enumerate((0.18 * pi, 1.18 * pi)):
                emit('shoe_%d%d' % (s, k), extrude(sector(12.2, 13.6, a0, a0 + 0.64 * pi, 16), 4.6, z0=-9.4), 'steel', wx, RW, wd, o)
            for k, zz in enumerate((6.4, -6.4)):
                emit('shoe_spring_%d%d' % (s, k), xf(sweep(helix(0.5, 0.5, 9.0, 16), round_section(0.11, 6)), rot=Matrix.Rotation(pi / 2, 4, 'Y'),
                                                    loc=(-4.5, zz, -7.0)), 'steel', wx, RW, wd, o)
            emit('wheel_cyl_%d' % s, xf(cyl(1.2, 6.0, 16, z0=-3.0), rot=Matrix.Rotation(pi / 2, 4, 'Y'), loc=(0, 11.0, -7.0)), 'castiron', wx, RW, wd, o)
        spin(g, -WHEEL_REV, 'd')
# front: short and long arms, coil springs on the lower arms, shocks inside the springs, anti-roll bar
for s in SIDES:
    ld, ud = s * 70.0, s * 66.0
    emit('lower_arm_%d' % s, extrude([(XF - 2, -ld), (XF - 22, -s * 40), (XF + 16, -s * 40)], 1.6, holes=[circle(4.0, 24, XF - 3, -s * 56)], z0=20), 'sheet', orient='up')
    emit('upper_arm_%d' % s, extrude([(XF - 1, -ud), (XF - 14, -s * 44), (XF + 12, -s * 44)], 1.2, z0=52), 'sheet', orient='up')
    for k, bx_ in enumerate((XF - 22, XF + 16)):
        emit('lbush_%d%d' % (s, k), tube(2.4, 0.9, 4.6, 20, z0=-2.3), 'rubber', bx_, 20.8, s * 40, 'right')
    emit('lball_%d' % s, dome(2.3, 2.6, 20, 5, z0=21.6), 'steel', XF - 2, 0, ld, 'up')
    emit('uball_%d' % s, dome(2.0, 2.2, 20, 5, z0=50.0), 'steel', XF - 1, 0, ud, 'up')
    emit('fcoil_%d' % s, sweep(helix(7.4, 7.4, 28, 6.0), round_section(0.85, 10)), 'steel', XF - 3, 22.0, s * 56, 'up')
    emit('fshock_%d' % s, tube(2.2, 1.9, 26, 20, z0=22.5), 'steel', XF - 3, 0, s * 56, 'up')
    emit('fshock_rod_%d' % s, cyl(0.7, 14, 12, z0=46), 'steel', XF - 3, 0, s * 56, 'up')
    emit('ftower_%d' % s, tube(9.6, 8.8, 6.0, 40, z0=50), 'sheet', XF - 3, 0, s * 56, 'up')
emit('arb_f', sweep(catmull(P([(XF + 22, 26, -64), (XF + 34, 24, -48), (XF + 34, 24, 48), (XF + 22, 26, 64)]), 8), round_section(1.2, 12)), 'steel', orient='up')
# steering: box on the frame, pitman arm, centre link, idler arm, tie rods
SB = (494.0, 40.0, -40.0)
emit('steer_box', extrude(rrect(12, 9, 2, 0, 0), 9.0, z0=-4.5), 'castiron', *SB, ALONG_D)
emit('steer_worm', sweep(helix(1.6, 1.6, 8.0, 7), round_section(0.3, 8)), 'steel', *SB, aim((-1, 0.3, 0)))
emit('pitman', sweep(P([(SB[0], SB[1] - 4, SB[2] + 2), (SB[0] - 4, 29, SB[2] + 4)]), rect_section(1.6, 2.4)), 'steel', orient='up')
emit('centre_link', pipe(P([(SB[0] - 4, 29, -36), (SB[0] - 4, 29, 36)]), 1.4, 1.0, 14), 'steel', orient='up')
emit('idler_arm', sweep(P([(SB[0] - 4, 29, 36), (SB[0], 40, 40)]), rect_section(1.4, 2.0)), 'steel', orient='up')
for s in SIDES:
    emit('tierod_%d' % s, sweep(P([(SB[0] - 4, 29, s * 28), (XF + 13, 32, s * 66)]), round_section(0.8, 10)), 'steel', orient='up')
    emit('tierod_end_%d' % s, dome(1.6, 1.8, 20, 4), 'steel', XF + 13, 31, s * 66, 'up')
    emit('steer_arm_%d' % s, sweep(P([(XF + 13, 31, s * 66), (XF + 2, 33, s * 72)]), rect_section(1.2, 1.8)), 'steel', orient='up')
# rear: coil springs on the axle, upper and lower trailing arms, shocks
for s in SIDES:
    emit('rcoil_%d' % s, sweep(helix(7.0, 7.0, 16.5, 5.0), round_section(0.8, 10)), 'steel', XR, RW + 5.0, s * 50, 'up')
    emit('rlower_arm_%d' % s, sweep(P([(XR + 92, 26, s * 62), (XR - 2, RW - 4, s * 56)]), rect_section(3.2, 1.6)), 'steel', orient='up')
    emit('rupper_arm_%d' % s, sweep(P([(XR + 70, 42, s * 30), (XR + 10, RW + 10, s * 12)]), rect_section(2.6, 1.4)), 'steel', orient='up')
    emit('rshock_%d' % s, tube(2.0, 1.7, 24, 20, z0=0), 'steel', XR - 10, RW - 6, s * 60, aim((-0.25, 1, 0)))
    emit('rshock_rod_%d' % s, cyl(0.6, 12, 12, z0=22), 'steel', XR - 10, RW - 6, s * 60, aim((-0.25, 1, 0)))
    for k, (bx_, bz_, bd_) in enumerate(((XR + 92, 26, 62), (XR + 70, 42, 30))):
        emit('rbush_%d%d' % (s, k), tube(2.2, 0.8, 4.0, 20, z0=-2.0), 'rubber', bx_, bz_, s * bd_, ALONG_D)

# ================================================================== 7. exhaust: manifolds, down pipes, converter, muffler, tailpipe
for bk, (gam, side, off) in BANK.items():
    u = (0.0, sin(radians(gam)), -cos(radians(gam)))
    w = (0.0, -cos(radians(45)), side * sin(radians(45)))
    a = at(XB0 + 2, u, w, DECK + 4.0, 13.5)
    emit('downpipe_' + bk, pipe(catmull(P([a, (XB0 - 6, EZ - 6, side * 26), (XB0 - 20, 20, side * 16), (XB0 - 50, 18, side * 8), (302, 18, 4)]), 8), 2.9, 2.6, 20),
         'steel', orient='up')
CAT = (300.0, 18.0, 4.0)
emit('cat_shell', shell_lathe([(3.0, 0), (8.0, 8), (8.0, 34), (3.0, 42)], 0.2, 48), 'steel', CAT[0] - 42, CAT[1], CAT[2], ALONG_X)
emit('cat_brick', cyl(7.4, 24, 48, z0=9), 'cordierite', CAT[0] - 42, CAT[1], CAT[2], ALONG_X)
emit('cat_shield', extrude(rrect(19, 10, 4, 0, 1.2), 38, holes=[rrect(18.6, 9.6, 3.8, 0, 1.2)], z0=2), 'alu', CAT[0] - 42, CAT[1], CAT[2], ALONG_X)
MUF = (220.0, 21.0, 30.0)
emit('mid_pipe', pipe(catmull(P([(CAT[0] - 42, CAT[1], CAT[2]), (252, 19, 18), (MUF[0] + 28, MUF[1], MUF[2])]), 8), 2.8, 2.55, 20), 'steel', orient='up')
box_ring('muffler', ELL(14, 6.5), ELL(13.7, 6.2), 56, 'steel', -28, ALONG_X, x=MUF[0], z=MUF[1], d=MUF[2])
for k, dx in enumerate((-14, 0, 14)):
    emit('muf_baffle_%d' % k, extrude(ELL(13.6, 6.1), 0.2, holes=[circle(1.8, 20, -6, 0), circle(1.8, 20, 6, 0), circle(1.1, 16, 0, 2.6)], z0=dx),
         'steel', MUF[0], MUF[1], MUF[2], ALONG_X)
for k, dd in enumerate((-6, 6)):
    emit('muf_tube_%d' % k, pipe(P([(MUF[0] - 26, MUF[1], MUF[2] + dd), (MUF[0] + 26, MUF[1], MUF[2] + dd)]), 1.9, 1.7, 16), 'steel', orient='up')
    for q in range(11):
        emit('muf_perf_%d%d' % (k, q), tube(1.95, 1.85, 0.6, 16, z0=-22 + q * 4.2), 'steel', MUF[0], MUF[1], MUF[2] + dd, ALONG_X)
emit('tailpipe', pipe(catmull(P([(MUF[0] - 28, MUF[1], MUF[2]), (186, 24, 52), (166, 48, 66), (128, 50, 66), (100, 36, 66), (40, 26, 66), (6, 26, 66)]), 8),
                      2.6, 2.35, 20), 'steel', orient='up')
emit('resonator', shell_lathe([(2.8, 0), (5.6, 4), (5.6, 30), (2.8, 34)], 0.15, 40), 'steel', 40, 26, 66, ALONG_X)
for k, (hx, hz, hd) in enumerate(((330, 21, 6), (200, 24, 30), (100, 39, 66), (30, 29, 66))):
    emit('hanger_%d' % k, tube(1.7, 0.8, 1.2, 16, z0=-0.6), 'rubber', hx, hz, hd, ALONG_X)

# ================================================================== 8. fuel: tank under the trunk, line along the frame, pump, carburettor
TK = (80.0, 34.0)
box_ring('tank', rrect(66, 20, 4, *TK), rrect(65.4, 19.4, 3.7, *TK), 92, 'sheet', -46, ALONG_D)
for k, dd in enumerate((-16, 16)):
    emit('tank_baffle_%d' % k, extrude(rrect(65.2, 19.2, 3.6, *TK), 0.15, holes=[circle(3.0, 24, TK[0] - 16, TK[1] - 5), circle(3.0, 24, TK[0] + 16, TK[1] - 5),
                                                                                 circle(5.0, 32, TK[0], TK[1] + 3)], z0=dd), 'sheet', orient=ALONG_D)
emit('fuel', extrude(rrect(65.0, 9.0, 3.0, TK[0], TK[1] - 4.8), 90, z0=-45), 'fuel', orient=ALONG_D)
SEND = (TK[0] + 10, TK[1], -30.0)
emit('sender_tube', pipe(P([(SEND[0], TK[1] + 10, SEND[2]), (SEND[0], TK[1] - 8, SEND[2])]), 0.6, 0.45, 12), 'steel', orient='up')
emit('sender_strainer', extrude(rrect(8, 5, 2, 0, 0), 0.8, z0=-0.4), 'insul', SEND[0], TK[1] - 8.6, SEND[2], 'up')
emit('sender_arm', sweep(P([(SEND[0] - 1, TK[1] + 5, SEND[2]), (SEND[0] - 18, TK[1] - 3, SEND[2] + 6)]), round_section(0.2, 6)), 'brass', orient='up')
emit('sender_float', dome(2.0, 1.6, 20, 5, z0=-0.8, base=1.6), 'plastic', SEND[0] - 19, TK[1] - 4.0, SEND[2] + 6, 'up')
emit('sender_coil', tube(1.6, 1.0, 2.2, 24, z0=-1.1), 'copper', SEND[0] - 1, TK[1] + 5, SEND[2], ALONG_D)
emit('filler_neck', pipe(catmull(P([(TK[0] - 20, TK[1] + 8, 0), (40, 46, 0), (14, 50, 0), (6, 52, 0)]), 8), 2.8, 2.6, 20), 'sheet', orient='up')
FUEL = [(SEND[0], TK[1] + 11, SEND[2]), (SEND[0] + 8, TK[1] + 12, SEND[2] - 4), (128, 50, -36), (172, 50, -36), (195, 30, -44), (215, 25, -52),
        (330, 25, -52), (380, 27, -50), (430, 30, -36), (470, 34, -30), (FP[0] + 4, FP[1] - 6, FP[2] - 2), (FP[0] + 1, FP[1], FP[2]),
        (FP[0] + 2, FP[1] + 10, -16), (XB1 - 2, CAMZ + 22, -12), (FFIL[0] + 4, FFIL[1], FFIL[2]), (CARB[0] + 2, CARB[1] + 3, -6.5)]
pulse_path('fuel_line', FUEL, round_section(0.6, 12), 'fuelline', pulses=16, smooth=6)

# ================================================================== 9. the cabin: column and key, pedals, dash, 8-track, HVAC, seats, doors
SW = (322.0, 89.0, -38.0)                    # steering wheel centre, driver on -d
COLB = (392.0, 66.0, -36.0)
col = Vector((SW[0] - COLB[0], SW[1] - COLB[1])).normalized()
CU = (col.x, col.y, 0.0)
CL = Vector((SW[0] - COLB[0], SW[1] - COLB[1])).length
emit('col_tube', tube(3.4, 3.05, CL - 6, 32), 'steel', *COLB, aim(CU))
emit('col_shaft', cyl(1.1, CL, 16), 'steel', *COLB, aim(CU))
emit('col_inter', sweep(P([COLB, (430, 52, -38), (470, 44, -40), (SB[0] - 4, SB[1] + 2, SB[2])]), round_section(1.0, 12)), 'steel', orient='up')
emit('col_rag', cyl(3.4, 1.6, 24, z0=-0.8), 'rubber', 470, 44, -40, aim((1, -0.2, 0)))
emit('sw_rim', lathe([(19.5 + 1.7 * cos(tau * k / 16), 1.7 * sin(tau * k / 16)) for k in range(16)], 120), 'plastic', *SW, aim(CU))
emit('sw_core', lathe([(19.5 + 0.5 * cos(tau * k / 12), 0.5 * sin(tau * k / 12)) for k in range(12)], 120), 'steel', *SW, aim(CU))
for k, a in enumerate((0.15, pi - 0.15)):
    emit('sw_spoke_%d' % k, xf(extrude(rrect(16.0, 3.6, 1.0, 11.5, 0), 0.8, z0=-0.4), rot=Matrix.Rotation(a, 4, 'Z')), 'steel', *SW, aim(CU))
emit('sw_hub', shell_lathe([(2.0, -3.0), (6.4, -2.0), (7.0, 0.5)], 0.3, 48), 'plastic', *SW, aim(CU))
emit('horn_contact', tube(3.6, 3.0, 0.4, 32, z0=-2.4), 'brass', *SW, aim(CU))
# ignition lock on the right of the column; the key in it is the trigger
KEY = (SW[0] - col.x * 24.0, SW[1] - col.y * 24.0 + 1.6, SW[2] + 5.2)
KO_ = aim((col.x, col.y, 0.35))
emit('lock_body', tube(1.8, 1.25, 6.4, 32, z0=-6.4), 'castiron', *KEY, KO_)
emit('lock_plug', cyl(1.2, 6.2, 32, z0=-6.3), 'brass', *KEY, KO_)
for k in range(6):
    emit('tumbler_%d' % k, xf(cyl(0.17, 1.6, 10, z0=0.2), rot=Matrix.Rotation(pi / 2, 4, 'X'), loc=(0, 0, -1.0 - k * 0.92)), 'brass', *KEY, KO_)
    emit('tumbler_spring_%d' % k, xf(sweep(helix(0.13, 0.13, 0.9, 5), round_section(0.03, 5)), rot=Matrix.Rotation(-pi / 2, 4, 'X'),
                                    loc=(0, 1.85, -1.0 - k * 0.92)), 'steel', *KEY, KO_)
emit('ign_rod', sweep(P([KEY, (KEY[0] + 14, KEY[1] - 8, KEY[2] - 3), (360, 70, -32)]), round_section(0.3, 8)), 'steel', orient='up')
emit('ign_switch', box(4.0, 3.0, 2.4, 0.4, c=(360, 32, 70)), 'plastic', orient='up')
group('key', *KEY)
KR = KO_ @ Matrix.Rotation(-pi / 2, 4, 'Y')
BLADE = [(-6.2, -0.45), (-5.8, -0.8), (-5.0, -0.45), (-4.2, -0.8), (-3.4, -0.35), (-2.6, -0.8), (-1.8, -0.5), (-1.0, -0.8), (0.3, -0.8), (0.3, 0.75),
         (-5.6, 0.75), (-6.4, 0.2)]
emit('key_blade', extrude(BLADE, 0.22, z0=-0.11), 'brass', *KEY, orient=KR, parent='key')
emit('key_head', extrude(rrect(3.4, 3.4, 1.6, 2.0, 0), 0.25, holes=[circle(0.38, 16, 3.0, 0)], z0=-0.12), 'brass', *KEY, orient=KR, parent='key')
emit('key_ring', xf(lathe([(1.6 + 0.13 * cos(tau * k / 8), 0.13 * sin(tau * k / 8)) for k in range(8)], 48), rot=Matrix.Rotation(pi / 2, 4, 'X'), loc=(4.9, -1.2, 0)),
     'steel', *KEY, orient=KR, parent='key')
emit('key_fob', extrude(rrect(5.4, 2.6, 1.2, 0, 0), 0.4, holes=[circle(0.4, 12, -2.0, 0)], z0=-0.2), 'brass', *KEY,
     orient=KR @ Matrix.Translation((8.2, -3.6, 0.3)) @ Matrix.Rotation(-1.6, 4, 'Z'), parent='key')
emit('key_spare', extrude(BLADE, 0.22, z0=-0.11), 'brass', *KEY, orient=KR @ Matrix.Translation((10.0, -1.2, -0.3)) @ Matrix.Rotation(-0.9, 4, 'Z'), parent='key')
turn('key', CU, 62, drive='trigger')
# pedals, brake booster and master cylinder on the firewall, brake lines
for nm, pd, top, pad in (('brake', -36, (378, 76), (358, 40)), ('accel', -24, (380, 66), (362, 30))):
    emit('pedal_' + nm, sweep(P([(top[0], top[1], pd), ((top[0] + pad[0]) / 2 - 3, (top[1] + pad[1]) / 2, pd), (pad[0], pad[1], pd)]), rect_section(0.8, 2.2)), 'steel', orient='up')
    emit('pedal_pad_' + nm, box(1.0, 9.0 if nm == 'brake' else 5.0, 6.0 if nm == 'brake' else 12.0, 0.3, c=(pad[0] - 0.6, -pd, pad[1])), 'rubber', orient='up')
emit('booster', shell_lathe([(2.0, 0), (13.0, 0.6), (13.4, 5.0), (13.0, 9.6), (2.0, 10.2)], 0.25, 72), 'steel', 396, 72, -32, ALONG_X)
emit('booster_diaph', extrude(circle(12.6, 72), 0.25, holes=[circle(1.6, 16)], z0=5.0), 'rubber', 396, 72, -32, ALONG_X)
emit('master_cyl', tube(2.0, 1.2, 16.0, 24, z0=10.4), 'castiron', 396, 72, -32, ALONG_X)
emit('brake_res', extrude(rrect(12, 6, 1, 0, 0), 5.0, holes=[rrect(11.4, 5.4, 0.8, 0, 0)], z0=0), 'castiron', 418, 74.5, -32, 'up')
for k, (tx, td) in enumerate(((XF, 64), (XF, -64), (XR, 54), (XR, -54))):
    sg = 1 if td > 0 else -1
    wire('brakeline_%d' % k, [(420, 72, -32), (418, 40, 30 * sg), ((420 + tx) / 2, 26, (60 if tx == XR else 44) * sg), (tx + 4, RW + 6, td)], core=0.25, sheath=0.3,
         mat='steel', sheath_mat='steel')
# dashboard: instrument cluster, radio with an 8-track player, heater and A/C box, blower
CLU = (352.0, 92.0, -38.0)
FACE = aim((-1, 0.25, 0))
box_ring('cluster', rrect(40, 13, 2, 0, 0), rrect(39, 12, 1.6, 0, 0), 9, 'plastic', -4.5, FACE @ Matrix.Rotation(pi / 2, 4, 'Z'), *CLU)
for k, (gd, r) in enumerate(((-13, 4.2), (0, 6.0), (13, 4.2))):
    gp = (CLU[0] + 1.0, CLU[1], CLU[2] + gd)
    emit('gauge_face_%d' % k, extrude(circle(r, 48), 0.12, holes=[circle(0.4, 12)], z0=0), 'plastic', *gp, orient=FACE)
    emit('gauge_needle_%d' % k, xf(extrude([(0, -0.2), (r * 0.86, -0.04), (r * 0.86, 0.04), (0, 0.2)], 0.1, z0=0.2), rot=Matrix.Rotation(0.7 + k * 0.8, 4, 'Z')),
         'alu', *gp, orient=FACE)
    emit('gauge_coil_%d' % k, tube(1.5, 0.6, 1.5, 24, z0=-2.1), 'copper', *gp, orient=FACE)
    emit('gauge_magnet_%d' % k, cyl(0.6, 0.8, 16, z0=-1.9), 'ferrite', *gp, orient=FACE)
RD = (360.0, 72.0, 2.0)                       # radio and 8-track player in the centre stack
box_ring('radio', rrect(19, 6.0, 0.3, 0, 0), rrect(18.6, 5.6, 0.2, 0, 0), 20, 'steel', -20, ALONG_X, *RD)
emit('radio_pcb', box(17, 17, 0.16, c=(RD[0] - 10, -RD[2], RD[1] - 2.2)), 'pcb', orient='up')
for k in range(12):
    emit('radio_part_%d' % k, cyl(0.5 + (k % 3) * 0.2, 1.4 + (k % 2) * 0.8, 16, z0=0), 'epoxy', RD[0] - 17 + (k % 4) * 3.4, RD[1] - 2.1, RD[2] - 6 + (k // 4) * 4.2, 'up')
CART = (RD[0] - 7.0, RD[1] + 1.0, RD[2] + 1.0)              # the cartridge: one endless loop of tape on a single reel
emit('cart_shell', extrude(rrect(13.4, 10.0, 0.6, 0, 0), 2.2, holes=[rrect(12.8, 9.4, 0.4, 0, 0)], z0=-1.1), 'plastic', *CART, 'up')
group('cart_reel', CART[0] - 1.0, CART[1], CART[2])
emit('cart_tape', tube(4.2, 1.6, 1.0, 64, z0=-0.5), 'tape', CART[0] - 1.0, CART[1], CART[2], 'up', parent='cart_reel')
emit('cart_hub', extrude(gear_outline(16, 1.5), 1.2, holes=[circle(0.5, 12)], z0=-0.6), 'plastic', CART[0] - 1.0, CART[1], CART[2], 'up', parent='cart_reel')
spin('cart_reel', 0.25, 'z')
emit('cart_roller', cyl(0.5, 1.4, 16, z0=-0.7), 'rubber', CART[0] + 6.0, CART[1], CART[2] + 3.6, 'up')
emit('play_head', box(1.0, 1.6, 1.0, 0.2, c=(CART[0] + 7.0, -(CART[2] + 0.6), CART[1])), 'mumetal', orient='up')
group('capstan', CART[0] + 7.2, CART[1] - 1.0, CART[2] + 3.6)
emit('capstan', cyl(0.18, 3.2, 10, z0=-1.6), 'steel', CART[0] + 7.2, CART[1] - 1.0, CART[2] + 3.6, 'up', parent='capstan')
emit('flywheel', extrude(circle(2.4, 48), 0.5, holes=[circle(0.5, 12, 1.2 * cos(tau * q / 4), 1.2 * sin(tau * q / 4)) for q in range(4)], z0=-2.2), 'brass',
     CART[0] + 7.2, CART[1] - 1.0, CART[2] + 3.6, 'up', parent='capstan')
spin('capstan', 1.4, 'z')
emit('cart_motor', cyl(1.4, 3.0, 24, 0.2, z0=-1.5), 'steel', RD[0] - 16, RD[1] - 1.0, RD[2] - 5.0, ALONG_D)
box_ring('hvac', rrect(30, 26, 3, 380, 64), rrect(29, 25, 2.6, 380, 64), 64, 'plastic', -20, ALONG_D)
group('blower', 384, 56, 34)
emit('blower_ring', tube(7.0, 6.4, 7.0, 64, z0=-3.5), 'plastic', 384, 56, 34, 'up', parent='blower')
for k in range(32):
    emit('blower_blade_%d' % k, xf(box(1.2, 0.12, 6.6, c=(5.8, 0, 0)), rot=Matrix.Rotation(tau * k / 32 + 0.3, 4, 'Z')), 'plastic', 384, 56, 34, 'up', parent='blower')
emit('blower_motor', cyl(3.4, 6.0, 32, 0.3, z0=-9.4), 'steel', 384, 56, 34, 'up')
spin('blower', 1.6, 'z')
for k in range(12):
    emit('heater_tube_%d' % k, box(0.25, 22, 14, c=(374 + k * 0.6, 8, 66)), 'brass', orient='up')
    emit('evap_tube_%d' % k, box(0.25, 22, 14, c=(386 + k * 0.6, 8, 66)), 'alu', orient='up')
emit('dash_beam', pipe(P([(362, 80, -76), (362, 80, 76)]), 2.4, 2.1, 20), 'steel', orient='up')


# seats: the front split bench with recliners, the rear bench; frames, sinuous springs, foam
def seat(nm, x, d, half, back=True, cushion_len=52, z=38, back_lean=12):
    emit(nm + '_cframe', pipe(P([(x - cushion_len / 2, z, d - half), (x + cushion_len / 2, z + 2, d - half), (x + cushion_len / 2, z + 2, d + half),
                                 (x - cushion_len / 2, z, d + half)]), 1.1, 0.95, 12, closed=True), 'steel', orient='up')
    for k in range(6):
        sd = d - half + 2 * half * (k + 0.5) / 6
        emit(nm + '_cspring_%d' % k, sweep(catmull(P(zigzag((x - cushion_len / 2 + 2, z + 0.4, sd), (x + cushion_len / 2 - 2, z + 1.8, sd), 1.6, 8, (0, 0, 1))), 2),
                                           round_section(0.2, 6)), 'steel', orient='up')
    emit(nm + '_cfoam', box(cushion_len - 2, 2 * half - 2, 11.0, 3.0, c=(x, -d, z + 6.5)), 'seatfoam', orient='up')
    if not back:
        return
    bx0 = x - cushion_len / 2 + 2
    emit(nm + '_bframe', pipe(P([(bx0, z + 1, d - half + 1), (bx0 - back_lean, z + 54, d - half + 2), (bx0 - back_lean - 2, z + 62, d), (bx0 - back_lean, z + 54, d + half - 2),
                                 (bx0, z + 1, d + half - 1)]), 1.2, 1.05, 12), 'steel', orient='up')
    for k in range(5):
        emit(nm + '_bspring_%d' % k, sweep(catmull(P(zigzag((bx0 - 1.0 - k * 2.2, z + 6 + k * 10, d - half + 3), (bx0 - 1.0 - k * 2.2, z + 6 + k * 10, d + half - 3), 1.3,
                                                            int(half / 4), (0, 1, 0))), 2), round_section(0.18, 6)), 'steel', orient='up')
    emit(nm + '_bfoam', extrude(strip([(bx0 + 1, z + 4), (bx0 - back_lean, z + 58)], 9.0), 2 * half - 2, z0=d - half + 1), 'seatfoam', orient=ALONG_D)
    for sg in (-1, 1):
        emit(nm + '_recliner_%d' % (sg > 0), extrude(rrect(9, 11, 2, bx0 + 1, z + 1), 0.35, holes=[circle(1.0, 16, bx0 + 1, z + 1)], z0=d + sg * half - 0.17),
             'steel', orient=ALONG_D)
        emit(nm + '_recl_gear_%d' % (sg > 0), extrude(gear_outline(30, 3.0), 0.4, holes=[circle(1.0, 16)], z0=d + sg * (half + 0.5) - 0.2), 'steel', bx0 + 1, z + 1, 0, ALONG_D)
        emit(nm + '_rail_%d' % (sg > 0), extrude(rrect(2.6, 3.0, 0.4, 0, 0), 50, holes=[rrect(2.0, 2.4, 0.3, 0, 0)], z0=x - 25), 'steel', 0, 27.0, d + sg * (half - 3), ALONG_X)


for s in SIDES:
    seat('fseat_%d' % s, 300.0, s * 37.0, 25.0)
emit('armrest', box(30, 12, 8, 2.0, c=(296, 0, 56)), 'seatfoam', orient='up')
seat('rbench', 196.0, 0.0, 58.0, back=False, cushion_len=46, z=36)
emit('rbench_back', pipe(P([(176, 38, -56), (162, 92, -54), (162, 92, 54), (176, 38, 56)]), 1.2, 1.05, 12), 'steel', orient='up')
for k in range(5):
    emit('rbench_bspring_%d' % k, sweep(catmull(P(zigzag((174.5 - k * 2.4, 44 + k * 10, -52), (174.5 - k * 2.4, 44 + k * 10, 52), 1.2, 12, (0, 1, 0))), 2),
                                       round_section(0.18, 6)), 'steel', orient='up')
for s in SIDES:                              # seat belt retractors: spool, clock spring, webbing
    for k, (rx, rz, rd) in enumerate(((236.0, 30.0, 78), (150.0, 92.0, 66))):
        emit('retractor_%d%d' % (s, k), shell_lathe([(2.4, -2.6), (3.4, -2.6), (3.4, 2.6), (2.4, 2.6)], 0.25, 32), 'steel', rx, rz, s * rd, ALONG_X)
        spiral = [V(0, (0.4 + 1.8 * q / 60) * cos(q * 0.55), (0.4 + 1.8 * q / 60) * sin(q * 0.55)) for q in range(61)]
        emit('retr_spring_%d%d' % (s, k), sweep(spiral, rect_section(0.6, 0.05), up=(1, 0, 0)), 'steel', rx - 3.2, rz, s * rd, orient='up')
        emit('webbing_%d%d' % (s, k), sweep(P([(rx, rz + 3, s * rd), (rx + 30, rz + 46, s * (rd - 6)) if k == 0 else (rx + 40, rz + 10, s * (rd - 6))]),
                                           rect_section(4.8, 0.12), up=(0, -1, 0)), 'insul', orient='up')

# doors: two long doors with inner panels, side beams, window regulators, speakers, locks, hinges
DOOR = (231.0, 379.0)
for s in SIDES:
    x0, x1 = DOOR
    inner = [(x0 + 3, 30), (x1 - 3, 30), (x1 - 3, 86), (x0 + 3, 86)]
    holes = [rrect(40, 26, 4, x0 + 56, 66), rrect(32, 18, 4, x1 - 40, 58), circle(8.0, 40, x0 + 22, 44)]
    emit('dinner_%d' % s, extrude(inner, 0.35, holes=holes, z0=s * 88.0 - 0.17), 'chassis', orient=ALONG_D)
    for k, (zz0, zz1) in enumerate(((44, 50), (58, 62))):
        emit('dbeam_%d%d' % (s, k), pipe(P([(x0 + 8, zz0, s * 92), (x1 - 8, zz1, s * 92)]), 1.9, 1.6, 14), 'steel', orient='up')
    ax = x0 + 62
    for k, a in enumerate((0.5, -0.5)):
        emit('reg_arm_%d%d' % (s, k), extrude(slot(44, 1.1, ax, 70, a), 0.3, z0=s * 90 - 0.15), 'steel', orient=ALONG_D)
    emit('reg_sector_%d' % s, extrude(gear_outline(48, 8.0, a0=0.1), 0.35, holes=[circle(6.2, 40)], z0=s * 89.5 - 0.17), 'steel', ax - 14, 58, 0, ALONG_D)
    emit('reg_motor_%d' % s, cyl(2.6, 6.4, 20, 0.4, z0=-3.2), 'steel', ax - 14, 52, s * 87.5, ALONG_D)
    emit('reg_wind_%d' % s, tube(2.2, 1.3, 4.4, 20, z0=-2.2), 'copper', ax - 14, 52, s * 87.5, ALONG_D)
    spx, spz, sd = x0 + 22, 44, s * 89.0
    o = WO[s]
    emit('spk_basket_%d' % s, shell_lathe([(2.8, -3.4), (7.2, -0.8), (8.2, 0.0)], 0.12, 40), 'steel', spx, spz, sd, o)
    emit('spk_cone_%d' % s, shell_lathe([(2.2, -3.1), (7.0, -0.6)], 0.08, 40), 'plastic', spx, spz, sd, o)
    emit('spk_magnet_%d' % s, tube(4.6, 1.7, 1.6, 40, z0=-5.6), 'ferrite', spx, spz, sd, o)
    emit('spk_coil_%d' % s, tube(1.7, 1.5, 1.3, 24, z0=-4.0), 'copper', spx, spz, sd, o)
    emit('dlock_%d' % s, box(3.2, 2.4, 8.4, 0.4, c=(x0 + 4, -s * 90, 70)), 'steel', orient='up')
    emit('dlock_rod_%d' % s, sweep(P([(x0 + 4, 74, s * 90), (x0 + 16, 84, s * 89.5), (x0 + 40, 86, s * 89)]), round_section(0.26, 8)), 'steel', orient='up')
    for hz in (44, 74):
        emit('dhinge_%d_%d' % (s, hz), extrude(rrect(8, 5, 0.8, x1 - 2, hz), 0.5, z0=s * 92 - 0.25), 'steel', orient=ALONG_D)
        emit('dhinge_pin_%d_%d' % (s, hz), cyl(0.5, 6, 12, z0=-3), 'steel', x1 + 1, hz, s * 92, 'up')
    emit('dcard_%d' % s, extrude([(x0 + 4, 32), (x1 - 4, 32), (x1 - 4, 84), (x0 + 4, 84)], 0.4, holes=[circle(6.6, 40, spx, spz)], z0=s * 84 - 0.2), 'trim', orient=ALONG_D)

# ================================================================== 10. engine bay and trunk fittings: battery, lamps, wipers, spare, jack, wiring
bx, bz, bd = 510.0, 60.0, 54.0
emit('bat_case', extrude(rrect(26, 17.5, 1.0, bx, -bd), 19, holes=[rrect(25, 16.5, 0.6, bx, -bd)], z0=bz - 9.5), 'plastic', orient='up')
emit('bat_floor', extrude(rrect(25, 16.5, 0.6, bx, -bd), 0.5, z0=bz - 9.5), 'plastic', orient='up')
emit('bat_lid', extrude(rrect(26, 17.5, 1.0, bx, -bd), 1.6, z0=bz + 9.5), 'plastic', orient='up')
for c in range(6):
    cx = bx - 10.8 + c * 4.3
    if c:
        emit('bat_wall_%d' % c, box(0.2, 16.4, 17.5, c=(cx - 2.15, -bd, bz)), 'plastic', orient='up')
    for p in range(8):
        emit('bat_plate_%d%d' % (c, p), box(0.2, 14.6, 14.0, c=(cx - 1.8 + p * 0.5, -bd, bz - 1.0)), 'lead', orient='up')
    for k in (0, 1):
        emit('bat_strap_%d%d' % (c, k), box(3.8, 1.0, 0.8, 0.1, c=(cx, -bd + (5.6 if k else -5.6), bz + 6.8)), 'lead', orient='up')
for k, dz in enumerate((-5.6, 5.6)):
    emit('bat_post_%d' % k, lathe([(0, 0), (1.0, 0), (0.85, 2.3), (0, 2.3)], 20), 'lead', bx - 10.5, bz + 11.1, bd + dz, 'up')
emit('bat_tray', extrude(rrect(28, 19, 1, bx, -bd), 0.4, z0=bz - 10.1), 'sheet', orient='up')
wire('cable_pos', [(bx - 10.5, bz + 13.4, bd + 5.6), (bx - 18, bz + 10, 40), (XB0 + 10, EZ + 4, 30), ST], core=0.5, sheath=0.8)
wire('cable_neg', [(bx - 10.5, bz + 13.4, bd - 5.6), (bx - 16, 50, 30), (XB1 - 6, EZ + 8, 22)], core=0.5, sheath=0.8)
for s in SIDES:                               # quad headlamps behind the pop-up doors: reflectors, bulbs, filaments
    for k, dd in enumerate((51.0, 66.5)):
        hl = (545.0, 63.0, s * dd)
        emit('hl_reflector_%d%d' % (s, k), shell_lathe([(1.0 + 6.0 * q / 10, (1.0 + 6.0 * q / 10) ** 2 / 9.0) for q in range(11)], 0.15, 56), 'alu',
             hl[0] - 5.0, hl[1], hl[2], ALONG_X)
        emit('hl_bulb_%d%d' % (s, k), shell_lathe([(0.5, 0), (0.9, 1.1), (0.8, 2.8), (0.3, 3.2)], 0.06, 24), 'glass', hl[0] - 4.4, hl[1], hl[2], ALONG_X)
        emit('hl_filament_%d%d' % (s, k), xf(sweep(helix(0.16, 0.16, 1.0, 7), round_section(0.03, 5)), rot=Matrix.Rotation(pi / 2, 4, 'Y')), 'steel',
             hl[0] - 2.6, hl[1], hl[2] - 0.5, orient='up')
    for k in range(4):                         # tail lamps: a row of bulbs in sockets
        tl = (12.0, 64.0, s * (60 + k * 8.0))
        emit('tl_bulb_%d%d' % (s, k), shell_lathe([(0.6, 0), (1.4, 1.4), (1.2, 3.4), (0.4, 3.8)], 0.06, 24), 'glass', *tl, aim((-1, 0, 0)))
        emit('tl_socket_%d%d' % (s, k), tube(1.5, 1.05, 2.4, 24, z0=-1.6), 'brass', *tl, aim((-1, 0, 0)))
    emit('wiper_arm_%d' % s, sweep(P([(384, 95, s * 26 - 12), (380, 97, s * 30 - 12), (350, 112, s * 44 - 12)]), rect_section(0.5, 1.3)), 'steel', orient='up')
    emit('wiper_blade_%d' % s, sweep(P([(362, 106, s * 28 - 12), (342, 118, s * 62 - 12)]), rect_section(0.8, 0.5)), 'steel', orient='up')
emit('wiper_motor', cyl(3.2, 7.6, 32, 0.3, z0=-3.8), 'steel', 392, 88, 40, ALONG_D)
emit('wiper_link', sweep(P([(392, 90, 36), (386, 93, 14), (386, 93, -38)]), rect_section(0.6, 1.4)), 'steel', orient='up')
for k, r0 in enumerate((0.75, 0.6, 0.45, 0.3)):          # power antenna, retracted
    emit('antenna_%d' % k, tube(r0, r0 - 0.08, 52, 16, z0=36 + k * 0.5), 'steel', 405, 0, 84, 'up')
emit('antenna_motor', cyl(3.2, 9.0, 28, 0.4, z0=26), 'steel', 405, 0, 80, 'up')
SP = (62.0, 56.0, 0.0)                         # spare wheel lying in the trunk, jack beside it
emit('spare_tyre', shell_lathe([(19.4, -8.0), (23, -9.0), (32.0, -8.4), (33.2, -5.0), (33.2, 5.0), (32.0, 8.4), (23, 9.0), (19.4, 8.0)], 0.9, 112), 'tyre', *SP, 'up')
emit('spare_belt', tube(31.6, 31.4, 15.0, 112, z0=-7.5), 'belt', *SP, 'up')
emit('spare_rim', shell_lathe([(19.6, -8.4), (19.0, -5.0), (16.0, -3.6), (16.0, 3.6), (19.0, 5.0), (19.6, 8.4)], 0.35, 112), 'steel', *SP, 'up')
emit('spare_disc', extrude(circle(16.2, 112), 0.4, holes=[circle(3.0, 24)] + [circle(1.4, 16, 10.8 * cos(tau * k / 8), 10.8 * sin(tau * k / 8)) for k in range(8)], z0=0),
     'steel', *SP, 'up')
for k, a in enumerate((0.5, -0.5)):
    for q, side in enumerate((-1, 1)):
        emit('jack_arm_%d%d' % (k, q), extrude(slot(10, 0.8, 0, 0, a * side), 1.3, z0=-0.65), 'steel', 64, 52 + k * 3, 52 + side * 3.2, ALONG_D)
emit('jack_screw', cyl(0.55, 14, 12, z0=-7), 'steel', 64, 53.5, 52, ALONG_D)
for s in SIDES:
    emit('trunk_hinge_%d' % s, sweep(catmull(P([(120, 98, s * 52), (112, 88, s * 52), (98, 84, s * 52), (86, 94, s * 52)]), 6), rect_section(1.1, 2.8)), 'steel', orient='up')
emit('trunk_torsion', sweep(P([(116, 94, -58), (116, 94, 58)]), round_section(0.5, 8)), 'steel', orient='up')
emit('trunk_latch', box(5, 4, 3, 0.5, c=(12, 0, 86)), 'steel', orient='up')
HARN = [[(bx - 4, bz + 14, bd), (500, 72, 30), (440, 82, 30), (396, 84, 20), (370, 80, 0), (356, 84, -30)],
        [(370, 80, 0), (370, 34, 70), (300, 28, 76), (200, 30, 78), (130, 52, 74), (40, 62, 70), (14, 64, 68)],
        [(500, 72, 30), (535, 66, 44), (540, 63, 66)], [(500, 72, 30), (520, 70, -20), (540, 63, -66)],
        [(370, 80, 0), (372, 34, -70)], [(130, 52, 74), (60, 70, 0), (14, 64, -68)],
        [(XB1 - 2, EZ + 30, 14), (XB0 + 8, EZ + 30, 14), (XB0 - 4, EZ + 24, 4)]]
for k, h in enumerate(HARN):
    wire('harness_%d' % k, h, core=0.24, sheath=0.7)

# ================================================================== 11. where the camera looks
R2 = [c for c in CYLS if c[0] == 2][0]
anchor('trigger', *KEY, frame_cm=19.32)                   # the ignition lock and key fill the opening close-up
anchor('heart', PINS[1] - 2, EZ + 10, 0)
close(*at(R2[2], R2[3], R2[4], DECK + 6, 1.5), frame_cm=38.64)   # valves, springs, rockers and a spark plug
close(XF, RW + 4, TRK['f'] - 8, frame_cm=50.23)           # front brake disc and caliper
close(DIST[0], DIST[1] + 5, DIST[2], frame_cm=34.78)      # distributor rotor and cap
close(CARB[0], CARB[1] + 6, 0)                            # carburettor under the air cleaner
close(XP, TXZ, 0)                                         # planetary gear sets
close(XR + 4, RW, 0)                                      # ring and pinion
close(XF - 3, 36, 56, frame_cm=50.23)                     # front coil spring and shock
close(bx, bz, bd)                                         # battery plates
close(300, 40, 37)                                        # seat springs
close(CART[0], CART[1], CART[2])                          # 8-track cartridge and capstan
close(SEND[0] - 8, TK[1], SEND[2])                        # fuel sender in the tank
close(MUF[0], MUF[1], MUF[2])                             # muffler internals
inside((PINS[1], EZ + 12, 0), (330, 86, -30))
