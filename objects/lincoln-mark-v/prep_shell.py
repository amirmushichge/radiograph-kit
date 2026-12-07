"""Turn the Lincoln Continental Mark V model (Barbo, CC-BY 4.0) into shell.blend for the Radiograph kit.

Run once, after the Car Wash debadge script, on the author's file:
  blender -b --disable-autoexec animation34.blend -P debadge_lincoln_geo.py -P prep_shell.py -- shell.blend
Keeps car 1, splits it by material (and the wheels into four), moves it into kit coordinates (cm, x along the
car with the nose at +x, z up, d across) and saves only the meshes: no textures, no materials.
"""
import bpy, bmesh, sys
from math import pi
from mathutils import Matrix, Vector

out = sys.argv[sys.argv.index('--') + 1]
M = Matrix.Translation((526, 0, 0)) @ Matrix.Rotation(pi / 2, 4, 'Z') @ Matrix.Scale(100, 4)
keep = [o for o in bpy.data.collections['Car 1'].all_objects if o.type == 'MESH']
parts = {}
for o in keep:
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bm.transform(M @ o.matrix_world)
    mats = [m.name if m else 'none' for m in me.materials]
    for mi, mname in enumerate(mats):
        sub = bm.copy()
        bmesh.ops.delete(sub, geom=[f for f in sub.faces if f.material_index != mi], context='FACES')
        bmesh.ops.delete(sub, geom=[v for v in sub.verts if not v.link_faces], context='VERTS')
        if not sub.faces:
            sub.free(); continue
        key = '%s__%s' % (o.name.replace(' ', ''), mname.replace(' ', ''))
        if o.name == 'Wheels':
            c = Vector((0, 0, 0))
            for f in sub.faces:
                pass
            cx = sum(v.co.x for v in sub.verts) / len(sub.verts)
            for nm, fx, fd in (('wheel_fl', 1, -1), ('wheel_fr', 1, 1), ('wheel_rl', -1, -1), ('wheel_rr', -1, 1)):
                q = sub.copy()
                bmesh.ops.delete(q, geom=[f for f in q.faces if (f.calc_center_median().x - cx) * fx < 0 or f.calc_center_median().y * fd < 0], context='FACES')
                bmesh.ops.delete(q, geom=[v for v in q.verts if not v.link_faces], context='VERTS')
                parts[nm] = q
            sub.free(); continue
        parts[key] = sub
    bm.free()
# The game model's cabin and engine bay hold simple stand-in blocks (seats, engine, drive shaft). Those go to
# '<name>__inner' meshes so the kit model can leave them out and build the real parts instead.
INNER = [((125, 385), 80, (14, 100)),       # cabin below the belt line
         ((385, 530), 76, (14, 92)),        # engine bay under the hood (the lamps start at 537)
         ((20, 125), 78, (14, 62)),         # trunk floor and spare
         ((0, 600), 62, (0, 30))]           # under the floor: drive shaft, exhaust


def is_trim(lo, hi):
    """Dark trim parts (the 'Badges' material) that sit on the outer skin: rubbing strips, bezels, window
    surrounds, bumper guards. Everything else under that material is the stand-in floor, tubs and axles."""
    return max(abs(lo[1]), abs(hi[1])) > 84 or hi[0] < 35 or lo[0] > 535 or lo[2] > 95


def split_inner(bm, trim_only=False):
    bm.verts.ensure_lookup_table()
    seen, inner = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        st, grp = [v], []
        seen.add(v.index)
        while st:
            a = st.pop(); grp.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index); st.append(b)
        lo = [min(a.co[i] for a in grp) for i in range(3)]
        hi = [max(a.co[i] for a in grp) for i in range(3)]
        if trim_only and not is_trim(lo, hi):
            inner.extend(grp)
            continue
        for (x0, x1), dm, (z0, z1) in INNER:
            if lo[0] >= x0 and hi[0] <= x1 and max(abs(lo[1]), abs(hi[1])) <= dm and lo[2] >= z0 and hi[2] <= z1:
                inner.extend(grp)
                break
    return inner


for k in [k for k in parts if not k.startswith(('wheel', 'Paint', 'Glass'))]:
    bm = parts[k]
    inner = set(split_inner(bm, trim_only=k == 'Badges__Badges'))
    if not inner:
        continue
    q = bm.copy()
    q.verts.ensure_lookup_table()
    keep_idx = {v.index for v in inner}
    bmesh.ops.delete(q, geom=[v for v in q.verts if v.index not in keep_idx], context='VERTS')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v in inner], context='VERTS')
    parts[k + '__inner'] = q
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
for k, bm in sorted(parts.items()):
    me = bpy.data.meshes.new(k); bm.to_mesh(me); bm.free()
    me.materials.clear()
    ob = bpy.data.objects.new(k, me); bpy.context.scene.collection.objects.link(ob)
    vs = [v.co for v in me.vertices]
    lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]
    print('[shell] %-22s tris=%6d  x %.0f..%.0f  d(-y) %.0f..%.0f  z %.0f..%.0f' % (k, sum(len(p.vertices) - 2 for p in me.polygons), lo[0], hi[0], -hi[1], -lo[1], lo[2], hi[2]))
for d in (bpy.data.materials, bpy.data.images, bpy.data.node_groups, bpy.data.textures, bpy.data.cameras, bpy.data.lights, bpy.data.worlds):
    for x in list(d):
        d.remove(x)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
