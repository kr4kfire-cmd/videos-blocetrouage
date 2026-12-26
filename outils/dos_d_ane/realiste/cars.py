# Voitures de tous les jours en Blender (formes génériques, aucune marque). Repère local : X droite, Y avant, Z haut, origine = centre du châssis physique.
import bpy, bmesh, math
from mathutils import Vector
def mat(name, col, metal=0.0, rough=0.4, coat=0.0, emit=None, ew=0.0, trans=0.0, alpha=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
    if trans: b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = 1.45
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = ew
    return m
def srgb(h): h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]; return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)
def interp(keys, u):
    if u <= keys[0][0]: return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= u <= b: k = (u - a) / (b - a); k = k * k * (3 - 2 * k); return va + (vb - va) * k
    return keys[-1][1]
def loft(name, ys, sec, ncirc=28):
    """sec(y) -> (hw, zb, zt, nexp_bottom, nexp_top, topscale) ; superellipse fermée"""
    bm = bmesh.new(); rings = []
    for y in ys:
        hw, zb, zt, nb, nt, ts = sec(y); zc = (zb + zt) / 2; h = (zt - zb) / 2; ring = []
        for i in range(ncirc):
            a = 2 * math.pi * i / ncirc; c, s = math.cos(a), math.sin(a); n = nt if s > 0 else nb
            x = math.copysign(abs(c) ** (2 / n), c) * hw; z = zc + math.copysign(abs(s) ** (2 / n), s) * h
            if s > 0: x *= 1 - (1 - ts) * (abs(s) ** 1.5)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(ncirc): bm.faces.new((r0[i], r0[(i + 1) % ncirc], r1[(i + 1) % ncirc], r1[i]))
    for r, rev in ((rings[0], True), (rings[-1], False)):
        c = bm.verts.new(sum((v.co for v in r), Vector()) / len(r))
        for i in range(ncirc):
            f = (r[i], r[(i + 1) % ncirc], c); bm.faces.new(f[::-1] if not rev else f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me)
    for p in me.polygons: p.use_smooth = True
    return o
def box(name, s, p, m, bev=0.02):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.scale = s; o.location = p; o.data.materials.append(m)
    if bev: md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 3; md.limit_method = 'NONE'
    for q in me.polygons: q.use_smooth = True
    return o
def cyl(name, r, d, m, axis='X', verts=40, p=(0, 0, 0), bev=0.0):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=d)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); o.data.materials.append(m)
    if axis == 'X': o.rotation_euler = (0, math.pi / 2, 0)
    elif axis == 'Y': o.rotation_euler = (math.pi / 2, 0, 0)
    o.location = p
    if bev: md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 4; md.limit_method = 'ANGLE'
    for q in me.polygons: q.use_smooth = True
    return o
def link(o, col):
    col.objects.link(o); return o
def apply_all(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
def join(objs, name):
    bm = bmesh.new(); mats = []
    me_out = bpy.data.meshes.new(name)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev); me.transform(o.matrix_basis)
        off = len(mats)
        for m in me.materials: mats.append(m)
        for p in me.polygons: p.material_index += off
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    bm.to_mesh(me_out); bm.free()
    for m in mats: me_out.materials.append(m)
    return bpy.data.objects.new(name, me_out)
# --------- matériaux communs
M = {}
def init_mats():
    M['glass'] = mat('glass', (0.015, 0.02, 0.025), metal=0.0, rough=0.0, coat=0.0); M['glass'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 1.0
    M['black'] = mat('plast', (0.018, 0.018, 0.02), rough=0.55)
    M['chrome'] = mat('chrome', (0.8, 0.8, 0.82), metal=1, rough=0.12)
    M['alu'] = mat('alu', (0.55, 0.56, 0.58), metal=1, rough=0.28)
    M['tire'] = mat('tire', (0.03, 0.03, 0.03), rough=0.85)
    M['disc'] = mat('disc', (0.22, 0.22, 0.22), metal=0.8, rough=0.45)
    M['head'] = mat('head', (0.9, 0.9, 0.9), rough=0.05, emit=(1, 0.95, 0.85), ew=2.0)
    M['tail'] = mat('tail', (0.5, 0.02, 0.02), rough=0.1, emit=(1, 0.05, 0.03), ew=1.5)
    M['orange'] = mat('orange', (0.8, 0.3, 0.02), rough=0.1, emit=(1, 0.4, 0.05), ew=0.5)
    M['plate'] = mat('plate', (0.85, 0.85, 0.85), rough=0.3)
    M['blue'] = mat('pblue', (0.0, 0.05, 0.4), rough=0.3)
    M['liner'] = mat('liner', (0.01, 0.01, 0.01), rough=0.9)
# --------- silhouettes : (u de -1 arrière à +1 avant)
SIL = {
 'citadine': dict(L=3.7, W=1.66, color='#b3121b', metal=0.3, z0=-0.22,
   bot=[(-1, 0.05), (-0.85, -0.02), (0.85, -0.02), (1, 0.08)], top=[(-1, 0.38), (-0.9, 0.48), (0.55, 0.47), (0.95, 0.3), (1, 0.22)],
   gh=(-0.92, 0.5), roof=[(-0.92, 0.48), (-0.88, 0.95), (-0.55, 1.02), (0.0, 1.03), (0.15, 1.0), (0.5, 0.49)], hatch=True),
 'berline': dict(L=4.7, W=1.8, color='#80858b', metal=0.7, z0=-0.2,
   bot=[(-1, 0.02), (-0.9, -0.03), (0.9, -0.03), (1, 0.03)], top=[(-1, 0.32), (-0.92, 0.42), (-0.55, 0.43), (0.38, 0.41), (0.92, 0.28), (1, 0.18)],
   gh=(-0.6, 0.38), roof=[(-0.6, 0.42), (-0.4, 0.9), (-0.15, 0.97), (0.05, 0.97), (0.36, 0.42)], hatch=False),
 'monospace': dict(L=4.5, W=1.82, color='#f2f2f0', metal=0.0, z0=-0.33,
   bot=[(-1, 0.08), (-0.88, -0.02), (0.88, -0.02), (1, 0.1)], top=[(-1, 0.5), (-0.95, 0.6), (0.45, 0.58), (0.92, 0.38), (1, 0.28)],
   gh=(-0.96, 0.47), roof=[(-0.96, 0.6), (-0.93, 1.27), (-0.6, 1.32), (0.05, 1.32), (0.45, 0.6)], hatch=True),
 'fourgon': dict(L=5.4, W=2.0, color='#e9ebec', metal=0.0, z0=-0.85,
   bot=[(-1, 0.05), (-0.95, 0.0), (0.92, 0.0), (1, 0.1)], top=[(-1, 1.85), (-0.98, 1.95), (0.4, 1.95), (0.55, 1.85), (0.62, 1.2), (0.9, 0.8), (1, 0.62)],
   gh=(0.38, 0.68), roof=[(0.38, 1.25), (0.42, 1.65), (0.5, 1.7), (0.6, 1.25)], hatch=False, cab=True),
 'suv': dict(L=4.6, W=1.86, color='#16233f', metal=0.75, z0=-0.33,
   bot=[(-1, 0.1), (-0.85, 0.02), (0.85, 0.02), (1, 0.12)], top=[(-1, 0.6), (-0.93, 0.7), (0.4, 0.7), (0.9, 0.55), (1, 0.42)],
   gh=(-0.92, 0.4), roof=[(-0.92, 0.7), (-0.87, 1.22), (-0.5, 1.28), (0.05, 1.28), (0.38, 0.72)], hatch=True, clad=True),
 'gros4x4': dict(L=4.9, W=1.96, color='#3a4a2c', metal=0.2, z0=-0.3,
   bot=[(-1, 0.15), (-0.92, 0.08), (0.92, 0.08), (1, 0.18)], top=[(-1, 0.75), (-0.97, 0.82), (0.45, 0.82), (0.55, 0.8), (0.97, 0.72), (1, 0.6)],
   gh=(-0.95, 0.45), roof=[(-0.95, 0.82), (-0.94, 1.48), (-0.5, 1.5), (0.3, 1.5), (0.43, 0.84)], hatch=True, clad=True, spare=True, rails=True),
}
def plate_mat(txt):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (520, 110), (240, 240, 240)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 44, 110), fill=(0, 51, 153)); d.rectangle((476, 0, 520, 110), fill=(0, 51, 153))
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 78); d.text((262, 58), txt, fill=(15, 15, 15), font=f, anchor='mm'); d.rectangle((2, 2, 517, 107), outline=(20, 20, 20), width=4)
    p = f'/tmp/plate_{txt}.png'; im.save(p); img = bpy.data.images.load(p)
    m = bpy.data.materials.new('plate_' + txt); m.use_nodes = True; nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.35; return m
def plate(name, txt, p, rot):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bm.loops.layers.uv.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); o.data.materials.append(plate_mat(txt)); o.scale = (0.52, 0.11, 1); o.rotation_euler = (rot[0], rot[1], rot[2] + math.pi); o.location = p
    return o
def wheel(name, V, col):
    r, w = V['wr'], V['ww']; parts = []
    t = cyl(name + 't', r, w, M['tire'], axis='Z', verts=48, bev=min(0.06, r * 0.18)); parts.append(t)
    ri = cyl(name + 'r', r * 0.64, w + 0.01, M['alu'], axis='Z', verts=40, bev=0.01); parts.append(ri)
    hub = cyl(name + 'h', r * 0.16, w + 0.04, M['chrome'], axis='Z', verts=20); parts.append(hub)
    for s in (-1, 1):
        for k in range(5):
            a = k * 2 * math.pi / 5; sp = box(name + f's{k}{s}', (r * 0.5, r * 0.1, 0.03), (math.cos(a) * r * 0.27, math.sin(a) * r * 0.27, s * (w / 2 + 0.005)), M['chrome'], bev=0.008); sp.rotation_euler = (0, 0, a); parts.append(sp)
        dk = cyl(name + f'dk{s}', r * 0.46, 0.012, M['black'], axis='Z', verts=30, p=(0, 0, s * (w / 2 + 0.0))); parts.append(dk)
    o = join(parts, name)
    for p in parts: bpy.data.objects.remove(p)
    for q in o.data.polygons: q.use_smooth = True
    col.objects.link(o); return o
def build(vid, V, col, plate_txt):
    S = SIL[vid]; L, W = S['L'], S['W']; z0 = S['z0']; body = mat('paint_' + vid, srgb(S['color']), metal=S['metal'] * 0.6, rough=0.38, coat=1.0)
    ys = [L / 2 * (-1 + 2 * (i / 60) ** 1.0) for i in range(61)]
    ys = [L / 2 * math.sin(math.pi / 2 * (-1 + 2 * i / 60)) for i in range(61)]
    def sec(y):
        u = 2 * y / L; e = max(0.0, 1 - abs(u) ** 6) ** 0.5
        hw = W / 2 * (0.25 + 0.75 * e) if abs(u) > 0.97 else W / 2 * (0.93 + 0.07 * e)
        return hw, z0 + interp(S['bot'], u), z0 + interp(S['top'], u), 9, 5.0, 0.965
    lo = loft(vid + '_body', ys, sec, 32); lo.data.materials.append(body); lo.data.materials.append(M['liner'])
    # passages de roue
    cuts = []
    for yz in (V['axF'], V['axR']):
        c = cyl('cut', V['wr'] + 0.07, W + 0.5, M['liner'], axis='X', verts=40, p=(0, yz, V['conY'] - V['rest'] * 0.72)); bpy.context.scene.collection.objects.link(c); cuts.append(c)
        md = lo.modifiers.new('bo', 'BOOLEAN'); md.object = c; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.material_mode = 'TRANSFER'
    col.objects.link(lo); bpy.context.view_layer.update(); apply_all(lo)
    for c in cuts: bpy.data.objects.remove(c)
    for p in lo.data.polygons: p.use_smooth = True
    sm = lo.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
    # vitres (habitacle)
    ga, gb = S['gh']; yA, yB = ga * L / 2, gb * L / 2
    gys = [yA + (yB - yA) * i / 40 for i in range(41)]
    def gsec(y):
        u = 2 * y / L; zt = z0 + interp(S['roof'], u); zb = z0 + interp(S['top'], u) - 0.06
        return W / 2 * 0.9, zb, max(zt, zb + 0.02), 12, 7.0, 0.86
    gh = loft(vid + '_gh', gys, gsec, 32); gh.data.materials.append(M['glass']); gh.data.materials.append(body); gh.data.materials.append(M['black'])
    roofz = z0 + max(v for _, v in S['roof'])
    rk = S['roof']; ywt, yrt = rk[1][0] * L / 2, rk[-2][0] * L / 2  # haut du pare-brise / haut de la lunette
    for p in gh.data.polygons:
        c = p.center; n = p.normal; zr = z0 + interp(rk, 2 * c.y / L); belt = z0 + interp(S['top'], 2 * c.y / L)
        if n.z > 0.62: p.material_index = 1
        elif abs(n.x) > 0.55:
            ok = belt + 0.05 < c.z < zr - 0.07 and min(yA, yB) + 0.12 < c.y < max(yA, yB) - 0.12 and (ywt - 0.05 > c.y > yrt + 0.05 or c.z < zr - 0.12)
            p.material_index = 0 if ok else (2 if c.z < belt + 0.05 else 1)
        else: p.material_index = 0 if abs(c.x) < W / 2 * 0.9 * 0.8 and c.z > belt + 0.02 else 1
    col.objects.link(gh)
    objs = [lo, gh]
    # montants
    yBp = (yA + yB) / 2 + 0.05 * L / 2
    for s in (-1, 1):
        zt = z0 + interp(S['roof'], 2 * yBp / L); zb = z0 + interp(S['top'], 2 * yBp / L)
        objs.append(link(box(vid + 'pB', (0.02, 0.09, zt - zb - 0.02), (s * (W / 2 * 0.86 + 0.0), yBp, (zt + zb) / 2), M['black'], bev=0.005), col))
    # phares / feux / calandre / plaques
    ft = z0 + interp(S['top'], 0.96); rt = z0 + interp(S['top'], -0.96)
    for s in (-1, 1):
        h = link(box(vid + 'ph', (W * 0.2, 0.06, 0.09), (s * W * 0.31, L / 2 - 0.05, ft - 0.08), M['head'], bev=0.025), col); h.rotation_euler = (0, 0, -s * 0.12); objs.append(h)
        tl = link(box(vid + 'fe', (W * 0.17, 0.05, 0.1), (s * W * 0.34, -L / 2 + 0.05, rt - 0.1), M['tail'], bev=0.02), col); objs.append(tl)
    objs.append(link(box(vid + 'cal', (W * 0.4, 0.05, 0.12), (0, L / 2 - 0.01, ft - 0.2), M['black'], bev=0.02), col))
    objs.append(link(plate(vid + 'plf', plate_txt, (0, L / 2 + 0.035, z0 + interp(S['bot'], 1) + 0.2), (math.pi / 2, 0, 0)), col))
    objs.append(link(plate(vid + 'plr', plate_txt, (0, -L / 2 - 0.035, rt - 0.3), (math.pi / 2, 0, math.pi)), col))
    for yy in (L / 2 - 0.06, -L / 2 + 0.06): objs.append(link(box(vid + 'bb', (W * 0.86, 0.1, 0.14), (0, yy, z0 + interp(S['bot'], 1 if yy > 0 else -1) + 0.08), M['black'], bev=0.03), col))
    if S.get('clad'):
        for s in (-1, 1): objs.append(link(box(vid + 'cl', (0.04, L * 0.5, 0.14), (s * (W / 2 - 0.0), 0, z0 + 0.12), M['black'], bev=0.02), col))
    if S.get('rails'):
        for s in (-1, 1): objs.append(link(box(vid + 'rl', (0.04, L * 0.45, 0.04), (s * W * 0.36, -0.15, roofz + 0.04), M['black'], bev=0.01), col))
    # pièces détachables
    parts = {}
    for b in V.get('boxes', []):
        sx, sy, sz = b['s']; px, py, pz = b['p']  # repère cannon (x, y haut, z avant) -> blender (x, z, y)
        m = body if b['part'] in ('retro', 'porte') else M['black']
        o = link(box(vid + '_' + b['part'], (sx, sz, sy), (0, 0, 0), m, bev=0.03), col); parts[b['part']] = (o, (px, pz, py))
    # rétros fixes si non détachables
    if not any(b['part'] == 'retro' for b in V.get('boxes', [])):
        for s in (-1, 1): objs.append(link(box(vid + 'rt', (0.08, 0.16, 0.11), (s * (W / 2 + 0.04), yA + 0.25, z0 + interp(S['top'], 2 * (yA + 0.25) / L) + 0.08), body, bev=0.02), col))
    car = join(objs, vid)
    for o in objs: bpy.data.objects.remove(o)
    col.objects.link(car)
    if S.get('spare'):
        sp = wheel(vid + '_spare', V, col); sp.parent = car; sp.rotation_euler = (math.pi / 2, 0, 0); sp.location = (0, -L / 2 - V['ww'] / 2 - 0.02, z0 + 0.6)
    for k, (o, lp) in parts.items(): o.parent = car; o.location = lp
    wheels = [wheel(f'{vid}_w{i}', V, col) for i in range(4)]
    return car, wheels, {k: (o, lp) for k, (o, lp) in parts.items()}
