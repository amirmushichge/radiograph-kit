"""Example 1: a pocket tape player (fictional, no brand). Episode 001 of Radiograph, ported to the kit.

World of this model: x right, z up, d toward the viewer, centimetres. The cassette's long axis runs up the body.
Built with the transport engaged; the head plate and pinch arm are moved out by `released` drives at rest.
"""
import random
from math import atan2, hypot, sin, cos
import bmesh
from rg import *

random.seed(11)
meta('Pocket tape player', stand=None, sound='tape', size_hint_cm=15.2)

# ------------------------------------------------------------------ layout
W, H, D = 9.2, 15.2, 3.2
CX, CZ = -0.9, 0.1            # cassette centre; its long axis runs up the body


def C(u, v):
    """Standard cassette coordinates (tape opening at -v) -> world (x, z)."""
    return (CX - v, CZ + u)


def Cp(pts):
    return [C(u, v) for u, v in pts]


HUB_A, HUB_B = (-2.125, 0.2), (2.125, 0.2)      # supply (lower), take-up (upper)
A, B = C(*HUB_A), C(*HUB_B)
R_A, R_B = 1.95, 1.45                           # tape pack radii, mid-side
TAPE_V = -2.9
CAP = (1.9, TAPE_V + 0.1)                       # capstan, standard coords
F = C(*CAP)                                     # flywheel axis
M = (2.95, -6.0)                                # motor axis
PLAY_TRAVEL = 0.45

# ------------------------------------------------------------------ shell
emit('shell_ring', extrude(rrect(W, H, 0.9, seg=20), D, holes=[rrect(W - 0.3, H - 0.3, 0.76, seg=20)], z0=-D / 2), 'shell', tags=('ext',))
emit('shell_back', extrude(rrect(W - 0.24, H - 0.24, 0.78, seg=20), 0.14, z0=-D / 2), 'shell', tags=('ext',))
emit('shell_front', extrude(rrect(W - 0.24, H - 0.24, 0.78, seg=20), 0.14,
                            holes=[rrect(6.9, 10.6, 0.4, CX, CZ, seg=12), circle(0.17, 20, 3.55, 6.55)], z0=D / 2 - 0.14), 'shell', tags=('ext',))
WIN = rrect(3.3, 6.6, 0.3, A[0], CZ, seg=10)
emit('door', extrude(rrect(6.8, 10.5, 0.36, CX, CZ, seg=12), 0.2, holes=[WIN], z0=D / 2 - 0.2), 'shell', tags=('ext',))
emit('door_glass', extrude(rrect(3.42, 6.72, 0.33, A[0], CZ, seg=10), 0.06, z0=D / 2 - 0.17), 'acrylic', tags=('ext', 'glass'))
for i in range(8):
    emit('rib_%d' % i, box(4.6, 0.085, 0.07, 0.025, c=(-1.6, -5.52 - i * 0.215, D / 2 + 0.02)), 'shell', tags=('ext',))
for i, zz in enumerate((-4.0, 4.2)):            # door hinge knuckles on the left edge
    emit('hinge_%d' % i, cyl(0.09, 0.9, 14), 'steel', CX - 3.36, zz - 0.45, 1.3, 'up')

# case screws in bosses
for i, (sx, sz) in enumerate(((-4.05, 7.05), (4.05, 7.05), (-4.05, -7.05), (4.05, -7.05))):
    emit('boss_%d' % i, tube(0.25, 0.11, 2.6, 20, z0=-1.46), 'plastic', sx, sz)
    screw('case_screw_%d' % i, sx, sz, -1.58, 1.5)

# ------------------------------------------------------------------ keys (right edge)
KEYS = dict(stop=(-1.05, 0.95), play=(0.35, 1.25), ff=(1.75, 0.95), rew=(2.9, 0.95))
for kname, (kz, kh) in KEYS.items():
    group('key_' + kname, 4.6, kz, 0.3)
    emit('keycap_' + kname, box(0.46, kh, 1.0, 0.07, 3, c=(4.8, kz, 0.3)), 'keycap', parent='key_' + kname, tags=('ext',))
    emit('keystem_' + kname, box(0.95, 0.3, 0.26, 0.03, c=(4.12, kz, 0.3)), 'plastic', parent='key_' + kname)
    # steel lever riveted to the stem, reaching in toward the latch
    lev = rrect(1.5, 0.2, 0.06, 3.45, kz - 0.28)
    emit('keylever_' + kname, extrude(lev, 0.05, holes=[circle(0.045, 10, 2.85, kz - 0.28), circle(0.045, 10, 3.9, kz - 0.28)], z0=0.12),
         'steel', parent='key_' + kname)
    emit('keypin_' + kname, cyl(0.035, 0.9, 8), 'steel', 3.15, kz + 0.3, 0.3, 'right')
    spring('keyspring_' + kname, 3.2, kz + 0.3, 0.3, 0.085, 0.085, 0.62, 7, 0.016, 'right')
# latch bar with one window per key
bar_holes = [rrect(0.09, 0.34, 0.02, 4.24, kz + 0.02) for kz, _ in KEYS.values()]
emit('latch_bar', extrude(rrect(0.2, 5.4, 0.05, 4.24, 0.95), 0.05, holes=bar_holes, z0=0.52), 'steel')
spring('latch_spring', 4.24, 3.72, 0.545, 0.07, 0.07, 0.55, 6, 0.015, 'up')

# ------------------------------------------------------------------ chassis plate
ch_holes = [rrect(7.6, 1.5, 0.15, 0, 6.3), rrect(5.4, 1.7, 0.15, -1.45, -6.2), circle(1.04, 48, *M),
            circle(0.3, 24, *A), circle(0.3, 24, *B), circle(0.22, 20, *F),
            slot(1.6, 0.2, -3.6, 0.1, pi / 2), circle(0.3, 24, -3.5, 3.9), circle(0.3, 24, -3.5, -3.7),
            circle(0.26, 20, 0.95, -0.35), slot(0.9, 0.16, 1.2, -3.9, 0.0), slot(1.2, 0.14, 3.3, -2.9, pi / 2),
            circle(0.2, 16, -2.6, 4.75), circle(0.2, 16, 0.6, 4.75), circle(0.16, 16, 3.6, 4.6), circle(0.16, 16, 3.6, -4.2)]
emit('chassis', extrude(rrect(8.6, 14.5, 0.5, seg=10), 0.08, holes=ch_holes, z0=-0.15), 'chassis')
for i, (sx, sz) in enumerate(((-4.0, 5.2), (4.0, 5.2), (-4.0, -4.6), (1.55, -4.75))):
    screw('chassis_screw_%d' % i, sx, sz, -0.02, 0.9, r=0.06, head=0.14, head_h=0.07, flip=True)
    emit('chassis_post_%d' % i, tube(0.16, 0.07, 1.2, 12, z0=-1.42), 'plastic', sx, sz)

# ------------------------------------------------------------------ cassette
plate_holes = [circle(0.56, 40, *HUB_A), circle(0.56, 40, *HUB_B), rrect(2.3, 1.2, 0.22, 0, 0.2, seg=6),
               circle(0.3, 20, 1.9, CAP[1]), circle(0.3, 20, -1.9, CAP[1]), circle(0.19, 16, 3.3, -2.15), circle(0.19, 16, -3.3, -2.15)]
for nm, d0 in (('back', 0.15), ('front', 0.93)):
    emit('cas_plate_' + nm, extrude(Cp(rrect(10.04, 6.38, 0.28, seg=10)), 0.12, holes=[Cp(h) for h in plate_holes], z0=d0), 'plastic')
walls = [(0, 3.12, 10.04, 0.14), (-4.95, 0, 0.14, 6.1), (4.95, 0, 0.14, 6.1),
         (-4.28, -3.12, 1.47, 0.14), (-1.0, -3.12, 0.5, 0.14), (1.0, -3.12, 0.5, 0.14), (4.28, -3.12, 1.47, 0.14),
         (-2.72, -3.12, 0.24, 0.14), (2.72, -3.12, 0.24, 0.14)]
for i, (u, v, su, sv) in enumerate(walls):
    emit('cas_wall_%d' % i, extrude(Cp(rrect(su, sv, 0.03, u, v, seg=2)), 0.68, z0=0.26), 'plastic')
for i, (u, v) in enumerate(((-4.62, 2.75), (4.62, 2.75), (-3.75, -2.3), (3.75, -2.3), (0, -1.95))):
    sx, sz = C(u, v)
    screw('cas_screw_%d' % i, sx, sz, 1.06, 0.72, r=0.055, head=0.13, head_h=0.06, flip=True)
    emit('cas_boss_%d' % i, tube(0.15, 0.06, 0.66, 12, z0=0.27), 'plastic', sx, sz)

for nm, hub, rp in (('A', A, R_A), ('B', B, R_B)):
    g = 'reel' + nm
    group(g, hub[0], hub[1], 0.6)
    emit('hub_' + nm, tube(1.1, 0.56, 0.42, 64, z0=0.39), 'plastic', *hub, parent=g)
    for k in range(6):                                              # drive teeth inside the hub
        a = tau * k / 6
        emit('hubtooth_%s%d' % (nm, k), extrude(geo.poly_xf(rrect(0.2, 0.13, 0.02, 0.5, 0), ang=a), 0.42, z0=0.39), 'plastic', *hub, parent=g)
    emit('pack_' + nm, tube(rp, 1.085, 0.381, 96, z0=0.4095), 'tape', *hub, parent=g, tags=('tape',))
    kid = [sector(1.27, 1.86, tau * k / 3 + 0.3, tau * k / 3 + 1.75, 16) for k in range(3)]
    dots = [circle(0.1, 12, 1.56 * cos(tau * k / 3 + 2.04), 1.56 * sin(tau * k / 3 + 2.04)) for k in range(3)]
    for side, d0 in (('b', 0.335), ('f', 0.83)):
        emit('flange_%s%s' % (nm, side), extrude(circle(2.08, 96), 0.035, holes=[circle(0.56, 40)] + kid + dots, z0=d0), 'alu', *hub, parent=g)
    # spindle: shaft, three-wing driver, gear and slip clutch behind the chassis
    emit('spindle_' + nm, cyl(0.12, 1.75, 14, z0=-0.72), 'steel', *hub, parent=g)
    for k in range(3):
        emit('driver_%s%d' % (nm, k), extrude(geo.poly_xf(rrect(0.36, 0.1, 0.03, 0.3, 0), ang=tau * k / 3 + 0.5), 0.6, z0=0.3), 'plastic', *hub, parent=g)
    emit('spindle_cap_' + nm, dome(0.13, 0.1, 14, 4, z0=1.03), 'plastic', *hub, parent=g)
    emit('clutch_' + nm, tube(0.42, 0.13, 0.05, 28, z0=-0.3), 'felt', *hub, parent=g)
    spring('clutch_spring_' + nm, hub[0], hub[1], -0.25, 0.26, 0.2, 0.2, 3.5, 0.016, parent=g)

# tape strand: supply pack -> roller -> across the heads -> roller -> take-up pack
ROLL_L, ROLL_R = (-4.3, -2.6), (4.3, -2.6)
strand = wrap_path([(HUB_A, R_A, 1), (ROLL_L, 0.3, 1), (ROLL_R, 0.3, 1), (HUB_B, R_B, 1)], per_rad=14, straight_step=0.4)
emit('tape_strand', sweep([(x, z, 0.6) for x, z in Cp(strand)], rect_section(0.381, 0.022), up=(0, 0, 1)), 'tape', tags=('tape', 'accent'))
for i, r in enumerate((ROLL_L, ROLL_R)):
    emit('roller_%d' % i, tube(0.29, 0.085, 0.42, 20, z0=0.39), 'plastic', *C(*r))
    emit('roller_pin_%d' % i, cyl(0.075, 0.7, 10, z0=0.25), 'steel', *C(*r))
for i, u in enumerate((-0.62, 0.62)):                               # guide posts either side of the head
    emit('guide_%d' % i, cyl(0.07, 0.68, 10, z0=0.26), 'plastic', *C(u, -2.72))
emit('pad', extrude(Cp(rrect(0.52, 0.2, 0.04, 0, TAPE_V + 0.115)), 0.34, z0=0.43), 'felt')
pad_spring = [C(1.35 * t, -2.25 - 0.42 * (1 - t * t)) for t in [k / 10 - 1 for k in range(21)]]
emit('pad_spring', sweep([(x, z, 0.6) for x, z in pad_spring], rect_section(0.3, 0.018), up=(0, 0, 1)), 'bronze')
emit('shield', extrude(Cp(rrect(1.3, 0.045, 0.01, 0, -2.42)), 0.5, z0=0.35), 'mumetal')

# ------------------------------------------------------------------ transport: head plate (built engaged)
group('headplate', 0, 0)
hp_holes = [slot(0.55, 0.1, -3.0, -4.15, pi / 2), slot(0.55, 0.1, 3.0, -4.2, pi / 2), circle(0.16, 14, -1.5, -4.2),
            circle(0.16, 14, 0.9, -4.45), rrect(0.5, 0.3, 0.05, -2.2, -4.2), circle(0.1, 10, 0, -4.35)]
emit('head_plate', extrude(Cp(rrect(7.2, 1.45, 0.16, 0, -4.05, seg=5)), 0.06, holes=[Cp(h) for h in hp_holes], z0=-0.04), 'steel', parent='headplate')
# record / play head: a hollow mu-metal can, two stacked channels inside
HV = TAPE_V - 0.42
emit('head_shell', extrude(Cp(rrect(0.96, 0.8, 0.16, 0, HV, seg=6)), 0.82, holes=[Cp(rrect(0.84, 0.68, 0.11, 0, HV, seg=6))], z0=0.19), 'mumetal', parent='headplate')
for nm, d0 in (('a', 0.19), ('b', 0.97)):
    emit('head_cap_' + nm, extrude(Cp(rrect(0.9, 0.74, 0.13, 0, HV, seg=6)), 0.04, z0=d0), 'mumetal', parent='headplate')
for ch, dc in enumerate((0.42, 0.78)):
    for s in (-1, 1):
        emit('head_core_%d%d' % (ch, s), extrude(Cp(rrect(0.07, 0.5, 0.01, s * 0.2, HV + 0.06)), 0.1, z0=dc - 0.05), 'iron', parent='headplate')
        cx_, cz_ = C(s * 0.2, HV - 0.12)
        emit('head_coil_%d%d' % (ch, s), tube(0.12, 0.055, 0.28, 12), 'copper', cx_ - 0.14, cz_, dc, 'right', parent='headplate')
    emit('head_gap_%d' % ch, extrude(Cp(rrect(0.33, 0.07, 0.01, 0, HV + 0.3)), 0.1, z0=dc - 0.05), 'iron', parent='headplate')
emit('head_bracket', extrude(Cp(rrect(1.9, 0.5, 0.06, 0, HV - 0.42)), 0.05, holes=[Cp(circle(0.07, 10, -0.75, HV - 0.42)), Cp(circle(0.07, 10, 0.75, HV - 0.42))], z0=0.16), 'steel', parent='headplate')
for i, u in enumerate((-0.75, 0.75)):
    sx, sz = C(u, HV - 0.42)
    screw('head_screw_%d' % i, sx, sz, 0.75, 0.74, r=0.05, head=0.11, head_h=0.06, flip=True, parent='headplate')
    emit('head_standoff_%d' % i, tube(0.1, 0.055, 0.17, 10, z0=-0.02), 'brass', sx, sz, parent='headplate')
spring('azimuth_spring', *C(0.75, HV - 0.42), 0.22, 0.105, 0.105, 0.44, 5.5, 0.017, parent='headplate')
# erase head
EV = TAPE_V - 0.3
emit('erase_body', extrude(Cp(rrect(0.42, 0.56, 0.08, -3.22, EV, seg=4)), 0.6, z0=0.3), 'epoxy', parent='headplate')
emit('erase_core', extrude(Cp(rrect(0.16, 0.34, 0.02, -3.22, EV + 0.08)), 0.36, z0=0.42), 'ferrite', parent='headplate')
ex, ez = C(-3.22, EV - 0.12)
emit('erase_coil', tube(0.11, 0.05, 0.2, 10), 'copper', ex - 0.1, ez, 0.6, 'right', parent='headplate')
emit('erase_post', cyl(0.06, 0.4, 8, z0=-0.02), 'steel', *C(-3.22, EV - 0.2), parent='headplate')
emit('tape_guide', extrude(Cp(rrect(0.1, 0.34, 0.02, -1.6, TAPE_V - 0.12)), 0.5, z0=0.35), 'steel', parent='headplate')
for i, u in enumerate((-3.0, 3.0)):                                 # plate guide pins fixed to the chassis
    emit('plate_pin_%d' % i, cyl(0.085, 0.3, 10, z0=-0.1), 'steel', *C(u, -4.15 if u < 0 else -4.2))
spring('plate_spring', *C(-1.5, -4.2), 0.06, 0.07, 0.07, 0.9, 9, 0.014, 'right')

# pinch roller on its arm (built engaged; pivots on the chassis)
PIV = (3.5, -4.25)
PIN = (CAP[0], TAPE_V - 0.57)
group('pinch', *C(*PIV), 0.6)
ang = atan2(PIN[1] - PIV[1], PIN[0] - PIV[0])
L = hypot(PIN[0] - PIV[0], PIN[1] - PIV[1])
mid = ((PIV[0] + PIN[0]) / 2, (PIV[1] + PIN[1]) / 2)
for nm, d0 in (('b', 0.2), ('f', 0.96)):
    arm = slot(L, 0.2, mid[0], mid[1], ang)
    emit('pinch_arm_' + nm, extrude(Cp(arm), 0.05, holes=[Cp(circle(0.065, 10, *PIV)), Cp(circle(0.065, 10, *PIN))], z0=d0), 'steel', parent='pinch')
group('pinch_roller', *C(*PIN), 0.6, parent='pinch')
emit('pinch_rubber', tube(0.55, 0.15, 0.68, 56, z0=0.26), 'rubber', *C(*PIN), parent='pinch_roller')
emit('pinch_sleeve', tube(0.14, 0.07, 0.72, 16, z0=0.24), 'brass', *C(*PIN), parent='pinch_roller')
emit('pinch_pin', cyl(0.06, 0.86, 10, z0=0.17), 'steel', *C(*PIN), parent='pinch')
emit('pinch_pivot', cyl(0.06, 1.2, 10, z0=-0.1), 'steel', *C(*PIV))
spring('pinch_spring', *C(*PIV), 0.3, 0.15, 0.15, 0.36, 4.5, 0.02)

# ------------------------------------------------------------------ capstan, flywheel, gear train
group('flywheel', F[0], F[1], 0.0)
emit('capstan', cyl(0.1, 2.12, 16, z0=-1.06), 'steel', *F, parent='flywheel')
fw_holes = [circle(0.29, 24, 0.8 * cos(tau * k / 5), 0.8 * sin(tau * k / 5)) for k in range(5)]
emit('fly_disc', extrude(circle(1.3, 96), 0.13, holes=fw_holes, z0=-0.8), 'brass', *F, parent='flywheel')
emit('fly_rim', lathe([(1.24, -0.96), (1.5, -0.96), (1.5, -0.8), (1.41, -0.72), (1.5, -0.64), (1.5, -0.5), (1.24, -0.5)], 96), 'brass', *F, parent='flywheel')
emit('fly_boss', tube(0.3, 0.085, 0.34, 24, z0=-1.0), 'brass', *F, parent='flywheel')
NP, NI, NB, MOD = 12, 34, 40, 0.05
phi = atan2(B[1] - F[1], B[0] - F[0])
emit('pinion', extrude(gear_outline(NP, MOD * NP / 2, a0=phi - pi / NP), 0.2, holes=[circle(0.085, 12)], z0=-0.48), 'gear', *F, parent='flywheel')
emit('capstan_bush', tube(0.2, 0.115, 0.3, 16, z0=-0.2), 'bronze', *F)
# thrust bridge behind the flywheel
emit('thrust_bridge', extrude(slot(3.5, 0.24, F[0], F[1], 0.5), 0.06, holes=[circle(0.07, 10, *F)], z0=-1.14), 'steel')
for i, s in enumerate((-1, 1)):
    px, pz = F[0] + s * 1.75 * cos(0.5), F[1] + s * 1.75 * sin(0.5)
    emit('bridge_post_%d' % i, tube(0.12, 0.05, 0.96, 12, z0=-1.1), 'brass', px, pz)
    screw('bridge_screw_%d' % i, px, pz, -1.2, 0.7, r=0.045, head=0.11, head_h=0.06)

IC = (F[0] + (MOD * (NP + NI) / 2) * cos(phi), F[1] + (MOD * (NP + NI) / 2) * sin(phi))
group('idler', IC[0], IC[1], 0.0)
id_holes = [circle(0.07, 12)] + [sector(0.28, 0.62, tau * k / 4 + 0.25, tau * k / 4 + tau / 4 - 0.25, 8) for k in range(4)]
emit('idler_gear', extrude(gear_outline(NI, MOD * NI / 2, a0=phi + pi), 0.16, holes=id_holes, z0=-0.46), 'gear', *IC, parent='idler')
emit('idler_pin', cyl(0.06, 0.5, 10, z0=-0.55), 'steel', *IC)
for nm, hub, a0 in (('A', A, 0.3), ('B', B, phi + pi - pi / NB)):
    g_holes = [circle(0.105, 14)] + [circle(0.17, 14, 0.62 * cos(tau * k / 6), 0.62 * sin(tau * k / 6)) for k in range(6)]
    emit('reel_gear_' + nm, extrude(gear_outline(NB, MOD * NB / 2, a0=a0), 0.16, holes=g_holes, z0=-0.46), 'gear', *hub, parent='reel' + nm)
# parked fast-wind idler between the reel gears, and a brake lever
FW = (A[0] + 1.35, (A[1] + B[1]) / 2)
emit('wind_idler', extrude(gear_outline(16, MOD * 8, a0=0.1), 0.16, holes=[circle(0.06, 10)], z0=-0.46), 'gear', *FW)
emit('wind_arm', extrude(slot(1.9, 0.14, FW[0] + 0.85, FW[1], 0.0), 0.05, holes=[circle(0.05, 8, *FW), circle(0.06, 8, FW[0] + 1.7, FW[1])], z0=-0.62), 'steel')

# ------------------------------------------------------------------ motor and belt
emit('motor_can', tube(1.0, 0.945, 1.7, 72, z0=-0.4), 'steel', *M)
emit('motor_end_b', extrude(circle(0.97, 64), 0.05, holes=[circle(0.13, 14)], z0=-0.4), 'steel', *M)
emit('motor_end_f', extrude(circle(0.97, 64), 0.12, holes=[circle(0.09, 12), rrect(0.2, 0.34, 0.03, 0, 0.6), rrect(0.2, 0.34, 0.03, 0, -0.6)], z0=1.2), 'plastic', *M)
for i, a in enumerate((0.0, pi)):
    emit('magnet_%d' % i, extrude(sector(0.73, 0.94, a - 1.05, a + 1.05, 20), 1.15, z0=-0.2), 'magnet', *M)
group('rotor', M[0], M[1], 0.0)
emit('rotor_shaft', cyl(0.05, 2.5, 10, z0=-1.02), 'steel', *M, parent='rotor')
emit('rotor_core', cyl(0.2, 0.9, 20, z0=-0.08), 'lam', *M, parent='rotor')
for k in range(3):
    a = tau * k / 3 + 0.2
    emit('rotor_neck_%d' % k, extrude(geo.poly_xf(rrect(0.42, 0.15, 0.0, 0.38, 0), ang=a), 0.9, z0=-0.08), 'lam', *M, parent='rotor')
    emit('rotor_shoe_%d' % k, extrude(sector(0.55, 0.69, a - 0.82, a + 0.82, 16), 0.9, z0=-0.08), 'lam', *M, parent='rotor')
    coil = box(0.26, 0.5, 1.12, 0.1, 3)
    bmesh.ops.transform(coil, matrix=Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((0.38, 0, 0.37)), verts=coil.verts[:])
    emit('rotor_coil_%d' % k, coil, 'winding', *M, parent='rotor')
    seg = sector(0.09, 0.17, a + 0.12, a + tau / 3 - 0.12, 8)
    emit('commutator_%d' % k, extrude(seg, 0.24, z0=0.92), 'copper', *M, parent='rotor')
emit('pulley', lathe([(0.042, -0.88), (0.3, -0.88), (0.3, -0.8), (0.2, -0.72), (0.3, -0.64), (0.3, -0.58), (0.042, -0.58)], 28), 'brass', *M, parent='rotor')
for i, s in enumerate((-1, 1)):
    emit('brush_%d' % i, extrude(rrect(0.07, 0.42, 0.01, 0, s * 0.4), 0.14, z0=0.97), 'bronze', *M)
    emit('brush_tab_%d' % i, extrude(rrect(0.12, 0.3, 0.02, 0, s * 0.72), 0.3, z0=1.22), 'brass', *M)
for i, a in enumerate((0.9, 0.9 + pi)):
    mx, mz = M[0] + 1.22 * cos(a), M[1] + 1.22 * sin(a)
    emit('motor_grommet_%d' % i, tube(0.2, 0.08, 0.3, 16, z0=-0.3), 'rubber', mx, mz)
    screw('motor_screw_%d' % i, mx, mz, 0.05, 0.6, r=0.05, head=0.12, head_h=0.06, flip=True)
for i, a in enumerate((0.9, 0.9 + pi)):
    mx, mz = M[0] + 1.16 * cos(a), M[1] + 1.16 * sin(a)
    emit('motor_lug_%d' % i, extrude(slot(0.36, 0.2, mx, mz, a), 0.05, holes=[circle(0.06, 10, M[0] + 1.22 * cos(a), M[1] + 1.22 * sin(a))], z0=-0.22), 'steel')
belt = wrap_path([(M, 0.215, 1), (F, 1.425, 1)], closed=True, per_rad=12, straight_step=0.35)
emit('belt', sweep([(x, z, -0.72) for x, z in belt], rect_section(0.075, 0.07), closed=True, up=(0, 0, 1)), 'belt', tags=('belt',))

# ------------------------------------------------------------------ battery bay (one AA, plus toward the motor)
BX0, BZ = -3.97, -6.2
emit('aa_can', tube(0.71, 0.684, 4.86, 40, z0=0.05), 'steel', BX0, BZ, 0, 'right')
emit('aa_neg', cyl(0.6, 0.06, 28), 'steel', BX0, BZ, 0, 'right')
emit('aa_pos', lathe([(0, 4.9), (0.7, 4.9), (0.7, 4.95), (0.29, 4.95), (0.27, 5.08), (0, 5.08)], 28), 'steel', BX0, BZ, 0, 'right')
emit('aa_cathode', tube(0.676, 0.47, 4.2, 40, z0=0.5), 'cathode', BX0, BZ, 0, 'right')
emit('aa_anode', cyl(0.44, 3.9, 32, z0=0.6), 'anode', BX0, BZ, 0, 'right')
emit('aa_nail', lathe([(0, 0.07), (0.24, 0.07), (0.24, 0.12), (0.07, 0.12), (0.07, 3.3), (0.03, 3.45), (0, 3.45)], 12), 'brass', BX0, BZ, 0, 'right')
emit('aa_seal', tube(0.67, 0.09, 0.26, 28, z0=0.14), 'plastic', BX0, BZ, 0, 'right')
spring('batt_spring', BX0 - 0.5, BZ, 0, 0.46, 0.2, 0.5, 4.5, 0.03, 'right')
emit('batt_neg_plate', box(0.05, 1.05, 0.9, c=(BX0 - 0.53, BZ, 0)), 'brass')
emit('batt_pos_plate', extrude(rrect(0.06, 0.9, 0.02, 1.16, BZ), 0.7, z0=-0.35), 'brass')
emit('bay_wall_top', extrude(rrect(5.75, 0.08, 0.02, -1.5, -5.3), 1.5, z0=-0.75), 'plastic')
emit('bay_wall_right', extrude(rrect(0.08, 1.8, 0.02, 1.34, -6.2), 1.5, z0=-0.75), 'plastic')

# ------------------------------------------------------------------ top board
PZ, PD = 6.3, -0.55                      # board centre height, board back face depth
TOPD = PD + 0.1                          # component side
pcb_holes = [circle(0.1, 10, -3.72, 6.95), circle(0.1, 10, 3.72, 5.65), circle(0.1, 10, 3.72, 6.95)]
emit('pcb', extrude(rrect(7.9, 1.72, 0.1, 0, PZ, seg=4), 0.1, holes=pcb_holes, z0=PD), 'pcb')

pads = []          # (x, z) of soldered joints
traces = []        # polylines on the board


def ic(name, x, z, n=8, pitch=0.127, bw=0.42, vertical=False):
    L = n * pitch + 0.1
    sx, sz = (bw, L) if vertical else (L, bw)
    emit(name + '_body', box(sx, sz, 0.16, 0.02, c=(x, z, TOPD + 0.1)), 'epoxy')
    emit(name + '_paddle', box(sx * 0.42, sz * 0.5, 0.015, c=(x, z, TOPD + 0.08)), 'copper')
    emit(name + '_die', box(0.16, 0.14, 0.03, c=(x, z, TOPD + 0.1)), 'ceramic')
    out = []
    for k in range(n):
        t = (k - (n - 1) / 2) * pitch
        for s in (-1, 1):
            px, pz = (x + s * (bw / 2 + 0.1), z + t) if vertical else (x + t, z + s * (bw / 2 + 0.1))
            lx, lz = (0.24, 0.05) if vertical else (0.05, 0.24)
            emit('%s_lead_%d%d' % (name, k, s), box(lx, lz, 0.025, c=(px, pz, TOPD + 0.03)), 'copper')
            ex, ez = (x + s * (bw / 2 + 0.2), z + t) if vertical else (x + t, z + s * (bw / 2 + 0.2))
            out.append((ex, ez))
    return out


def ecap(name, x, z, r=0.26, h=0.6):
    emit(name + '_can', tube(r, r - 0.014, h, 28, z0=TOPD), 'alu', x, z)
    emit(name + '_top', cyl(r - 0.005, 0.014, 24, z0=TOPD + h - 0.014), 'alu', x, z)
    emit(name + '_roll', tube(r - 0.035, 0.05, h - 0.12, 24, z0=TOPD + 0.07), 'foil', x, z)
    emit(name + '_bung', cyl(r - 0.02, 0.06, 20, z0=TOPD + 0.005), 'rubber', x, z)
    for s in (-1, 1):
        emit('%s_leg%d' % (name, s), cyl(0.024, 0.3, 6, z0=PD - 0.08), 'copper', x + s * r * 0.4, z)
        pads.append((x + s * r * 0.4, z))


def resistor(name, x, z, vertical=False, L=0.52):
    prof = [(0, 0), (0.06, 0), (0.08, 0.02), (0.08, 0.1), (0.062, 0.13), (0.062, L - 0.13), (0.08, L - 0.1), (0.08, L - 0.02), (0.06, L), (0, L)]
    ori = 'up' if vertical else 'right'
    x0, z0 = (x, z - L / 2) if vertical else (x - L / 2, z)
    emit(name + '_body', lathe(prof, 12), 'ceramic', x0, z0, TOPD + 0.09, ori)
    for i, t in enumerate((0.01, L - 0.11)):
        cap = tube(0.086, 0.06, 0.1, 12, z0=t)
        emit('%s_cap%d' % (name, i), cap, 'steel', x0, z0, TOPD + 0.09, ori)
    span = L + 0.36
    lx0, lz0 = (x, z - span / 2) if vertical else (x - span / 2, z)
    emit(name + '_lead', cyl(0.02, span, 6), 'copper', lx0, lz0, TOPD + 0.09, ori)
    ends = [(x, z - span / 2), (x, z + span / 2)] if vertical else [(x - span / 2, z), (x + span / 2, z)]
    for j, e in enumerate(ends):
        emit('%s_leg_%d' % (name, j), cyl(0.02, 0.26, 6, z0=PD - 0.07), 'copper', *e)
        pads.append(e)
    return ends


def transistor(name, x, z):
    emit(name + '_body', extrude(circle(0.2, 14)[0:8] , 0.2, z0=TOPD + 0.02), 'epoxy', x, z)
    emit(name + '_tab', box(0.2, 0.012, 0.14, c=(0, 0.06, TOPD + 0.12)), 'copper', x, z)
    for s in (-1, 0, 1):
        emit('%s_leg%d' % (name, s), cyl(0.02, 0.3, 6, z0=PD - 0.07), 'copper', x + s * 0.1, z + 0.02)
        pads.append((x + s * 0.1, z + 0.02))


def trimpot(name, x, z):
    emit(name + '_ring', tube(0.28, 0.2, 0.1, 24, z0=TOPD), 'ceramic', x, z)
    emit(name + '_track', tube(0.26, 0.21, 0.012, 24, z0=TOPD + 0.1), 'foil', x, z)
    emit(name + '_rotor', cyl(0.15, 0.14, 16, z0=TOPD + 0.02), 'brass', x, z)
    emit(name + '_wiper', box(0.44, 0.05, 0.03, c=(0.06, 0, TOPD + 0.15)), 'bronze', x, z)
    for a in (-2.1, -1.05, pi / 2):
        e = (x + 0.33 * cos(a), z + 0.33 * sin(a))
        emit('%s_leg%d' % (name, int(a * 10)), cyl(0.022, 0.3, 6, z0=PD - 0.07), 'copper', *e)
        pads.append(e)


# audio amp, motor governor, and the passive field around them
u1 = ic('ic_amp', -0.2, 6.2, n=8)
u2 = ic('ic_gov', 2.3, 6.1, n=4, vertical=True)
for i, (x, z, r, h) in enumerate(((-1.75, 6.72, 0.26, 0.62), (-1.75, 5.88, 0.2, 0.5), (0.95, 6.78, 0.2, 0.5), (1.45, 6.0, 0.3, 0.7), (-2.85, 5.8, 0.17, 0.42))):
    ecap('ecap_%d' % i, x, z, r, h)
for i, (x, z, v) in enumerate(((-0.95, 6.95, False), (-0.95, 5.62, False), (0.1, 6.92, False), (0.42, 5.6, False),
                               (3.15, 6.25, True), (2.95, 5.62, False), (-2.45, 6.55, True), (2.75, 6.95, False))):
    resistor('res_%d' % i, x, z, v)
for i, (x, z) in enumerate(((-1.2, 6.3), (0.85, 6.3), (-3.1, 6.4))):
    transistor('q_%d' % i, x, z)
trimpot('trim_speed', 1.75, 6.78)
for i, (x, z) in enumerate(((-2.2, 5.72), (0.62, 6.62), (2.0, 5.62), (-3.25, 5.75))):
    emit('ccap_%d' % i, box(0.26, 0.07, 0.2, 0.03, c=(x, z, TOPD + 0.14)), 'ceramic')
    for s_ in (-1, 1):
        emit('ccap_%d_leg%d' % (i, s_), cyl(0.018, 0.3, 6, z0=PD - 0.07), 'copper', x + s_ * 0.09, z)
        pads.append((x + s_ * 0.09, z))

# volume: pot on the board edge, knurled wheel breaking the left side of the body
VX, VZ = -4.05, 6.2
emit('pot_can', tube(0.46, 0.43, 0.4, 36, z0=TOPD), 'steel', VX, VZ)
emit('pot_back', cyl(0.43, 0.03, 28, z0=TOPD), 'pcb', VX, VZ)
emit('pot_track', extrude(sector(0.26, 0.37, -2.2, 2.2, 28), 0.012, z0=TOPD + 0.04), 'foil', VX, VZ)
group('volume', VX, VZ, 0)
emit('pot_shaft', cyl(0.13, 1.25, 16, z0=TOPD + 0.05), 'brass', VX, VZ, parent='volume')
emit('pot_wiper', extrude(slot(0.3, 0.04, 0.16, 0, 0), 0.02, z0=TOPD + 0.07), 'bronze', VX, VZ, parent='volume')
emit('vol_wheel', extrude(gear_outline(46, 0.8, 0.05), 0.34, holes=[circle(0.3, 20)], z0=0.42), 'keycap', VX, VZ, parent='volume', tags=('ext',))
emit('vol_hub', tube(0.32, 0.12, 0.34, 20, z0=0.42), 'plastic', VX, VZ, parent='volume', tags=('ext',))
for i, a in enumerate((-0.5, 0.0, 0.5)):
    e = (VX + 0.2 + 0.52 * cos(a), VZ + 0.52 * sin(a))
    emit('pot_lug_%d' % i, box(0.3, 0.07, 0.02, c=(e[0] - 0.12, e[1], TOPD + 0.02)), 'brass')
    pads.append(e)

# two headphone sockets through the top edge, each with a pair of sprung contacts
for i, jx in enumerate((-2.35, -1.05)):
    emit('jack_barrel_%d' % i, tube(0.3, 0.185, 0.62, 24, z0=6.98), 'brass', jx, 0, -0.1, 'up', tags=('ext',))
    emit('jack_body_%d' % i, box(0.62, 0.56, 0.9, 0.04, c=(jx, 0.1, 6.53)), 'plastic', orient='up')
    for s_ in (-1, 1):
        path = [(jx + s_ * 0.2, 0.1, 6.12), (jx + s_ * 0.2, 0.1, 6.5), (jx + s_ * 0.1, 0.1, 6.74), (jx + s_ * 0.2, 0.1, 6.95)]
        emit('jack_contact_%d%d' % (i, s_), sweep(catmull(path, 5), rect_section(0.22, 0.02), up=(0, 1, 0)), 'bronze', orient='up')
        emit('jack_leg_%d%d' % (i, s_), cyl(0.022, 0.5, 6, z0=PD - 0.07), 'copper', jx + s_ * 0.2, 6.12)
        pads.append((jx + s_ * 0.2, 6.12))

# power LED standing tall on its legs to reach the front panel
LX, LZ = 3.55, 6.55
emit('led_dome', dome(0.15, 0.14, 20, 5, z0=1.2, base=0.28), 'led', LX, LZ, tags=('ext', 'accent'))
emit('led_flange', tube(0.19, 0.1, 0.05, 20, z0=1.16), 'led', LX, LZ)
emit('led_anvil', extrude(rrect(0.11, 0.13, 0.01, 0.045, 0), 0.22, z0=1.18), 'copper', LX, LZ)
emit('led_post', extrude(rrect(0.05, 0.1, 0.01, -0.07, 0), 0.2, z0=1.18), 'copper', LX, LZ)
emit('led_die', box(0.05, 0.05, 0.03, c=(0.04, 0, 1.415)), 'ceramic', LX, LZ, tags=('accent',))
for s_, lx in ((1, 0.045), (-1, -0.07)):
    emit('led_leg%d' % s_, cyl(0.022, 1.72, 6, z0=PD - 0.07), 'copper', LX + lx, LZ)
    pads.append((LX + lx, LZ))


# routing: 45-degree traces, each chip pin to its nearest free joint, then joint to joint
def route(p, q, bend=0.5):
    (x0, z0), (x1, z1) = p, q
    dx, dz = x1 - x0, z1 - z0
    k = min(abs(dx), abs(dz))
    sx, sz = (1 if dx > 0 else -1), (1 if dz > 0 else -1)
    if abs(dx) >= abs(dz):
        a = (abs(dx) - k) * bend
        pts = [(x0, z0), (x0 + sx * a, z0), (x0 + sx * (a + k), z1), (x1, z1)]
    else:
        a = (abs(dz) - k) * bend
        pts = [(x0, z0), (x0, z0 + sz * a), (x1, z0 + sz * (a + k)), (x1, z1)]
    clean = [pts[0]]
    for pt in pts[1:]:
        if hypot(pt[0] - clean[-1][0], pt[1] - clean[-1][1]) > 0.03:
            clean.append(pt)
    if len(clean) > 1:
        traces.append(clean)


used = [0] * len(pads)


def nearest(p, skip=-1, lo=0.2, hi=2.0):
    best = None
    for i, q in enumerate(pads):
        dd = hypot(p[0] - q[0], p[1] - q[1])
        if i == skip or used[i] >= 2 or dd < lo or dd > hi:
            continue
        if best is None or dd < best[0]:
            best = (dd, i)
    return best


for p in u1 + u2:
    hit = nearest(p)
    if hit:
        used[hit[1]] += 1
        route(p, pads[hit[1]], random.choice((0.15, 0.5, 0.85)))
for i, p in enumerate(pads):
    if used[i] == 0:
        hit = nearest(p, skip=i, lo=0.3)
        if hit:
            used[i] += 1
            used[hit[1]] += 1
            route(p, pads[hit[1]], random.choice((0.2, 0.5, 0.8)))
traces.append([(-3.3, 5.5), (3.6, 5.5)])            # supply rail
traces.append([(-3.0, 7.1), (2.4, 7.1)])            # ground rail
for i, tr in enumerate(traces):
    emit('trace_%d' % i, sweep([(x, z, TOPD - 0.106) for x, z in tr], rect_section(0.014, 0.034), up=(0, 0, 1)), 'trace')
wire_pads = [(-3.75, 5.55), (-3.5, 5.55), (2.4, 5.5), (2.6, 5.5), (2.8, 5.5), (3.4, 5.5), (3.6, 5.5)]
for i, (x, z) in enumerate(pads + wire_pads):
    emit('solder_%d' % i, lathe([(0, 0), (0.015, 0), (0.026, 0.04), (0.052, 0.1), (0, 0.1)], 10), 'solder', x, z, PD - 0.11)
    emit('pad_%d' % i, tube(0.068, 0.028, 0.014, 12, z0=PD - 0.014), 'trace', x, z)

# ------------------------------------------------------------------ wiring loom
wire('w_batt_neg', [(-4.5, -6.2, 0.1), (-4.42, -5.4, -0.5), (-4.34, -3.0, -0.95), (-4.3, 0.5, -1.0), (-4.34, 3.6, -0.95), (-4.2, 5.0, -0.8), (-3.75, 5.55, -0.66)])
wire('w_batt_pos', [(1.2, -6.2, -0.3), (1.0, -5.2, -0.85), (-1.5, -5.08, -1.0), (-3.6, -5.02, -1.0), (-4.18, -4.3, -1.0), (-4.14, -1.0, -1.05),
                    (-4.2, 2.8, -1.0), (-4.05, 4.9, -0.85), (-3.5, 5.55, -0.66)])
wire('w_motor_a', [(M[0], M[1] + 0.72, 1.5), (M[0] + 0.5, M[1] + 1.15, 1.2), (4.2, -4.2, 0.2), (4.33, -2.4, -0.9), (4.3, 1.0, -1.1), (4.32, 3.9, -1.0), (3.9, 5.1, -0.8), (3.4, 5.5, -0.66)])
wire('w_motor_b', [(M[0], M[1] - 0.72, 1.5), (M[0] + 0.95, M[1] - 0.3, 1.25), (4.28, -4.6, 0.3), (4.4, -2.5, -0.8), (4.38, 0.9, -1.0), (4.4, 3.8, -0.95), (4.05, 5.15, -0.8), (3.6, 5.5, -0.66)])
hx, hz = C(0, HV - 0.38)
for i, off in enumerate((-0.2, 0.0, 0.2)):
    wire('w_head_%d' % i, [(hx - 0.1, hz + off, 0.6), (hx + 0.35, hz + off * 0.6, 0.2), (hx + 0.5, hz + 0.9 + off * 0.3, -0.75),
                           (3.3 + off * 0.3, 3.4, -1.15), (3.0 + off * 0.4, 4.9, -1.0), (2.6 + off, 5.5, -0.66)])

# ------------------------------------------------------------------ sheet-metal and moulding detail
# folded flange around the chassis, and a pressed bead around the cassette well
emit('chassis_flange', extrude(rrect(8.6, 14.5, 0.5, seg=10), 0.5, holes=[rrect(8.47, 14.37, 0.435, seg=10)], z0=-0.15), 'chassis')
emit('chassis_bead', extrude(rrect(6.74, 10.36, 0.34, CX, CZ, seg=8), 0.05, holes=[rrect(6.56, 10.18, 0.25, CX, CZ, seg=8)], z0=-0.07), 'chassis')
# moulded fins inside the shell walls
fin = 0
for zz in [k * 0.95 - 6.15 for k in range(14)]:
    for sx in (-1, 1):
        if sx > 0 and -1.9 < zz < 3.7:
            continue                                        # key openings
        emit('fin_%d' % fin, box(0.34, 0.035, 2.7, c=(sx * 4.3, zz, 0.0)), 'shell'); fin += 1
for xx in [k * 0.95 - 3.325 for k in range(8)]:
    for sz in (-1, 1):
        if sz > 0 and -2.9 < xx < -0.5:
            continue                                        # sockets
        emit('fin_%d' % fin, box(0.035, 0.34, 2.7, c=(xx, sz * 7.3, 0.0)), 'shell'); fin += 1
# cassette: liner ribs hugging each reel, corner gussets, and leader splices in the packs
for nm, hub, sgn in (('A', HUB_A, -1), ('B', HUB_B, 1)):
    arc_pts = [(hub[0] + 2.3 * cos(a), hub[1] + 2.3 * sin(a)) for a in [pi / 2 - sgn * (0.35 + 2.3 * k / 30) for k in range(31)]]
    arc_pts = [q for q in arc_pts if -2.3 < q[1] < 2.95 and abs(q[0]) < 4.8]
    emit('cas_rib_' + nm, sweep([(x, z, 0.6) for x, z in Cp(arc_pts)], rect_section(0.64, 0.035), up=(0, 0, 1)), 'plastic')
for i, (u, v) in enumerate(((-4.55, 2.2), (4.55, 2.2))):
    emit('cas_gusset_%d' % i, extrude(Cp(rrect(0.6, 0.05, 0.01, u, v)), 0.64, z0=0.28), 'plastic')
for nm, hub, radii in (('A', A, (1.28, 1.47, 1.62, 1.81)), ('B', B, (1.2, 1.33))):
    for k, rr in enumerate(radii):
        emit('wind_%s%d' % (nm, k), tube(rr + 0.012, rr - 0.012, 0.381, 96, z0=0.4095), 'wind', *hub, parent='reel' + nm)
# steel pins through the key caps
for kname, (kz, kh) in KEYS.items():
    emit('keyrod_' + kname, cyl(0.04, 0.9, 10), 'steel', 4.1, kz, 0.3, 'right', parent='key_' + kname)

# ------------------------------------------------------------------ the tape strand carries the red pulses
so = [o for o in __import__('bpy').data.objects if o.name == 'tape_strand'][0]
spts = Cp(strand)
acc = [0.0]
for i in range(1, len(spts)):
    acc.append(acc[-1] + hypot(spts[i][0] - spts[i - 1][0], spts[i][1] - spts[i - 1][1]))
uvl = so.data.uv_layers.new(name='U')
for lp in so.data.loops:
    uvl.data[lp.index].uv = (acc[min(lp.vertex_index // 4, len(acc) - 1)] / 2.4, 0.0)   # one pulse every 2.4 cm
so['pulse'] = 1

# ------------------------------------------------------------------ motion
REV_B = 0.52                                       # take-up reel, turns per second
spin('reelB', -REV_B, 'd', wobble=0.019)
spin('reelA', -REV_B * 1.45 / 1.95, 'd', wobble=0.016)
spin('flywheel', -REV_B * NB / NP, 'd', wobble=0.005)
spin('idler', REV_B * NB / NI, 'd', wobble=0.012)
spin('rotor', -40.0 * 30 / 360.0, 'd')
spin('pinch_roller', REV_B * NB / NP * (0.1 / 0.55), 'd', wobble=0.01)
slide('headplate', (PLAY_TRAVEL, 0, 0), drive='released')
turn('pinch', 'd', 11.46, drive='released')
slide('key_play', (-0.3, 0, 0), drive='trigger')

# ------------------------------------------------------------------ where the camera looks
IDL = IC
anchor('trigger', 4.8, KEYS['play'][0], 0.3, frame_cm=4.0)
anchor('heart', B[0], B[1] - 1.0, 0.6)
close((IDL[0] + F[0]) / 2, (IDL[1] + F[1]) / 2, -0.38, frame_cm=3.5)   # gear mesh
close(M[0], M[1], 0.95, frame_cm=3.0)                     # motor
close(0.4, 6.3, -0.5)                                     # board
close(3.5, 1.0, 0.3)                                      # key springs
close(A[0], A[1], 0.6)                                    # reel hub
close(-4.2, -6.2, 0.0)                                    # battery spring
close(2.4, 0.1, 0.6, frame_cm=3.0)                        # head
close(F[0], F[1], -0.7)                                   # flywheel
close(-1.7, 6.6, -0.1)                                    # socket contacts
close(2.3, 2.0, 0.6)                                      # pinch roller
travel([(x, z, 0.6) for x, z in Cp(strand)])
inside((F[0] + 1.4, F[1], -0.7), (0.4, 1.6, -0.2))
