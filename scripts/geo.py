"""Watertight mesh builders for radiograph scenes.

Every builder returns a bmesh whose edges all have exactly two faces. That is not
cosmetic: the radiograph look is rendered as volume absorption, and Cycles tracks
"inside / outside" per surface crossing, so a single open edge streaks the frame.

Units are centimetres. Local Z is the extrusion / lathe axis.
"""
import bmesh
from math import cos, sin, tau, acos, atan2, pi, hypot
from mathutils import Vector, Matrix

BMFace = bmesh.types.BMFace
BMVert = bmesh.types.BMVert


def _finish(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def is_closed(bm):
    return all(len(e.link_faces) == 2 for e in bm.edges)


# ---------------------------------------------------------------- 2D outlines
def circle(r, n=32, cx=0.0, cy=0.0, a0=0.0):
    n = max(n, 20 if r < 0.08 else 32 if r < 0.2 else 56 if r < 0.7 else 112)
    return [(cx + r * cos(a0 + tau * k / n), cy + r * sin(a0 + tau * k / n)) for k in range(n)]


def rrect(w, h, r=0.0, cx=0.0, cy=0.0, seg=6):
    r = max(0.0, min(r, w / 2 - 1e-4, h / 2 - 1e-4))
    if r <= 0:
        return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    pts = []
    corners = [(cx + w / 2 - r, cy - h / 2 + r, -pi / 2), (cx + w / 2 - r, cy + h / 2 - r, 0.0),
               (cx - w / 2 + r, cy + h / 2 - r, pi / 2), (cx - w / 2 + r, cy - h / 2 + r, pi)]
    for ox, oy, a in corners:
        for k in range(seg + 1):
            t = a + (pi / 2) * k / seg
            pts.append((ox + r * cos(t), oy + r * sin(t)))
    return pts


def slot(length, r, cx=0.0, cy=0.0, ang=0.0, seg=8):
    """Stadium: two half circles of radius r whose centres are `length` apart."""
    pts = []
    for side, base in ((1, -pi / 2), (-1, pi / 2)):
        for k in range(seg + 1):
            t = base + pi * k / seg
            pts.append((side * length / 2 + r * cos(t), r * sin(t)))
    c, s = cos(ang), sin(ang)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


def sector(r0, r1, a0, a1, seg=14, cx=0.0, cy=0.0):
    """Annular sector (a kidney cut-out)."""
    out = [(cx + r1 * cos(a0 + (a1 - a0) * k / seg), cy + r1 * sin(a0 + (a1 - a0) * k / seg)) for k in range(seg + 1)]
    inn = [(cx + r0 * cos(a1 - (a1 - a0) * k / seg), cy + r0 * sin(a1 - (a1 - a0) * k / seg)) for k in range(seg + 1)]
    return out + inn


def gear_outline(teeth, r_pitch, depth=None, cx=0.0, cy=0.0, a0=0.0):
    """Trapezoid-tooth gear. Reads as a real gear at radiograph scale."""
    depth = depth if depth is not None else 2.2 * r_pitch / teeth
    ro, rr = r_pitch + depth * 0.45, r_pitch - depth * 0.55
    pts = []
    step = tau / teeth
    for k in range(teeth):
        a = a0 + k * step
        for f, r in ((0.00, rr), (0.20, rr), (0.34, ro), (0.66, ro), (0.80, rr)):
            pts.append((cx + r * cos(a + f * step), cy + r * sin(a + f * step)))
    return pts


def poly_xf(pts, dx=0.0, dy=0.0, ang=0.0, mirror_x=False):
    c, s = cos(ang), sin(ang)
    out = []
    for x, y in pts:
        if mirror_x:
            x = -x
        out.append((dx + x * c - y * s, dy + x * s + y * c))
    return out[::-1] if mirror_x else out


# ---------------------------------------------------------------- solids
def lathe(profile, segs=40):
    rmax = max(r for r, _ in profile)
    segs = max(segs, 14 if rmax < 0.08 else 28 if rmax < 0.2 else 56 if rmax < 0.7 else 112)
    """Revolve (r, z) points about Z. First and last on the axis -> solid with poles,
    otherwise the profile is treated as a closed loop (a ring)."""
    bm = bmesh.new()
    n = len(profile)
    poles = profile[0][0] == 0 and profile[-1][0] == 0
    rings = []
    for r, z in profile:
        if r == 0:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * cos(tau * k / segs), r * sin(tau * k / segs), z)) for k in range(segs)])
    for i in range(n - 1 if poles else n):
        a, b = rings[i], rings[(i + 1) % n]
        for k in range(segs):
            k2 = (k + 1) % segs
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[k], b[k2]))
            elif len(b) == 1:
                bm.faces.new((a[k], b[0], a[k2]))
            else:
                bm.faces.new((a[k], b[k], b[k2], a[k2]))
    return _finish(bm)


def cyl(r, h, segs=32, bev=0.0, z0=0.0):
    if bev > 0:
        prof = [(0, z0), (r - bev, z0), (r, z0 + bev), (r, z0 + h - bev), (r - bev, z0 + h), (0, z0 + h)]
    else:
        prof = [(0, z0), (r, z0), (r, z0 + h), (0, z0 + h)]
    return lathe(prof, segs)


def tube(ro, ri, h, segs=40, z0=0.0):
    return lathe([(ri, z0), (ro, z0), (ro, z0 + h), (ri, z0 + h)], segs)


def dome(r, h, segs=24, steps=6, z0=0.0, base=0.0):
    """Cylinder of height `base` topped by a half-ellipsoid of height h."""
    prof = [(0, z0), (r, z0)]
    for k in range(steps + 1):
        a = (pi / 2) * k / steps
        if k == steps:
            prof.append((0, z0 + base + h))
        else:
            prof.append((r * cos(a), z0 + base + h * sin(a)))
    return lathe(prof, segs)


def box(sx, sy, sz, bev=0.0, segs=2, c=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    if bev > 0:
        bev = min(bev, min(sx, sy, sz) * 0.49)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=segs, affect='EDGES', profile=0.5)
    bmesh.ops.translate(bm, vec=c, verts=bm.verts[:])
    return _finish(bm)


def extrude(outline, h, holes=(), z0=0.0):
    """Prism from a 2D outline with optional holes."""
    bm = bmesh.new()

    def loop(pts):
        vs = [bm.verts.new((x, y, z0)) for x, y in pts]
        return [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]

    edges = loop(outline)
    for hl in holes:
        edges += loop(hl)
    res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    faces = [g for g in res['geom'] if isinstance(g, BMFace)]
    if not faces:
        raise RuntimeError('triangle_fill produced no faces')
    dup = bmesh.ops.duplicate(bm, geom=faces)
    top = [g for g in dup['geom'] if isinstance(g, BMFace)]
    ext = bmesh.ops.extrude_face_region(bm, geom=top)
    bmesh.ops.translate(bm, vec=(0, 0, h), verts=[g for g in ext['geom'] if isinstance(g, BMVert)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    # extrude may leave the source faces behind as doubles of the bottom cap
    seen = {}
    for f in bm.faces[:]:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen:
            bm.faces.remove(f)
        else:
            seen[key] = f
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    return _finish(bm)


def sweep(path, section, closed=False, up=None):
    """Sweep a closed 2D section along a 3D path. `up` pins the frame for planar paths."""
    bm = bmesh.new()
    path = [Vector(p) for p in path]
    n = len(path)
    tans = []
    for i in range(n):
        if closed:
            t = path[(i + 1) % n] - path[i - 1]
        else:
            t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        tans.append(t.normalized())
    if up is not None:
        nrm = Vector(up).normalized()
    else:
        ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
        nrm = (ref - tans[0] * ref.dot(tans[0])).normalized()
    rings = []
    for i in range(n):
        t = tans[i]
        if up is not None:
            nn = Vector(up).normalized()
            nn = (nn - t * nn.dot(t)).normalized()
        else:
            nrm = (nrm - t * nrm.dot(t)).normalized()
            nn = nrm
        b = t.cross(nn)
        rings.append([bm.verts.new(path[i] + nn * u + b * v) for u, v in section])
    m = len(section)
    for i in range(n if closed else n - 1):
        a, c = rings[i], rings[(i + 1) % n]
        for k in range(m):
            bm.faces.new((a[k], a[(k + 1) % m], c[(k + 1) % m], c[k]))
    if not closed:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
    return _finish(bm)


def join(*bms):
    """Merge several closed bmeshes into one mesh (shells stay separate solids)."""
    import bpy
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new('_tmp')
        b.to_mesh(me)
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
        b.free()
    return out


def xf(bm, loc=(0, 0, 0), rot=None, scale=None):
    if scale is not None:
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts[:])
    if rot is not None:
        bmesh.ops.transform(bm, matrix=rot, verts=bm.verts[:])
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts[:])
    if scale is not None and (scale[0] * scale[1] * scale[2]) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


# ---------------------------------------------------------------- paths
def catmull(points, per=10):
    pts = [Vector(p) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    out.append(pts[-1])
    return out


def helix(r0, r1, length, turns, per=14, flat_ends=True):
    """Helix along +Z, radius r0 -> r1 (conical springs)."""
    n = int(turns * per)
    pts = []
    for k in range(n + 1):
        f = k / n
        a = tau * turns * f
        r = r0 + (r1 - r0) * f
        z = length * f
        if flat_ends:
            # ground ends: pitch eases to zero over the first / last turn
            e = 1.0 / turns
            if f < e:
                z = length * (f * f / (2 * e)) / (1 - e)
            elif f > 1 - e:
                g = 1 - f
                z = length * (1 - (g * g / (2 * e)) / (1 - e))
            else:
                z = length * (f - e / 2) / (1 - e)
        pts.append(Vector((r * cos(a), r * sin(a), z)))
    return pts


def round_section(r, n=8):
    return [(r * cos(tau * k / n), r * sin(tau * k / n)) for k in range(n)]


def rect_section(a, b):
    return [(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)]


def tangent(a, ra, sa, b, rb, sb):
    """Directed common tangent from circle A to circle B.
    s = +1 when the path goes counter-clockwise around that circle, -1 clockwise."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = hypot(dx, dy)
    k = sb * rb - sa * ra
    th = atan2(dy, dx) + acos(max(-1.0, min(1.0, k / L)))
    nx, ny = cos(th), sin(th)
    return (a[0] - sa * ra * nx, a[1] - sa * ra * ny), (b[0] - sb * rb * nx, b[1] - sb * rb * ny)


def arc(c, r, p_in, p_out, s, per_rad=10):
    a0 = atan2(p_in[1] - c[1], p_in[0] - c[0])
    a1 = atan2(p_out[1] - c[1], p_out[0] - c[0])
    d = (a1 - a0) % tau if s > 0 else -((a0 - a1) % tau)
    n = max(2, int(abs(d) * per_rad))
    return [(c[0] + r * cos(a0 + d * k / n), c[1] + r * sin(a0 + d * k / n)) for k in range(n + 1)]


def wrap_path(circles, closed=False, per_rad=10, straight_step=0.5):
    """Path of a belt / tape around circles [(centre, radius, sense), ...]."""
    n = len(circles)
    pairs = []
    for i in range(n if closed else n - 1):
        (a, ra, sa), (b, rb, sb) = circles[i], circles[(i + 1) % n]
        pairs.append(tangent(a, ra, sa, b, rb, sb))
    pts = []

    def line(p, q):
        L = hypot(q[0] - p[0], q[1] - p[1])
        m = max(1, int(L / straight_step))
        return [(p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m) for k in range(m)]

    for i, (p_out, q_in) in enumerate(pairs):
        pts += line(p_out, q_in)
        j = (i + 1) % n
        if closed or j < n - 1:
            nxt = pairs[(i + 1) % len(pairs)][0]
            c, r, s = circles[j]
            seg = arc(c, r, q_in, nxt, s, per_rad)
            pts += seg[:-1]
        else:
            pts.append(q_in)
    return pts


def pipe(path, ro, ri, n=16, closed=False, up=None):
    """Hollow tube (wall ro - ri) swept along a 3D path: hoses, exhaust, frame tubes, runners."""
    bm = bmesh.new()
    path = [Vector(p) for p in path]
    m = len(path)
    tans = []
    for i in range(m):
        if closed:
            t = path[(i + 1) % m] - path[i - 1]
        else:
            t = path[min(i + 1, m - 1)] - path[max(i - 1, 0)]
        tans.append(t.normalized())
    ref = Vector(up) if up is not None else (Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0)))
    nrm = (ref - tans[0] * ref.dot(tans[0])).normalized()
    outer, inner = [], []
    for i in range(m):
        t = tans[i]
        nrm = (nrm - t * nrm.dot(t)).normalized()
        b = t.cross(nrm)
        outer.append([bm.verts.new(path[i] + (nrm * cos(tau * k / n) + b * sin(tau * k / n)) * ro) for k in range(n)])
        inner.append([bm.verts.new(path[i] + (nrm * cos(tau * k / n) + b * sin(tau * k / n)) * ri) for k in range(n)])
    for i in range(m if closed else m - 1):
        j = (i + 1) % m
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((outer[i][k], outer[i][k2], outer[j][k2], outer[j][k]))
            bm.faces.new((inner[i][k], inner[j][k], inner[j][k2], inner[i][k2]))
    if not closed:
        for ring_o, ring_i in ((outer[0], inner[0]), (outer[-1], inner[-1])):
            for k in range(n):
                k2 = (k + 1) % n
                bm.faces.new((ring_o[k], ring_i[k], ring_i[k2], ring_o[k2]))
    return _finish(bm)


def strip(pts, t):
    """A thin closed 2D band of thickness t along an open polyline (a panel seen edge-on)."""
    n = len(pts)
    off = []
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = hypot(dx, dy) or 1.0
        off.append((pts[i][0] + dy / L * t, pts[i][1] - dx / L * t))
    return list(pts) + off[::-1]


def clip_x(poly, x0, x1):
    """Clip a 2D polygon to the vertical band x0 <= x <= x1 (Sutherland-Hodgman)."""
    def clip(pts, keep, cut):
        out = []
        for i in range(len(pts)):
            p, q = pts[i - 1], pts[i]
            ip, iq = keep(p), keep(q)
            if iq:
                if not ip:
                    out.append(cut(p, q))
                out.append(q)
            elif ip:
                out.append(cut(p, q))
        return out

    def at(xc):
        return lambda p, q: (xc, p[1] + (q[1] - p[1]) * (xc - p[0]) / ((q[0] - p[0]) or 1e-9))
    pts = clip(list(poly), lambda p: p[0] >= x0, at(x0))
    return clip(pts, lambda p: p[0] <= x1, at(x1)) if pts else pts
