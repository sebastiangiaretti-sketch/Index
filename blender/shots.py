"""Las 27 tomas. u = segundos dentro de la toma."""
from sets import *
W = np.random.default_rng(11)
ident = np.eye(3)
def xf(pose, c0, R, t):
    """transforma una pose completa alrededor de c0"""
    c0, t = A(*c0), A(*t); return {k: (c0 + R @ (p - c0) + t, R @ Q) for k, (p, Q) in pose.items()}
def swept(pose, c0, dt, d, v=5., sink=3.2, under=.55):
    """el agua lo golpea: cae, se lo lleva y DESAPARECE bajo la superficie"""
    if dt <= 0: return pose
    d = unit(A(*d)); ax = np.cross(A(0,0,1), d); a = 1.45*ss(0, .5, dt); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); R = ident + math.sin(a)*K + (1-math.cos(a))*K@K
    return xf(pose, c0, R, d*v*max(0, dt-.05) + A(0,0,.25*ss(0,.25,dt) - sink*ss(.22, under+.45, dt)))
def curtain(sh, base, v0, t0, seed=0, n=90, m=16, life=.9, var=.5, g=WATER, thick=.16, vox=None):
    """golpe de agua: lenguas irregulares que saltan desde el borde base(a) con velocidad v0"""
    r = np.random.default_rng(seed); n = int(n*1.1); a = np.sort(r.random(n)); B = np.array([base(x) for x in a]) + r.normal(0, .12, (n, 3)); v0 = A(*v0); gr = 1 + .55*vnoise(np.stack([a*7, a*0], -1), seed)
    V = v0*(gr*r.uniform(.45, 1.12, n)*np.sin(np.pi*np.clip(a, .04, .96))**.35)[:, None] + r.normal(0, var*1.9, (n, 3)); R0 = thick*r.uniform(.6, 1.9, n)*(1.25 - .5*r.random(n)); d0 = r.uniform(0, .16, n); K, J = 11, 7; an = np.arange(J)*2*math.pi/J; q = np.linspace(0, 1, K); ph = r.uniform(0, 9, (n, 1, 1))
    def f(u):
        if u <= t0: return np.zeros((n, K, J, 3)) + A(0, 0, -60)
        t = np.clip(u - t0 - d0, 0, None)[:, None]; tail = np.clip(t - life, 0, None)*.8; tau = tail + (np.minimum(t, life*1.25) - tail).clip(0)*q[None]; P = B[:, None] + V[:, None]*tau[..., None] + A(0,0,-4.9)*tau[..., None]**2
        rad = (R0[:, None]*(1.55 - .85*q[None])*np.sqrt(np.clip(1 - q[None]**5, 0, 1))*np.clip(t*9, 0, 1)*np.clip((life*1.9 - t)*3, 0, 1))[..., None]*(1 + .5*vnoise(np.stack(np.broadcast_arrays(np.cos(an)[None, None]*1.2 + ph, np.sin(an)[None, None]*1.2, q[None, :, None]*6 - u*9), -1), seed))
        D = V[:, None] + A(0,0,-9.8)*tau[..., None]; D /= np.linalg.norm(D, axis=-1, keepdims=True) + 1e-9; S = np.cross(D, A(.3,.9,.1)); S /= np.linalg.norm(S, axis=-1, keepdims=True) + 1e-9; U = np.cross(S, D)
        return P[:, :, None] + rad[..., None]*(np.cos(an)[None, None, :, None]*S[:, :, None] + np.sin(an)[None, None, :, None]*U[:, :, None])
    P0 = f(t0 + .4); mm = M(); [mm.loft(list(p)) for p in P0]; o = bake(put(mm.mesh('salpicadura', True), 'salpicadura', g), sh, f, 1 if sh.T < 1 else 2)
    e = o.modifiers.new('fundir', 'REMESH'); e.mode = 'VOXEL'; e.voxel_size = vox or thick*.62; e.use_smooth_shade = True; e = o.modifiers.new('suave', 'SMOOTH'); e.factor = .6; e.iterations = 5
    tx = bpy.data.textures.new('agua', 'CLOUDS'); tx.noise_scale = thick*4; tx.noise_depth = 3; e = o.modifiers.new('rugoso', 'DISPLACE'); e.texture = tx; e.texture_coords = 'GLOBAL'; e.strength = thick*1.7; return o
def dbg(): pass

# ---------- gente ----------
PEOPLE = [dict(sex='f', hair='long', top='jacket', bottom='pants', h=1.66), dict(sex='m', hair='short', top='shirt', bottom='pants', h=1.76), dict(sex='f', hair='pony', top='shirt', bottom='skirt', h=1.62),
          dict(sex='m', hair='short', top='jacket', bottom='pants', h=1.72, fat=1.12), dict(sex='f', hair='bun', top='jacket', bottom='pants', h=1.60, fat=1.08), dict(sex='m', hair='short', top='vest', bottom='pants', h=1.80)]
def pers(i, **k): return person(f'persona{i}', **{**PEOPLE[i % 6], **k})
phone_m = lambda: M().box((0,0,0), (.078, .010, .158))
def hold_phone(r, s='R'):
    d = unit(A((.6 if s == 'R' else -.6), 0, -.8)); z = A(0,1,0); R = Matrix(np.stack([np.cross(d, z), d, z], 1)); return r.hold('ha'+s, phone_m(), .32, tuple(A(*r.rest['ha'+s]) + d*.155*r.q + A(0,.02,0)), R.to_euler())
def sit(r, pel, yaw, hands, feet, lean=-.25, head=(0,0,0), twist=0, elbow=None, side=0):
    return human_pose(r, pel, yaw, lean=lean, pel=lean*.6, hands=hands, feet=feet, head=head, twist=twist, elbow=elbow, side=side)
def cyclist(sh, i, path, d0, v, side=0, g=SKIN, helmet=True, stop=None):
    """ciclista pedaleando sobre el camino"""
    r = pers(i, hair='helmet' if helmet else 'short', bottom='pants', top='shirt'); b = put(bike(), 'bici', BUILD-.2); D = lambda u: d0 + v*u; R0 = rz(path.yaw)
    def fr(u): c = path.at(D(u), side); return c, R0 @ ry(.025*math.sin(4*u+i))
    anim(b, sh, fr)
    def f(u):
        c, R = fr(u); w = lambda p: c + R @ A(*p); a = -D(u)/.80; ft = {}
        for s, x, o in (('L', -1, 0), ('R', 1, math.pi)): ft[s] = (w((x*.12, -.08 + .165*math.cos(a+o) - .05, .30 + .165*math.sin(a+o) + .09)), path.yaw, -.15 - .15*math.sin(a+o))
        return human_pose(r, w((0, -.235, 1.03)), path.yaw, lean=.62, pel=.35, feet=ft, hands={'L': w((-.27,.30,1.03)), 'R': w((.27,.30,1.03))}, head=(.12*math.sin(1.3*u+i), .12, 0))
    r.animate(sh, f); return r
def aflood(sh, y0, v, depth, far=130, near=-30, n=(-26, 26), res=(330, 170), **k):
    """crecida por la avenida, corre hacia -y; y0: posición inicial del frente"""
    F = Flood(sh, 'agua', (-far, -near), n, lambda s, n: (n, -s, 0*s), lambda u: -y0 + v*u, depth, v, res=res, **k); F.y0 = y0; return F
def junk(sh, F, items):
    """(tipo, metros detrás del frente, x, giro, semilla)"""
    f0 = F.front(0)
    for t, b, n, yaw, sd in items:
        if t == 'bus': o, sk, c = put(bus(), 'micro', BUILD), .15, (0,0,1.3)
        elif t == 'log': o, sk, c = put(log(sd % 4), 'tronco', .45), .0, (0,0,0)
        elif t == 'branch': o, sk, c = put(branch(sd % 4), 'rama', .45), -.05, (0,0,0)
        else: o, sk, c = put(car(t), 'auto', CARC - .08*(sd % 3)), .12, (0,0,.62)
        F.float(sh, o, f0 - b, n, yaw=yaw, sink=sk, seed=sd, spin=(-1)**sd*.35, tilt=.10 if t == 'bus' else .17, ctr=c)
def traffic(sh, cars):
    for t, x, y, yaw, v, g in cars: anim(put(car(t), 'auto', CARC-g), sh, lambda u, x=x, y=y, yaw=yaw, v=v: (rz(yaw) @ A(0, v*u, 0) + A(x, y, 0), rz(yaw)))

# ---------- 1 a 10: cordillera ----------
def t01(sh):
    use(sh, 'AVENIDA', avenue); F = aflood(sh, 34, 17, 2.5, far=130, near=10, amp=.7, nose=3.5, lobes=1.6, res=(420, 200))
    junk(sh, F, [('sedan', 3.4, -3.2, .7, 1), ('log', 1.6, 1.8, 1.2, 2), ('suv', 7, 3.6, 2.2, 3), ('branch', 1.5, -.8, .5, 4), ('van', 15, -6.5, 1.9, 5), ('hatch', 12, 7.5, .3, 6), ('log', 6, -6.5, .4, 7), ('sedan', 22, 1, 1.1, 8)])
    sh.cam(24, lambda u: ((.3, 17.6 - 1.6*u, .55 + .25*u), (-1.5, 40, 5.4 + 1.2*u), .03*u), 3.)
def dam_scene(sh, wall=True):
    use(sh, 'CERROS', dam_terrain); use(sh, 'LAGUNA', dam_pond)
    if wall: use(sh, 'MURO', dam_intact)
def t02(sh):
    dam_scene(sh); sh.cam(26, lambda u: (keys(u, (0, (188, -92, 92)), (1.25, (160, -74, 76))), keys(u, (0, (-60, 10, 10)), (1.25, (-50, 8, 6)))), 6)
def crest(x, y): return DAM_Z + .06
def t03(sh):
    dam_scene(sh); v = 1.0
    for i, (k, x, b, o) in enumerate((('fox', -.9, 0, 0), ('kit', -.55, .98, .1), ('kit', -1.15, 1.45, .3), ('kit', -.7, 1.95, .22))):
        q = Quad(f'zorro{i}' if i else 'zorra', k, fine=True); P = Line((x, 0, DAM_Z), 0, crest)
        q.animate(sh, lambda u, q=q, P=P, b=b, o=o, i=i: q.go(P, 30 - b + v*u + o*0, head=(.18*math.sin(2.2*u+i*2), .02 + .06*math.sin(3*u+i), 0)))
    sh.cam(35, lambda u: ((2.35, 30.55 + v*u*.93, DAM_Z + .62 - .08*u), (-1.2, 29.42 + v*u, DAM_Z + .27)), 1.6)
def t04(sh):
    dam_scene(sh); nx, ny = 300, 220; X, Y = np.meshgrid(np.linspace(-.42, .42, nx), np.linspace(-.42, .5, ny), indexing='ij'); base = .007*fbm(np.stack([X*9, Y*9], -1), 4, 3) + .0022*fbm(np.stack([X*60, Y*60], -1), 2, 4)
    r = np.random.default_rng(12); segs = []
    def crack(p, a, n, t0, w):
        for k in range(n):
            a += r.normal(0, .42); q = p + .034*A(math.cos(a), math.sin(a)); segs.append((p, q, t0 + k*.017, w*(1-.7*k/n)))
            if r.random() < .22 and n > 6: crack(q, a + r.choice([-1, 1])*r.uniform(.6, 1.1), n//2, t0 + k*.017, w*.55)
            p = q
    crack(A(-.36, -.08), .12, 24, -.12, .024); crack(A(.05, .40), -1.4, 15, .02, .016)
    XY = np.stack([X, Y], -1); info = []
    for p, q, t, w in segs: ab = q-p; k = np.clip((XY-p)@ab/(ab@ab), 0, 1); info.append((np.linalg.norm(XY-p-k[..., None]*ab, axis=-1), t, w))
    def f(u):
        z = base.copy(); dp = np.zeros_like(z)
        for d, t, w in info: ww = w*ss(t, t+.35, u); dp = np.maximum(dp, np.clip(1 - d/(ww+1e-6), 0, 1)**.5*min(1, ww/.006)) if ww > 1e-5 else dp
        side = np.sign(Y - .12*X + .08)*.007*ss(.1, .7, u); return np.stack([X-.2, Y+30, DAM_Z+.09 + z - .075*dp + side*np.exp(-np.abs(Y+.06)*6)], -1)
    P = f(0); bake(put(M().grid(P).mesh('grietas', False), 'grietas', GROUND+.1), sh, f)
    q = Quad('zorra4', 'fox', fine=True); Pth = Line((-.27, 0, DAM_Z), 0, lambda x, y: DAM_Z+.095); q.animate(sh, lambda u: q.go(Pth, 29.75 + .75*u, head=(0, -.1, 0)))
    for i in range(60): put(rock(i % 6), 'piedrita', GROUND, (-.2+r.uniform(-.4, .4), 30+r.uniform(-.4, .45), DAM_Z+.095), (r.uniform(0,6),)*3, r.uniform(.003, .011))
    sh.cam(100, lambda u: ((.62 - .05*u, 29.22 + .10*u, DAM_Z + .62 - .06*u), (-.20 + .07*u, 30.0, DAM_Z+.10)), .45)
def jet(sh, y, z, t0, v, r, seed):
    """chorro a presión que sale del talud, más ancho mientras cae"""
    x0 = dam_section(0, z) - 1.6; g = np.random.default_rng(seed); q = g.normal(0, .55*r, (400, 2)); k = iter(range(10**6))
    return curtain(sh, lambda a: (x0, y + q[(i := next(k) % 400)][0], z + q[i][1]), (v, 0, 4.5), t0, seed, 26, 0, 3., 1.5, thick=.36*r)
def t05(sh):
    dam_scene(sh)
    for i, (y, z, t0) in enumerate(((8, -7, -.12), (1.5, -11.5, .02), (14, -13, .10), (-5, -5.5, .17), (4.6, -3.2, .24), (19, -8, .28), (10.5, -17, .06), (-1, -16, .3))): jet(sh, y, z, t0, 32, .85 + .3*(i % 3), i)
    r = np.random.default_rng(5)
    for i in range(34):
        y, z = r.uniform(-7, 21), r.uniform(-17, -3); v = r.uniform(6, 20); t0 = r.uniform(-.1, .25); x0 = dam_section(0, z); s = r.uniform(.12, .5); w = r.normal(0, 4, 3)
        anim(put(rock(i % 6), 'terron', GROUND, sc=s), sh, lambda u, y=y, z=z, v=v, t0=t0, x0=x0, w=w: ((lambda t: (A(x0 + v*t, y + w[0]*t*.5, z + 4*t - 4.9*t*t), rx(w[1]*t) @ ry(w[2]*t)))(max(0, u-t0))))
    sh.cam(35, lambda u: ((66 + 3*u, -27 - 1*u, -15.5), (22, 7.5, -10.5), .04), 7)
def chunks(sh, ys, zs, xs, t0fn, v=6., seed=0, g=GROUND+.08):
    """trozos del muro que se quiebran y caen aguas abajo"""
    r = np.random.default_rng(seed)
    for a, b in zip(ys, ys[1:]):
        for c, d in zip(zs, zs[1:]):
            for e, f in zip(xs, xs[1:]):
                m = M(); dam_solid(m, a, b, c, d, (e, f), .45*(b-a), seed); V = m.v[0]; ctr = V.mean(0); m.v[0] = V - ctr; o = put(m.mesh('trozo'), 'trozo', g); t0 = t0fn(ctr) + r.uniform(-.08, .08); w = r.normal(0, .55, 3); q = r.uniform(.6, 1.3)
                def fn(u, ctr=ctr, t0=t0, w=w, q=q): t = max(0, u - t0); k = ss(t0-.32, t0, u); return ctr + k*A(.10*w[1], .16*w[0], -.10 + .16*w[2]) + A(v*q*t*t*.8, w[2]*t, -.7*t - 4.9*t*t), rx(.05*k*w[2] + w[0]*t*1.6) @ ry(.05*k*w[0] + q*.8*t) @ rz(.05*k*w[1] + w[1]*t)
                anim(o, sh, fn)
def t06(sh):
    dam_scene(sh, False); m = M(); dam_solid(m, 11, 160, -36, DAM_Z); dam_solid(m, -160, -22, -36, DAM_Z); dam_solid(m, -22, 11, -36, -3.); put(m, 'muro', GROUND+.08)
    # la grieta persigue a los zorros
    chunks(sh, list(np.arange(-22, 11.1, 1.1)), (-3., 1.6, DAM_Z), (-1, -.5, 0, .5, 1), lambda c: (c[1] + 4.2)/5.8 - .30 + .10*vnoise(c*.7) + (.07 if c[2] < 1 else 0) - .05*(c[0] > 1), 5., 3)
    F = Flood(sh, 'agua', (-30, 40), (-13, 13), lambda s, n: (s, -10 + n*(1+.02*s), np.where(s < 0, .3, .3 - 13*ss(0, 30, s) - .1*s)), lambda u: -3 + 26*u, 2.6, 13, nose=4, amp=.6, res=(180, 130))
    fam = (('fox', -.5, 0), ('kit', .15, .75), ('kit', -1.2, 1.15), ('kit', -.35, 1.75))
    for i, (k, x, b) in enumerate(fam):
        q = Quad(f'zorro6{i}', k); P = Line((x, 0, DAM_Z), 0, crest)
        # sobresalto y carrera
        q.animate(sh, lambda u, q=q, P=P, b=b, i=i: q.go(P, .4 - b + 5.9*(u - .12*(1-math.exp(-u*6))), 'run', stride=1.7 + .5*(i > 0), head=(.25*math.sin(5*u+i), .1, 0)))
    sh.cam(35, lambda u: ((1.5 - .5*u, 3.0 + 5.3*u, DAM_Z + .75 + .25*u), (-.75, -1.6 + 5.2*u, DAM_Z + .12), .06*math.sin(6*u)), 5)
def dam_bed(s, n):
    """del embalse, por la brecha, al fondo de la quebrada; n de -1 a 1"""
    s = np.asarray(s, float); c = 34*np.sin((s+40)/170) - 34*math.sin(40/170); w = np.where(s < 0, 24 + 60*ss(0, -60, s), 24 + 46*ss(5, 60, s)); z = np.where(s < 0, -.2 - 1.5*ss(-30, 0, s), -1.7 - 29.5*ss(-4, 46, s) - .115*np.maximum(s, 0)) + 5.*ss(-2, 14, s)*(1-ss(40, 75, s)); return s, c*ss(10, 60, s) + n*w, z
def t07(sh):
    dam_scene(sh, False); put(dam_part(30, 155), 'muro', GROUND+.08); put(dam_part(-155, -30), 'muro', GROUND+.08)
    chunks(sh, list(np.linspace(-30, 30, 21)), (-36, -29, -22, -16, -10.5, -5, 0, DAM_Z), (-.2, .35, .7, 1), lambda c: (abs(c[1])/26)**1.5*1.7 - 1.05 + .010*(c[2]+10), 9., 4)
    F = Flood(sh, 'agua', (-70, 210), (-1, 1), dam_bed, lambda u: 62 + 46*u, lambda u: 5 + 2*u, 34, amp=2.4, nose=16, lobes=7, res=(340, 170), freq=.075, chop=2., dry=6); F.o.name = 'torrente'
    f0 = F.front(0); r = np.random.default_rng(9)
    for i in range(14): F.float(sh, put(log(i % 4), 'tronco', .45, sc=2.), f0 - 4 - 4*i, r.uniform(-.5, .5), v=34, yaw=r.uniform(0, 3), sink=0, seed=i, ctr=(0,0,0))
    sh.cam(24, lambda u: ((168 - 5*u, -30 - 3*u, 17 + 3*u), (4, 6, -9 - 3*u), .02), 12)
def t08(sh):
    use(sh, 'QUEBRADA', ravine); bed = lambda s, n: (rav_c(s) + n, s, -.16*s + .3); F = Flood(sh, 'agua', (-170, 45), (-24, 24), bed, lambda u: -29 + 29*u, 5.6, 24, amp=1.25, nose=8, lobes=3.5, res=(460, 150), freq=.13, chop=1.1, dry=4, rough=.8)
    junk(sh, F, [('log', 3, -3, .3, 1), ('log', 5, 3, 1.3, 2), ('branch', 4, 0, 2, 3), ('log', 9, 5, .8, 4), ('log', 12, -5, 2.2, 5), ('log', 17, 1, .1, 6), ('branch', 8, -6, 1, 7), ('log', 24, -2, 1.7, 8), ('log', 2, 6, 1.0, 9)])
    sh.cam(28, lambda u: ((rav_c(6) + 5, 5 + 9*u, 8.4 - .8*u), (rav_c(-24), -24, 6.8), -.04), 9)
def stand(q, x, y, yaw, g, **k):
    """parado, las cuatro patas en el suelo"""
    Z = rz(yaw); mid = (q.J['pel'] + q.J['che'])/2; c = A(x, y, g(x, y)); P = {}
    for a in ('fL', 'fR', 'hL', 'hR'): j = q.J[a[0]+'4'+a[1]]; p = c + Z @ A(j[0], j[1]-mid[1], 0); p[2] = g(p[0], p[1]) + j[2]; P[a] = (p, 0)
    return q.pose(c + A(0, 0, mid[2] - .01), yaw, P, **k)
def t09(sh):
    use(sh, 'LADERA', slope_set); q = Quad('zorra9', 'fox', fine=True); x, y = .2, 14.; z = float(slope_ground(x, y)); k = Quad('cria9', 'kit', fine=True); g = lambda a, b: float(slope_ground(a, b))
    q.animate(sh, lambda u: stand(q, x, y, 2.45, g, neck=(keys(u, (.22, .1), (.52, -.5)), .10 + .10*ss(.1, .4, u)), head=(keys(u, (.18, .45), (.46, -.55)), keys(u, (.2, -.22), (.5, .04)), .06), pitch=.01*math.sin(9*u), tail=(.2*u, 0)))
    k.animate(sh, lambda u: stand(k, x+.42, y+.62, 2.2, g, neck=(0, .1), head=(keys(u, (.25, .3), (.5, -.5)), .05, 0)))
    sh.cam(85, lambda u: ((x-.55, y-2.0+.10*u, z+.55), (x-.17, y-.42, z+.505)), .8)
@shared
def rabbit():
    P = [ell('x', (0,-.07,.12), (.075,.115,.085)), ell('x', (0,.06,.115), (.055,.09,.065)), ell('x', (0,.165,.165), (.04,.055,.042)), ell('x', (0,.205,.15), (.022,.025,.022)), ell('x', (0,-.185,.13), (.028,.028,.03))]
    for s in (-1, 1): P += [cap('x', (s*.022,.14,.195), (s*.034,.085,.30), .016, .009), ell('x', (s*.055,-.09,.09), (.03,.065,.055)), cap('x', (s*.055,-.13,.03), (s*.055,-.02,.02), .017, .015), cap('x', (s*.035,.09,.09), (s*.035,.125,.02), .018, .013)]
    return blob('conejo', P, .008, .03)
def birds(sh, n, c, v, spread, seed=0):
    r = np.random.default_rng(seed); D = []
    for k in range(4):
        m = M(); m.tube([(0,-.20,0),(0,-.08,.01),(0,.05,.015),(0,.14,.02),(0,.20,.02)], [.012,.045,.05,.028,.005], 8); nb = m.n; ph = k*1.6
        w = A(*[(s*a, b, 0) for s in (-1, 1) for a in (.03, .22, .48) for b in (.07, -.07)]); m.add(w, [(0,2,3,1),(2,4,5,3),(6,7,9,8),(8,9,11,10)]); m.add([(-.03,-.17,.0),(.03,-.17,0),(.07,-.32,0),(-.07,-.32,0)], [(0,1,2,3)]); o = put(m.mesh(f'ave{seed}{k}'), 'ave', .42); V = np.concatenate(m.v)
        def fl(u, V=V, ph=ph): P = V.copy(); a = np.abs(P[nb:nb+12, 0]); P[nb:nb+12, 2] += a*1.5*math.sin(38*u+ph) + np.maximum(a-.2, 0)*1.2*math.sin(38*u+ph-1); return P
        D.append(bake(o, sh, fl).data); bpy.data.objects.remove(o)
    yaw = math.atan2(-v[0], v[1])
    for i in range(n):
        p = A(*c) + r.uniform(-1, 1, 3)*A(*spread); w = A(*v)*r.uniform(.85, 1.2) + r.normal(0, .8, 3); anim(put(D[i % 4], 'ave', .42), sh, lambda u, p=p, w=w, i=i: (p + w*u + A(0,0,.15*math.sin(7*u+i)), rz(yaw + .1*math.sin(i)) @ rx(.2) @ ry(.35*math.sin(3*u+i))))
def t10(sh):
    use(sh, 'LADERA', slope_set); g = lambda a, b: float(slope_ground(a, b)); r = np.random.default_rng(3)
    for i, (k, x, y0) in enumerate((('fox', -.5, 13.2), ('kit', .35, 14.2), ('kit', -1.2, 14.7), ('kit', .0, 15.6))):
        q = Quad(f'zorro10{i}', k); P = Line((x, y0, 0), math.pi, g); q.animate(sh, lambda u, q=q, P=P, i=i: q.go(P, 6.3*u + i*.3, 'run', stride=1.8 + .6*(i > 0), head=(.1*math.sin(6*u+i), .05, 0)))
    for i in range(8):
        x, y0, v = r.uniform(-3.2, 3.2), r.uniform(12.5, 19), r.uniform(5.2, 6.8); ph = r.uniform(0, 1); L = 1.15
        def f(u, x=x, y0=y0, v=v, ph=ph): h = (v*u/L + ph) % 1; y = y0 - v*u; X = x + .25*math.sin(2*u+ph*6); return A(X, y, g(X, y) + .34*4*h*(1-h)), rz(math.pi) @ rx(.75*(.5-h)*1.4)
        anim(put(rabbit(), 'conejo', SKIN-.12), sh, f)
    birds(sh, 22, (0, 17, 5.2), (0, -9, .6), (5, 7, 1.6), 1)
    F = Flood(sh, 'agua', (-150, -5), (-32, 32), lambda s, n: (n, -s, -.10*s + .3 + .02*n), lambda u: -52 + 17*u, 3.4, 16, amp=1.1, nose=6, lobes=3, res=(260, 140), freq=.16, dry=4); junk(sh, F, [('log', 3, -4, .4, 1), ('log', 5, 5, 1.2, 2), ('branch', 3, 1, 2, 3), ('log', 9, 0, .9, 4)])
    sh.cam(30, lambda u: ((1.1, 8.0 - 5.6*u, g(1.1, 8.0-5.6*u) + .62), (-.3, 14.5 - 6.0*u, g(0, 14.5-6*u) + .95), -.02), 3.5)

# ---------- 11 a 13 y 15: Mapocho ----------
def river(sh, y0=-60, y1=420, depth=1.7):
    return Flood(sh, 'rio_mapocho', (-y1, -y0), (-RW-1, RW+1), lambda s, n: (n, -s, -RD + 0*s), 1e4, depth, 4.5, amp=.32, res=(420, 60), freq=.35, chop=.3)
def t11(sh):
    use(sh, 'MAPOCHO', mapocho); river(sh); ph = math.pi; x0 = PX1 - 1.35; v = 1.3
    a, b = person('el_joven', 1.78, 'm', 'short', 'jacket', 'pants'), person('ella_joven', 1.66, 'f', 'long', 'shirt', 'skirt'); Pa, Pb = Line((x0-.36, 40, .1), math.pi), Line((x0+.30, 40, .1), math.pi); J = lambda u: A(x0-.02, 40 - v*u + .05*math.sin(5*u), .86)
    a.animate(sh, lambda u: walk(a, Pa, v*u, 1.42, hands={'L': J(u)}, head=(.35*math.sin(1.7*u+.6)+.25, 0, 0))); b.animate(sh, lambda u: walk(b, Pb, v*u+.62, 1.36, hands={'R': J(u)+A(.02,0,.02)}, head=(-.4*ss(0, .7, u), .04, .06)))
    L = Line((PX0+3.7, 40, .12), math.pi); cyclist(sh, 1, L, -9, 6.2); cyclist(sh, 0, L, -15.5, 6.0, .7); cyclist(sh, 3, Line((PX0+2.6, 29, .12), 0), 0, 5.6)
    sh.cam(50, lambda u: ((x0+.25, 31.0 - .75*u, 1.35), (x0+1.1, 40 - v*u, 1.95)), 1.8)
def t12(sh):
    use(sh, 'MAPOCHO', mapocho); river(sh); w = person('mujer_perro', 1.67, 'f', 'pony', 'jacket', 'pants'); d = Quad('perro', 'dog'); yaw = math.pi; x0 = PX1 - 2.0; D = lambda u: 1.25*u - .5*1.25/.45*max(0, min(u, 1.05)-.6)**2 - max(0, u-1.05)*1.25; Dd = lambda u: 1.35*min(u, .48) + .10*ss(.48, .62, u)
    P, Q = Line((x0, 30, .1), yaw), Line((x0+.75, 29.1, .1), yaw)
    col_ = lambda u: Q.at(Dd(u)) + rz(yaw) @ A(0, .40, .66); hand = lambda u: keys(u, (.5, (0,0,0)), (.95, (.10, .42, .06))) + P.at(D(u)) + rz(yaw) @ A(-.32, .06, .98)
    w.animate(sh, lambda u: walk(w, P, D(u), 1.3, settle=float(ss(.85, 1.08, u)), hands={'L': hand(u)}, head=(keys(u, (.7, 0), (1.1, .95)), keys(u, (.5, 0), (.8, -.2), (1.2, 0)), 0), twist=.4*ss(.75, 1.2, u)))
    d.animate(sh, lambda u: d.go(Q, Dd(u), stride=.70, settle=float(ss(.48, .62, u)), neck=(keys(u, (.42, 0), (.75, .5)), keys(u, (.4, -.1), (.7, .25))), head=(keys(u, (.42, 0), (.72, .75)), 0, .08*math.sin(5*u)*(u > .7)), tail=(.35*math.sin(16*u)*(1-ss(.4, .55, u)), -.9 + .7*ss(.45, .7, u))))
    m = M(); m.tube([(0,0,0)]*8, .008, 5) if 0 else m.tube(np.stack([np.zeros(9), np.linspace(0, 1, 9), np.zeros(9)], 1), .008, 5); base = m.v[0].copy()
    def leash(u): a, b = hand(u), col_(u); t = base[:, 1:2]; s = .30*(1 - ss(.6, .95, u)); return a + (b-a)*t + base*A(1,0,1) - A(0,0,1)*s*4*t*(1-t)
    bake(put(m.mesh('correa'), 'correa', .4), sh, leash)
    sh.cam(35, lambda u: ((x0-1.3 + .3*u, 24.2 + .35*u, .95), keys(u, (0, (x0+.5, 29.3, .88)), (1.5, (x0+.65, 28.2, .80)))), 2)
def t13(sh):
    use(sh, 'MAPOCHO', mapocho); hit = 1.32; xr = PX1; F = Flood(sh, 'rio_mapocho', (-75, 40), (-RW-4.7, RW+40), lambda s, n: (n, -s, -RD + 0*s), 1e4, lambda u: float(keys(u, (0, 3.2), (.6, 4.6), (hit, 7.3), (2.75, 8.4))), 7.5, amp=.75, res=(260, 170), freq=.24, chop=.7)
    G = Flood(sh, 'desborde', (-4, 13), (-16, 26), lambda s, n: (xr + .5 - s, 20 + n, .1 + 0*s), lambda u: -6. if u < hit - .22 else -2.2 + 7.2*(u - hit + .22), lambda u: 1.15 + .45*ss(hit, 2.5, u), 6, amp=.45, nose=1.6, lobes=.9, res=(110, 260), freq=.42, chop=.35, dry=1.)
    curtain(sh, lambda a: (xr + .55, 9 + 24*a, .5), (-2.0, -2.2, 3.6), hit-.24, 2, 300, 22, .5, .7); curtain(sh, lambda a: (xr + .5, 12 + 15*a, .6), (-2.6, -2.8, 2.6), hit-.10, 5, 220, 20, .5, .7)
    ch = [person('chica_a', 1.66, 'f', 'long', 'shirt', 'pants'), person('chica_b', 1.62, 'f', 'pony', 'jacket', 'skirt')]; hold_phone(ch[0], 'R'); Y = math.pi/2; fw = A(-1,0,0)
    for i, (r, y) in enumerate(zip(ch, (20.24, 19.72))):
        x = xr - .62
        def f(u, r=r, i=i, y=y):
            q = r.q; sg = 1 if i else -1; st = ss(.95, 1.2, u); lx = .03*math.sin(2*u+i*2); t_ = .09*(1 if i == 0 else -1); feet = {s: ((x + .02, y + (.10 if s == 'R' else -.10), .1+.085*q), Y + .1*sg, 0) for s in 'LR'}
            H = {'R': A(xr-1.16, 20.62 + .03*math.sin(3*u), 1.70 + .03*math.sin(2.3*u) - .35*st), 'L': A(x-.02, 19.85, 1.33)} if i == 0 else {'R': A(x+.06, 20.15, 1.28), 'L': lerp(A(x-.24, 19.62, 1.36 + .02*math.sin(9*u)), A(x+.10, 19.25, 1.45), st)}
            p = human_pose(r, (x + lx, y, .1 + (.915 - .06*st)*q), Y, lean=-.05 + .22*st, side=-t_*1.2, twist=(-.10 if i == 0 else .12)*(1-st) - .9*st*(1 if i else .8), head=(keys(u, (.9, .15*sg*-1), (1.2, -.85)), -.03 + .05*math.sin(4*u)*(1-st), t_*1.6*(1-st)), feet=feet, hands=H)
            return swept(p, (x, y, .5), u - hit - .05*i, (-.72, -.70, 0), 4.6, 3.4)
        r.animate(sh, f)
    sh.cam(35, lambda u: ((xr-4.15 - .9*ss(1.2, 2.2, u), 19.0 - .25*u, 1.45 + 1.75*ss(1.25, 2.1, u)), keys(u, (0, (xr-.6, 20.35, 1.22)), (1.15, (xr-.5, 20.3, 1.22)), (1.7, (xr-1.1, 19.4, 1.25)), (2.35, (xr+1., 17.8, 3.25)), (2.75, (xr+1., 17.6, 3.3)))), lambda u: 2 + 5*ss(1.1, 1.4, u))
def t14(sh):
    use(sh, 'AVENIDA', avenue); F = aflood(sh, -80, 6.5, 1.5, far=110, near=-40, amp=.38, nose=6, res=(330, 160), freq=.28); junk(sh, F, [('hatch', 95, -9.5, 1.1, 11), ('sedan', 101, -5, 2.4, 12), ('suv', 107, -9, .4, 13), ('sedan', 111, -3.5, .8, 1), ('suv', 117, -8, 2.2, 2), ('hatch', 127, .5, 1.4, 3), ('van', 138, -5, .2, 4), ('log', 112, -.5, .7, 5), ('sedan', 122, 5, 2.8, 6), ('branch', 103.5, -7.5, .4, 7), ('sedan', 150, 1, 1.9, 8), ('log', 119, -4, 1.6, 9)])
    m = M(); m.box((-20.6, 12, 1.), (6.8, 26, 2.04)); [m.box((-16.9+.35*k, 12, 1.62-.26*k), (.7, 26, .26)) for k in range(7)]; put(m, 'escalinata', BUILD); z = 2.02
    for i, (x, y, s) in enumerate(((-19.0, 11.3, 'R'), (-19.3, 12.5, 'L'), (-18.7, 13.6, 'R'), (-18.9, 15.0, 'L'))):
        r = pers((i*2+1) % 6 if i else 0); hold_phone(r, s); Y = -math.pi/2 + .25 - .12*i
        def f(u, r=r, x=x, y=y, s=s, Y=Y, i=i):
            q = r.q; Z = rz(Y); c = A(x + .02*math.sin(1.5*u+i), y, z); o = 'L' if s == 'R' else 'R'; pan = -.25*u; g = 1 if s == 'R' else -1; H = {s: c + rz(Y+pan) @ A(g*.10, .44, 1.50*q + .02*math.sin(4*u+i)), o: ('c', (-g*.20, .12, 1.0)) if i % 2 else c + rz(Y+pan) @ A(-g*.02, .42, 1.40*q)}
            return human_pose(r, c + A(0,0,.915*q), Y, lean=.05, twist=pan, head=(-.1*math.sin(2*u+i), .04, 0), hands=H, feet={k: (c + Z @ A(w*.12, .08*w*(i%2*2-1), .085*q), Y - w*.15, 0) for k, w in (('L',-1),('R',1))})
        r.animate(sh, f)
    sh.cam(30, lambda u: ((-22.6 + .25*u, 9.3 + .35*u, z + 1.95), (-10., 17.0 - 1.6*u, 1.75)), 2)
def t15(sh):
    use(sh, 'AVENIDA', avenue); F = aflood(sh, -80, 3.4, 2.3, far=120, near=-20, amp=.26, nose=6, res=(420, 220), freq=.42, chop=.35); q = Quad('vaca', 'cow'); r0 = {b: (A(*p), ident) for b, p in q.rest.items()}
    r0['nec'] = (r0['nec'][0], rx(.35) @ rz(.2)); d = A(*q.rest['head']) - A(*q.rest['nec']); r0['head'] = (r0['nec'][0] + r0['nec'][1] @ d, rx(.45) @ rz(.3)); q.animate(sh, lambda u: r0)
    F.float(sh, q.o, -25., 1.2, v=3.4, yaw=1.2, sink=-.42, spin=.10, seed=2, tilt=.05, pre=ry(-1.25), ctr=(0, -.05, 1.24)); q.o['x'] = 1; junk(sh, F, [('branch', 108.6, 5.6, .5, 1), ('log', 113, -2.5, 1.3, 2), ('sedan', 126, -5.5, .7, 3), ('suv', 134, 5, 2, 4), ('branch', 111.5, 1.8, 2.1, 5)])
    sh.cam(35, lambda u: ((-.9, 18.6 - .5*u, 2.98 + .05*math.sin(3*u)), (.95, 25 - 3.0*u, 2.95), .03*math.sin(2*u)), 3)

# ---------- 16 a 23: avenida y ciudad ----------
def t16(sh):
    use(sh, 'AVENIDA', avenue)
    for i, (x, y, v) in enumerate(((-1.3, 60, 6.3), (.5, 62.4, 6.4), (2.3, 60.8, 6.1), (-3.3, 64.5, 6.6), (3.9, 66, 6.3))): cyclist(sh, i, Line((x, y, 0), math.pi), 0, v, helmet=i != 3)
    traffic(sh, [('sedan', 8.5, 80, 0, 0, 0), ('hatch', -9.2, 92, math.pi, 7, .1), ('suv', 8.5, 66, 0, 0, .1)]); sh.cam(28, lambda u: ((1.6 - .5*u, 53.2 - 5.7*u, .95), (-1.2, 62 - 6.1*u, 2.75)), 2.6)
CAR = A(-3, 60, 0)
def in_car(sh, driver, F=None, move=None):
    c = put(car('sedan', True), 'auto_heroe', CARC); r = person('chofer', 1.74, 'm', 'short', 'jacket', 'pants', fat=1.05, hero=False); r.o.parent = c; r.animate(sh, lambda u: driver(r, u)); return c, r
def driver(r, u, lean=-.24, head=(0,0,0), hands=None, twist=0, side=0):
    H = hands or {'L': (-.60, .42, .93), 'R': (-.24, .42, .93)}; return sit(r, (-.42, -.08, .585), 0, H, {'L': ((-.52, .62, .40), 0, .45), 'R': ((-.32, .64, .40), 0, .45)}, lean, head, twist, {'L': (-.7, -.4, -.8), 'R': (.7, -.4, -.8)}, side)
def t17(sh):
    use(sh, 'AVENIDA', avenue)
    def d(r, u): s = ss(.45, .75, u); b = 1.0*ss(.75, 1.05, u); return driver(r, u, -.24 + .30*s - .42*b, (keys(u, (.0, -.55), (.35, -.5), (.55, .0)), -.08*s + .10*b, .05*s), None, .05*s)
    c, r = in_car(sh, d); anim(c, sh, lambda u: (CAR + A(0, 1.2*min(u, .8), .0), rx(-.02*ss(.6, .85, u)*(1-ss(.95, 1.2, u)))))
    traffic(sh, [('hatch', -8.6, 58, 0, .8, .1), ('suv', -8.8, 52, 0, .8, 0)]); p = pers(2); P = Line((-6.4, 63.5, 0), math.pi); p.animate(sh, lambda u: walk(p, P, 5.2*u, 2.5, .36, .22, .05, .30, .86, True, lean=.25))
    p2 = pers(1); P2 = Line((-6.0, 66.5, 0), math.pi); p2.animate(sh, lambda u: walk(p2, P2, 5.4*u, 2.5, .36, .22, .05, .30, .86, True, lean=.25))
    sh.cam(35, lambda u: (CAR + A(.60, .80 + 1.2*min(u, .8), 1.14), CAR + A(-.42, -.10 + 1.2*min(u, .8) + .08*ss(.45, .75, u), 1.07)), 1.2)
def t18(sh):
    use(sh, 'AVENIDA', avenue); hit = 1.22; yc = CAR[1] + 2.2; v = 15.; y0 = yc + v*hit; F = aflood(sh, y0, v, lambda u: 1.2 + .1*u, far=170, near=48, amp=.26, nose=4, lobes=1.3, res=(420, 190), freq=.3)
    lift = lambda u: .80*ss(hit+.05, hit+.6, u); C = lambda u: (CAR + A(0, -3.2*max(0, u-hit)**1.3, lift(u)), rx(.13*ss(hit, hit+.25, u)*(1-.6*ss(hit+.3, hit+.8, u))) @ ry(.06*math.sin(6*(u-hit))*(u > hit)) @ rz(.12*ss(hit, 2, u)))
    def d(r, u): b = ss(hit-.35, hit, u); return driver(r, u, -.24 - .10*b, (0, .05, 0), {'L': (-.60 - .02*b, .42 + .05*b, .93 + .14*b), 'R': (-.24 + .02*b, .42 + .05*b, .93 + .14*b)})
    c, r = in_car(sh, d); anim(c, sh, C)
    # autos estacionados en la fila, que el agua levanta y empuja contra el nuestro
    for i, (t, x, y, w) in enumerate((('hatch', -2.6, 71, .5), ('suv', 1.8, 75, -.8), ('van', -7.4, 80, .7), ('sedan', 5.4, 70, .4), ('sedan', -2.6, 86, -1.4), ('hatch', 2.6, 90, 1.7))):
        th = (y0 - y)/v; lo = CAR[1] + 5.0 + i*2.2
        def f(u, x=x, y=y, w=w, th=th, i=i, lo=lo): t = max(0, u - th + .05); yy = y - v*.80*max(0, t-.06); yy = max(yy, lo + 1.2*math.exp(-t)) if i in (0, 4) else yy; k = ss(0, .35, t); return A(x, yy, (.62 + .12*math.sin(5*t+i))*k), rx(.30*k*math.exp(-t*1.4) + .08*math.sin(4*t+i)*k) @ ry(.12*math.sin(3.1*t+i*2)*k) @ rz(w*min(t, 1.1) + (math.pi if x > 0 else 0))
        anim(put(car(t), 'auto', CARC-.08*(i % 3)), sh, f)
    junk(sh, F, [('log', 1.5, -.6, 1.4, 1), ('branch', 2.4, -4.6, .6, 2), ('log', 7, 4, .6, 3)])
    # golpe en el parabrisas: el agua trepa por el vidrio (coordenadas del auto)
    n, m = 60, 26; ax = np.linspace(-.70, .70, n); ay = np.linspace(0, 1, m); X, T_ = np.meshgrid(ax, ay, indexing='ij'); edge = .75 + .35*fbm(np.stack([ax*4, ax*0], -1), 3, 4)
    def g(u):
        t = u - hit; h = np.clip(keys(t, (0, 0), (.13, 1.0), (.32, .62), (.8, .42))*edge, 0, 1)[:, None]*T_ if t > 0 else T_*0; p0, p1 = A(0, 1.10, .93), A(0, .40, 1.42); P = p0 + (p1-p0)*h[..., None]; P[..., 0] = X*(1 - .20*h)
        nr = unit(np.cross(A(1,0,0), p1-p0)); P = P + nr*(.03 + .035*fbm(np.stack([X*7, T_*5 - u*7], -1), 3, 6)*(t > 0))[..., None]; return P if t > 0 else P*0 + A(0, 1.3, .3)
    o = put(M().grid(g(hit+.2)).mesh('agua_vidrio', True), 'agua_vidrio', WATER, parent=c); bake(o, sh, g)
    curtain(sh, lambda a: (CAR[0]-1.2+2.4*a, CAR[1]+2.0, .8), (.0, -1.0, 3.0), hit-.02, 7, 70, 14, .30, .3, thick=.10)
    def cm(u): P, R = C(u); return P + R @ A(.04, -.36 - .05*ss(hit, hit+.1, u), 1.17), P + R @ A(-.02, 3., 1.22), .5*(.12*math.sin(9*(u-hit))*math.exp(-3*(u-hit)) if u > hit else 0)
    sh.cam(24, cm, lambda u: 1.4 + 6*math.exp(-3*(u-hit))*(u > hit))
def t19(sh):
    use(sh, 'AVENIDA', avenue); F = aflood(sh, -80, 4.2, 1.75, far=140, near=-20, amp=.36, nose=6, res=(420, 190), freq=.33)
    def d(r, u): k = math.sin(9*u); return driver(r, u, .10 + .03*k, (.55 + .25*math.sin(3*u), .02, .25), {'L': (-1.02, .30, .92), 'R': (-.90 + .02*k, .22, 1.40 + .03*k)}, .75, -.62)
    c, r = in_car(sh, d); F.float(sh, c, -42., -2., v=4.2, yaw=-2.5, sink=-.02, spin=.12, seed=3, tilt=.10, ctr=(0, 0, .70)); junk(sh, F, [('log', 128.5, -5.2, .5, 1), ('branch', 117.2, -5.6, 1.4, 2), ('suv', 133, 3.5, .7, 3), ('sedan', 140, -6, 2., 4), ('van', 151, 2, .5, 5)])
    sh.cam(40, lambda u: ((-6.6 + .3*u, 38.6 - 3.8*u, 2.75), (-2.3, 41.9 - 4.2*u, 2.35), .02*math.sin(3*u)), 3)
def t20(sh):
    use(sh, 'MAPOCHO', mapocho); bed = lambda s, n: (n, -s, -RD - np.maximum(np.abs(n)-24, 0)*.045 + .55*fbm(np.stack([np.asarray(s)/26., np.asarray(n)/26.+0*s], -1), 3, 2)*(np.abs(n) > 20))
    F = Flood(sh, 'agua', (-900, 60), (-130, 130), bed, 1e4, lambda u: 7.9 + .75*u, 17, amp=1.1, res=(560, 200), freq=.10, chop=1.6)
    r = np.random.default_rng(4)
    for i in range(34): t = ('sedan', 'suv', 'hatch', 'van', 'log', 'log')[i % 6]; n = r.uniform(-15, 15) if i % 2 else r.choice([-1, 1])*r.uniform(24, 50); o = put(car(t) if t != 'log' else log(i % 4), t, CARC if t != 'log' else .4, sc=1 if t != 'log' else 1.6); F.float(sh, o, -r.uniform(40, 330), n, v=17 if abs(n) < 18 else 6, yaw=r.uniform(0, 6), seed=i, sink=0)
    sh.cam(24, lambda u: ((-14 + 3*u, -58 + 15*u, 74 - 2*u), (52, 330 + 10*u, 34), -.02 + .015*u), 10)
def runners(sh, L, v=5.2, zfn=0):
    for i, (k, x, y) in enumerate(L): r = pers(k); P = Line((x, y, 0), math.pi + .04*math.sin(i*2)); r.animate(sh, lambda u, r=r, P=P, i=i: walk(r, P, (v + .3*math.sin(i))*u + i*.55, 2.5, .36, .24, .05, .30, .855, True, lean=.27, head=((.9 if i % 2 else -.7)*float(keys(u, (.2+.15*i, 0), (.45+.15*i, 1), (.75+.15*i, 1), (1.05+.15*i, 0))), .1, 0)))
def t21(sh):
    use(sh, 'AVENIDA', avenue); F = aflood(sh, 62, 8.5, 2.1, far=170, near=14, amp=.6, nose=3.5, lobes=2., res=(440, 190), freq=.26); junk(sh, F, [('sedan', 2.5, -3, 1.2, 1), ('suv', 4.5, 3.2, .4, 2), ('hatch', 8, -7, 2.3, 3), ('van', 10, 7, 1., 4), ('log', 1.2, .5, 1.3, 5), ('sedan', 14, 0, .3, 6), ('branch', 1.6, 6.5, .5, 7), ('log', 6, -10, .9, 8), ('bus', 27, -4, .5, 9)])
    runners(sh, [(0, -1.6, 48.5), (1, .9, 50.2), (3, 3.1, 48.9), (2, -3.6, 51.5)]); sh.cam(32, lambda u: ((1.8 - .6*u, 41.2 - 5.0*u, 1.15), (-.6, 51 - 5.4*u, 1.75), .03*math.sin(5*u)), 5)
def t22(sh):
    use(sh, 'AVENIDA', avenue); H = 12.5; F = aflood(sh, -80, 6., 2.2, far=190, near=-10, amp=.5, res=(420, 130), freq=.22); r = np.random.default_rng(2)
    junk(sh, F, [(('sedan','suv','log','hatch','van','log')[i % 6], 80 + 42 + 9.*i + r.uniform(-2, 2), r.uniform(-9, 9), r.uniform(0, 6), i) for i in range(11)] + [('bus', 172, 3, .6, 12)])
    m = M(); m.box((-21.6, 40, H-.15), (4.6, 9, .3)); m.tube([(-19.45,35.6,H+1.08),(-19.45,44.4,H+1.08)], .045, 8); [m.box((-19.45, y, H+.54), (.035,.035,1.08)) for y in np.arange(35.6, 44.5, .16)]; m.box((-21.6, 44.4, H+1.6), (4.6, .2, 3.2)); put(m, 'balcon', BUILD+.05)
    for i, (y, s) in enumerate(((40.6, 'R'), (41.75, 'L'))):
        w = person(f'vecina{i}', (1.63, 1.70)[i], 'f', ('bun', 'long')[i], ('shirt', 'jacket')[i], ('skirt', 'pants')[i]); hold_phone(w, s); Y = -math.pi/2 + (.35, .1)[i]; x = -19.98
        def f(u, w=w, y=y, s=s, Y=Y, i=i):
            q = w.q; c = A(x, y, H); Z = rz(Y - .15*u); g = 1 if s == 'R' else -1; pt = ss(.3, .6, u); H_ = {s: c + Z @ A(g*.08, .50, 1.45*q + .015*math.sin(5*u+i)), 'L' if s == 'R' else 'R': c + Z @ A(-g*.10, .46, 1.36*q) if i == 0 else lerp(c + A(.42, .22, 1.12), c + A(.10, -.08, 1.50*q), pt)}
            return human_pose(w, c + A(0,0,.915*q), Y, lean=.13 + .06*pt*i, twist=-.15*u, head=(-.1*math.sin(2*u) + (.5*pt if i else 0), .22, 0), hands=H_, feet={k: (c + rz(Y) @ A(e*.11, -.05*e, .085*q), Y, 0) for k, e in (('L',-1),('R',1))})
        w.animate(sh, f)
    sh.cam(28, lambda u: ((-22.2 + .15*u, 37.0 + .25*u, H+1.9), (-12.5, 47.6 - 1.*u, H-2.3)), 2)
def t23(sh):
    use(sh, 'MAPOCHO', mapocho); yb = BR[0]; hit = .62; v = 17.; y0 = yb + 5.5 + v*hit; F = Flood(sh, 'agua', (-190, -5), (-RW-3.8, RW+3.8), lambda s, n: (n, -s, -RD + 0*s), lambda u: -y0 + v*u, lambda u: 6.6 + .5*u, 14, amp=.75, nose=6, lobes=2.4, res=(420, 130), freq=.22, chop=.7, dry=2); river(sh, -5, 200, 1.5)
    curtain(sh, lambda a: (-19 + 38*a, yb + 5.9, .2), (0, -3.6, 9.2), hit, 3, 200, 18, 1.25, .55, thick=.35); curtain(sh, lambda a: (-14 + 27*a, yb + 5.7, .6), (0, -7.2, 6.4), hit+.16, 8, 160, 18, 1.2, .5, thick=.35); curtain(sh, lambda a: (-17 + 30*a, yb + 5.9, .4), (.8, -4.8, 7.6), hit+.62, 13, 160, 18, 1.2, .6, thick=.35)
    G = Flood(sh, 'sobre_puente', (-5.2, 5.2), (-19, 19), lambda s, n: (n, yb - s, .95 + 0*s), lambda u: -7 + 11*max(0, u-hit-.1), .85, 8, amp=.35, nose=1.5, lobes=1.2, res=(60, 160), freq=.45, dry=.5)
    f0 = -y0
    for i, (t, b, n, z) in enumerate((('sedan', 1.5, -6, .5), ('log', .5, 3, 1.4), ('suv', 4, 8, 1.9), ('log', 3, -11, .7), ('log', 6, 0, 1.2))):   # chocan y quedan trabados contra el tablero
        o = put(car(t) if t != 'log' else log(i), t, CARC if t != 'log' else .45, sc=1 if t != 'log' else 1.5)
        def f(u, b=b, n=n, z=z, i=i, t=t): y = y0 + b - v*u; k = ss(0, .3, (yb + 8.2 - y)/v); y = max(y, yb + 7.4 + .4*math.sin(6*u+i)); return A(n + .5*k, y, -.55 + .9*k + .2*math.sin(5*u+i)), rz(z + .4*k) @ rx(.45*k*math.sin(3*u+i+1) + .06*math.sin(6*u+i)) @ ry(.2*math.sin(4*u+i))
        anim(o, sh, f)
    sh.cam(28, lambda u: ((-19.6 - .6*u, 41.5 - 2.2*u, 2.15 + .8*u), keys(u, (0, (1, 66, 1.4)), (2, (-1, 62, 2.2))), .02), lambda u: 3 + 9*ss(hit-.05, hit+.05, u)*math.exp(-1.6*max(0, u-hit)))

# ---------- 24 a 27: los abuelitos ----------
def elders():
    vest = []; shawl = []
    for i in range(14):
        a = i*2*math.pi/14; c, s = math.cos(a), math.sin(a); k = 1.22 if s > .3 else 1.0
        shawl.append(cap('spine', (c*.085, s*.06-.01, 1.44), (c*.20, s*.125, 1.33), .030, .030)); shawl.append(cap('spine', (c*.20, s*.125, 1.33), (c*.245, s*.165, (1.10 if abs(c) > .5 else 1.02)), .030, .017))
    shawl += [cap('spine', (.05,.12,1.36), (.02,.17,1.10), .035, .025), cap('spine', (-.05,.12,1.36), (-.05,.175,1.02), .035, .022)]
    for i in range(12): a = i*2*math.pi/12; c, s = math.cos(a), math.sin(a); vest.append(cap('spine', (c*.105, s*.062, 1.35), (c*.150, s*.112 + .006, .93), .060, .052))
    collar = [cap('spine', (x*.055,.01,1.455), (x*.018,.078,1.40), .017, .014) for x in (-1, 1)]
    he = person('EL_80', 1.68, 'm', 'beret', 'shirt', 'pants', 1.03, True, ([vest, .009, .03, .02, -.28, (.17, .085, .04)], [collar, .006, .01, .02, .08, (.55, .55, .53)]), cloth=((.55, .55, .53), (.07, .065, .06)))
    she = person('ELLA_78', 1.56, 'f', 'bun', 'shirt', 'dress', 1.06, True, ([shawl, .009, .035, .03, -.24, (.24, .018, .045)],), cloth=((.03, .05, .15), (.03, .05, .15))); return he, she
def cane(sh, fn):
    """fn(u)->(puño, punta)"""
    m = M(); m.tube([(0,0,-.86),(0,0,0)], [.011,.013], 9); m.tube([(0,0,-.88),(0,0,-.84)], .016, 9); m.tube([(0,-.07,-.005),(0,-.03,.012),(0,.03,.012),(0,.075,-.01)], [.012,.016,.016,.012], 9)
    def f(u): h, t = map(lambda p: A(*p), fn(u)); d = unit(h - t); return h, np.stack([unit(np.cross(A(0,1,0), d)), np.cross(d, unit(np.cross(A(0,1,0), d))), d], 1)
    return anim(put(m.mesh('baston', True), 'baston', .38), sh, f)
def bag(r, s='R'):
    """bolso de tela colgado del antebrazo"""
    m = M(); m.loft([A((-.12*k,-.03*k2,z),(.12*k,-.03*k2,z),(.12*k,.03*k2,z),(-.12*k,.03*k2,z)) for z, k, k2 in ((-.60,.8,.7),(-.55,1,1.5),(-.42,1.02,1.3),(-.28,.95,.5))]); a = np.linspace(0, math.pi, 9)
    for y in (-.012, .012): m.tube([(-.09*math.cos(t), y, -.28 + .27*math.sin(t)) for t in a], .009, 6)
    return m.mesh('bolso')
def hang_bag(sh, r, fnpose, s='R'):
    b = put(bag(r), 'bolso', .60)
    def f(u): p = fnpose(u); a, w = p['fa'+s][0], p['ha'+s][0]; return lerp(a, w, .72) + A(0,0,-.005), rz(.35) @ ry(.06*math.sin(3*u)) @ rx(.05*math.sin(2.3*u))
    return anim(b, sh, f)
def dummy(): pass
def el_far(sh, y0, v, **k):
    F = aflood(sh, y0, v, k.pop('depth', 2.7), far=k.pop('far', 190), near=k.pop('near', 30), amp=.55, nose=4, lobes=2.2, res=(460, 170), freq=.24, **k)
    junk(sh, F, [('sedan', 2.5, -4.6, 1.0, 1), ('suv', 5.5, 5., .5, 2), ('log', 1.2, 2.8, 1.3, 3), ('bus', 11, -1.0, .35, 4), ('hatch', 7, -8.6, 2.3, 5), ('van', 15, 7.5, 1., 6), ('log', 3.5, -1.8, .6, 7), ('sedan', 20, 1.5, .3, 8), ('branch', 1.4, 6.4, .5, 9), ('branch', 2, -7.5, 1.5, 10), ('sedan', 27, -6, 1.8, 11)]); return F
def t24(sh):
    use(sh, 'AVENIDA', avenue); he, she = elders(); v = .60; Y = -math.pi/2; P, Q = Line((-1.35, .10, 0), Y), Line((-1.02, -.44, 0), Y)
    hand = lambda u: P.at(v*u) + A(.16, .27, .80); arm = lambda u: P.at(v*u) + A(.06, -.20, 1.0)
    def ct(u): m, w = gait(v*u + .1, .82, .1, .7); p = P.at(m, 0) + A(.12, .30, 0); p[2] = .0 + (.05*math.sin(math.pi*w) if w is not None else 0); return hand(u), p
    fh = lambda u: walk(he, P, v*u, .82, .72, .035, .010, .05, .855, lean=.22, hands={'L': hand(u), 'R': ('c', (.17, .17, 1.08))}, head=(-.32*ss(.5, 1.1, u), .06, 0)); fs = lambda u: walk(she, Q, v*u + .25, .78, .72, .03, .010, .04, .855, lean=.20, hands={'L': arm(u), 'R': ('c', (.17, .20, 1.06))}, head=(.5*ss(.35, .9, u), -.02, -.05))
    he.animate(sh, fh); she.animate(sh, fs); cane(sh, ct); hang_bag(sh, she, fs)
    traffic(sh, [('sedan', 8.8, 26, math.pi, 0, 0), ('hatch', -9, 34, 0, 0, .1)]); sh.cam(26, lambda u: ((.75 + .28*u, -4.95 + .18*u, 1.02), (-.95 + .34*u, 6, 2.62)), .9)
def t25(sh):
    use(sh, 'AVENIDA', avenue); he, she = elders(); el_far(sh, 92, 11)
    hand = A(.62, .28, .80); J = lambda u: A(.03, .10, .82 + .02*ss(.8, 1.3, u))
    def f(r, x, o):
        def g(u): q = r.q; s = ss(.75, 1.35, u); br = .006*math.sin(4*u+o); H = {'R': hand, 'L': J(u)} if o else {'L': ('c', (-.19, .19, 1.08)), 'R': J(u) + A(-.03,0,.02)}; return human_pose(r, (x + (.05 if not o else -.05)*s, 0, (.885+br)*q), 0, lean=.17 - .05*s, side=(.05 if not o else -.05)*s, twist=(-.12 if not o else .12)*s, head=((-.75 if not o else 0)*ss(1.3, 1.9, u), -.05, 0), hands=H, feet={k: ((x + e*.09, .06*e*(1 if o else -1), .085*q), -.12*e, 0) for k, e in (('L',-1),('R',1))})
        return g
    fh, fs = f(he, .33, 1), f(she, -.29, 0); he.animate(sh, fh); she.animate(sh, fs); cane(sh, lambda u: (hand, (.66, .34, 0))); hang_bag(sh, she, fs, 'L')
    sh.cam(25, lambda u: ((.10 + .06*u, -1.55 + .20*u, 1.72), (-.25, 12, 1.95 + .04*u)), 1.2)
def face(r, x, y, yaw, u, lean, head, hands, z=0., pel=0, side=0, sway=0):
    q = r.q; return human_pose(r, (x, y, (.885)*q + z), yaw, lean=lean, pel=pel, head=head, hands=hands, side=side, feet={k: (A(x, y, .085*q) + rz(yaw) @ A(e*.10, e*.03, 0), yaw - .15*e, 0) for k, e in (('L',-1),('R',1))})
def t26(sh):
    use(sh, 'AVENIDA', avenue); he, she = elders(); el_far(sh, 64, 8.5, near=8)
    def pair(u):
        s = float(ss(.55, 1.65, u)); br = .010*math.sin(2.6*u); d = lerp(.33, .222, s)
        a = face(he, -d, 0, -math.pi/2 + .10, u, .08 + .27*s + br, (.0, lerp(-.17, -.30, s), .03), {'R': A(.02 + .03*s, -.15, 1.22 - .02*s), 'L': A(.10, .20, 1.10)}, z=-.075*s)
        b = face(she, d, 0, math.pi/2 + .10, u, .05 + .10*s - br, (.0, lerp(.24, .06, s), -.03), {'L': A(-.13, -.15, 1.08), 'R': A(-.18, .19, 1.12)}); return a, b
    he.animate(sh, lambda u: pair(u)[0]); she.animate(sh, lambda u: pair(u)[1])
    sh.cam(75, lambda u: ((.10 - .10*u, -2.55 + .10*u, 1.50), (0, 0, 1.465)), .7)
def t27(sh):
    use(sh, 'AVENIDA', avenue); he, she = elders(); F = el_far(sh, 43.5, 8.2, depth=lambda u: 2.7 + .35*ss(5.2, 7, u), near=-32); hit = 5.15
    def pair(u):
        s = float(ss(.1, 1.2, u)); t = 3.0*u; tr = .004*math.sin(17*u)*ss(3, 5, u); br = .010*math.sin(2.4*u); tight = .05*ss(4.2, 5.0, u); d = lerp(.25, .165, s) - tight*.3
        a = face(he, -d + tr, 0, -math.pi/2 + .20, u, .12 + .08*s + br + tight, (lerp(0, -.75, s), lerp(-.15, .10, s) + tight*2, .10*s), {'R': A(lerp(.05, .20, s), lerp(-.12, -.14, s), 1.16 + br), 'L': A(lerp(.1, .20, s), .17, 1.05)})
        b = face(she, d + tr, 0, math.pi/2 + .20, u, .10 + .10*s - br + tight, (lerp(0, -.85, s), lerp(.10, .16, s) + tight*2, -.12*s), {'L': A(lerp(-.1, -.22, s), -.17, 1.12), 'R': A(-.22, .15, 1.20)})
        k = u - hit; return [swept(p, (0, 0, .3), k, (0, -1, 0), 3.0, 3.6, .75) for p in (a, b)]
    he.animate(sh, lambda u: pair(u)[0]); she.animate(sh, lambda u: pair(u)[1])
    # el bastón queda en el suelo; el bolso, a sus pies
    cane(sh, lambda u: ((.95, -.35 - 2.6*max(0, u-hit), .03 - 2*max(0, u-hit)), (.12, -.62 - 2.6*max(0, u-hit), .02 - 2*max(0, u-hit)))); b = put(bag(None), 'bolso', .60); anim(b, sh, lambda u: (A(.62, .16 - 2.6*max(0, u-hit), .60 - 3*max(0, u-hit)), rz(.4)))
    sh.cam(38, lambda u: (keys(u, (0, (.9, -5.2, 1.35)), (4.6, (.35, -3.9, 1.42)), (5.95, (.2, -9.6, 3.9)), (7, (.1, -11.2, 5.2))), keys(u, (0, (-.1, 0, 1.28)), (4.6, (-.05, 0, 1.40)), (5.5, (-.1, 0, 1.5)), (6.4, (-.6, 6, 3.4)), (7, (-.8, 8, 5.0)))), lambda u: .8 + 4*ss(4.6, 5.3, u))
