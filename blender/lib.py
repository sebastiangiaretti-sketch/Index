"""Base de la maqueta: mallas, cuerpos con esqueleto, pasos, río y cámaras."""
import bpy, math, os, pickle, hashlib
import numpy as np
from mathutils import Matrix
from skimage.measure import marching_cubes

FPS = 24
CUTS = [0, .75, 2, 3.75, 4.5, 5, 6, 7.5, 8.5, 9.25, 10.5, 11.75, 13.25, 16, 17.5, 18.75, 20.25,
        21.5, 23.5, 25, 27, 28.5, 29.75, 31.75, 33.5, 35.75, 38, 45]
F0 = [round(c * FPS) + 1 for c in CUTS]          # primer cuadro de cada toma
assert F0[-1] == 1081 and len(CUTS) == 28
CACHE = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'ola_cache'); os.makedirs(CACHE, exist_ok=True)
A = lambda *v: np.array(v, float)
GROUND, BUILD, FAR, SKIN, WATER, MARK, CARC = .56, .70, .80, .86, (.17, .43, .30), .92, .76   # agua de relave: verde jade

# ---------- colores (planos, sin texturas) ----------
PINK = (.42, .24, .16); BLACK = (.015, .015, .018); GLASS = (.03, .05, .07)
COL = dict(cerros=(.20, .115, .07), quebrada=(.20, .115, .07), ladera=(.22, .14, .08), muro=(.27, .20, .13), trozo=(.25, .18, .115), grietas=(.25, .18, .12), roca=(.17, .11, .075), piedra=(.19, .13, .09), piedrita=(.19, .13, .09), terron=(.18, .12, .08),
    coiron=(.42, .30, .07), andes=(.21, .19, .21), cerro=(.15, .16, .11), calzada=(.085, .087, .093), calles=(.085, .087, .093), ciclovia=(.10, .06, .055), paseo=(.33, .31, .29), veredas=(.32, .30, .28), suelo=(.15, .15, .13), riberas=(.13, .16, .08), cauce=(.30, .28, .25), marcas=(.55, .55, .52),
    platano=[(.13, .09, .055), (.24, .15, .035)], arbol=[(.13, .09, .055), (.09, .15, .04)], farol=(.10, .10, .11), barandas=(.36, .39, .42), puente=(.33, .31, .28), COSTANERA=(.15, .25, .34), TITANIUM=(.10, .22, .30), mall=(.42, .37, .31), escalinata=(.34, .32, .29), balcon=(.38, .35, .31),
    micro=[(.42, .02, .02), GLASS], auto_heroe=(.30, .32, .35), bici=(.02, .16, .20), tronco=(.16, .09, .045), rama=(.14, .085, .045), log=(.16, .09, .045), conejo=(.24, .17, .11), ave=(.03, .03, .035), baston=(.13, .06, .025), bolso=(.42, .34, .22), correa=(.25, .02, .02))
CARS = [(.42, .42, .42), (.32, .02, .02), (.03, .08, .25), (.05, .05, .055), (.24, .25, .27), (.40, .28, .04)]; TOWERS = [(.36, .32, .26), (.14, .22, .29), (.40, .38, .35), (.30, .20, .14), (.24, .26, .28)]
CLOTH = [((.05, .16, .30), (.04, .05, .09)), ((.32, .05, .04), (.05, .05, .06)), ((.40, .30, .06), (.10, .13, .22)), ((.10, .20, .10), (.16, .12, .08)), ((.38, .36, .34), (.05, .06, .10)), ((.24, .08, .22), (.05, .05, .06))]
HAIRS = [(.05, .025, .012), (.02, .014, .010), (.12, .06, .02)]
_mat, _cnt = {}, {}
def mat(c):
    c = tuple(round(float(x), 3) for x in c)
    if c not in _mat: m = _mat[c] = bpy.data.materials.new('color'); m.diffuse_color = (*c, 1); m.roughness = .8
    return _mat[c]
def paint(o, name, g):
    """color por objeto (las mallas se comparten entre copias)"""
    if o.type != 'MESH': return
    k = name.split('.')[0]; n = _cnt[k] = _cnt.get(k, -1) + 1
    if isinstance(g, tuple): cs = [g]
    elif isinstance(g, list): cs = g
    elif k == 'auto': cs = [CARS[n % 6], GLASS]
    elif k == 'auto_heroe': cs = [COL[k], GLASS]
    elif k in ('sedan', 'suv', 'hatch', 'van'): cs = [CARS[n % 6], GLASS]
    elif k == 'edificio' or k.startswith('oval'): cs = [TOWERS[(n*3 + n//5) % 5]] if k == 'edificio' else [(.10, .16, .20)]
    else: cs = COL.get(k, COL.get(k.split('_')[0], (g, g, g))); cs = cs if isinstance(cs, list) else [cs]
    if k == 'platano': cs = [cs[0], [(.24, .15, .035), (.16, .15, .04), (.27, .12, .03)][n % 3]]
    me = o.data
    while len(me.materials) < max(len(cs), 1): me.materials.append(None)
    for i, c in enumerate(cs[:len(o.material_slots)]): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = mat(c)

# ---------- mates ----------
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def unit(v): return v / (np.linalg.norm(v) + 1e-12)
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def keys(u, *ks):
    """interpolación suave entre (tiempo, valor)"""
    if u <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if u <= b: return lerp(np.asarray(va, float), np.asarray(vb, float), ss(a, b, u))
    return np.asarray(ks[-1][1], float)
def frame(d, side):
    d = unit(d); s = unit(side - d * (side @ d)); return np.stack([s, d, np.cross(s, d)], 1)
def ik2(a, c, l1, l2, pole):
    """codo o rodilla: articulación intermedia que apunta hacia pole"""
    v = c - a; L = np.linalg.norm(v); d = v / (L + 1e-9); L2 = min(L, (l1 + l2) * .999)
    if L > L2: c = a + d * L2
    x = np.clip((l1*l1 - l2*l2 + L2*L2) / (2*L2), -l1, l1)
    p = unit(pole - d * (pole @ d)); return a + d*x + p*math.sqrt(max(l1*l1 - x*x, 0)), c
def vnoise(p, seed=0):
    """ruido de valor suave en numpy, p (...,k)"""
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p - i; f = f*f*(3-2*f); k = p.shape[-1]; out = 0
    for c in range(1 << k):
        h = np.full(p.shape[:-1], seed*7919 + 12345, np.int64); w = 1.
        for a in range(k):
            b = c >> a & 1; h = (h ^ (i[..., a] + b)) * [73856093, 19349663, 83492791][a] & 0x7fffffff; h ^= h >> 13
            w = w * (f[..., a] if b else 1 - f[..., a])
        h = (h * 1103515245 + 12345) & 0x7fffffff; out = out + w * ((h >> 8 & 0xffff) / 32767.5 - 1)
    return out
def fbm(p, oct=4, seed=0):
    p = np.asarray(p, float); out = 0
    for o in range(oct):
        c, s = math.cos(.6 + 1.1*o), math.sin(.6 + 1.1*o); q = p.copy(); q[..., 0] = c*p[..., 0] - s*p[..., 1]; q[..., 1] = s*p[..., 0] + c*p[..., 1]
        if p.shape[-1] > 2: z = q[..., 2].copy(); q[..., 2] = c*z - s*q[..., 0]; q[..., 0] = c*q[..., 0] + s*z
        out = out + vnoise(q * 2**o, seed + o) / 2**o
    return out

# ---------- mallas ----------
class M:
    def __init__(s): s.v = []; s.f = []; s.n = 0; s.cut = []
    def add(s, v, f):
        v = np.asarray(v, float).reshape(-1, 3); s.v.append(v); s.f += [tuple(int(i) + s.n for i in q) for q in f]; s.n += len(v); return s
    def box(s, c, d, R=None, taper=(1, 1)):
        x, y, z = [q / 2 for q in d]
        v = np.array([[a*x*(taper[0] if k > 0 else 1), b*y*(taper[1] if k > 0 else 1), k*z] for k in (-1, 1) for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))])
        if R is not None: v = v @ np.asarray(R).T
        return s.add(v + np.asarray(c, float), [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def tube(s, pts, r, n=10, cap=True):
        pts = np.asarray(pts, float); r = np.broadcast_to(r, len(pts)); V = []
        for i, p in enumerate(pts):
            d = unit(pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]); Q = frame(d, A(1, .013, .02) if abs(d[0]) < .9 else A(0, 1, .02))
            a = np.arange(n) * 2*math.pi/n; V.append(p + r[i] * (np.cos(a)[:, None]*Q[:, 0] + np.sin(a)[:, None]*Q[:, 2]))
        m = len(pts); F = [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j) for i in range(m-1) for j in range(n)]
        F = [q[::-1] for q in F]
        if cap: F += [tuple(range(n)), tuple(range((m-1)*n, m*n))[::-1]]
        return s.add(np.concatenate(V), F)
    def loft(s, secs):
        n = len(secs[0]); m = len(secs)
        F = [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j) for i in range(m-1) for j in range(n)]
        return s.add(np.concatenate(secs), F + [tuple(range(n))[::-1], tuple(range((m-1)*n, m*n))])
    def grid(s, P):
        h, w = P.shape[:2]
        i = np.arange(h*w).reshape(h, w); q = np.stack([i[:-1,:-1], i[:-1,1:], i[1:,1:], i[1:,:-1]], -1).reshape(-1, 4)
        return s.add(P.reshape(-1, 3), q)
    def mesh(s, name, smooth=False):
        me = bpy.data.meshes.new(name); v = np.concatenate(s.v); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
        lens = np.array([len(f) for f in s.f]); me.loops.add(int(lens.sum())); me.polygons.add(len(s.f))
        me.loops.foreach_set('vertex_index', np.concatenate([np.array(f) for f in s.f]) if len(set(lens)) > 1 else np.array(s.f).ravel())
        me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(lens)[:-1]])); me.update(calc_edges=True)
        if s.cut:           # partes con segundo color: (desde, hasta)
            mi = np.zeros(len(s.f), np.int32)
            for a, b in s.cut: mi[a:b] = 1
            me.materials.append(None); me.materials.append(None); me.polygons.foreach_set('material_index', mi)
        me.polygons.foreach_set('use_smooth', np.full(len(s.f), smooth)); me.validate(); return me

class Stage:
    """qué objeto se ve en qué tomas"""
    cur = None; vis = {}; cols = {}
def col(name):
    if name not in Stage.cols:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); Stage.cols[name] = c
    return Stage.cols[name]
def put(me, name=None, g=BUILD, loc=(0, 0, 0), rot=(0, 0, 0), sc=1, parent=None):
    if isinstance(me, M): me = me.mesh(name or 'm')
    o = bpy.data.objects.new(name or getattr(me, 'name', 'vacio'), me); col(Stage.cur).objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.scale = (sc,)*3 if np.isscalar(sc) else sc; o.color = (*g, 1) if isinstance(g, tuple) else (g, g, g, 1)
    if parent: o.parent = parent
    paint(o, name or '', g); return o

def channels(idb, idtype, frames, tracks):
    """curvas de animación en bloque: {(ruta, índice): valores}"""
    ad = idb.animation_data_create()
    if ad.action is None:
        ac = bpy.data.actions.new(idb.name); sl = ac.slots.new(id_type=idtype, name=idb.name); ac.layers.new('L').strips.new(type='KEYFRAME')
        ad.action = ac; ad.action_slot = sl
    cb = ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    for (path, i), vals in tracks.items():
        fc = cb.fcurves.find(path, index=i) or cb.fcurves.new(path, index=i); n = len(frames); kp = fc.keyframe_points; kp.add(n)
        kp.foreach_set('co', np.stack([frames, vals], 1).astype(np.float32).ravel()); kp.foreach_set('interpolation', np.full(n, 1 if path not in ('hide_render', 'hide_viewport') else 0, np.int32)); fc.update()
def quats(Rs):
    q = np.array([Matrix(R).to_quaternion() for R in Rs])
    for i in range(1, len(q)):
        if q[i] @ q[i-1] < 0: q[i] = -q[i]
    return q
def anim(o, sh, fn):
    """fn(u)->(pos, R) en segundos locales de la toma"""
    P, R = zip(*[fn(u) for u in sh.us]); q = quats(R); P = np.array(P); o.rotation_mode = 'QUATERNION'
    channels(o, 'OBJECT', sh.fr, {**{('location', i): P[:, i] for i in range(3)}, **{('rotation_quaternion', i): q[:, i] for i in range(4)}}); return o
def bake(o, sh, fn, step=1):
    """deforma la malla cuadro a cuadro (shape keys absolutas); fn(u)->verts"""
    n = len(o.data.vertices); us = sh.us[::step]; o.shape_key_add(name='b')
    for u in us: o.shape_key_add(name=f'{u:.2f}', from_mix=False).data.foreach_set('co', np.asarray(fn(u), np.float32).ravel())
    k = o.data.shape_keys; k.use_relative = False; fr = [b.frame for b in k.key_blocks][1:]
    channels(k, 'KEY', sh.fr[::step], {('eval_time', 0): fr}); return o

# ---------- cuerpos por campo de distancia ----------
def cap(bone, a, b, ra, rb=None, k=None): return dict(b=bone, t='c', a=A(*a), e=A(*b), ra=ra, rb=ra if rb is None else rb)
def ell(bone, c, r, R=None): return dict(b=bone, t='e', c=A(*c), r=A(*r), R=np.eye(3) if R is None else R)
def sdf(p, P):
    if p['t'] == 'c':
        ab = p['e'] - p['a']; t = np.clip((P - p['a']) @ ab / (ab @ ab), 0, 1); return np.linalg.norm(P - p['a'] - t[..., None]*ab, axis=-1) - lerp(p['ra'], p['rb'], t)
    q = (P - p['c']) @ p['R']; k0 = np.linalg.norm(q / p['r'], axis=-1); k1 = np.linalg.norm(q / p['r']**2, axis=-1); return k0*(k0 - 1)/(k1 + 1e-9)
def bounds(parts):
    lo = np.min([np.minimum(p['a'], p['e']) - max(p['ra'], p['rb']) if p['t'] == 'c' else p['c'] - p['r'].max() for p in parts], 0)
    hi = np.max([np.maximum(p['a'], p['e']) + max(p['ra'], p['rb']) if p['t'] == 'c' else p['c'] + p['r'].max() for p in parts], 0); return lo, hi
def organic(parts, vox, k, soft, rough=0, rfreq=1):
    """unión suave de piezas -> malla + pesos por hueso (con caché en disco)"""
    key = hashlib.md5(pickle.dumps((parts, vox, k, soft, rough, rfreq, 6))).hexdigest(); fp = f'{CACHE}/{key}.pkl'
    if os.path.exists(fp): return pickle.load(open(fp, 'rb'))
    lo, hi = bounds(parts); pad = vox*3 + abs(rough); ax = [np.arange(l - pad, h + pad, vox) for l, h in zip(lo, hi)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); d = None
    for p in parts:
        e = sdf(p, G)
        if d is None: d = e
        else: h = np.maximum(k - np.abs(d - e), 0) / k; d = np.minimum(d, e) - h*h*k/4
    if rough: d = d + rough * fbm(G*rfreq, 3, 5)
    v, f, _, _ = marching_cubes(d, 0, spacing=(vox,)*3); v = v + [a[0] for a in ax]
    from scipy.sparse import coo_matrix
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); C = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v),)*2).tocsr(); C = C + C.T; dg = np.asarray(C.sum(1))
    for w_ in (.6, -.55, .6, -.55, .6, -.5): v = v + w_*((C @ v)/dg - v)       # reparte los vértices sin encoger
    names = sorted({p['b'] for p in parts}); D = np.full((len(v), len(names)), 9.)
    for p in parts: i = names.index(p['b']); D[:, i] = np.minimum(D[:, i], sdf(p, v))
    W = np.exp(-(D - D.min(1, keepdims=True)) / soft); W[W < .04] = 0; W /= W.sum(1, keepdims=True)
    for _ in range(int(soft/vox*4) + 2): W = .4*W + .6*(C @ W)/dg
    W[W < .02] = 0; W /= W.sum(1, keepdims=True)
    r = (v, f[:, ::-1], names, W); pickle.dump(r, open(f'{fp}.{os.getpid()}', 'wb')); os.replace(f'{fp}.{os.getpid()}', fp); return r
def blob(name, parts, vox, k=.05, rough=0, rfreq=1, smooth=True):
    v, f, _, _ = organic(parts, vox, k, .02, rough, rfreq); return M().add(v, f).mesh(name, smooth)

class Rig:
    """huesos sueltos con reposo sin giro: pose = (posición, rotación) en mundo"""
    def __init__(s, name, rest, layers, g=SKIN, dye=None):
        s.rest = rest; s.name = name; ar = bpy.data.armatures.new(name); s.o = put(ar, name + '_rig')
        bpy.context.view_layer.objects.active = s.o; bpy.ops.object.mode_set(mode='EDIT')
        for b, p in rest.items(): e = ar.edit_bones.new(b); e.head = p; e.tail = A(*p) + A(0, .06, 0)
        bpy.ops.object.mode_set(mode='OBJECT'); ar.display_type = 'WIRE'; s.o.hide_viewport = False; s.meshes = []
        for i, (parts, vox, k, soft, dg) in enumerate(layers):
            v, f, names, W = organic(parts, vox, k, soft); o = put(M().add(v, f).mesh(f'{name}_{i}', True), f'{name}_{i}', g + dg); s.meshes.append(o)
            if dye:                     # dye[i]: color, o (colores, función hueso/altura -> índice por vértice)
                q = dye[i]; cs, fn = q if callable(q[1]) else ([q], None)
                while len(o.data.materials) < len(cs): o.data.materials.append(None)
                for k, c in enumerate(cs): o.material_slots[k].link = 'OBJECT'; o.material_slots[k].material = mat(c)
                if fn: vi = fn(np.array(names)[W.argmax(1)], v); o.data.polygons.foreach_set('material_index', np.median(vi[f], 1).astype(np.int32))
            for j, b in enumerate(names):
                vg = o.vertex_groups.new(name=b)
                for q in np.nonzero(W[:, j])[0].tolist(): vg.add([q], float(W[q, j]), 'REPLACE')
            m = o.modifiers.new('rig', 'ARMATURE'); m.object = s.o; o.parent = s.o; c = o.modifiers.new('piel', 'CORRECTIVE_SMOOTH'); c.iterations = 8; c.factor = .5; c.show_viewport = c.show_render = i == 0
    def animate(s, sh, fn, us=None):
        us = sh.us if us is None else us; poses = [fn(u) for u in us]; tr = {}
        for b, j in s.rest.items():
            P = np.array([p[b][0] for p in poses]) - A(*j); q = quats([p[b][1] for p in poses]); pre = f'pose.bones["{b}"].'
            for i in range(3): tr[pre + 'location', i] = P[:, i]
            for i in range(4): tr[pre + 'rotation_quaternion', i] = q[:, i]
        channels(s.o, 'OBJECT', sh.fr, tr); return s
    def hold(s, bone, me, g=SKIN, loc=(0, 0, 0), rot=(0, 0, 0)):
        """objeto pegado a un hueso; loc en coordenadas de reposo relativas al hueso"""
        o = put(me, None, g, loc, rot); o.parent = s.o; o.parent_type = 'BONE'; o.parent_bone = bone
        h = s.rest[bone]; o.matrix_parent_inverse = Matrix.Translation((-h[0], -.06-h[1], -h[2])); return o

# ---------- personas ----------
HR = dict(pelvis=(0,0,.93), spine=(0,0,1.07), head=(0,.012,1.472))
for s_, x_ in (('L', -1), ('R', 1)):
    HR.update({'th'+s_: (x_*.092,0,.90), 'sh'+s_: (x_*.105,.008,.49), 'ft'+s_: (x_*.115,-.005,.085),
               'ua'+s_: (x_*.172,0,1.385), 'fa'+s_: (x_*(.172+.6*.27),0,1.385-.8*.27), 'ha'+s_: (x_*(.172+.6*.51),0,1.385-.8*.51)})
L_TH = np.linalg.norm(A(*HR['thR'])-A(*HR['shR'])); L_SH = np.linalg.norm(A(*HR['shR'])-A(*HR['ftR'])); L_UA, L_FA = .27, .24
def person(name, h=1.70, sex='f', hair='long', top='shirt', bottom='pants', fat=1., hero=False, extra=(), g=SKIN, cloth=None):
    j = {k: A(*v) for k, v in HR.items()}; w = .95 if sex == 'f' else 1.06; f = fat; B = []; add = B.append
    hipw = 1.08 if sex == 'f' else .98; puff = {'shirt': .004, 'jacket': .018, 'vest': .014, 'bare': 0}[top]
    add(ell('pelvis', (0,-.005,.945), (.158*hipw*f,.108*f,.115))); add(ell('spine', (0,.004,1.09), (.132*w*f+puff,.098*f+puff,.15)))
    add(ell('spine', (0,.0,1.27), (.158*w+puff,.108*f+puff,.17))); add(cap('spine', (-.13*w,-.005,1.385), (.13*w,-.005,1.385), .055+puff))
    if sex == 'f': add(ell('spine', (0,.075,1.255), (.115,.055,.06)))
    add(cap('spine', (0,-.014,1.38), (0,.002,1.50), .054, .047)); add(cap('spine', (-.115,-.012,1.385), (-.03,-.014,1.445), .042, .04)); add(cap('spine', (.115,-.012,1.385), (.03,-.014,1.445), .042, .04))
    for s, x in (('L', -1), ('R', 1)):
        th, sh, ft, ua, fa, ha = [j[q+s] for q in ('th','sh','ft','ua','fa','ha')]; pt = .012 if bottom in ('pants',) else 0
        add(cap('th'+s, th, sh, .082*f+pt, .052+pt)); add(cap('sh'+s, sh, ft, .05+pt, .036+pt*1.6)); add(ell('sh'+s, lerp(sh, ft, .3)+A(0,-.018,0), (.048+pt,.052+pt,.12)))
        add(cap('ft'+s, ft+A(0,-.03,-.045), ft+A(x*.012,.125,-.055), .038, .031)); add(cap('ft'+s, ft, ft+A(0,.04,-.04), .038, .034))
        sl = .008 if top != 'jacket' else .02
        add(cap('ua'+s, ua, fa, .043*w+sl, .034+sl)); add(cap('fa'+s, fa, ha, .037+(sl if top != 'bare' else 0), .025+sl*.7))
        d = unit(ha - fa); add(cap('ha'+s, ha+d*.02, ha+d*.09, .03, .024)); add(cap('ha'+s, ha+d*.09, ha+d*.155, .023, .012)); add(cap('ha'+s, ha+d*.03, ha+d*.085+A(0,.045,0), .015, .01))
    if bottom in ('skirt', 'dress'):
        L = .50 if bottom == 'skirt' else .36
        for i in range(12):
            a = i*2*math.pi/12; dx, dy = math.cos(a), math.sin(a); add(cap('sk', (dx*.09,dy*.07,.96), (dx*.165,dy*.15,L), .055, .04))
    body = [B, .012, .05, .022, 0]
    # cabeza con facciones
    H = []; o = j['head']; e = lambda c, r, R=None: H.append(ell('head', o + A(*c), r, R)); c_ = lambda a, b, ra, rb=None: H.append(cap('head', o+A(*a), o+A(*b), ra, rb))
    e((0,-.012,.125), (.074,.093,.088)); e((0,.028,.075), (.062,.066,.085)); e((0,.045,.012), (.044,.045,.032)); c_((0,.075,-.006), (0,.078,-.004), .02)
    c_((0,.09,.095), (0,.112,.058), .010, .015); e((-.013,.098,.053), (.010,.010,.009)); e((.013,.098,.053), (.010,.010,.009))
    c_((-.038,.082,.112), (-.010,.092,.110), .010); c_((.038,.082,.112), (.010,.092,.110), .010); e((-.040,.060,.055), (.026,.024,.026)); e((.040,.060,.055), (.026,.024,.026)); e((-.029,.070,.086), (.017,.014,.012)); e((.029,.070,.086), (.017,.014,.012))
    c_((-.02,.084,.026), (.02,.084,.026), .008); c_((-.016,.082,.014), (.016,.082,.014), .009); c_((0,-.02,.03), (0,-.012,-.07), .05, .052)
    for x in (-1, 1): e((x*.074,-.008,.075), (.010,.02,.032), ry(x*.2))
    eyes = [ell('head', o + A(x*.029,.0795,.089), (.0115,.0115,.0075)) for x in (-1, 1)]; Hh = []
    he = lambda c, r, R=None: Hh.append(ell('head', o + A(*c), r, R)); hc = lambda a, b, ra, rb=None: Hh.append(cap('head', o+A(*a), o+A(*b), ra, rb))
    if hair != 'bald': he((0,-.03,.142), (.083,.092,.083)); he((0,-.055,.09), (.077,.065,.08))
    if hair == 'long': hc((-.045,-.06,.08), (-.05,-.075,-.13), .045, .03); hc((.045,-.06,.08), (.05,-.075,-.13), .045, .03); hc((0,-.075,.08), (0,-.095,-.15), .05, .035)
    if hair == 'pony': hc((0,-.10,.13), (0,-.16,.08), .025, .035); hc((0,-.16,.08), (0,-.15,-.08), .035, .015)
    if hair == 'bun': he((0,-.125,.155), (.042,.036,.04)); he((0,-.02,.155), (.080,.088,.075))
    if hair == 'beret': Hh.clear(); he((0,-.05,.085), (.075,.062,.055)); he((.012,-.005,.205), (.115,.12,.032), rx(.16) @ ry(.13)); he((0,-.008,.175), (.083,.095,.035), rx(.12)); hc((.0,-.01,.232), (.0,-.01,.245), .006)
    if hair == 'helmet': Hh.clear(); he((0,-.015,.155), (.092,.118,.078)); hc((-.05,.075,.15), (.05,.075,.15), .018)
    if hero and sex == 'm':   # bigote y cejas
        for x in (-1, 1): Hh.append(cap('head', o+A(x*.004,.106,.036), o+A(x*.034,.09,.026), .011, .006)); Hh.append(cap('head', o+A(x*.014,.099,.118), o+A(x*.042,.085,.119), .006, .004))
    if hero: H += [cap('head', o+A(x*.024,.088,.045), o+A(x*.036,.076,.012), .004) for x in (-1, 1)]
    lay = [body, [H, .0045 if hero else .008, .018, .02, .02], [eyes, .003, .001, .02, -.35]]
    if Hh: lay.append([Hh, .007 if hero else .010, .02, .02, -.30])
    for ex in extra: lay.append(ex)
    if bottom not in ('skirt', 'dress'): HRr = {k: v for k, v in HR.items()}
    else: HRr = {**HR, 'sk': (0, 0, .93)}
    # escala uniforme a la altura pedida
    q = h / 1.70; sm = sum(map(ord, name)); up, dn = cloth or CLOTH[sm % 6]; hc_ = HAIRS[sm % 3]; half = top == 'shirt' and not hero
    def dress(b, v):
        k = np.array([x[:2] for x in b]); z = v[:, 2]/q; r = np.zeros(len(b), int); r[np.isin(k, ['pe', 'th', 'sh', 'sk'])] = 1; r[k == 'ft'] = 3
        r[(k == 'ha') | ((k == 'fa') & half) | ((k == 'sp') & (z > 1.425) & (np.abs(v[:, 0])/q < .072))] = 2
        if bottom in ('skirt', 'dress'): r[k == 'sh'] = 2; r[(k == 'th') & (z < .5)] = 2
        if bottom == 'dress': r[r == 0] = 1
        return r
    hair_ = ((.60, .60, .60) if hero else hc_) if hair not in ('beret', 'helmet') else (([(.17, .17, .18), (.62, .62, .62)], lambda b, v: (v[:, 2]/q < 1.472 + .158).astype(int)) if hair == 'beret' else CLOTH[(sm+2) % 6][0])
    dye = [([up, dn, PINK, (.03, .025, .02)], dress), PINK, BLACK] + ([hair_] if Hh else []) + [ex[5] for ex in extra]; lay = [l[:5] for l in lay]
    def sc(p): p = dict(p); [p.__setitem__(k, p[k]*q) for k in ('a','e','c','r','ra','rb') if k in p]; return p
    r = Rig(name, {k: A(*v)*q for k, v in HRr.items()}, [[[sc(p) for p in l[0]], l[1]*q, l[2]*q, l[3]*q, l[4]] for l in lay], g, dye); r.q = q; r.skirt = 'sk' in HRr; return r

def human_pose(r, pos, yaw=0, lean=0, pel=None, twist=0, side=0, head=(0, 0, 0), feet=None, hands=None, elbow=None, knee=None, Rroot=None):
    """pos: centro de la pelvis. feet: {L:(pos,yaw,pitch)}. hands: {L: pos en mundo o ('c', pos local al pecho)}"""
    q = r.q; Z = rz(yaw); pos = A(*pos); pel = lean*.35 if pel is None else pel; R0 = np.eye(3) if Rroot is None else Rroot
    Rp = R0 @ Z @ rx(-pel) @ ry(side*.4); Rc = R0 @ Z @ rz(twist) @ rx(-lean) @ ry(side); sp = pos + Rp @ A(0,0,.14*q); at = lambda x: sp + Rc @ ((A(*x) - A(*HR['spine']))*q)
    Rh = Rc @ rx(lean*.75) @ rz(head[0]) @ rx(head[1]) @ ry(head[2]); out = dict(pelvis=(pos, Rp), spine=(sp, Rc), head=(at(HR['head']), Rh))
    th_dirs = []
    for s, x in (('L', -1), ('R', 1)):
        hip = pos + Rp @ ((A(*HR['th'+s]) - A(*HR['pelvis']))*q); fp, fy, ft = feet[s] if feet else (hip + R0 @ Z @ A(0,0,-.815*q), yaw, 0)
        fr = R0 @ Z @ A(x*.08, 1, 0) if knee is None else knee[s]; k, an = ik2(hip, A(*fp), L_TH*q, L_SH*q, fr); sd = Z[:, 0]
        for b, a, c, ra, rc in (('th', hip, k, 'th', 'sh'), ('sh', k, an, 'sh', 'ft')):
            out[b+s] = (a, frame(c - a, sd) @ frame(A(*HR[rc+s]) - A(*HR[ra+s]), A(1,0,0)).T)
        out['ft'+s] = (an, R0 @ rz(fy) @ rx(ft)); th_dirs.append(out['th'+s][1])
        S = at(HR['ua'+s]); H = (hands or {}).get(s, ('c', (x*.24, .06, .82))); H = sp + Rc @ ((A(*H[1]) - A(*HR['spine']))*q) if isinstance(H[0], str) else A(*H)
        po = Rc @ (A(x*.5, -1, -.35) if elbow is None or s not in elbow else A(*elbow[s])); E, W = ik2(S, H, L_UA*q, L_FA*q, po); fwd = Rc[:, 1]
        rd = A(x*.6, 0, -.8)
        for b, a, c in (('ua', S, E), ('fa', E, W)): out[b+s] = (a, frame(c - a, fwd + A(0,0,.3)) @ frame(rd, A(0,1,0)).T)
        out['ha'+s] = (W, out['fa'+s][1])
    if r.skirt:
        q0 = [Matrix(m).to_quaternion() for m in (Rp, *th_dirs)]; m = q0[1].slerp(q0[2], .5); out['sk'] = (pos, np.array(q0[0].slerp(m, .75).to_matrix()))
    return out

def gait(d, stride, off, duty):
    """avance d -> (posición del pie sobre el camino, fase de vuelo 0..1 o None): pie clavado mientras pisa"""
    ph = d/stride - off; k = math.floor(ph); f = ph - k; base = (k + off + duty/2)*stride
    if f < duty: return base, None
    v = (f - duty)/(1 - duty); return base + stride*(v*v*(3 - 2*v)*.6 + v*.4), v
class Line:
    def __init__(s, p, yaw, ground=None): s.p = A(*p); s.yaw = yaw; s.g = ground
    def at(s, d, side=0):
        x = s.p + rz(s.yaw) @ A(side, d, 0)
        if s.g: x[2] = s.g(x[0], x[1])
        return x
def walk(r, path, d, stride=1.3, duty=.62, lift=.07, bob=.02, arm=.16, h=.875, run=False, settle=0, **kw):
    """caminar o correr sobre el camino; d = metros avanzados"""
    q = r.q; feet = {}; stride *= q
    for s, x, off in (('L', -1, 0.), ('R', 1, .5)):
        m, v = gait(d, stride, off, duty); p = path.at(m, x*.085*q); f = 0
        rel = (m - d)/stride
        if v is not None: p[2] += lift*q*math.sin(math.pi*v); f = -.9*math.sin(math.pi*min(1, v*1.25))*(1.3 if run else .7) + (.3*ss(.7, 1, v))
        else: f = -.55*ss(.14, .34, -rel)*(1.6 if run else 1)
        if settle: p[2] -= settle*(lift*q*math.sin(math.pi*v) if v is not None else 0); f *= 1 - settle      # al detenerse, apoya ambos pies
        p[2] += .085*q + max(0, -math.sin(f))*.10*q; feet[s] = (p, path.yaw, f)
    a = 2*math.pi*d/stride; c = path.at(d); c[2] += (h + bob*math.cos(2*a)*(-1 if not run else 1))*q; c += rz(path.yaw) @ A(.018*math.cos(a), 0, 0)
    sw = arm*math.cos(a); hands = {'L': ('c', (-.24, .05 - sw, .84 + abs(sw)*.18)), 'R': ('c', (.24, .05 + sw, .84 + abs(sw)*.18))}
    if run: hands = {'L': ('c', (-.2, .2 - sw*1.6, 1.12 - sw*.7)), 'R': ('c', (.2, .2 + sw*1.6, 1.12 + sw*.7))}
    hands.update(kw.pop('hands', {}) or {}); return human_pose(r, c, path.yaw, feet=feet, hands=hands, twist=kw.pop('twist', 0) + .10*math.cos(a), **kw)

# ---------- cuadrúpedos ----------
def quad_spec(kind):
    """articulaciones y volúmenes; x>0 derecha, y adelante"""
    dog = kind == 'dog'; cow = kind == 'cow'; kit = kind == 'kit'; z = {'dog': 1.42, 'cow': 3.5}.get(kind, 1.); B = []
    j = dict(pel=(0,-.20,.36), che=(0,.15,.36), nec=(0,.235,.395), head=(0,.335,.44 if not dog else .50), t1=(0,-.29,.375), t2=(0,-.41,.285), t3=(0,-.545,.205))
    for s, x in (('L', -1), ('R', 1)):
        j.update({'f1'+s: (x*.058,.19,.32), 'f2'+s: (x*.066,.145,.215), 'f3'+s: (x*.066,.175,.085), 'f4'+s: (x*.066,.185,.022),
                  'h1'+s: (x*.05,-.205,.345), 'h2'+s: (x*.07,-.135,.225), 'h3'+s: (x*.07,-.265,.13), 'h4'+s: (x*.07,-.235,.022)})
    J = {k: A(*v) for k, v in j.items()}; a = B.append; t = 1.16 if cow else 1.12
    a(ell('che', (0,.14,.355), (.068*t,.12,.092*t))); a(ell('che', (0,.03,.352), (.066*t,.13,.082*t))); a(cap('che', (0,.15,.357), (0,0,.355), .080, .074)); a(cap('pel', (0,0,.355), (0,-.20,.357), .074, .074)); a(ell('pel', (0,-.205,.355), (.066,.10,.082)))
    a(cap('nec', (0,.17,.375), J['head']+A(0,-.02,-.012), .074, .056)); a(ell('che', (0,.205,.34), (.052,.06,.075)))
    h = J['head']; m = .8 if kit else 1.
    a(ell('head', h+A(0,.01,.0), (.052,.066,.047))); a(ell('head', h+A(-.034,.0,-.014), (.026,.038,.028))); a(ell('head', h+A(.034,.0,-.014), (.026,.038,.028)))
    if cow: a(cap('head', h+A(0,.05,-.01), h+A(0,.17,-.045), .038, .03)); a(ell('head', h+A(0,.18,-.05), (.034,.02,.026)))
    else: a(cap('head', h+A(0,.035,-.012), h+A(0,.05+.078*m,-.027), .033 if not dog else .035, .0125 if not dog else .020)); a(ell('head', h+A(0,.056+.086*m,-.022), (.008,.007,.006) if not dog else (.012,.010,.009))); a(cap('head', h+A(0,.04,-.034), h+A(0,.05+.058*m,-.042), .015, .009))
    for x in (-1, 1):
        if dog: a(cap('head', h+A(x*.043,-.01,.035), h+A(x*.062,.0,-.02), .016, .012))
        elif cow: a(ell('head', h+A(x*.07,-.02,.02), (.035,.01,.015))); a(cap('head', h+A(x*.03,-.01,.04), h+A(x*.05,.0,.08), .009, .004))
        else: [a(cap('head', h+A(x*q,-.008,.024), h+A(x*.050,-.016,.104), .0125, .0025)) for q in (.022, .038, .054)]
    if kind in ('fox', 'kit'): a(cap('t1', J['t1']+A(0,.03,0), J['t2'], .026, .042)); a(cap('t2', J['t2'], J['t3'], .044, .046)); a(cap('t3', J['t3'], J['t3']+A(0,-.13,-.03), .044, .010))
    else: q = .014 if dog else .009; a(cap('t1', J['t1']+A(0,.03,0), J['t2'], q*1.3, q)); a(cap('t2', J['t2'], J['t3'], q, q)); a(cap('t3', J['t3'], J['t3']+A(0,-.08,-.03), q*(1 if dog else 1.6), q*.7))
    for s in 'LR':
        F = [J[f'f{i}{s}'] for i in (1,2,3,4)]; H = [J[f'h{i}{s}'] for i in (1,2,3,4)]
        a(cap('f1'+s, F[0]+A(0,-.01,.02), F[1], .036, .025)); a(cap('f2'+s, F[1], F[2], .024, .0155)); a(cap('f3'+s, F[2], F[3], .016, .015)); a(cap('f4'+s, F[3]+A(0,0,-.004), F[3]+A(0,.028,-.007), .0165, .013))
        a(cap('h1'+s, H[0], H[1], .054, .032)); a(cap('h2'+s, H[1], H[2], .031, .0155)); a(cap('h3'+s, H[2], H[3], .016, .0145)); a(cap('h4'+s, H[3]+A(0,0,-.004), H[3]+A(0,.03,-.007), .0165, .013))
    eyes = [ell('head', h+A(x*.0335,.050,.015), (.0095,.010,.0075)) for x in (-1, 1)]
    if kit: z = .56
    if kind == 'fox': z = 1.12
    return J, B, eyes, z
class Quad(Rig):
    def __init__(s, name, kind, fine=False, g=SKIN, z=None):
        J, B, eyes, z0 = quad_spec(kind); s.z = z = z or z0; s.J = {k: v*z for k, v in J.items()}
        def sc(p): return {k: (v*z if k in ('a','e','c','r','ra','rb') else v) for k, v in p.items()}
        two = {'dog': ((.32, .20, .09), (.20, .11, .05)), 'cow': ((.16, .075, .035), (.45, .42, .38))}.get(kind, ((.25, .17, .10), (.36, .14, .045)))
        def coat(b, v):
            k = np.array([x[:2] for x in b]); r = np.isin(k, ['he', 'f1', 'f2', 'f3', 'f4', 'h2', 'h3', 'h4', 'ne']).astype(int)
            if kind == 'cow': r = (vnoise(v*1.7, 4) > .12).astype(int)
            elif kind != 'dog': r[k == 't3'] = 2
            return r
        dye = ([*two, (.05, .035, .025)], coat)
        super().__init__(name, s.J, [[[sc(p) for p in B], (.0055 if fine else .009)*z, .016*z, .022*z, 0], [[sc(p) for p in eyes], .003*z, .001, .01, -.55]], g, [dye, BLACK])
    def pose(s, body, yaw, paws, pitch=0, flex=0, head=(0, 0, 0), neck=(0, 0), tail=(0, 0), Rroot=None):
        """paws: posición de cada pata en mundo; flex: arqueo del lomo"""
        J, z = s.J, s.z; Z = rz(yaw) if Rroot is None else Rroot; Rm = Z @ rx(pitch); mid = (J['pel'] + J['che'])/2; c = A(*body)
        Rp, Rc = Rm @ rx(flex), Rm @ rx(-flex); root = lambda R, k, b: c + R @ (J[k] - mid)
        out = dict(pel=(root(Rp, 'pel', 0), Rp), che=(root(Rc, 'che', 0), Rc)); on = lambda b, k: out[b][0] + out[b][1] @ (J[k] - J[b])
        Rn = Rc @ rz(neck[0]) @ rx(neck[1]); out['nec'] = (on('che', 'nec'), Rn); out['head'] = (on('nec', 'head'), Rn @ rx(-neck[1]*.6) @ rz(head[0]) @ rx(head[1]) @ ry(head[2]))
        Rt = Rp @ rz(tail[0]*.5) @ rx(-tail[1]); out['t1'] = (on('pel', 't1'), Rt); Rt = Rt @ rz(tail[0]*.6) @ rx(-tail[1]*.4); out['t2'] = (on('t1', 't2'), Rt); out['t3'] = (on('t2', 't3'), Rt @ rz(tail[0]*.6))
        for s_ in 'LR':
            for g, b, pole in (('f', 'che', -1), ('h', 'pel', 1)):
                k = [f'{g}{i}{s_}' for i in (1,2,3,4)]; P, fold = paws[g+s_]; S = on(b, k[0]); v3 = J[k[2]] - J[k[3]]; R3 = Z @ rx(fold)
                an = P + R3 @ v3; l = [np.linalg.norm(J[k[i]] - J[k[i+1]]) for i in range(2)]
                kn, an = ik2(S, an, *l, Z @ A(0, pole, .15)); P = an - R3 @ v3; pts = [S, kn, an, P]; sd = Z[:, 0]
                for i in range(3): out[k[i]] = (pts[i], frame(pts[i+1] - pts[i], sd) @ frame(J[k[i+1]] - J[k[i]], A(1,0,0)).T)
                out[k[3]] = (P, Z @ rx(fold*.5))
        return out
    def go(s, path, d, mode='walk', stride=None, settle=0, **kw):
        z = s.z; walk_ = mode == 'walk'; stride = (stride or (.62 if walk_ else 1.75))*z; duty = .66 if walk_ else .27
        off = dict(hL=0, fL=.22, hR=.5, fR=.72) if walk_ else dict(hL=0, hR=.10, fL=.48, fR=.60); paws = {}
        for k, o in off.items():
            j = s.J[k[0]+'4'+k[1]]; mid = (s.J['pel'][1] + s.J['che'][1])/2; m, v = gait(d, stride, o, duty); p = path.at(m + j[1] - mid, j[0]*.85); f = 0
            p[2] += j[2]
            if v is not None: l = math.sin(math.pi*v)*(1-settle); p[2] += (.055 if walk_ else .13)*z*l; f = -(1-settle)*(.8 if walk_ else 1.3)*math.sin(math.pi*v)**.8*(1 if k[0] == 'f' else .8)
            paws[k] = (p, f)
        a = 2*math.pi*d/stride; p0, p1 = path.at(d - .17*z), path.at(d + .17*z); c = path.at(d); hz = (s.J['pel'][2] + s.J['che'][2])/2
        c[2] = (p0[2] + p1[2])/2 + hz + (.006*math.cos(2*a) if walk_ else .05*math.sin(a + .6))*z - .012*z
        pitch = math.atan2(p1[2] - p0[2], .34*z) + (0 if walk_ else .13*math.sin(a + 2.2)); kw.setdefault('neck', (0, (-.28 if walk_ else -.1) + .05*math.sin(2*a)))
        kw.setdefault('tail', (.16*math.sin(a), 0 if walk_ else -.75)); return s.pose(c, path.yaw, paws, pitch, 0 if walk_ else .10*math.sin(a + .4), **kw)

# ---------- río ----------
class Ex:
    """mini lenguaje para armar nodos: Ex + Ex, Ex * número"""
    def __init__(s, t, k): s.t = t; s.k = k
    def m(s, op, *o, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((s, *o)):
            if isinstance(x, Ex): s.t.links.new(x.k, n.inputs[i])
            else: n.inputs[i].default_value = x
        return Ex(s.t, n.outputs[0])
    __add__ = __radd__ = lambda s, o: s.m('ADD', o)
    __mul__ = __rmul__ = lambda s, o: s.m('MULTIPLY', o)
    __sub__ = lambda s, o: s.m('SUBTRACT', o)
    def sat(s): return s.m('ADD', 0., clamp=True)
def prof(d, nose): return np.sqrt(np.clip(d/nose, 0, 1))
class Flood:
    """río pesado: superficie con frente que avanza y turbulencia arrastrada por la corriente.
    bed(s, n)->(x,y,z): s metros corriente abajo, n a lo ancho"""
    def __init__(f, sh, name, s, n, bed, front, depth, speed, amp=.5, nose=5., lobes=1.5, res=(260, 200), freq=.22, chop=.5, dry=1.5, g=WATER, rough=None, pow_=None):
        f.bed, f.nose = bed, nose; f.front = front if callable(front) else (lambda u: front); f.depth = depth if callable(depth) else (lambda u: depth); f.speed = speed
        rough = amp*1.15 + .12 if rough is None else rough; pow_ = pow_ or (1.8 if res[0] >= 300 else 1.); tt = np.linspace(0, 1, res[0])   # más densa hacia la cámara
        S, N_ = np.meshgrid(s[1] - (s[1]-s[0])*(1-tt)**pow_, np.linspace(*n, res[1]), indexing='ij'); P = np.stack(np.broadcast_arrays(*bed(S, N_)), -1).astype(float)
        me = M().grid(P).mesh(name, True); e = 1e-1; D = np.stack(np.broadcast_arrays(*bed(S+e, N_)), -1) - P; D /= np.linalg.norm(D, axis=-1, keepdims=True)
        for nm, V in (('flow', np.stack([S, N_, S*0], -1)), ('dir', D)): me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype(np.float32).ravel())
        f.o = o = put(me, name, g); nt = bpy.data.node_groups.new(name, 'GeometryNodeTree'); f.nt = nt; new = nt.nodes.new
        nt.interface.new_socket('G', in_out='INPUT', socket_type='NodeSocketGeometry'); nt.interface.new_socket('G', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        gi, go = new('NodeGroupInput'), new('NodeGroupOutput')
        def attr(nm): a = new('GeometryNodeInputNamedAttribute'); a.data_type = 'FLOAT_VECTOR'; a.inputs['Name'].default_value = nm; return next(x for x in a.outputs if x.enabled and x.name == 'Attribute')
        def val(nm): v = new('ShaderNodeValue'); v.name = nm; return Ex(nt, v.outputs[0])
        def xyz(x, y, z):
            c = new('ShaderNodeCombineXYZ')
            for i, q in enumerate((x, y, z)):
                if isinstance(q, Ex): nt.links.new(q.k, c.inputs[i])
                else: c.inputs[i].default_value = q
            return c.outputs[0]
        def noise(x, y, z, sc, det=3.):
            t = new('ShaderNodeTexNoise'); t.noise_dimensions = '3D'; nt.links.new(xyz(x, y, z), t.inputs['Vector']); t.inputs['Scale'].default_value = sc; t.inputs['Detail'].default_value = det; t.inputs['Roughness'].default_value = .55
            return (Ex(nt, t.outputs[0]) - .5)*2.
        sp = new('ShaderNodeSeparateXYZ'); nt.links.new(attr('flow'), sp.inputs[0]); s_, n_ = Ex(nt, sp.outputs[0]), Ex(nt, sp.outputs[1])
        T, Fr, De = val('T'), val('Front'), val('Depth'); adv = s_ - T*speed
        lob = noise(n_*1., T*.8, 3.3, .16, 4.)*lobes*2 + noise(n_*1., T*1.6, 8.1, .7, 2.)*lobes*.5
        d = Fr + lob - s_; w = (d*(1/nose)).sat(); pr = w.m('SQRT'); wet = (d*2.).sat()
        big = noise(adv*.6, n_*1., T*.5, freq, 4.); rid = noise(adv*.8, n_*1.2, T*.9 + 11., freq*2.7, 3.).m('ABSOLUTE')*-2. + .55
        head = (d*(-1/(nose*3)) + 1.).sat()*.9 + 1.       # la cabeza va más revuelta
        hgt = De*pr + (big*amp + rid*amp*.45)*head*pr - (Ex(nt, wet.k)*-1. + 1.)*dry
        push = noise(adv*1., n_*1., T*.7 + 5., freq*1.7, 3.)*chop*pr
        se = new('GeometryNodeSetPosition'); vm = new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; nt.links.new(attr('dir'), vm.inputs[0]); nt.links.new(push.k, vm.inputs['Scale'])
        va = new('ShaderNodeVectorMath'); nt.links.new(vm.outputs[0], va.inputs[0]); nt.links.new(xyz(0., 0., hgt), va.inputs[1]); nt.links.new(va.outputs[0], se.inputs['Offset'])
        nt.links.new(gi.outputs[0], se.inputs['Geometry']); ps, nr, s2, v2 = new('GeometryNodeInputPosition'), new('GeometryNodeInputNormal'), new('GeometryNodeSetPosition'), new('ShaderNodeVectorMath'); sq = new('ShaderNodeSeparateXYZ'); nt.links.new(ps.outputs[0], sq.inputs[0]); px, py, pz = [Ex(nt, q) for q in sq.outputs]
        dm = new('ShaderNodeSeparateXYZ'); nt.links.new(attr('dir'), dm.inputs[0]); dx, dy = Ex(nt, dm.outputs[0]), Ex(nt, dm.outputs[1]); ax, ay, az = px - T*dx*speed*.8, py - T*dy*speed*.8, pz + T*1.5
        r1 = noise(ax*1., ay*1., az*1., freq*2.6, 4.); r2 = noise(ax*1., ay*1., az*1.3 + 9., freq*6., 4.).m('ABSOLUTE')*-2. + .5
        v2.operation = 'SCALE'; nt.links.new(nr.outputs[0], v2.inputs[0]); nt.links.new(((r1*rough + r2*rough*.42)*(head - .72)*Ex(nt, wet.k)).k, v2.inputs['Scale']); nt.links.new(se.outputs[0], s2.inputs['Geometry']); nt.links.new(v2.outputs[0], s2.inputs['Offset']); nt.links.new(s2.outputs[0], go.inputs[0]); o.modifiers.new('rio', 'NODES').node_group = nt
        pth = lambda k: (f'nodes["{k}"].outputs[0].default_value', 0)
        channels(nt, 'NODETREE', sh.fr, {pth('T'): sh.us + 7 + sh.n, pth('Front'): [f.front(u) for u in sh.us], pth('Depth'): [f.depth(u) for u in sh.us]})
    def top(f, u, s, n):
        """punto aproximado de la superficie"""
        p = A(*[float(np.asarray(q)) for q in f.bed(np.float64(s), np.float64(n))]); p[2] += f.depth(u)*float(prof(f.front(u) - s, f.nose)); return p
    def float(f, sh, o, s0, n0, v=None, sink=.4, yaw=0, spin=.3, seed=0, tilt=.14, dn=0, pre=None, ctr=(0, 0, .55)):
        """objeto a la deriva: avanza con el agua, cabecea y gira"""
        v = f.speed*.92 if v is None else v; k = seed*1.7 + 1; e = .5
        def fn(u):
            s, n = s0 + v*u, n0 + dn*u + .3*math.sin(1.3*u + k); p = f.top(u, s, n); a, b = f.top(u, s+e, n), f.top(u, s-e, n); d = unit(A(*f.bed(np.float64(s+e), np.float64(n))) - A(*f.bed(np.float64(s-e), np.float64(n))))
            y = math.atan2(-d[0], d[1]); p[2] += -sink + .16*math.sin(2.3*u + k*2) + .07*math.sin(5.1*u + k); slope = math.atan2(a[2]-b[2], 2*e)*.6
            R = rz(y) @ rx(np.clip(slope, -.5, .5)) @ rz(yaw + spin*u) @ rx(tilt*math.sin(1.9*u + k)) @ ry(tilt*1.2*math.sin(1.5*u + k*3)) @ (np.eye(3) if pre is None else pre); return p - R @ A(*ctr), R
        return anim(o, sh, fn)

# ---------- cámara y tomas ----------
class Shot:
    def __init__(s, n):
        s.n = n; s.a, s.b = F0[n-1], F0[n]; s.fr = np.arange(s.a, s.b); s.us = (s.fr - s.a)/FPS; s.T = CUTS[n] - CUTS[n-1]; Stage.cur = f'T{n:02d}'
    def cam(s, lens, fn, shake=1., dof=None):
        """fn(u)->(posición, objetivo[, inclinación]); se suma pulso de cámara en mano"""
        cd = bpy.data.cameras.new(f'CAM_{s.n:02d}'); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = .03; cd.clip_end = 9000; o = put(cd, f'CAM_{s.n:02d}_{lens}mm')
        w = lambda u, k: math.sin(u*2.1 + k*1.7)*.5 + math.sin(u*5.3 + k*2.9)*.27 + math.sin(u*11.7 + k*4.1)*.12
        def f(u):
            r = fn(u); p, t = A(*r[0]), A(*r[1]); roll = r[2] if len(r) > 2 else 0; k = s.n; sh = shake(u) if callable(shake) else shake; d = unit(t - p); sd = unit(np.cross(d, A(0,0,1))); up = np.cross(sd, d)
            p = p + .012*sh*(sd*w(u, k) + up*w(u, k+5)); R = np.stack([sd, up, -d], 1) @ rx(.0045*sh*w(u, k+9)) @ ry(.0045*sh*w(u, k+13)) @ rz(roll + .004*sh*w(u, k+17)); return p, R
        anim(o, s, f); m = bpy.context.scene.timeline_markers.new(f'T{s.n:02d}', frame=s.a); m.camera = o; s.camera = o; return o
SETS = {}
def use(sh, name, builder):
    """decorado compartido por varias tomas"""
    if name not in SETS: c = Stage.cur; Stage.cur = name; SETS[name] = [builder(), set()]; Stage.cur = c
    SETS[name][1].add(sh.n); return SETS[name][0]
def finish(built):
    """visibilidad por toma y ajustes de escena"""
    sc = bpy.context.scene; first = F0[min(built)-1]
    for cn, c in Stage.cols.items():
        ns = SETS[cn][1] if cn in SETS else {int(cn[1:])}
        fr, v = [0], [1]
        for n in sorted(ns): fr += [F0[n-1], F0[n]]; v += [0, 1]
        d = dict(zip(fr, v)); fr = sorted(d); v = [d[x] for x in fr]
        for o in c.objects:
            hide = o.type == 'ARMATURE'; t = {('hide_render', 0): v, ('hide_viewport', 0): v}
            if o.type != 'CAMERA': channels(o, 'OBJECT', fr, t)
    sc.frame_start, sc.frame_end = 1, 1080; sc.render.fps = FPS; r = sc.render; r.resolution_x, r.resolution_y = 1280, 720; r.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.cavity_ridge_factor = .6; sh.cavity_valley_factor = 1.0; sh.curvature_ridge_factor = .6; sh.curvature_valley_factor = .8
    sh.show_shadows = True; sc.display.shadow_shift = .35; sc.display.shadow_focus = .4; sh.shadow_intensity = .38; sc.display.light_direction = (-.45, .35, .82); sc.display.matcap_ssao_distance = 1.; sc.display.render_aa = 'FXAA'; sh.show_specular_highlight = False; sh.show_object_outline = False
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 1.0; w = bpy.data.worlds.new('cielo'); w.color = (.22, .33, .47); sc.world = w; sh.background_type = 'WORLD'
