# python3 scene.py [still t1,t2,..] | [range f0-f1]  -> frames fr/%05d.jpg (720x1280, Cycles)
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Quaternion, Matrix
import cars as CA
D = os.path.dirname(os.path.abspath(__file__)); FPS = 24
VJ = json.loads(os.popen(f"node -e \"const v=require('{D}/veh2.js');console.log(JSON.stringify(v))\"").read()); VEH, BUMPS = VJ['VEH'], VJ['BUMPS']
SIMS = [json.load(open(f'{D}/sim_{v["id"]}.json')) for v in VEH]
NAMES = {'citadine': 'LA CITADINE', 'berline': 'LA BERLINE', 'monospace': 'LE MONOSPACE', 'fourgon': 'LA CAMIONNETTE', 'suv': 'LE SUV', 'gros4x4': 'LE GROS 4X4'}
PLATES = {'citadine': 'FR-241-KD', 'berline': 'GT-508-LM', 'monospace': 'BN-713-PA', 'fourgon': 'DV-390-RC', 'suv': 'HK-926-TS', 'gros4x4': 'MZ-100-XX'}
# ---------------- minutage (même logique que la version 1)
VID = {'citadine': 8.2, 'berline': 9.2, 'monospace': 10, 'fourgon': 10.8, 'suv': 12, 'gros4x4': 11.5}
CAMS = ['chase', 'side', 'front', 'wheel', 'high', 'side2']
SEG = []; T = 0.0
def push(vi, s0, s1, rate, cam, **ex):
    global T; d = (s1 - s0) / rate; SEG.append(dict(vi=vi, s0=s0, s1=s1, rate=rate, cam=cam, t0=T, t1=T + d, **ex)); T += d
def smooth_track(S):
    a = [f['c'][:3] for f in S['frames']]; n = len(a); o = [list(v) for v in a]
    for k in range(3):
        al = .5 if k == 2 else .12; m = a[0][k]
        for i in range(n): m += (a[i][k] - m) * al; o[i][k] = m
        m = o[-1][k]
        for i in range(n - 1, -1, -1): m += (o[i][k] - m) * al; o[i][k] = m
    return o
SM = [smooth_track(S) for S in SIMS]
def tAtZ(S, z):
    for i, f in enumerate(S['frames']):
        if f['c'][2] >= z: return i / 60
    return S['dur']
MI = len(VEH) - 1
S = SIMS[MI]; bi, by = 0, -1
for i, f in enumerate(S['frames']):
    if 60 < f['c'][2] < 200 and f['c'][1] > by: by, bi = f['c'][1], i
push(MI, bi / 60 - .12, bi / 60 + .12, .2, 'hero', cover=True)
for vi, V in enumerate(VEH):
    S = SIMS[vi]; L = VID[V['id']]; ci = vi * 2; tb = tAtZ(S, BUMPS['z0'] - V['axF']) - .7; fail = S['failT']
    runEnd = fail - .9 if fail else tAtZ(S, BUMPS['z0'] + 100 * BUMPS['dz'] - V['axF'] + 2) + 1.4
    tail = 4.6 if fail else 0; budget = L - tail; span = runEnd - tb; k = max(1, round(budget / 2.1)); ln = budget / k
    for i in range(k):
        st = tb if k == 1 else tb + i * (span - ln) / (k - 1); push(vi, st, st + min(ln, span), 1, CAMS[(ci + i) % 6], first=i == 0, last=(not fail and i == k - 1))
    if fail:
        push(vi, fail - .9, fail + .6, 1, CAMS[(ci + k) % 6]); push(vi, fail - .3, fail + .5, .5, 'orbit', slow=True); push(vi, fail + .6, fail + 2.1, 1, 'high2', result=True)
e = SIMS[MI]['dur'] - .02; push(MI, e - .001, e, .0004, 'orbitEnd', endcard=True)
json.dump(dict(total=T, seg=SEG, names=[NAMES[v['id']] for v in VEH], ids=[v['id'] for v in VEH], scores=[s['score'] for s in SIMS], failT=[s['failT'] for s in SIMS]), open(f'{D}/timeline.json', 'w'))
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'plan': print('total', T); sys.exit()
# ---------------- scène
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SPP', 8)); sc.cycles.adaptive_threshold = float(os.environ.get('ATH', .1))
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.denoising_quality = 'BALANCED'; sc.cycles.denoising_prefilter = 'FAST'
sc.cycles.max_bounces = 4; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2; sc.cycles.diffuse_bounces = 2; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = 720, 1280; sc.render.resolution_percentage = int(os.environ.get('PCT', 100))
sc.render.use_persistent_data = True; sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .45
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [l.name for l in []] else 'None'
col = sc.collection
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
for k, v in (('sun_disc', False), ('sun_elevation', math.radians(32)), ('sun_rotation', math.radians(205)), ('altitude', 200.0), ('air_density', 1.0), ('aerosol_density', 0.4)):
    if hasattr(sky, k): setattr(sky, k, v)
nt.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = .26
sunL = bpy.data.lights.new('sun', 'SUN'); sunL.energy = 4.2; sunL.angle = math.radians(1.2); sunL.color = (1, .96, .9)
so = bpy.data.objects.new('sun', sunL); col.objects.link(so); so.rotation_euler = (math.radians(58), 0, math.radians(25))
CA.init_mats()
def nmat(name, c1, c2, scale, rough=.8, bump=.3, c3=None, det=6):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    tc = t.nodes.new('ShaderNodeTexCoord'); n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = det
    t.links.new(tc.outputs['Object'], n.inputs['Vector']); r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
    if c3: e = r.color_ramp.elements.new(.75); e.color = (*c3, 1)
    t.links.new(n.outputs['Fac'], r.inputs['Fac']); t.links.new(r.outputs['Color'], b.inputs['Base Color'])
    n2 = t.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = scale * 18; t.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    bu = t.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; t.links.new(n2.outputs['Fac'], bu.inputs['Height']); t.links.new(bu.outputs['Normal'], b.inputs['Normal'])
    return m
S_ = CA.srgb
grass = nmat('grass', S_('#3f5a22'), S_('#6d7a34'), .5, rough=.95, bump=.8, c3=S_('#8c8448'))
asph = nmat('asph', S_('#2f3133'), S_('#4a4c4f'), 9, rough=.85, bump=.25)
grav = nmat('grav', S_('#7a7062'), S_('#a39886'), 6, rough=.95, bump=.5)
def plane(name, sx, sy, p, m):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.scale = (sx, sy, 1); o.location = p; o.data.materials.append(m); col.objects.link(o); return o
plane('ground', 1400, 1400, (0, 150, -0.02), grass); plane('road', 8.4, 520, (0, 180, 0), asph)
for s in (-1, 1): plane('shoulder', 1.6, 520, (s * 5.0, 180, -0.01), grav)
white = CA.mat('white', (.8, .8, .8), rough=.5)
for s in (-1, 1): plane('ligne', .15, 520, (s * 3.95, 180, .003), white)
for i in range(70): plane('pt', .12, 3, (0, -40 + i * 7, .003), white)
# dos-d'âne en caoutchouc (modules jaunes/noirs)
yel = CA.mat('yel', S_('#e7b416'), rough=.6); blk = CA.mat('rub', (.02, .02, .02), rough=.8)
segs = []; blk2 = CA.mat('rub2', (.035, .035, .035), rough=.75)
for j in range(8):
    o = CA.cyl('bseg', BUMPS['r'], BUMPS['w'] / 8 - .02, yel if j % 2 == 0 else blk2, axis='X', verts=48, p=(-BUMPS['w'] / 2 + (j + .5) * BUMPS['w'] / 8, 0, BUMPS['y']), bev=.015); segs.append(o)
bump = CA.join(segs, 'bump')
for o in segs: bpy.data.objects.remove(o)
for s in (-1, 1):
    b = bpy.data.objects.new('bumps', bump.data); b.location = (s * BUMPS['w'] / 2, BUMPS['z0'] + (.8 if s > 0 else 0), 0); col.objects.link(b)
    a = b.modifiers.new('arr', 'ARRAY'); a.count = BUMPS['n']; a.use_relative_offset = False; a.use_constant_offset = True; a.constant_offset_displace = (0, BUMPS['dz'], 0)
# panneaux / portiques
from PIL import Image, ImageDraw, ImageFont
FT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def imgmat(name, w, h, draw):
    im = Image.new('RGB', (w, h), 'white'); draw(ImageDraw.Draw(im), w, h); p = f'/tmp/{name}.png'; im.save(p)
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; tx = t.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(p)
    t.links.new(tx.outputs['Color'], t.nodes['Principled BSDF'].inputs['Base Color']); t.nodes['Principled BSDF'].inputs['Roughness'].default_value = .4; return m
def card(name, sx, sz, p, m):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bm.loops.layers.uv.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5, calc_uvs=True); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.data.materials.append(m); o.rotation_euler = (math.pi / 2, 0, math.pi); o.scale = (sx, sz, 1); o.location = p; col.objects.link(o)
    o2 = bpy.data.objects.new(name + 'b', me); o2.rotation_euler = (math.pi / 2, 0, 0); o2.scale = (sx, sz, 1); o2.location = (p[0], p[1] - .01, p[2]); col.objects.link(o2); return o
metal = CA.M['alu']
for i in range(10, 100, 10):
    y = BUMPS['z0'] + (i - 1) * BUMPS['dz'] + 1.2
    def dr(d, w, h, i=i): d.rectangle((0, 0, w, h), fill='white'); d.rectangle((8, 8, w - 8, h - 8), outline=(200, 20, 30), width=18); d.text((w / 2, h / 2), str(i), fill=(20, 20, 20), font=ImageFont.truetype(FT, 150), anchor='mm')
    card('sg', 1.2, .8, (-5.6, y, 2.1), imgmat(f'sign{i}', 360, 240, dr)); col.objects.link(CA.cyl('pole', .04, 2.2, metal, axis='Z', p=(-5.6, y + .03, 1.1)))
def gantry(y, txt, chk):
    for s in (-1, 1): col.objects.link(CA.box('gp', (.25, .25, 6), (s * 5.8, y, 3), white, bev=.02))
    def dr(d, w, h):
        if chk:
            for a in range(32):
                for b2 in range(4): d.rectangle((a * w / 32, b2 * h / 4, (a + 1) * w / 32, (b2 + 1) * h / 4), fill='black' if (a + b2) % 2 else 'white')
            d.rectangle((w * .3, h * .15, w * .7, h * .85), fill='white'); d.text((w / 2, h / 2), txt, fill='black', font=ImageFont.truetype(FT, int(h * .5)), anchor='mm')
        else: d.rectangle((0, 0, w, h), fill=(205, 25, 35)); d.text((w / 2, h / 2), txt, fill='white', font=ImageFont.truetype(FT, int(h * .55)), anchor='mm')
    card('ban', 11.8, 1.3, (0, y, 6.2), imgmat('ban' + str(chk), 1180, 130, dr))
gantry(BUMPS['z0'] - 4, "100 DOS-D'ÂNE", False); gantry(BUMPS['z0'] + 100 * BUMPS['dz'] + 4, 'ARRIVÉE', True)
for a in range(16):
    for b2 in range(2): plane('dam', 8.4 / 16, .5, (-4.2 + (a + .5) * 8.4 / 16, BUMPS['z0'] + 100 * BUMPS['dz'] + 4 + (b2 - .5) * .5, .004), white if (a + b2) % 2 else blk)
# arbres (3 modèles instanciés)
import random; R = random.Random(5)
leaf = nmat('leaf', S_('#26401a'), S_('#5a7a2e'), 4, rough=.9, bump=1.0, c3=S_('#3b5a22')); bark = CA.mat('bark', S_('#4a3727'), rough=.9)
protos = []
for k in range(3):
    tc = bpy.data.collections.new(f'tree{k}'); parts = []
    parts.append(CA.cyl('tr', .18, 3, bark, axis='Z', p=(0, 0, 1.5)))
    for j in range(14):
        rr = .7 + R.random() * .7; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rr); me = bpy.data.meshes.new('f'); bm.to_mesh(me); bm.free()
        a = R.random() * 6.28; d = R.random() * 1.6; f = bpy.data.objects.new('f', me); f.data.materials.append(leaf); f.location = (math.cos(a) * d, math.sin(a) * d, 3.2 + R.random() * 3.2); f.scale = (1, 1, .8)
        tx = bpy.data.textures.new('n', 'CLOUDS'); tx.noise_scale = .25; tx.noise_depth = 3; md = f.modifiers.new('d', 'DISPLACE'); md.texture = tx; md.strength = .7; md.mid_level = .6; parts.append(f)
    t = CA.join(parts, f'tree{k}')
    for p in parts: bpy.data.objects.remove(p)
    for q in t.data.polygons: q.use_smooth = False
    tc.objects.link(t); protos.append(tc)
for i in range(340):
    s = R.choice((-1, 1)); x = s * (9 + (R.random() ** 1.5) * 110); y = -60 + R.random() * 440
    e = bpy.data.objects.new('t', None); e.instance_type = 'COLLECTION'; e.instance_collection = R.choice(protos); e.location = (x, y, 0); e.rotation_euler = (0, 0, R.random() * 6); sc_ = .8 + R.random() * .6; e.scale = (sc_, sc_, sc_); col.objects.link(e)
# collines lointaines
hill = nmat('hill', S_('#4d6340'), S_('#6f7f5a'), .05, rough=1, bump=.1)
for s in (-1, 1):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=60, y_segments=120, size=.5); me = bpy.data.meshes.new('h'); bm.to_mesh(me); bm.free()
    h = bpy.data.objects.new('hill', me); h.scale = (300, 1100, 1); h.location = (s * 330, 150, -2); h.data.materials.append(hill); col.objects.link(h)
    tx = bpy.data.textures.new('hn', 'CLOUDS'); tx.noise_scale = .25; md = h.modifiers.new('d', 'DISPLACE'); md.texture = tx; md.strength = 70; md.texture_coords = 'GLOBAL'
# voitures
CARS = []
for V in VEH:
    car, wheels, parts = CA.build(V['id'], V, col, PLATES[V['id']]); CARS.append((car, wheels, parts))
for o in bpy.data.objects:
    if o.type in ('MESH', 'EMPTY'): o.rotation_mode = 'QUATERNION' if o.name.split('.')[0] in [v['id'] for v in VEH] or '_w' in o.name or o.parent else o.rotation_mode
camd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', camd); col.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; camd.clip_end = 2000
# ---------------- animation
def c2b_p(a): return Vector((a[0], a[2], a[1]))
def c2b_q(a): return Quaternion((a[6], -a[3], -a[5], -a[4]))
def frame_at(vi, st):
    S = SIMS[vi]; fi = max(0, min(len(S['frames']) - 1.001, st * 60)); i = int(fi); u = fi - i; A = S['frames'][i]; B = S['frames'][min(i + 1, len(S['frames']) - 1)]; return A, B, u, i
def lerpT(A, B, u):
    p = c2b_p(A).lerp(c2b_p(B), u); qa, qb = c2b_q(A), c2b_q(B)
    if qa.dot(qb) < 0: qb.negate()
    return p, qa.slerp(qb, u)
def place(vi, st):
    car, wheels, parts = CARS[vi]; A, B, u, i = frame_at(vi, st); p, q = lerpT(A['c'], B['c'], u)
    car.location = p; car.rotation_mode = 'QUATERNION'; car.rotation_quaternion = q
    for k in range(4): wp, wq = lerpT(A['w'][k], B['w'][k], u); wheels[k].rotation_mode = 'QUATERNION'; wheels[k].location = wp; wheels[k].rotation_quaternion = wq
    for k, (o, lp) in parts.items():
        o.rotation_mode = 'QUATERNION'
        if k in A['p']:
            o.parent = None; pp, pq = lerpT(A['p'][k], B['p'].get(k, A['p'][k]), u); o.location = pp; o.rotation_quaternion = pq
        else: o.parent = None; o.location = p + q @ Vector(lp); o.rotation_quaternion = q
    sp = SM[vi]; a, b = sp[i], sp[min(i + 1, len(sp) - 1)]
    return p, Vector((a[0] + (b[0] - a[0]) * u, a[2] + (b[2] - a[2]) * u, a[1] + (b[1] - a[1]) * u)), A['n']
def campose(seg, st, pos, sp, V):
    Lh = V['half'][2] * 2; H = V['half'][1] * 2; u = (st - seg['s0']) / max(1e-6, seg['s1'] - seg['s0']); vi = seg['vi']; S = SIMS[vi]; fov = 50
    def smz(t): a = SM[vi][min(len(S['frames']) - 1, int(t * 60))]; return Vector((a[0], a[2], a[1]))
    c = seg['cam']; X = lambda x, y, z: Vector((x, y, z))
    if c == 'chase': p = sp + X(1.8, -5.5 - Lh * .9, 1.6 + H); l = sp + X(0, 6, .4)
    elif c == 'side': p = X(-6.5 - Lh * .6, sp.y + 1 + u * 1.5, 1.2 + H * .3); l = sp + X(0, .5, .2)
    elif c == 'side2': p = X(7 + Lh * .6, sp.y - 2, 2.4 + H * .3); l = sp + X(0, 1, .2)
    elif c == 'front': m = smz((seg['s0'] + seg['s1']) / 2); p = X(3.6 + V['half'][0] + V['wr'] * 2, m.y + 7 + Lh + V['wr'] * 6, .9 + H * .3); l = sp + X(0, 0, .3); fov = 42
    elif c == 'wheel': p = sp + X(V['track'] + V['ww'] + 1.8, Lh * .55 + 1.6, -sp.z + 1.0); l = sp + X(0, -Lh * .2, -.1); fov = 58
    elif c == 'high': p = sp + X(6, -7 - Lh * .5, 8 + H); l = sp + X(0, 3, 0)
    elif c == 'high2': a = smz(seg['s0']); p = X(a.x + 3.5 + Lh * .3, a.y + 7 + Lh * .5, 9.5 + H); l = sp.copy()
    elif c == 'orbit': a = smz(seg['s0']); ang = -.6 + u * .9; r = 6 + Lh * .7; p = X(a.x + math.cos(ang) * r, a.y + 4 + math.sin(ang) * r, 1.6 + H * .5); l = pos.copy(); fov = 46
    elif c == 'hero': p = sp + X(5.8, 8.5, -sp.z + 1.4); l = sp + X(0, 0, .2); fov = 40
    else: p = sp + X(5.5, 7, 2.5); l = sp + X(0, 0, .8)
    return p, l, fov, (-0.09 if not seg.get('cover') else -0.12)
def setcam(p, l, fov, shift):
    cam.location = p; cam.rotation_quaternion = (l - p).to_track_quat('-Z', 'Y'); camd.lens = 18 / math.tan(math.radians(fov) / 2); camd.shift_y = shift
def seg_at(t):
    for s in SEG:
        if s['t0'] <= t < s['t1']: return s
    return SEG[-1]
def pose(t, seg=None):
    seg = seg or seg_at(t); st = min(seg['s1'], seg['s0'] + (t - seg['t0']) * seg['rate'])
    for i, (car, wh, parts) in enumerate(CARS):
        vis = i == seg['vi']
        for o in [car] + wh + [o for o, _ in parts.values()] + list(car.children): o.hide_render = not vis
    pos, sp, n = place(seg['vi'], st); p, l, fov, sh = campose(seg, st, pos, sp, VEH[seg['vi']]); setcam(p, l, fov, sh)
    so.location = sp + Vector((10, -15, 20)); return seg
ANIM = []
def keyall(f):
    for i, (car, wh, parts) in enumerate(CARS):
        for o in [car] + wh + [o for o, _ in parts.values()]:
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); o.keyframe_insert('hide_render', frame=f)
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); camd.keyframe_insert('lens', frame=f); camd.keyframe_insert('shift_y', frame=f)
def render_frames(frames, od):
    os.makedirs(od, exist_ok=True)
    for f in frames:
        out = f'{od}/{f:05d}.jpg'
        if os.path.exists(out) and od.endswith('fr'): continue
        q = time.time(); t = f / FPS; seg = seg_at(t)
        for o in bpy.data.objects: o.animation_data_clear()
        camd.animation_data_clear()
        for df in (-.25, 0, .25):  # flou de bougé : sous-images dans le même plan
            tt = min(max(t + df / FPS, seg['t0']), seg['t1'] - 1e-4); pose(tt, seg); keyall(f + df)
        sc.frame_set(f); sc.render.filepath = out; bpy.ops.render.render(write_still=True)
        print('TIME', f, round(time.time() - q, 1), flush=True)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'still':
        ts = [float(x) for x in a[1].split(',')]; render_frames([round(t * FPS) for t in ts], f'{D}/st')
    else:
        f0, f1 = (int(x) for x in a[1].split('-')) if a else (0, int(T * FPS) + 1)
        render_frames(range(f0, f1), f'{D}/fr')
