"""Radiograph modelling API. A model file does `from rg import *` and builds the object part by part.

Coordinates: centimetres, real size. x to the right, z up, d toward the viewer (the viewer looks from the
front, d > 0 is nearer). The front view is the one the film opens and closes on.

    meta(name='Pocket tape player', stand=None, sound='tape')
    emit('door', extrude(rrect(6.8, 10.5, 0.36), 0.2), 'plastic', x, z, d, orient='front')
    group('reel', x, z, d); emit(..., parent='reel'); spin('reel', rev=0.5, axis='d')
    anchor('trigger', x, z, d); anchor('heart', x, z, d); close(x, z, d) ...

Every solid must be closed (watertight) with outward normals: the shader counts entries and exits.
`emit` checks both and stops the build on an open mesh.
"""
import bpy, bmesh, json, random
from math import pi, tau, radians, sin, cos, atan2, hypot, sqrt, degrees
from mathutils import Vector, Matrix

import geo
from geo import (circle, rrect, slot, sector, gear_outline, poly_xf, lathe, cyl, tube, dome, box, extrude, sweep,
                 join, xf, catmull, helix, round_section, rect_section, wrap_path, is_closed, pipe, strip, clip_x)

__all__ = ['meta', 'emit', 'shells', 'group', 'spin', 'slide', 'turn', 'crank', 'blink', 'anchor', 'close', 'travel', 'inside',
           'pulse_path', 'screw', 'spring', 'wire', 'DENS', 'MAT', 'V',
           'geo', 'circle', 'rrect', 'slot', 'sector', 'gear_outline', 'poly_xf', 'lathe', 'cyl', 'tube', 'dome', 'box',
           'extrude', 'sweep', 'pipe', 'strip', 'clip_x', 'aim', 'ALONG_X', 'ALONG_D', 'ALONG_Z', 'join', 'xf', 'catmull', 'helix', 'round_section', 'rect_section', 'wrap_path',
           'is_closed', 'pi', 'tau', 'radians', 'degrees', 'sin', 'cos', 'atan2', 'hypot', 'sqrt', 'Vector', 'Matrix']

# Radiodensity per centimetre, ordered like real attenuation and tuned for the picture. A model may add its own
# entries with MAT('name', density). The kit rescales exposure per object, so only the ratios matter.
DENS = dict(air=0.0, foam=0.03, flesh=0.07, glass=0.25, shell=0.10, plastic=0.22, acrylic=0.10, epoxy=0.35,
            felt=0.12, rubber=0.9, tyre=0.9, belt=4.0, tape=2.6, pcb=0.45, ceramic=0.9, foil=1.1, insul=0.22,
            gear=2.2, alu=1.5, magnesium=1.0, chassis=2.6, sheet=3.0, steel=6.0, iron=4.5, castiron=4.5,
            mumetal=5.0, ferrite=3.6, brass=6.5, bronze=6.0, copper=8.0, lead=12.0, trace=11.0, solder=9.0,
            cathode=1.0, anode=0.5, led=0.5, keycap=0.5, lam=1.5, winding=2.0, magnet=0.9, oil=0.15, fuel=0.12,
            coolant=0.18, acid=0.3, wind=0.3, bone=0.5, cortex=1.2, silicon=1.4, battery=1.6)

_S = dict(meta=None, solids=0, groups={}, pivots={}, movers=[], anchors={}, close=[], travel=None, inside=None, pulses=[],
          root=None, coll=None, mats={}, jit=random.Random(5), jscale=0.0022)

ROT = {'front': Matrix.Rotation(pi / 2, 4, 'X'),   # local z -> toward the viewer, local (x, y) -> (x, z)
       'up': Matrix.Identity(4),                    # local z -> up
       'right': Matrix.Rotation(pi / 2, 4, 'Y')}    # local z -> +x


def aim(direction, spin_deg=0.0):
    """An orient matrix that points a shape's local z along a model direction (x, z, d), e.g. an angled shaft."""
    v = Vector(_vec(direction)).normalized()
    q = v.to_track_quat('Z', 'Y' if abs(v.z) < 0.95 else 'X')
    return (q.to_matrix().to_4x4() @ Matrix.Rotation(radians(spin_deg), 4, 'Z'))


# local z along the model axis; for ALONG_X the 2D outline is (d, z), for ALONG_D it is (x, z), for ALONG_Z (x, -d)
ALONG_X = Matrix(((0, 0, 1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
ALONG_D = Matrix.Rotation(pi / 2, 4, 'X')
ALONG_Z = Matrix.Identity(4)


def V(x, z, d=0.0):
    """Model point (x, z, d) as a Blender vector (x, -d, z)."""
    return Vector((x, -d, z))


def _vec(v):
    """Axis given as 'x' / 'z' / 'd' or as a model vector (x, z, d)."""
    if isinstance(v, str):
        return {'x': (1, 0, 0), 'z': (0, 0, 1), 'd': (0, -1, 0)}[v]
    x, z, d = v
    return (x, -d, z)


def _material(name):
    if name in _S['mats']:
        return _S['mats'][name]
    if name not in DENS:
        raise KeyError('unknown material %r: add it with MAT(%r, density)' % (name, name))
    m = bpy.data.materials.new('X_' + name)
    m['density'] = DENS[name]
    _S['mats'][name] = m
    return m


def MAT(name, density):
    """Add a material of your own (density per cm, compare with DENS)."""
    DENS[name] = float(density)
    return name


def _setup():
    if _S['coll'] is not None:
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coll = bpy.data.collections.new('object')
    bpy.context.scene.collection.children.link(coll)
    root = bpy.data.objects.new('RG_ROOT', None)
    coll.objects.link(root)
    _S['coll'], _S['root'] = coll, root


def meta(name, stand='auto', sound='hum', size_hint_cm=None, notes='', exposure=1.0, accent_gain=1.0):
    """Call first.
    name    what the object is, as the user typed it.
    stand   'x' turns the object so its x axis points up (a car stands on its tail, filmed on a rotisserie);
            None keeps it as built; 'auto' stands it up when it is much wider than tall.
    sound   the running sound: 'tape' (music played by the mechanism), 'motor' (small electric motor),
            'engine' (combustion; 'engine:8' for eight cylinders), 'hum' (electronics: mains hum and coil whine), 'tick' (clockwork), 'fan' (air).
    size_hint_cm   the largest dimension, roughly. Sets the jitter that keeps faces apart.
    exposure       trim on top of the automatic exposure (0.5 = thinner, 2 = denser look).
    accent_gain    how strongly red parts glow (raise it for thin red parts on a large object)."""
    _setup()
    _S['meta'] = dict(name=name, stand=stand, sound=sound, notes=notes, exposure=exposure, accent_gain=accent_gain)
    if size_hint_cm:
        _S['jscale'] = 0.0022 * max(1.0, size_hint_cm / 15.0)


def group(name, x=0.0, z=0.0, d=0.0, parent=None):
    """A moving assembly. Its location is the pivot for spin and turn. Parts join it with emit(..., parent=name)."""
    _setup()
    e = bpy.data.objects.new('G_' + name, None)
    e.empty_display_size = 0.3
    _S['coll'].objects.link(e)
    loc = V(x, z, d)
    if parent:
        p = _S['groups'][parent]
        e.parent = p
        e.matrix_parent_inverse = Matrix.Translation(-_S['pivots'][parent])
    else:
        e.parent = _S['root']
    e.location = loc
    _S['pivots'][name] = loc.copy()
    _S['groups'][name] = e
    return e


def _signed_volume(bm):
    vol = 0.0
    for f in bm.faces:
        vs = [l.vert.co for l in f.loops]
        for i in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[i].cross(vs[i + 1]))
    return vol / 6.0


def emit(name, bm, mat, x=0.0, z=0.0, d=0.0, orient='front', parent=None, tags=()):
    """Place one closed solid. orient: 'front' (local z toward the viewer), 'up' (local z up), 'right' (local z to +x),
    or a 4x4 Matrix. tags: 'accent' glows red while the object runs; 'ext' marks the outer skin."""
    _setup()
    if _S['meta'] is None:
        raise RuntimeError('call meta(...) first')
    if not is_closed(bm):
        raise RuntimeError('open mesh: ' + name + ' (every edge needs exactly two faces)')
    if _signed_volume(bm) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    j = _S['jscale']
    bmesh.ops.translate(bm, vec=[_S['jit'].uniform(-j, j) for _ in range(3)], verts=bm.verts[:])
    om = orient if isinstance(orient, Matrix) else ROT[orient]
    bmesh.ops.transform(bm, matrix=om, verts=bm.verts[:])
    if om.to_3x3().determinant() < 0:       # a mirroring orient turns the solid inside out: turn it back
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    try:
        me.set_sharp_from_angle(angle=radians(32))
    except Exception:
        pass
    me.materials.append(_material(mat))
    ob = bpy.data.objects.new(name, me)
    _S['coll'].objects.link(ob)
    loc = V(x, z, d)
    if parent:
        g = _S['groups'][parent]
        ob.parent = g
        ob.matrix_parent_inverse = Matrix.Translation(-_S['pivots'][parent])
    else:
        ob.parent = _S['root']
    ob.location = loc
    ob['rad'] = mat
    for t in tags:
        ob[t] = 1
    _S['solids'] += 1
    return ob


def _shell_material(name, thick):
    key = '%s~%g' % (name, thick)
    if key not in _S['mats']:
        if name not in DENS:
            raise KeyError('unknown material %r: add it with MAT(%r, density)' % (name, name))
        m = bpy.data.materials.new('X_%s_sheet%g' % (name, thick))
        m['density'] = DENS[name]
        m['shell'] = float(thick)
        _S['mats'][key] = m
    return _S['mats'][key]


def shells(path, parts, default=None):
    """Bring in surface meshes from a .blend file (a car body from a game, a scan, a CAD export) that are not
    closed solids. Each one counts as a sheet: every crossing adds density x thickness, more at a grazing angle,
    like sheet metal on a real plate. The meshes must already be in model centimetres (x, z, d as Blender
    (x, -d, z)); see objects/lincoln-mark-v/prep_shell.py for how to get them there.
    parts   {mesh name: (material, thickness_cm)} or (material, thickness_cm, group) to ride a moving group,
            optionally a 4th item: tags. Meshes not listed use `default` (or are skipped when it is None)."""
    _setup()
    with bpy.data.libraries.load(path) as (src, dst):
        dst.meshes = list(src.meshes)
    out = []
    for me in dst.meshes:
        spec = parts.get(me.name, default)
        if spec is None:
            bpy.data.meshes.remove(me)
            continue
        mat, thick = spec[0], spec[1]
        grp = spec[2] if len(spec) > 2 else None
        tags = spec[3] if len(spec) > 3 else ()
        me.materials.clear()
        me.materials.append(_shell_material(mat, thick))
        ob = bpy.data.objects.new('S_' + me.name, me)
        _S['coll'].objects.link(ob)
        if grp:
            g = _S['groups'][grp]
            ob.parent = g
            ob.matrix_parent_inverse = Matrix.Translation(-_S['pivots'][grp])
        else:
            ob.parent = _S['root']
        ob['rad'] = mat
        for t in tags:
            ob[t] = 1
        _S['solids'] += 1
        out.append(ob)
    return out


# ---------------------------------------------------------------- common parts
def screw(name, x, z, d, length, r=0.085, head=0.2, head_h=0.1, orient='front', pitch=0.07, parent=None, flip=False, mat='steel'):
    """Machine screw as one lathe: head, then a thread zig-zag. Points toward the viewer unless flipped."""
    prof = [(0, 0), (head * 0.8, 0), (head, head_h * 0.35), (head, head_h), (r * 0.82, head_h)]
    zz = head_h + pitch * 0.6
    while zz < head_h + length - pitch:
        prof += [(r * 0.82, zz), (r * 1.15, zz + pitch * 0.5)]
        zz += pitch
    prof += [(r * 0.82, zz), (r * 0.5, head_h + length), (0, head_h + length)]
    bm = lathe(prof, 14)
    if flip:
        bmesh.ops.scale(bm, vec=(1, 1, -1), verts=bm.verts[:])
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return emit(name, bm, mat, x, z, d, orient, parent)


def spring(name, x, z, d, r0, r1, length, turns, wire=0.02, orient='front', mat='steel', parent=None):
    return emit(name, sweep(helix(r0, r1, length, turns), round_section(wire, 6)), mat, x, z, d, orient, parent)


def wire(name, pts, core=0.014, sheath=0.036, mat='copper', sheath_mat='insul', parent=None, tags=()):
    """A cable through model points (x, z, d): a metal core inside a faint sleeve."""
    path = catmull([V(*p) for p in pts], per=8)
    path = [Vector((p.x, p.y, p.z)) for p in path]
    s = emit(name + '_sheath', sweep(path, round_section(sheath, 6)), sheath_mat, orient='up', parent=None)
    c = emit(name + '_core', sweep(path, round_section(core, 5)), mat, orient='up', parent=None, tags=tags)
    for ob in (s, c):                      # sweep already worked in Blender space: undo the (x,z,d) placement
        ob.location = (0, 0, 0)
        if parent:
            g = _S['groups'][parent]
            ob.parent = g
            ob.matrix_parent_inverse = Matrix.Translation(-_S['pivots'][parent])
    return c


def pulse_path(name, pts, section, mat, pulses=6, smooth=8, closed=False, parent=None, tags=('accent',)):
    """A solid swept along model points (x, z, d) that carries travelling red pulses while the object runs
    (tape, fuel, current, water). `pulses` is how many pulses fit along it. Also usable as the travel path."""
    path = catmull([V(*p) for p in pts], per=smooth) if smooth else [V(*p) for p in pts]
    acc = [0.0]
    for i in range(1, len(path)):
        acc.append(acc[-1] + (path[i] - path[i - 1]).length)
    L = acc[-1]
    bm = sweep(path, section, closed=closed)
    ob = emit(name, bm, mat, orient='up', parent=None, tags=tuple(tags) + ('pulse',))
    ob.location = (0, 0, 0)
    if parent:
        g = _S['groups'][parent]
        ob.parent = g
        ob.matrix_parent_inverse = Matrix.Translation(-_S['pivots'][parent])
    m = len(section)
    uvl = ob.data.uv_layers.new(name='U')
    for lp in ob.data.loops:
        uvl.data[lp.index].uv = (acc[min(lp.vertex_index // m, len(acc) - 1)] / L * pulses, 0.0)
    _S['pulses'].append(dict(name=name, pts=[list(p) for p in path], length=L))
    return ob


# ---------------------------------------------------------------- motion
def spin(grp, rev, axis='d', wobble=0.0):
    """Turn a group continuously while the object runs. rev: turns per second at full speed (keep the picture
    readable: 0.2 to 2). axis: 'x', 'z', 'd' or a model vector. wobble: radians of tilt riding the spin."""
    _S['movers'].append(dict(kind='spin', g=grp, rev=rev, axis=_vec(axis), wobble=wobble))


def slide(grp, vec, drive='engaged'):
    """Move a group by vec (x, z, d) in cm. drive 'engaged': moves in when the object starts, back when it stops
    (a head plate, a lens barrel). drive 'trigger': the button or key that starts it (pressed at the start and
    again at the stop)."""
    _S['movers'].append(dict(kind='slide', g=grp, vec=_vec(vec), drive=drive))


def turn(grp, axis, deg, drive='engaged'):
    """Rotate a group by deg about its pivot, driven like slide (an ignition key, a lever, a pinch arm)."""
    _S['movers'].append(dict(kind='turn', g=grp, axis=_vec(axis), deg=deg, drive=drive))


def crank(piston, rod, r, l, rev, phase_deg, line='z', axle='d'):
    """Slider-crank: the piston group slides along `line`, the rod group (a child of the piston, pivot at the
    piston pin) swings about `axle`. r crank radius, l rod length (cm). Build both at top dead centre."""
    _S['movers'].append(dict(kind='crank', g=piston, rod=rod, r=r, l=l, rev=rev, phase=radians(phase_deg),
                             line=_vec(line), axle=_vec(axle)))


def blink(prefix, rev, phase_deg=0.0, duty=0.18):
    """Accent parts whose name starts with prefix flash once per turn of `rev` (spark plugs, a strobe, an LED)."""
    _S['movers'].append(dict(kind='blink', prefix=prefix, rev=rev, phase=radians(phase_deg), duty=duty))


# ---------------------------------------------------------------- where the camera looks
def anchor(name, x, z, d=0.0, frame_cm=None):
    """Named points. Required: 'trigger' (what starts it, seen in the opening) and 'heart' (the busiest part).
    frame_cm: how tall the rough-cut close-up on this point is, in cm (default: an eighth of the object)."""
    _S['anchors'][name] = [x, z, d]
    _S.setdefault('frames', {})['a:' + name] = frame_cm


def close(x, z, d=0.0, frame_cm=None):
    """A spot worth an extreme close-up in the flash cuts and the rough cuts. Give 6 to 10, spread over the object.
    frame_cm: how tall the rough-cut close-up on it is, in cm (default: an eighth of the object). Make it the size
    of the part you want to read: a key about 20, a valve spring 35, a brake disc 50 on a car."""
    _S['close'].append([x, z, d])
    _S.setdefault('frames', {})['c:%d' % (len(_S['close']) - 1)] = frame_cm


def travel(pts):
    """Points (x, z, d) the camera flies along in the travel shot. Default: the longest pulse_path."""
    _S['travel'] = [list(p) for p in pts]


def inside(a, b):
    """The hot dolly shot moves its look from point a to point b (x, z, d)."""
    _S['inside'] = [list(a), list(b)]


# ---------------------------------------------------------------- finish (called by build.py)
def finish(out_blend):
    import os
    scene = bpy.context.scene
    root = _S['root']
    bpy.context.view_layer.update()
    lo = Vector((1e9, 1e9, 1e9)); hi = -lo
    for ob in _S['coll'].objects:
        if ob.type != 'MESH':
            continue
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = mw @ v.co
            lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    size = hi - lo
    stand = _S['meta']['stand']
    if stand == 'auto':
        stand = 'x' if size.x > 1.3 * size.z else None
    R = Matrix.Rotation(-pi / 2, 4, 'Y') if stand == 'x' else Matrix.Identity(4)
    plate = 15.2                                   # the whole object is scaled to the size the camera is tuned for
    rs = (R.to_3x3() @ size)
    s = plate / max(abs(rs.x), abs(rs.z), abs(rs.y) * 0.8)
    c = (lo + hi) / 2
    M = Matrix.Scale(s, 4) @ R @ Matrix.Translation(-c)
    root.matrix_world = M
    bpy.context.view_layer.update()

    def P(p):
        q = M @ V(*p)
        return [q.x, q.y, q.z]

    groups = {k: dict(pivot=list(_S['pivots'][k])) for k in _S['groups']}
    trav = _S['travel']
    if trav is None and _S['pulses']:
        pp = max(_S['pulses'], key=lambda q: q['length'])['pts']
        trav = [[p[0], p[2], -p[1]] for p in pp]
    if trav is None:
        raise RuntimeError('no travel path: call travel([...]) or make a pulse_path')
    for need in ('trigger', 'heart'):
        if need not in _S['anchors']:
            raise RuntimeError('missing anchor %r' % need)
    if len(_S['close']) < 4:
        raise RuntimeError('give at least 4 close(...) spots (6 to 10 is better)')
    ins = _S['inside'] or [_S['anchors']['heart'], [((lo + hi) / 2).x, ((lo + hi) / 2).z, -((lo + hi) / 2).y]]
    ext = M.to_3x3() @ size
    info = dict(name=_S['meta']['name'], sound=_S['meta']['sound'], stand=stand, solids=_S['solids'],
                exposure_trim=_S['meta']['exposure'], accent_gain=_S['meta']['accent_gain'],
                size_cm=[round(size.x, 2), round(size.z, 2), round(size.y, 2)], scale=s,
                plate_extent=[abs(ext.x), abs(ext.y), abs(ext.z)],
                anchors={k: P(v) for k, v in _S['anchors'].items()}, close=[P(p) for p in _S['close']],
                frames={k: (v * s if v else None) for k, v in _S.get('frames', {}).items()},
                travel=[P(p) for p in trav], inside=[P(p) for p in ins], groups=groups, movers=_S['movers'],
                materials={m.name: m['density'] for m in _S['mats'].values()})
    scene['radiograph'] = json.dumps(info)
    os.makedirs(os.path.dirname(os.path.abspath(out_blend)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_blend))
    with open(os.path.splitext(os.path.abspath(out_blend))[0] + '.json', 'w') as f:
        json.dump(info, f, indent=1)
    return info
