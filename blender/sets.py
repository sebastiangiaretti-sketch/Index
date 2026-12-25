"""Decorados: represa, quebrada, Mapocho, avenida, y utilería (autos, micro, bicis, árboles)."""
from lib import *
rng = np.random.default_rng(7)

# ---------- utilería ----------
_lib = {}
def shared(fn):
    def w(*a):
        k = (fn.__name__, a)
        if k not in _lib: _lib[k] = fn(*a)
        return _lib[k]
    return w
def wheel(m, c, r=.33, w=.22):
    c = A(*c); m.tube([c - A(w/2,0,0), c - A(w/2-.03,0,0), c + A(w/2-.03,0,0), c + A(w/2,0,0)], [r*.86, r, r, r*.86], 18)
    for s in (-1, 1): m.tube([c + A(s*w/2,0,0), c + A(s*(w/2+.012),0,0)], [r*.55, r*.5], 12)
def rsec(w, y, z0, z1, r=.12):
    """sección de carrocería (en xz) a lo largo de y"""
    P = []; x = w/2
    for cx, cz, a0 in ((x-r, z1-r, 0), (-x+r, z1-r, 90), (-x+r, z0+r*.6, 180), (x-r, z0+r*.6, 270)):
        for a in (0, 30, 60, 90): t = math.radians(a0+a); P.append((cx + r*math.cos(t), y, cz + r*(1 if a0 < 180 else .6)*math.sin(t)))
    return A(*P)[::-1]
@shared
def car(kind='sedan', hollow=False):
    """frente hacia +y"""
    m = M(); L = {'sedan': 4.4, 'hatch': 3.9, 'suv': 4.6, 'van': 4.9}[kind]; h = {'sedan': 1.45, 'hatch': 1.5, 'suv': 1.72, 'van': 1.95}[kind]; w = 1.78; b = .92 if kind != 'suv' else 1.05
    y0, y1 = -L/2, L/2; hood = {'sedan': 1.15, 'hatch': .95, 'suv': 1.1, 'van': .7}[kind]; tr = {'sedan': .75, 'hatch': .12, 'suv': .1, 'van': .05}[kind]; nose = b - .17
    if not hollow: secs = [(y0, .45, b-.16, .9), (y0+.08, .3, b-.04, .97), (y0+tr+.2, .24, b, 1), (y1-hood, .24, b, 1), (y1-.35, .26, nose, .97), (y1-.08, .32, nose-.09, .9), (y1, .42, nose-.2, .8)]; m.loft([rsec(w*k, y, a, c) for y, a, c, k in secs])
    else:
        m.loft([rsec(w*k, y, a, c) for y, a, c, k in ((y0, .45, b-.16, .9), (y0+.08, .3, b-.04, .97), (y0+tr+.25, .24, b, 1))]); m.loft([rsec(w*k, y, a, c) for y, a, c, k in ((y1-hood-.1, .24, b, 1), (y1-hood, .24, b, 1), (y1-.35, .26, nose, .97), (y1-.08, .32, nose-.09, .9), (y1, .42, nose-.2, .8))])
        ya, yb = y0+tr+.2, y1-hood-.05; m.box((0,(ya+yb)/2,.3), (w-.05, yb-ya, .1))
        for s in (-1, 1): m.box((s*(w/2-.05),(ya+yb)/2,.62), (.1, yb-ya, .62)); m.box((s*.42, -.12, .52), (.52,.52,.2)); m.box((s*.42,-.42,.88), (.5,.16,.68), rx(.2)); m.box((s*.42,-.53,1.27), (.26,.09,.18), rx(.2))
        m.box((0,-1.0,.6), (1.4,.5,.3)); m.box((0,-1.28,.9), (1.4,.14,.55), rx(.25))
        m.box((0, yb-.16, .82), (w-.12, .34, .24)); m.box((-.42, yb-.34, .95), (.34,.1,.08))
        a = np.linspace(0, 2*math.pi, 25); c = A(-.42, yb-.50, .86); Q = rx(.5); m.tube([c + Q @ A(.18*math.cos(t), 0, .18*math.sin(t)) for t in a], .016, 8, False); m.box(c, (.34,.02,.04), Q); m.box(c, (.1,.04,.1), Q); m.tube([c, c+Q@A(0,.2,0)], .025)
    # techo y pilares
    f0, r0 = y1-hood-.08, y0+tr+.1; rf, rr = f0-(.72 if kind != 'van' else .5), r0+(.55 if kind == 'sedan' else .22); tw, bw = w*.72, w*.93
    c0 = len(m.f)
    if not hollow: m.loft([A((-bw/2+.05,r0+.05,b-.03),(bw/2-.05,r0+.05,b-.03),(bw/2-.05,f0-.05,b-.03),(-bw/2+.05,f0-.05,b-.03)), A((-tw/2+.04,rr+.03,h-.05),(tw/2-.04,rr+.03,h-.05),(tw/2-.04,rf-.03,h-.05),(-tw/2+.04,rf-.03,h-.05))])
    if not hollow: m.cut.append((c0, len(m.f)))
    q = lambda k: A((-tw/2*k,rr,0),(tw/2*k,rr,0),(tw/2*k,rf,0),(-tw/2*k,rf,0))
    m.loft([q(1)+A(0,0,h-.07), q(1.01)+A(0,0,h-.04), q(.9)+A(0,0,h)])
    for s in (-1, 1):
        mid = (rf+rr)/2 - .05
        for a_, b_ in (((bw/2-.02, f0-.02), (tw/2-.02, rf)), ((bw/2-.02, r0+.05), (tw/2-.02, rr+.04)), ((bw/2-.01, mid), (tw/2-.02, mid))): m.tube([(s*a_[0],a_[1],b-.06), (s*b_[0],b_[1],h-.04)], .038, 6)
        m.box((s*(w/2+.09), f0-.28, b+.05), (.18,.09,.13))
        for y in (y1-.82, y0+.78): wheel(m, (s*(w/2-.1), y, .33))
        m.box((s*.62, y1-.06, nose-.2), (.34,.12,.12)); m.box((s*.68, y0+.02, b-.2), (.26,.08,.14))
    return m.mesh(f'auto_{kind}{"_hueco" if hollow else ""}')
@shared
def bus():
    m = M(); L, w = 11.5, 2.5; m.loft([rsec(w*k, y, a, c, .18) for y, a, c, k in ((-L/2,.45,2.95,.94),(-L/2+.15,.35,3.1,1),(L/2-.25,.35,3.1,1),(L/2,.5,2.9,.92))])
    c0 = len(m.f)
    for s in (-1, 1): m.box((s*(w/2-.02), -.1, 1.8), (.07, 10.7, 1.3))
    m.box((0, L/2-.02, 1.9), (2.2, .12, 1.5)); m.cut.append((c0, len(m.f)))
    for s in (-1, 1):
        for i in range(8): m.box((s*w/2, -4.9+i*1.3, 1.3), (.07,.10,2.0)); 
        for z in (1.12, 2.5): m.box((s*w/2, -.1, z), (.09, 10.8, .13))
        for y in (3.6, -3.2): wheel(m, (s*(w/2-.12), y, .48), .48, .3)
        m.box((s*(w/2+.18), L/2+.1, 2.3), (.2,.12,.5)); m.box((s*(w/2-.04), L/2, 1.8), (.1,.1,1.9)); m.box((s*.85, L/2, .75), (.4,.1,.2))
    m.box((0, L/2, 2.75), (2.3,.12,.35)); m.box((0, L/2, 1.05), (2.3,.12,.12)); m.box((0, 0, 3.2), (1.7, 5, .22)); return m.mesh('micro')
@shared
def log(i):
    r = np.random.default_rng(i); L = r.uniform(3.5, 7); m = M(); t = np.linspace(-.5, .5, 7); p = np.stack([t*0 + r.normal(0, .06, 7), t*L, r.normal(0, .06, 7)], 1); m.tube(p, np.linspace(.24, .14, 7), 9)
    for k in range(5): q = p[r.integers(1, 6)]; d = unit(A(r.normal(), r.uniform(.2, .9), r.normal())); m.tube([q, q+d*.5, q+d*r.uniform(.8, 1.7)+A(0,.1,.1)], [.07,.05,.02], 6)
    return m.mesh(f'tronco{i}')
@shared
def branch(i):
    r = np.random.default_rng(i+90); m = M(); p = A((0,-1.3,0),(.1,-.4,.1),(0,.4,.05),(.15,1.3,.2)); m.tube(p, [.06,.05,.035,.015], 6)
    for k in range(9): q = lerp(p[1], p[3], r.random()); d = unit(A(r.normal(), .8, r.normal()*.7)); m.tube([q, q+d*.4, q+d*.8+A(0,0,.1)], [.025,.018,.006], 5)
    return m.mesh(f'rama{i}')
@shared
def bike():
    m = M(); R = .34; W = (A(0,-.52,R), A(0,.54,R))
    for c in W:
        t = np.linspace(0, 2*math.pi, 29); m.tube([c + A(0, R*math.cos(a), R*math.sin(a)) for a in t], .021, 7, False)
        for k in range(7): a = k*math.pi/7; d = A(0, R*math.cos(a), R*math.sin(a)); m.tube([c-d, c+d], .0035, 4)
        m.tube([c-A(.05,0,0), c+A(.05,0,0)], .025, 8)
    bb, st, hd, sad = A(0,-.08,.30), A(0,-.22,.80), A(0,.38,.84), A(0,-.25,.95)
    for a, b, r in ((bb,st,.017),(bb,hd-A(0,-.02,.08),.02),(st,hd,.017),(st,W[0],.011),(bb,W[0],.012),(hd,W[1],.016),(st,sad,.014),(hd,hd+A(0,-.03,.14),.016)): m.tube([a, b], r, 7)
    h = hd+A(0,-.03,.14); m.tube([h+A(-.29,-.05,.02), h+A(-.1,.03,0), h+A(.1,.03,0), h+A(.29,-.05,.02)], .014, 7); m.box(sad+A(0,.02,.02), (.14,.26,.05), taper=(.8,.9)); m.tube([bb-A(.06,0,0), bb+A(.06,0,0)], .06, 12); return m.mesh('bici')
def tree(i, h=11.):
    k = ('tree', i)
    if k not in _lib:
        r = np.random.default_rng(i); m = M(); top = A(r.normal(0,.3), r.normal(0,.3), h*.42); m.tube([(0,0,-.3), (.05,0,h*.2), top], [.28,.2,.16], 8); P = []
        for q in range(11):
            a = r.uniform(0, 6.28); c = top + A(math.cos(a)*r.uniform(.6,2.6), math.sin(a)*r.uniform(.6,2.6), r.uniform(.4, h*.46)); m.tube([top, lerp(top, c, .6)+A(0,0,.3), c], [.10,.06,.03], 5); P.append(ell('x', c, A(*r.uniform(1.1, 1.9, 3))*A(1.15,1.15,.85)))
        v, f, _, _ = organic(P, .24, .7, .2, 1.05, .95); c0 = len(m.f); m.add(v, f); m.cut.append((c0, len(m.f))); _lib[k] = m.mesh(f'arbol{i}', False)
    return _lib[k]
@shared
def lamp():
    m = M(); m.tube([(0,0,0),(0,0,8.6),(.3,0,9),(2.0,0,9.2)], [.09,.06,.05,.04], 8); m.box((2.2,0,9.2), (.7,.24,.09)); return m.mesh('farol')
def building(w, d, h, i=0, fh=3.4):
    k = ('b', w, d, h, i % 4)
    if k not in _lib:
        m = M(); m.box((0,0,h/2), (w,d,h)); n = int(h/fh); t = i % 4
        if t in (0, 2):
            for q in range(1, n+1): m.box((0,0,q*fh), (w+.7,d+.7,.45 if t == 0 else 1.1))
        if t in (1, 2):
            for s in (-1, 1):
                for x in np.arange(-w/2, w/2+.1, w/max(3, round(w/4))): m.box((x, s*d/2, h/2+1.5), (.5,.6,h-3))
                for y in np.arange(-d/2, d/2+.1, d/max(3, round(d/4))): m.box((s*w/2, y, h/2+1.5), (.6,.5,h-3))
        if t == 3:
            for q in range(1, n):
                for s in (-1, 1): m.box((s*(w/2+.6), 0, q*fh), (1.3, d*.8, .2)); m.box((s*(w/2+1.2), 0, q*fh+.55), (.1, d*.8, 1.0)); m.box((0, s*(d/2+.6), q*fh), (w*.8, 1.3, .2)); m.box((0, s*(d/2+1.2), q*fh+.55), (w*.8, .1, 1.0))
        m.box((0,0,h+1), (w*.6,d*.6,2.4)); m.box((0,0,2.2), (w+1.6,d+1.6,.5)); _lib[k] = m.mesh('edificio')
    return _lib[k]
@shared
def costanera():
    """Gran Torre Costanera, 300 m: planta cuadrada con esquinas rehundidas, fuste que se afina, corona abierta"""
    m = M()
    def sec(z, k=1.):
        t = z/300; w = 27*(1 - .06*t - .30*ss(.45, 1.05, t)**1.25)*k; c = w*(.52 + .10*t); n = w*.90
        P = []
        for q in range(4): R = rz(q*math.pi/2); P += [R @ A(w, -c, 0), R @ A(w*1.03, 0, 0), R @ A(w, c, 0), R @ A(n, c, 0), R @ A(n*.93, n*.93, 0), R @ A(c, n, 0)]
        return A(*P) + A(0,0,z)
    m.loft([sec(z) for z in np.linspace(0, 262, 34)]); m.loft([sec(z, .82) for z in (262, 276)])
    for q in range(4):                      # paños de vidrio que sobresalen en la corona, a distinta altura
        R = rz(q*math.pi/2); top = (300, 291, 297, 288)[q]; S = [sec(z) for z in np.linspace(260, top, 7)]
        P = [np.stack([(s @ R)[i] for i in (0, 1, 2)]) for s in S]; V = [np.concatenate([p, p[::-1] - A(1.3,0,0)]) @ R.T for p in P]; m.loft(V)
        for s in (-1, 1): m.loft([A((n-.9,s*c_,z),(n,s*c_,z),(n,s*(c_+4),z),(n-.9,s*(c_+4),z))[::1 if s > 0 else -1] @ R.T for z, n, c_ in ((255, sec(255)[1][0]*.97, abs(sec(255)[2][1])), (top-9, sec(top-9)[1][0]*.93, abs(sec(top-9)[2][1])))])
    m.box((0,0,4), (66,66,8)); return m.mesh('Costanera')
@shared
def titanium():
    m = M(); S = []
    for z in np.linspace(0, 190, 20):
        a = np.linspace(-1, 1, 9); w, d = 17, 13*(1 - .15*(z/190)**2); S.append(np.concatenate([np.stack([a*w, -d*.35 - d*.75*np.sqrt(1-(a*.86)**2), a*0+z], 1), np.stack([a[::-1]*w, d*.35 + d*.55*np.sqrt(1-(a*.9)**2), a*0+z], 1)]))
    m.loft(S); m.loft([S[-1]*A(.8,.8,1), S[-1]*A(.8,.8,1)+A(0,0,6)])
    for z in np.arange(6, 188, 7.): i = np.searchsorted(np.linspace(0,190,20), z); m.loft([S[i]*A(1.02,1.02,0)+A(0,0,z), S[i]*A(1.02,1.02,0)+A(0,0,z+.8)])
    return m.mesh('Titanium')
@shared
def oval():
    m = M(); a = np.linspace(0, 2*math.pi, 28, endpoint=False); c = lambda z, k=1: np.stack([16*k*np.cos(a), 11*k*np.sin(a), a*0+z], 1); m.loft([c(0), c(82)]); m.loft([c(82,.7), c(87,.7)])
    for z in np.arange(4, 82, 4.): m.loft([c(z,1.03), c(z+.8,1.03)])
    return m.mesh('torre_oval')
@shared
def andes(seed=0):
    """cordillera de fondo"""
    x, y = np.meshgrid(np.linspace(-5200, 5200, 420), np.linspace(0, 2600, 110), indexing='ij'); p = np.stack([x/1300, y/1300], -1)
    r = sum((1 - np.abs(vnoise(p*2**o, seed+o)*1.0))**2 / 2**o for o in range(5)); h = (y/2600)**.8*(300 + 620*r) - 40; return M().grid(np.stack([x, y, h], -1)).mesh('andes', True)
def hill(name, r, h, seed):
    x, y = np.meshgrid(*[np.linspace(-r, r, 80)]*2, indexing='ij'); d = np.sqrt(x*x+y*y)/r; p = np.stack([x, y], -1)/r*2.4; q = np.clip(1-d, 0, 1); return M().grid(np.stack([x, y, h*(q**1.2)*(1+.35*fbm(p, 5, seed)) - 8], -1)).mesh(name, True)

# ---------- represa ----------
DAM_Z, CREST, HALF = 5., 4.2, 95.       # coronamiento sobre el agua, semiancho, medio largo
def dam_ground(x, y):
    """x: aguas abajo. Laguna x<0, quebrada x>0"""
    x, y = np.asarray(x, float), np.asarray(y, float); c = 34*np.sin((x+40)/170) - 34*math.sin(40/170); w = 88 - 48*ss(10, 230, x) + 14*np.sin(x/70)*(x < 0); a = np.abs(y - c)
    floor = np.where(x < 0, -16., -30 - .12*np.maximum(x, 0)); floor = lerp(-16., floor, ss(-10, 45, x)); u = np.maximum(a - w, 0); p = np.stack([x/95, y/95], -1)
    r = 1 - np.abs(vnoise(p*1.0, 3)); r2 = 1 - np.abs(vnoise(p*2.3, 4)); s = .72*u*(1 + .25*vnoise(p*.6, 9)) + ss(10, 130, u)*(56*r*r + 24*r2*r2) + fbm(p*5, 3, 2)*2.6*ss(0, 30, u)
    shore = ss(0, 8, u)*(1 - ss(14, 16, u)); base = floor + ss(0, 30, u)*(-floor)*1.0; z = base + s
    rd = np.exp(-((a - w - 34)/5.5)**4)*(y - c < 0)*(x < 8); return z*(1 - rd) + rd*(DAM_Z + 1)       # camino por la orilla
def dam_section(y, z):
    """semiancho del muro a cada altura (respecto al coronamiento)"""
    return CREST + (DAM_Z - z)*1.75
def dam_solid(m, y0, y1, z0, z1, xs=(-1, 1), jit=0., seed=0):
    """trozo del muro entre y0..y1 y z0..z1; xs fracciones del ancho"""
    V = []
    for z in (z0, z1):
        w = dam_section(0, z)
        for y, fx in ((y0, xs[0]), (y0, xs[1]), (y1, xs[1]), (y1, xs[0])): V.append((w*fx, y + jit*vnoise(A(y*.9, z*.7+fx*3), seed)*1.0, z))
    return m.add(V, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def dam_wall_smooth(y0=-HALF-60, y1=HALF+60):
    y = np.linspace(y0, y1, int((y1-y0)*1.1)); prof_ = [(-CREST-37, DAM_Z-37/1.75)] + [(-CREST-v, DAM_Z-v/1.75) for v in np.linspace(34, 0, 14)] + [(v, DAM_Z) for v in np.linspace(-CREST+.8, CREST-.8, 8)] + [(CREST+v, DAM_Z-v/1.75) for v in np.linspace(0, 72, 34)]
    X = A(*[p[0] for p in prof_]); Z = A(*[p[1] for p in prof_]); P = np.zeros((len(y), len(X), 3)); P[..., 0] = X; P[..., 1] = y[:, None]; P[..., 2] = Z
    e = np.abs(X) > CREST - .3; n = fbm(P*.22, 3, 8); P[..., 2] += np.where(e, n*.40, n*.05); b = np.abs(X) > CREST-1; P[..., 2] += np.where(~e & b, .10, 0); return M().grid(P)
def rock(i):
    k = ('rock', i)
    if k not in _lib: r = np.random.default_rng(i); _lib[k] = blob(f'roca{i}', [ell('x', r.normal(0,.3,3), r.uniform(.5,.95,3)) for _ in range(4)], .13, .2, .35, 1.4, False)
    return _lib[k]
def dam_part(y0, y1, z0=-36):
    """tramo de muro que queda en pie: talud rugoso y corte macizo"""
    m = dam_wall_smooth(y0, y1); V = m.v[0]
    if z0 > -36: V[:, 2] = np.where(np.abs(V[:, 0]) < dam_section(0, z0), np.minimum(V[:, 2], z0), V[:, 2])
    e = .5; P = []
    dam_solid(m, y0+.02, y1-.02, -36, (DAM_Z if z0 == -36 else z0) - 1.3, (-.95, .95)); return m
def dam_terrain():
    x, y = np.meshgrid(np.linspace(-560, 520, 330), np.linspace(-420, 420, 270), indexing='ij'); put(M().grid(np.stack([x, y, dam_ground(x, y)], -1)).mesh('cerros', True), 'cerros', GROUND)
    put(andes(3), 'andes', FAR, (-400, 1500, -150), (0,0,0)); put(andes(4), 'andes_o', FAR, (-1500, 0, -150), (0,0,math.pi/2)); put(andes(5), 'andes_s', FAR, (400, -1500, -150), (0,0,math.pi)); put(andes(6), 'andes_e', FAR, (1900, 0, -300), (0,0,-math.pi/2))
    r = np.random.default_rng(3)
    for i in range(150):
        X, Y = r.uniform(-300, 260), r.uniform(-200, 200); Z = float(dam_ground(X, Y))
        if Z > 4: put(rock(i % 6), 'roca', GROUND-.05, (X, Y, Z), (0,0,r.uniform(0,6)), r.uniform(.6, 2.6))
def dam_pond():
    x, y = np.meshgrid(np.linspace(-560, -4, 300), np.linspace(-190, 190, 200), indexing='ij'); p = np.stack([x/5, y/5], -1); put(M().grid(np.stack([x, y, fbm(p, 3, 4)*.10], -1)).mesh('laguna', True), 'laguna', WATER)
def dam_intact():
    put(dam_wall_smooth().mesh('muro', True), 'muro', GROUND+.08); r = np.random.default_rng(5)
    for i in range(170): s = r.choice([-1, 1]); y = r.uniform(-80, 80); v = r.uniform(.2, 12); put(rock(i % 6), 'piedra', GROUND, (s*(CREST+v), y, DAM_Z - v/1.75), (r.uniform(0,6),0,r.uniform(0,6)), r.uniform(.12, .5))

# ---------- quebrada ----------
def rav_c(s): return 16*np.sin(s/38) + 7*np.sin(s/17+1)
def rav_ground(x, y):
    """la quebrada baja hacia +y"""
    x, y = np.asarray(x, float), np.asarray(y, float); a = np.abs(x - rav_c(y)); p = np.stack([x/60, y/60], -1); u = np.maximum(a - 9, 0); r = 1 - np.abs(vnoise(p, 5)); r2 = 1 - np.abs(vnoise(p*2.7, 6))
    return -.16*y + .62*u*(1+.3*vnoise(p*.7, 2)) + ss(0, 40, u)*(30*r*r + 16*r2*r2) + fbm(p*7, 3, 1)*1.6*ss(0, 6, u) + .25*fbm(p*14, 2, 1)
def ravine():
    x, y = np.meshgrid(np.linspace(-190, 190, 300), np.linspace(-320, 150, 340), indexing='ij'); put(M().grid(np.stack([x, y, rav_ground(x, y)], -1)).mesh('quebrada', True), 'quebrada', GROUND); put(andes(8), 'andes', FAR, (0, -700, 10), (0,0,math.pi)); r = np.random.default_rng(4)
    for i in range(130):
        Y = r.uniform(-160, 60); X = float(rav_c(Y)) + r.choice([-1,1])*r.uniform(8, 45); put(rock(i%6), 'roca', GROUND-.05, (X, Y, float(rav_ground(X, Y))), (0,0,r.uniform(0,6)), r.uniform(.5, 2.4))

# ---------- ladera (huida de los animales) ----------
def slope_ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); p = np.stack([x/22, y/22], -1); return .10*y + .02*x + ss(5, 60, np.abs(x))*18*(1 + .5*fbm(p*.6, 3, 3)) + fbm(p*1.5, 3, 7)*.35
def slope_set():
    x, y = np.meshgrid(np.linspace(-150, 150, 320), np.linspace(-30, 260, 320), indexing='ij'); put(M().grid(np.stack([x, y, slope_ground(x, y)], -1)).mesh('ladera', True), 'ladera', GROUND); put(andes(9), 'andes', FAR, (0, 700, -20)); r = np.random.default_rng(6)
    for i in range(170):
        X, Y = r.uniform(-28, 28), r.uniform(1, 110)
        if abs(X) > 3.4: put(rock(i%6), 'roca', GROUND-.05, (X, Y, float(slope_ground(X, Y))), (0,0,r.uniform(0,6)), r.uniform(.15, 1.0))
    tuft = M()
    for k in range(26): a = r.uniform(0, 6.28); d = A(math.cos(a), math.sin(a), 0); q = r.uniform(.1,.35); tuft.tube([d*.04, d*q*.4+A(0,0,.28), d*q+A(0,0,r.uniform(.35,.55))], [.012,.009,.002], 4)
    t = tuft.mesh('coiron')
    for i in range(150):
        X, Y = r.uniform(-22, 22), r.uniform(1, 70)
        if abs(X) > 2: put(t, 'coiron', GROUND+.1, (X, Y, float(slope_ground(X, Y))), (0,0,r.uniform(0,6)), r.uniform(.6, 1.4))

# ---------- Santiago ----------
TREES = 5
def skyline(tower, titan, ovals, andes_y=2300):
    put(costanera(), 'COSTANERA', BUILD+.04, (*tower, 0), (0,0,math.radians(12))); put(titanium(), 'TITANIUM', BUILD, (*titan, 0), (0,0,.2))
    for i, o in enumerate(ovals): put(oval(), f'oval{i}', BUILD, (*o, 0), (0,0,.4))
    put(andes(1), 'andes', FAR+.02, (0, andes_y, 0), sc=(1, 1, .62)); put(hill('cerro', 1100, 420, 3), 'cerro', FAR-.04, (-1500, andes_y-500, 0))
def scatter(n, box, avoid, seed, hr=(18, 70)):
    r = np.random.default_rng(seed); done = []
    while len(done) < n:
        x, y = r.uniform(box[0], box[1]), r.uniform(box[2], box[3]); w, d = r.choice([18, 24, 30]), r.choice([18, 26])
        if avoid(x, y) or any(abs(x-a) < 32 and abs(y-b) < 30 for a, b in done): continue
        done.append((x, y)); h = float(r.choice(np.linspace(*hr, 5))); i = int(r.integers(4)); put(building(w, d, h, i), 'edificio', BUILD - .03*(i % 3), (x, y, 0), (0,0,r.choice([0, .06, -.05])))
AV = 12.                                  # semiancho de la calzada
AV_TOWER = (-52, 560)
def avenue():
    """avenida ancha hacia +y; el agua viene desde el fondo"""
    m = M(); m.box((0, 300, -.25), (24, 900, .5)); put(m, 'calzada', GROUND)
    m = M()
    for s in (-1, 1): m.box((s*(AV+5), 300, -.18), (10, 900, .66)); m.box((s*(AV+.12), 300, .02), (.24, 900, .32))
    put(m, 'veredas', GROUND+.12); m = M(); m.box((0,300,-.6), (3000,3200,.6)); put(m, 'suelo', GROUND+.05); m = M()
    for y in np.arange(-60, 560, 9.):
        for x in (-6, -0., 6):
            if not (-6 < y < 5): m.box((x, y, .012), (.16, 4.2, .02))
    for i in range(-11, 12): m.box((i*1.02, 0, .013), (.52, 4., .024))       # paso de cebra
    for s in (-1, 1): m.box((0, s*4.4, .012), (23, .35, .02))
    put(m, 'marcas', MARK); r = np.random.default_rng(2)
    for y in np.arange(-48, 300, 12.):
        for s in (-1, 1):
            if abs(y) < 7 or (s < 0 and (y > 210 or 34 < y < 60)): continue
            i = int(r.integers(TREES)); put(tree(i), 'platano', GROUND+.03, (s*(AV+3.2)+r.normal(0,.3), y+r.normal(0,1), .1), (0,0,r.uniform(0,6)), r.uniform(.8, 1.08))
    for y in np.arange(-42, 400, 36.):
        for s in (-1, 1): put(lamp(), 'farol', BUILD-.1, (s*(AV+.8), y+4, .1), (0,0,math.pi if s > 0 else 0))
    hs = [(26,34,2),(24,26,0),(30,62,1),(24,44,3),(28,30,2),(24,54,1)]; k = 0
    for s in (-1, 1):
        y = -70
        while y < 520:
            d, h, i = hs[k % 6]; k += 1; far = s < 0 and y > 170; x = s*(AV+12+13) if not far else -112
            put(building(26, d, float(h), i), 'edificio', BUILD-.03*(k % 3), (x, y + d/2, 0)); y += d + (5 if k % 3 else 14)
    skyline(AV_TOWER, (70, 760), ((-190, 700), (-240, 740), (-285, 790))); scatter(26, (-500, 500, 420, 1100), lambda x, y: abs(x) < 95 or (abs(x-70) < 60 and abs(y-760) < 60), 3, (25, 90))
# río a lo largo de y; corre hacia -y
RW, RD = 17., 6.5
PX0, PX1 = -29.5, -21.5                   # paseo y ciclovía
BR = (62., 190., 330.)                    # puentes
def rail(m, x, y0, y1, h=1.12):
    for y in np.arange(y0, y1, 2.): m.box((x, y, h/2), (.09,.05,h)); m.box((x-.03, y, h*.98), (.16,.07,.1))
    for z in (.3, .5, .7, .9): m.tube([(x,y0,z),(x,y1,z)], .016, 5)
    m.tube([(x,y0,h),(x,y1,h)], .045, 8)
@shared
def bridge_mesh():
    m = M(); m.box((0,0,.15), (62,11,.9)); m.box((0,0,-.55), (52,8,.9))
    for s in (-1, 1):
        m.box((0,s*5.3,.75), (62,.3,.35))
        for x in np.arange(-30, 31, 2.): m.box((x, s*5.3, 1.1), (.12,.12,.9))
        for z in (1.15, 1.5): m.tube([(-31,s*5.3,z),(31,s*5.3,z)], .05, 6)
    for s in (-1, 1): m.box((s*7, 0, -3.8), (1.3, 7, 6))
    return m.mesh('puente')
def mapocho():
    ys = (-140, 1100); m = M()
    X = A(-RW-4, -RW+3, RW-3, RW+4); Z = A(0, -RD, -RD, 0); Y = np.linspace(*ys, 200); P = np.zeros((200, 4, 3)); P[..., 0] = X; P[..., 1] = Y[:, None]; P[..., 2] = Z; m.grid(P); put(m, 'cauce', GROUND+.1)
    m = M(); m.box((-RW-4-1500, 1400, -.3), (3000, 3100, .6)); m.box((RW+4+1500, 1400, -.3), (3000, 3100, .6)); m.box((0, 2020, -.3), (60, 1860, .6)); put(m, 'riberas', GROUND+.03)
    m = M(); m.box(((PX0+PX1)/2, 480, .03), (PX1-PX0, 1240, .1)); put(m, 'paseo', GROUND+.16); m = M(); m.box((PX0+2.2, 480, .06), (4.2, 1240, .08)); put(m, 'ciclovia', GROUND-.04); m = M()
    for y in np.arange(-130, 400, 6.): m.box((PX0+2.2, y, .105), (.1, 2.4, .012))
    put(m, 'marcas', MARK); m = M(); rail(m, PX1+.1, -60, 57); rail(m, PX1+.1, 67, 260); rail(m, PX0-.1, -60, 57); rail(m, PX0-.1, 67, 260); put(m, 'barandas', BUILD+.06)
    for y in BR: put(bridge_mesh(), 'puente', BUILD-.02, (0, y, .3))
    m = M(); m.box((-46, 480, .05), (16, 1240, .12)); m.box((44, 480, .05), (16, 1240, .12)); put(m, 'calles', GROUND-.05)
    for y in np.arange(-60, 300, 30.): put(lamp(), 'farol', BUILD-.1, (PX0-1.2, y, 0), (0,0,0))
    r = np.random.default_rng(8)
    for y in np.arange(-60, 520, 9.):
        for x0, sd in ((-34.5, 1.2), (-57, 2), (29, 2.), (56, 2)):
            if r.random() < .72 and min(abs(y-b) for b in BR) > 9: i = int(r.integers(TREES)); put(tree(i), 'arbol', GROUND+.03, (x0+r.normal(0,sd*.5), y+r.normal(0,1.5), 0), (0,0,r.uniform(0,6)), r.uniform(.6, 1.0))
    tw = (125, 720); skyline(tw, (20, 1010), ((-90, 900), (-135, 950), (-180, 1010)), 2400); m = M(); m.box((110, 640, 13), (80, 70, 26)); m.box((100, 560, 10), (64, 80, 20)); put(m, 'mall', BUILD)
    big = lambda x, y: abs(x) < 90 or (abs(x-115) < 85 and 480 < y < 830) or (abs(x-20) < 70 and y > 850) or (-240 < x < -30 and y > 830)
    scatter(80, (-560, 620, 330, 1500), big, 15, (30, 95))
    scatter(70, (-420, 420, -40, 700), lambda x, y: abs(x) < 76 or (abs(x-115) < 80 and 500 < y < 790) or (abs(x-20) < 60 and y > 900) or (-220 < x < -30 and y > 850), 5, (9, 48))
