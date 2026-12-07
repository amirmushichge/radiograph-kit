"""{{OBJECT}}: built part by part for the Radiograph film.

Coordinates: centimetres at real size. x to the right, z up, d toward the viewer.
The front view (looking along -d) is the one the film opens and closes on: pick the view people recognise.

Replace everything below the line marked REPLACE. Keep the four sections in this order:
dimensions, parts, motion, camera. docs/MODELLING.md explains each step.
"""
from rg import *

meta('{{OBJECT}}', stand='auto', sound='hum', size_hint_cm=20)

# ================================================================== REPLACE from here
# ------------------------------------------------------------------ 1. key dimensions (from PARTS.md)
W, H, D = 12.0, 20.0, 4.0            # outer size, cm

# ------------------------------------------------------------------ 2. parts, inside out
# a light outer skin, hollow, so the inside reads
emit('skin', extrude(rrect(W, H, 1.0, seg=12), D, holes=[rrect(W - 0.4, H - 0.4, 0.8, seg=12)], z0=-D / 2), 'plastic', tags=('ext',))
emit('back', extrude(rrect(W - 0.4, H - 0.4, 0.8, seg=12), 0.2, z0=-D / 2), 'plastic', tags=('ext',))
# one moving assembly: a disc with holes on an axle
group('disc', 0, 3, 0)
emit('disc', extrude(circle(4.0), 0.15, holes=[circle(0.6, 24, 2.2 * cos(tau * k / 6), 2.2 * sin(tau * k / 6)) for k in range(6)]
                     + [circle(0.2)], z0=-0.5), 'alu', 0, 3, 0, parent='disc')
emit('axle', cyl(0.2, 3.0, z0=-1.5), 'steel', 0, 3, 0)
for i, (x, z) in enumerate(((-4.5, -8.5), (4.5, -8.5), (-4.5, 8.5), (4.5, 8.5))):
    screw('screw_%d' % i, x, z, -D / 2 + 0.2, 3.0, flip=True)
# the red story: something that flows while it runs
pulse_path('flow', [(-4, -7, 0.5), (-4, 0, 0.5), (-1, 3, 0.5), (3, 3, 0.5), (4, -7, 0.5)], round_section(0.12, 10), 'copper', pulses=5)

# ------------------------------------------------------------------ 3. motion
group('button', W / 2 + 0.2, -2, 0)
emit('button', box(0.6, 1.2, 1.0, 0.1, c=(W / 2 + 0.2, -2, 0)), 'keycap', parent='button', tags=('ext',))
slide('button', (-0.4, 0, 0), drive='trigger')
spin('disc', 0.6, 'd', wobble=0.01)

# ------------------------------------------------------------------ 4. where the camera looks
anchor('trigger', W / 2, -2, 0)
anchor('heart', 0, 3, 0)
for p in ((0, 3, 0), (2.2, 3, 0), (-4, -7, 0.5), (4, -7, 0.5), (-4.5, 8.5, -1.8), (W / 2, -2, 0)):
    close(*p)
inside((0, 3, 0), (0, -5, 0))
