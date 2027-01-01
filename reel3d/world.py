"""Ready-made 3D places, people and props for The Lantern Files. director.py puts them on screen.
Every place is a function that fills a Place: ground height, named marks to stand on, and what moves by itself.
x = right, y = away from the camera, z = up, metres. The default camera stands at negative y."""
from base_sets import *

class Place:
    def __init__(s, o, mood):
        s.o, s.mood = o, mood; s.root = empty('place'); s.z = lambda x, y: 0.; s.marks = {'centre': (0, 0)}; s.ticks = []
        s.now = []                 # things that only exist today: they fade away on a trip back in time
        s.bounds = None            # (x0, x1, y0, y1, z1): the camera stays inside
        s.indoor = False; s.moon = (-15, 60, 36); s.lens = 28; s.sky = None
        s.today = o.get('era') == 'now'
    def modern(s, *objs): s.now += objs

def merge(parts):
    V, F, k = [], [], 0
    for v, f in parts: V.append(np.asarray(v, float).reshape(-1, 3)); F += [tuple(i+k for i in q) for q in f]; k += len(V[-1])
    return np.vstack(V), F
def tubep(pts, rad, seg=6): n = len(pts); return tubev(pts, rad, seg), gridf(n, seg, True)+[tuple(range(seg))[::-1], tuple(range((n-1)*seg, n*seg))]
def boxp(x, y, z, sx, sy, sz):
    a, b = sx/2, sy/2; return [(x+i, y+j, z+k) for k in (0, sz) for i, j in ((-a, -b), (a, -b), (a, b), (-a, b))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
def clone(o, loc, rot=0, scale=1, parent=None):
    c = link(o.copy()); c.location = loc; c.rotation_euler = (0, 0, rot); c.scale = (scale,)*3 if not hasattr(scale, '__len__') else scale
    if parent: c.parent = parent
    return c
def wood(name='wood', a=(.115, .062, .030), b=(.19, .108, .054)): return mat(name, a, .6, col2=b, scale=3.2, stretch=(1, 9, 9), bump=.35)
def brass(): return mat('brass', (.55, .30, .09), .28, 1)
def iron(): return mat('iron', (.03, .032, .038), .45, .8)
def black(): return mat('black', (.018, .02, .025), .4)

# ---------- light and weather ----------
DUSK = dict(low=(.62, .26, .12), mid=(.17, .13, .20), top=(.035, .055, .12), cloud=(.42, .18, .13), stars=.5)
SPACE = dict(low=(.002, .003, .008), mid=(.002, .003, .008), top=(.002, .003, .008), cloud=(.002, .003, .008), stars=5)
MOODS = {   # sky, cover, gain, fog colour, fog density, sun (energy, colour, direction), fill (energy, colour, direction), moon
    'night': (NIGHT, .52, 1.15, (.024, .052, .086), .0095, (1.35, (.42, .60, 1), (.55, -.55, -.75)), (.34, (.35, .5, .9), (-.4, .8, -.5)), True),
    'mist': (NIGHT, .40, 1.7, (.052, .088, .120), .024, (1.2, (.45, .62, 1), (.55, -.45, -.75)), (.55, (.4, .55, .9), (-.4, .8, -.5)), False),
    'storm': (STORM, .36, 1.9, (.070, .115, .145), .012, (2.2, (.55, .72, .95), (-.5, -.75, -.6)), (.9, (.4, .5, .7), (.5, .7, -.6)), False),
    'dusk': (DUSK, .45, .9, (.26, .135, .095), .0085, (2.3, (1, .52, .26), (.75, -.62, -.30)), (.55, (.42, .5, .9), (-.4, .8, -.5)), False),
    'day': (DAY, .47, .75, (.33, .30, .28), .0065, (3.1, (1, .80, .58), (.55, .45, -.72)), (.5, (.5, .65, 1), (-.6, .3, -.5)), False),
    'space': (SPACE, .99, 1, (.002, .003, .008), 0, (4.2, (1, .95, .88), (.80, .55, -.25)), (.05, (.4, .5, .9), (-.5, .8, -.3)), False)}
def outdoors(P, moods=None):
    m = MOODS[P.mood]; n = P.sky = sky(); setsky(n, m[0], cover=m[1], gain=m[2]); fog(m[3], m[4]*P.o.get('fog', 1))
    P.key = light('SUN', m[5][0], m[5][1], size=.06, look=m[5][2]); P.fill = light('SUN', m[6][0], m[6][1], size=1.2, look=m[6][2])
    P.moonball = moon(P.moon, 2.2) if m[7] and P.o.get('moon', True) else None
def indoors(P, spots):
    """spots: (energy, warm?, position, size, look-at). Moods: lamp (warm), cold (moonlight), dark."""
    setsky(sky(), NIGHT); fog((.02, .03, .04), .004); P.indoor = True; k = {'lamp': (1.25, .7), 'cold': (.30, 1.35), 'dark': (.10, .75)}.get(P.mood, (.8, 1.))
    for e, warm, loc, size, look in spots: light('AREA', e*(k[0] if warm else k[1]), (1, .62, .35) if warm else (.40, .57, 1), loc, size, look=look)

# ---------- ground, trees, buildings ----------
GROUND = {  # colours, roughness, bump, height of the bumps
    'grass': ((.030, .050, .018), (.060, .082, .030), .95, .6, .30), 'snow': ((.42, .48, .58), (.55, .60, .68), .8, .25, .22), 'sand': ((.34, .215, .11), (.42, .28, .15), .9, .35, .8),
    'salt': ((.30, .275, .235), (.42, .39, .34), .85, .8, .02), 'dirt': ((.055, .040, .028), (.095, .070, .048), .95, .7, .25), 'moon': ((.13, .13, .135), (.22, .22, .22), .95, .6, .45), 'leaves': ((.045, .028, .014), (.11, .055, .020), .95, .8, .30)}
def ground(P, kind, size=70, flat=5., amp=None, shape=None, path=False, n=190):
    a, b, ro, bu, am = GROUND[kind]; am = am if amp is None else amp; q = np.linspace(-1, 1, n); ax = np.sign(q)*np.abs(q)**1.7*size
    def h(x, y):
        r = np.hypot(np.asarray(x, float), np.asarray(y, float)); far = np.clip((r-flat)/14, 0, 1)
        z = am*(.25+2.2*far)*noise2(np.asarray(x)*.13, np.asarray(y)*.13, 4)+am*.16*noise2(np.asarray(x)*.9, np.asarray(y)*.9, 1)
        if path: z = z-.07*np.exp(-(np.abs(x-path_x(y))/.8)**4)
        return z+(shape(np.asarray(x, float), np.asarray(y, float)) if shape else 0)
    X, Y = np.meshgrid(ax, ax); m = mat('ground_'+kind, a, ro, col2=b, scale=1.1, bump=bu)
    obj('land', np.stack([X, Y, h(X, Y)], -1).reshape(-1, 3), gridf(n, n), m)
    if path:
        ys = np.linspace(-9, 34, 90); w = np.linspace(-.72, .72, 9); xx, yy = np.meshgrid(w, ys); xx = xx*(1+.18*np.sin(yy*2.3))+path_x(yy)
        obj('path', np.stack([xx, yy, h(xx, yy)+.035-.05*np.abs(np.meshgrid(w, ys)[0]/.72)**3], -1).reshape(-1, 3), gridf(90, 9), mat('track', (.085, .062, .042), .95, col2=(.14, .105, .072), scale=2.5, bump=.6))
    P.z = lambda x, y: float(h(x, y)); return h
def path_x(y): return .8*np.sin(np.asarray(y)*.22)
def blades(h, kind='grass', n=7000, r=11, keep=.75, seed=4):
    rng = np.random.default_rng(seed); V, F = [], []; c = {'grass': ((.055, .085, .028), (.12, .125, .05)), 'dry': ((.20, .14, .06), (.30, .21, .10))}[kind]
    for _ in range(n):
        y = rng.uniform(-6, r); x = float(path_x(y))+rng.choice((-1, 1))*(keep+abs(rng.normal(0, r*.35))); z = float(h(x, y)); t = rng.uniform(.08, .27); a = rng.uniform(0, 2*pi); q = rng.uniform(-.05, .13); k = len(V)
        V += [(x-cos(a)*.012, y-sin(a)*.012, z-.03), (x+cos(a)*.012, y+sin(a)*.012, z-.03), (x+q, y, z+t)]; F.append((k, k+1, k+2))
    obj('blades', V, F, mat('blade_'+kind, c[0], .9, col2=c[1], scale=.7), smooth=False)
def bare_tree(seed, H=8.):
    rng = np.random.default_rng(seed); parts = []
    def grow(p, d, L, r, k):
        n = 6; pts = [np.array(p, float)]; d = np.array(d, float)
        for _ in range(n-1): d = d+rng.normal(0, .13+.05*k, 3)+np.array([0, 0, .03]); d /= np.linalg.norm(d); pts.append(pts[-1]+d*L/(n-1))
        parts.append(tubep(np.array(pts), np.linspace(r, r*.55, n), 7 if k < 2 else 5))
        if k < 4:
            for i in range(3 if k < 3 else 2):
                a = rng.uniform(0, 2*pi); s = rng.uniform(.55, 1.0); nd = d*.65+np.array([cos(a)*s, sin(a)*s, rng.uniform(-.05, .45)]); grow(pts[-1] if i < 2 else pts[-3], nd/np.linalg.norm(nd), L*rng.uniform(.55, .78), r*.50, k+1)
    grow((0, 0, -.3), (0, 0, 1), H*.42, H*.030, 0); v, f = merge(parts); return obj('tree', v, f, mat('bark', (.032, .026, .022), .95, col2=(.062, .050, .042), scale=5, bump=.8, stretch=(3, 3, .5)))
def pine(seed, H=9., snow=False):
    rng = np.random.default_rng(seed); V, F = [], []; n = 11
    for i in range(n):
        u = i/n; z = H*(.14+.84*u); R = H*.235*(1-u)**.85+.10; seg = 22; k = len(V); ph = rng.uniform(0, 6)
        V.append((0, 0, z+H*.15))
        for j in range(seg):
            a = 2*pi*j/seg+ph; r = R*(1.0 if j % 2 else .66)*rng.uniform(.85, 1.12); V.append((r*cos(a), r*sin(a), z-(.05*H if j % 2 else .0)*rng.uniform(.7, 1.2)))
        F += [(k, k+1+j, k+1+(j+1) % seg) for j in range(seg)]
    t = tubep([(0, 0, -.3), (0, 0, H*.3)], [H*.022, H*.018], 8); v, f = merge([(V, F), t])
    return obj('pine', v, f, mat('pine_s' if snow else 'pine', (.20, .25, .30) if snow else (.012, .030, .022), .95, col2=(.46, .52, .60) if snow else (.024, .050, .032), scale=2.2, bump=.5), smooth=False)
def trees(P, kind='bare', n=40, near=3.2, far=34, seed=1, lane=2.6, front=True, snow=False):
    rng = np.random.default_rng(seed); base = [bare_tree(seed*10+i, 8+i) if (kind == 'bare' or (kind == 'mixed' and i % 2)) else pine(seed*10+i, 8+i*1.2, snow) for i in range(4)]
    for b in base: b.location = (0, 0, -99)
    k = 0
    for _ in range(n*20):
        y = rng.uniform(-7 if front else near, far); x = rng.uniform(-22, 22)
        if abs(x-float(path_x(y))) < lane+max(0, -y)*.35 or any(abs(x-m[0]) < 1.6 and abs(y-m[1]) < 1.6 for m in P.marks.values()): continue
        clone(base[k % 4], (x, y, P.z(x, y)-.1), rng.uniform(0, 6), rng.uniform(.75, 1.25)); k += 1
        if k >= n: break
def window(parent, x, y, z, w=.8, h=1.1, lit=False, m=None):
    fr = m or mat('trimw', (.50, .48, .43), .7); box(w+.16, .10, h+.16, fr, parent=parent, loc=(x, y, z-.08)); g = mat('winlit', (1, .58, .22), emit=3.2) if lit else mat('glass', (.012, .018, .028), .08, coat=1)
    box(w, .06, h, g, bevel=0, parent=parent, loc=(x, y-.04, z)); box(.045, .05, h, fr, bevel=0, parent=parent, loc=(x, y-.075, z)); box(w, .05, .045, fr, bevel=0, parent=parent, loc=(x, y-.075, z+h*.52))
def gable(parent, x0, x1, y0, y1, z, rise, m, over=.35, side=None):
    """A pitched roof with its ridge along x, and the triangular walls under it."""
    c = (y0+y1)/2; s = rise/((y1-y0)/2); a, b = x0-over, x1+over; ya, yb, zl = y0-over, y1+over, z-over*s
    obj('roof', [(a, ya, zl), (b, ya, zl), (b, c, z+rise), (a, c, z+rise), (a, yb, zl), (b, yb, zl)], [(0, 1, 2, 3), (3, 2, 5, 4)], m, smooth=False, solid=.14, parent=parent)
    if side:
        for x, f in ((x0+.02, (0, 2, 1)), (x1-.02, (0, 1, 2))): obj('gable', [(x, y0, z), (x, y1, z), (x, c, z+rise)], [f], side, smooth=False, parent=parent)
def farmhouse(loc, turn=0, lit=(1,), wall=(.30, .30, .28)):
    r = empty('house', None, loc); r.rotation_euler = (0, 0, turn); w = mat('siding', wall, .85, col2=tuple(c*.72 for c in wall), scale=1.6, bump=.4, stretch=(1, 1, 7)); sl = mat('shingle', (.040, .042, .050), .8, col2=(.075, .075, .085), scale=6, bump=.6); tr = mat('trimw', (.50, .48, .43), .7); wd = wood('porch', (.10, .085, .07), (.17, .145, .12))
    for i in range(24): box(7.0+(.05 if i % 2 else 0), 5.6+(.05 if i % 2 else 0), .23, w, bevel=.006, parent=r, loc=(0, 2.8, .4+i*.22))
    box(7.2, 5.8, .45, mat('stone', (.13, .125, .12), .9, col2=(.20, .19, .175), scale=5, bump=.7), parent=r, loc=(0, 2.8, -.1)); gable(r, -3.5, 3.5, 0, 5.6, 5.68, 2.5, sl, side=w)
    box(.8, .8, 2.4, mat('brick', (.16, .06, .04), .9, col2=(.23, .10, .07), scale=9, bump=.6), parent=r, loc=(2.1, 2.8, 7.1))
    box(6.6, 1.9, .16, wd, parent=r, loc=(0, -.95, .25)); box(6.9, 2.2, .12, sl, parent=r, loc=(0, -.95, 2.95))
    for x in (-3.1, -1.1, 1.1, 3.1): box(.14, .14, 2.6, tr, parent=r, loc=(x, -1.75, .4))
    for i in range(2): box(1.5, .35, .14, wd, parent=r, loc=(0, -2.1-.33*i, .12-.12*i))
    box(1.12, .1, 2.2, tr, parent=r, loc=(0, -.02, .41)); dr = empty('hdoor', r, (-.46, -.09, .42)); box(.92, .06, 2.05, mat('fdoor', (.14, .030, .022), .5, bump=.3, scale=20, col2=(.10, .022, .018)), parent=dr, loc=(.46, 0, 0)); ball(.04, brass(), 10, parent=dr, loc=(.82, -.06, 1.0))
    box(.90, .05, 2.03, mat('doorvoid', (.004, .004, .006), 1), bevel=0, parent=r, loc=(0, -.055, .42))
    for i, (x, z) in enumerate(((-2.2, 1.15), (2.2, 1.15), (-2.2, 3.75), (0, 3.75), (2.2, 3.75))): window(r, x, -.03, z, .9, 1.25, i in lit)
    for i in lit:
        x, z = ((-2.2, 1.8), (2.2, 1.8), (-2.2, 4.4), (0, 4.4), (2.2, 4.4))[i]; light('AREA', 28, (1, .58, .25), (x, -.35, z), .8, look=(x, -4, z-2), parent=r)
    r['door'] = dr.name; return r
def cottage(loc, turn=0, lit=False, seed=0, m=None):
    r = empty('cottage', None, loc); r.rotation_euler = (0, 0, turn); w = mat('daub', (.26, .22, .165), .95, col2=(.35, .30, .23), scale=2, bump=.6); bm = wood('beam_', (.05, .032, .02), (.09, .058, .036)); th = mat('thatch', (.13, .095, .048), 1, col2=(.21, .155, .08), scale=4, bump=1, stretch=(9, 1, 1))
    box(4.6, 3.8, 2.5, w, bevel=.04, parent=r, loc=(0, 1.9, -.2)); gable(r, -2.3, 2.3, 0, 3.8, 2.3, 2.0, th, .5, w)
    for x in (-2.25, -.75, .75, 2.25): box(.15, .12, 2.5, bm, parent=r, loc=(x, -.02, -.2))
    for z in (.95, 2.2): box(4.6, .12, .14, bm, parent=r, loc=(0, -.03, z))
    box(.95, .10, 1.85, bm, parent=r, loc=(0, -.05, -.1)); window(r, -1.5, -.05, 1.15, .62, .62, lit, bm); window(r, 1.5, -.05, 1.15, .62, .62, lit, bm); box(.6, .6, 1.6, mat('stone', (.13, .125, .12), .9, col2=(.20, .19, .175), scale=5, bump=.7), parent=r, loc=(1.5, 2.2, 3.4))
    if lit: light('AREA', 16, (1, .55, .22), (0, -.4, 1.4), 1.2, look=(0, -4, 0), parent=r)
    return r
def car(loc, turn=0, col=(.12, .025, .02), lights=False, parent=None):
    r = empty('car', parent, loc); r.rotation_euler = (0, 0, turn); p = mat('paint%.2f' % col[0], col, .25, .3, coat=1); g = mat('glass', (.012, .018, .028), .08, coat=1); k = black()
    n = 26; Y = np.linspace(-2.15, 2.15, n); V = []
    for y in Y:
        u = abs(y)/2.15; w = .88*(1-.16*u**5); hood = .86-.16*max(0, (-y-.7)/1.45)**1.6-.05*max(0, (y-1.2)/.95)**2; c = clamp(1-((y-.25)/1.35)**4); top = hood+.52*c**.55 if c > 0 else hood
        for a in np.linspace(0, 1, 13): 
            q = pi*a; x = w*cos(q); z = lerp(hood, top, sin(q)**.45) if sin(q) > .02 else hood*.92; x *= 1-.20*clamp((z-hood)/.5) ; V.append((x, y, z))
        V += [(-w, y, .30), (w, y, .30)]
    obj('body', V, gridf(n, 15, True)+[tuple(range(15))[::-1], tuple(range((n-1)*15, n*15))], p, parent=r, sub=1)
    for sx in (-1, 1): box(.02, 1.75, .30, g, bevel=0, parent=r, loc=(sx*.80, .25, .95), rot=(0, sx*-.32, 0))
    for y in (-1.35, 1.35):
        for sx in (-1, 1): cyl(.33, .22, k, 24, parent=r, loc=(sx*.80-.11, y, .33), rot=(0, pi/2, 0)); cyl(.18, .24, mat('alu', (.45, .47, .5), .3, .9), 16, parent=r, loc=(sx*.80-.12, y, .33), rot=(0, pi/2, 0))
    for sx in (-1, 1): ball(.10, mat('headl', (1, .92, .72), emit=22) if lights else mat('lampoff', (.5, .5, .5), .1, coat=1), 14, sq=(1.3, .5, .8), parent=r, loc=(sx*.60, -2.10, .62)); ball(.08, mat('taill', (1, .04, .02), emit=5 if lights else .3), 12, sq=(1.6, .5, .7), parent=r, loc=(sx*.60, 2.12, .68))
    return r
def lamppost(loc, parent=None, on=True, e=130):
    r = empty('post', parent, loc); m = iron(); tube([(0, 0, 0), (0, 0, 4.6), (.15, 0, 5.0), (.75, 0, 5.1)], [.07, .05, .045, .04], m, 10, parent=r); box(.55, .22, .10, m, parent=r, loc=(.95, 0, 5.03)); box(.42, .16, .03, mat('led', (1, .82, .55), emit=14 if on else .02), bevel=0, parent=r, loc=(.95, 0, 5.0))
    if on: q = light('SPOT', e*4, (1, .76, .46), (.95, 0, 4.95), .15, look=(.8, 0, 0), parent=r); q.data.spot_size = 1.9; q.data.spot_blend = .8
    return r
def hull(L, B, D, m, sheer=.25, parent=None, n=32, inner=None, open_=True):
    """A boat hull with its bow at +y. Open hulls show the inside."""
    V = []; ys = np.linspace(-L/2, L/2, n); prof = np.linspace(0, 1, 9)
    for y in ys:
        u = y/(L/2); b = B/2*max(1-max(u, 0)**2.4, .012)*(1-.22*max(-u, 0)**3); top = D+sheer*(abs(u)**2.2)*(1.35 if u > 0 else .8)
        row = [(b*sin(p*pi/2)**.5, y+.12*L*0, D*.98-(D)*cos(p*pi/2)*1.0+(top-D)*p**2) for p in prof]; V += [(-x, yy, z) for x, yy, z in row[::-1]]+row[1:]
    k = 17; o = obj('hull', V, gridf(n, k)+[tuple(range(k))], m, parent=parent, solid=.05 if open_ else 0)
    if inner: o.data.materials.append(inner); o.modifiers['s'].material_offset = 1; o.modifiers['s'].offset = 1
    return o, lambda u: (B/2*max(1-max(u, 0)**2.4, .012)*(1-.22*max(-u, 0)**3), D+sheer*(abs(u)**2.2)*(1.35 if u > 0 else .8))

# ---------- places ----------
def place_lighthouse(P):
    P.moon = (-13, 60, 34); island(); P.z = lambda x, y: float(hgt(x, y))+.06; P.lh = lighthouse((0, 15.6, 1.75)); S = sea(70, 5, 7, 1.1, 8, loc=(-140, -120, -5.6)); outdoors(P); B = beam((0, 15.6, 12.1)); lit = P.o.get('lamp', True)
    if P.today: P.modern(modern())
    if lit: light('POINT', 60, (1, .8, .5), (0, 15.6, 12.1), .3)
    def tick(t): seatime(S, t*1.2+4); B.rotation_euler = (0, .03, 1.9+t*.62); setbeam(.40 if lit and P.mood != 'day' else 0); setmat('lamp', emit=26 if lit else .02)
    P.ticks.append(tick); P.marks.update(path=(float(px(2.6)), 2.6), near=(float(px(-.5)), -.5), far=(float(px(8)), 8.), door=(0, 13.2)); P.marks['centre'] = P.marks['path']
def rocking(P, S, amp=1., t0=9):
    def tick(t): seatime(S, t*1.25+t0); P.root.rotation_euler = (.022*sin(t*1.1)*amp, .040*sin(t*1.45)*amp, 0); P.root.location = (0, 0, .13*sin(t*1.45+.6)*amp)
    P.ticks.append(tick)
def rough(P): return {'storm': (2.0, 13, 1.3), 'mist': (.7, 6, .8)}.get(P.mood, (1.2, 9, 1.1))
def place_deck(P):
    r = ship(); r.parent = P.root; a = rough(P); S = sea(60, 5, 8, a[0]*1.3, a[1], a[2], loc=(-60, -150, -3.0)); outdoors(P); rocking(P, S, 1); P.z = lambda x, y: .06
    wt = MATS['paint']; wd = MATS['deckwood']; box(2.0, 2.4, 2.3, wt, parent=r, loc=(-2.0, 6.0, 0)); box(2.3, 2.7, .12, wd, parent=r, loc=(-2.0, 6.0, 2.3)); box(.8, .06, 1.8, wd, parent=r, loc=(-1.6, 4.78, .05)); window(r, -2.6, 4.78, 1.15, .4, .4, True, wd)
    for i in range(16): box(.27, 5, .06, wd, bevel=.006, parent=r, loc=(-2.1+i*.28, 6.02, 0))
    tube([(0, 7.5, 0), (0, 7.5, 11)], [.17, .11], wd, 14, parent=r); P.marks.update(rail=(1.7, .8), centre=(.3, .6), door=(-1.4, 4.0), mast=(0.2, 6.4)); P.bounds = (-9, 30, -14, 30, 20)
def boat(P, L=6.4):
    w1 = wood('hullw', (.20, .165, .13), (.30, .26, .21)); w2 = wood(); o, edge = hull(L, 2.05, .72, w1, .26, P.root, inner=w2); f = lambda u: edge(u)
    for s in (-1, 1): tube([(s*(f(u)[0]+.015), u*L/2, f(u)[1]) for u in np.linspace(-1, .995, 40)], .035, w2, 8, parent=P.root); tube([(s*(f(u)[0]*.93+.02), u*L/2, f(u)[1]-.22) for u in np.linspace(-1, .99, 40)], .018, w2, 6, parent=P.root)
    k = L/6.4
    for y in (-2.1*k, -.9*k, .3*k, 1.35*k): box(f(y/(L/2))[0]*2*.95, .30, .05, w2, parent=P.root, loc=(0, y, .43))
    for i in range(9): u = -.85+i*.2; b, _ = f(u); tube([(b*.97*sin(a), u*L/2, .72*(1-cos(a))+.02) for a in np.linspace(-1.45, 1.45, 15)], .022, w2, 6, parent=P.root)
    box(.9, L*.78, .03, w2, parent=P.root, loc=(0, -.2, .10)); P.z = lambda x, y: .13
    for s in (-1, 1): tube([(s*.2, .9, .62), (s*1.05, 1.0, .80), (s*2.6, 1.3, -.05)], .026, w1, 8, parent=P.root); box(.16, .60, .025, w1, parent=P.root, loc=(s*2.75, 1.33, -.14), rot=(0, s*.35, s*-1.4))
    P.marks.update(centre=(0, -.3*k), bow=(0, 2.1*k if L > 6 else 1.05), stern=(0, -2.6*k), seat1=(-.38, -2.1*k), seat2=(.38, -2.1*k), seat3=(-.42, -.9*k), seat4=(.42, -.9*k), seat5=(-.42, .3*k), seat6=(.42, .3*k), seat7=(0, 1.35*k))
def dry_boat(P, L=6.4, B=2.05, D=.72):         # no sea inside the boat: the water is see-through wherever it is inside the hull
    m = MATS['water']; n, l = m.node_tree.nodes, m.node_tree.links; out = next(x for x in n if x.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket
    def op(k, a, b=0.):
        q = n.new('ShaderNodeMath'); q.operation = k
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: l.new(v, q.inputs[i])
        return q.outputs[0]
    g = n.new('ShaderNodeTexCoord'); g.object = P.root; sp = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Object'], sp.inputs[0]); x, y, z = sp.outputs; u = op('DIVIDE', y, L/2)
    bow = op('SUBTRACT', 1., op('POWER', op('MAXIMUM', u, 0.), 2.4)); aft = op('SUBTRACT', 1., op('MULTIPLY', op('POWER', op('MAXIMUM', op('MULTIPLY', u, -1.), 0.), 3.), .22))
    c = op('MAXIMUM', op('DIVIDE', op('SUBTRACT', D*.98, z), D), 0.); rnd = op('POWER', op('MAXIMUM', op('SUBTRACT', 1., op('MULTIPLY', c, c)), 0.), .25)
    half = op('MULTIPLY', op('MULTIPLY', op('MULTIPLY', bow, aft), rnd), B/2*.985); inside = op('MULTIPLY', op('LESS_THAN', op('ABSOLUTE', x), half), op('LESS_THAN', op('ABSOLUTE', u), .985))
    t = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); l.new(inside, mx.inputs[0]); l.new(src, mx.inputs[1]); l.new(t.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0])
def place_lifeboat(P):
    boat(P); a = rough(P); S = sea(56, 5, 8, a[0]*.7, a[1]*.8, a[2], loc=(-140, -120, .06), foam=(1.1, 1.8, (.50, .62, .68))); dry_boat(P); outdoors(P); rocking(P, S, 1.1)
def place_ghostship(P):
    boat(P, 5.); a = rough(P); S = sea(56, 5, 8, a[0]*.7, a[1]*.8, a[2], loc=(-140, -120, .06), foam=(.75, 1.3, (.50, .62, .68))); dry_boat(P, 5.); P.moon = (12, 70, 33); outdoors(P); rocking(P, S, 1.)
    r = P.ship = empty('ghost', None, (1.5, 34, -1.2)); r['z'] = -1.2; w = wood('shipw', (.030, .024, .022), (.058, .046, .038)); hull(24, 6.4, 3.4, w, 1.3, r, 40, open_=False); wd = wood()
    box(5.6, 20, .1, wd, parent=r, loc=(0, -.8, 3.15)); st = box(5.0, 4.6, 1.7, w, parent=r, loc=(0, -9.4, 3.1)); lit = P.o.get('lamp', True)
    for x in (-1.5, 0, 1.5): box(.8, .1, .8, mat('winlit', (1, .58, .22), emit=3.2) if lit else black(), parent=r, loc=(x, -11.72, 3.5))
    sail = mat('sail', (.27, .26, .235), .95, col2=(.17, .165, .155), scale=1.2, bump=.4); rng = np.random.default_rng(6); torn = P.o.get('torn', P.mood not in ('dusk', 'day'))      # by daylight it is a working ship with whole sails
    for y, H in ((-6, 13), (.8, 15.5), (7, 13)):
        tube([(0, y, 2), (0, y, H+3)], [.24, .10], w, 10, parent=r)
        for z, hw, sh in ((5.2, 3.9, 3.4), (9.0, 3.1, 2.9), (12.2, 2.2, 2.2)):
            if z+sh > H+2.6: continue
            tube([(-hw-.3, y, z+sh), (hw+.3, y, z+sh)], .08, w, 6, parent=r); n = 70; X, Z = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, n)); Yb = -.75*np.sin(Z*pi)**.8*(1-X**4)
            F = [q for q in gridf(n, n) if not torn or noise2(q[0] % n*.17+z*3, q[0]//n*.13+y*2, 3) < .60 and not (q[0]//n < 9*abs(sin(q[0] % n*.55+z)+.4*sin(q[0] % n*1.7)))]; obj('sail', np.stack([X*hw*(1-.05*Z), y+Yb, z+sh*Z+.25*(X**2)*(1-Z)], -1).reshape(-1, 3), F, sail, parent=r, solid=.02)
        for s in (-1, 1): tube([(0, y, H+1.5), (s*3.1, y-.4, 3.4)], .03, w, 4, parent=r)
    tube([(0, 11.2, 4.4), (0, 16.5, 7)], [.16, .07], w, 8, parent=r); light('SUN', .9, (.42, .60, 1), size=.3, look=(-.35, .85, -.3)); P.focus = {'ship': (1.5, 31, 5.0)}; P.marks['ship'] = (1.5, 31)
    if lit: light('POINT', 260, (1, .6, .25), (1.5, 21.2, 3.2), .4).visible_glossy = False      # lights the stern; its mirror image in the water was a stray glare
    def tick(t): r.rotation_euler = (.012*sin(t*.8), .035*sin(t*.7), P.o.get('ship_turn', .38)); r.location = (1.5, 34, r['z']+.25*sin(t*.7+1))
    P.ticks.append(tick)
def place_cabin(P):
    d = P.parts = room(); indoors(P, [(26, True, (-.4, -1.4, 2.5), 1.8, (-1, 1.6, .9)), (30, False, (2.6, -1.5, 2.6), 1.6, (-1, 1.5, .8)), (14, True, (1.6, 1.8, 2.5), 1.0, (1.2, 3, 1))]); P.bounds = (-2.8, 2.8, -3.25, 3.0, 2.6)
    stop = P.o.get('clock_stopped')
    def tick(t): d['pend'].rotation_euler = (0, 0 if stop else .20*sin(t*6), 0); d['m'].rotation_euler = (0, 0, -2.1-t*.02); d['h'].rotation_euler = (0, 0, -4.9); d['door'].rotation_euler = (0, 0, -1.3*P.o.get('door', 0))
    P.ticks.append(tick); P.marks.update(centre=(.35, .2), table=(-.75, .9), door=(1.35, 2.7), bunk=(-1.7, 1.9), clock=(-.75, 2.6)); P.focus = {'clock': (-.75, 3.25, 2.05), 'table': (-.75, .9, .9), 'bunk': (-2.4, 1.9, .8), 'door': (1.35, 3.3, 1.2)}
def place_forest(P):
    k = P.o.get('ground', 'leaves'); P.marks.update(centre=(float(path_x(1)), 1.), near=(float(path_x(-1.5)), -1.5), far=(float(path_x(9)), 9.), edge=(3.4, 5.)); h = ground(P, k, path=k != 'snow'); outdoors(P); trees(P, P.o.get('trees', 'bare'), 95, lane=2.1, far=44, snow=k == 'snow')
    if k in ('grass', 'leaves'): blades(h, 'dry' if k == 'leaves' else 'grass', 3500)
    rng = np.random.default_rng(2); st = mat('slab', (.10, .10, .095), .9, col2=(.16, .16, .145), scale=4, bump=.8)
    for _ in range(22): y = rng.uniform(-3, 14); x = float(path_x(y))+rng.choice((-1, 1))*rng.uniform(1.2, 6); rock((x, y, P.z(x, y)), rng.uniform(.10, .42), st, rng)
def place_house(P):
    k = P.o.get('ground', 'grass'); P.marks.update(centre=(float(path_x(1)), 1.), near=(float(path_x(-2)), -2.), door=(0, 9.2), porch=(.9, 10.3), window=(-2.2, 9.6), side=(4.6, 7)); h = ground(P, k, path=True, flat=17); P.house = farmhouse((0, 12, P.z(0, 12)-.1), 0, tuple(P.o.get('lit', (4,)))); outdoors(P)
    dr = bpy.data.objects[P.house['door']]; P.focus = {'door': (0, 11.9, P.z(0, 12)+1.5), 'window': (2.2, 11.9, P.z(0, 12)+4.3)}
    def tick(t): dr.rotation_euler = (0, 0, 1.35*P.o.get('door', 0))
    P.ticks.append(tick); trees(P, P.o.get('trees', 'bare'), 34, near=20, lane=5.5, far=44, front=False, snow=k == 'snow')
    if k == 'grass': blades(h, 'grass', 7000, 11)
    fw = wood('fence', (.16, .14, .12), (.25, .22, .19))
    for s in (-1, 1):
        for i in range(9): x = s*(1.5+i*.95); box(.10, .10, 1.05, fw, parent=None, loc=(x, 5.2, P.z(x, 5.2)-.1))
        for z in (.45, .82): tube([(s*(1.5+i*.95), 5.2, P.z(s*(1.5+i*.95), 5.2)+z) for i in range(9)], .03, fw, 6)
    if P.today: P.modern(car((-3.6, 7.9, P.z(-3.6, 7.9)), 2.6, (.05, .08, .12)), lamppost((3.0, 3.6, P.z(3, 3.6)), e=90))
def place_street(P):
    rng = np.random.default_rng(P.o.get('seed', 5)); rd = mat('road', (.028, .029, .032), .55, col2=(.045, .046, .05), scale=3, bump=.3); pv = mat('pave', (.12, .12, .118), .85, col2=(.17, .168, .16), scale=5, bump=.4); box(7, 130, .1, rd, loc=(0, 40, -.12))
    for s in (-1, 1): box(3.0, 130, .15, pv, loc=(s*5.0, 40, -.05))
    for i in range(30): box(.14, 1.5, .012, mat('line', (.5, .48, .42), .8), bevel=0, loc=(0, -14+i*4, -.018))
    walls = [mat('w%d' % i, c, .85, col2=tuple(x*.7 for x in c), scale=6, bump=.5) for i, c in enumerate(((.17, .075, .05), (.20, .17, .13), (.10, .11, .125), (.22, .20, .17)))]; ON, OFF, FR = [], [], []; power = P.o.get('lights', True)
    for s in (-1, 1):
        y = -14.
        while y < 90:
            w = rng.uniform(6, 10); H = rng.uniform(5.5, 12) if y < 40 else rng.uniform(9, 24); x = s*(6.6+4); box(8, w-.05, H, walls[rng.integers(4)], bevel=.03, loc=(x, y+w/2, 0)); box(8.3, w+.1, .35, pv, loc=(x, y+w/2, H)); nx = s*6.58; n = int(w//1.9)
            for fl in range(int((H-.8)//2.7)):
                for k in range(n):
                    yy = y+w/2+(k-(n-1)/2)*1.9; z = 1.0+fl*2.7; (ON if power and rng.random() < .34 else OFF).append(boxp(nx, yy, z, .08, .95, 1.4)); FR.append(boxp(nx, yy, z-.10, .16, 1.15, .10))
            y += w
    for L, m in ((ON, mat('winlit', (1, .58, .22), emit=2.4)), (OFF, mat('glass', (.012, .018, .028), .08, coat=1)), (FR, pv)):
        if L: v, f = merge(L); obj('win', v, f, m, smooth=False)
    P.marks.update(centre=(0, 1.), near=(0, -2.), far=(0, 12.), pavement=(-4.6, 2.), corner=(4.6, 7.)); outdoors(P)
    for i, y in enumerate((-3, 9, 21, 33)): a = lamppost((-3.7, y, 0), on=power); b = lamppost((3.7, y+6, 0), on=power); b.rotation_euler = (0, 0, pi)
    for x, y, c in ((-2.7, 6, (.12, .025, .02)), (2.7, 11, (.05, .08, .12)), (-2.7, 17, (.16, .16, .15)), (2.7, 24, (.03, .06, .045))): car((x, y, 0), 0 if x < 0 else pi, c)
def place_plain(P):
    k = P.o.get('ground', 'sand')
    def dune(x, y): r = np.hypot(x, y); return np.clip((r-9)/20, 0, 1)*(3.2*np.abs(np.sin(x*.05+y*.075+.6*np.sin(y*.05)))**1.6-.7)
    h = ground(P, k, 110, shape=dune if k == 'sand' else None, flat=9); outdoors(P); P.marks.update(centre=(0, 1.), near=(0, -2.), far=(1.5, 12.))
    rng = np.random.default_rng(3); st = mat('slab', (.12, .10, .085), .9, col2=(.20, .17, .145), scale=4, bump=.8)
    for _ in range(P.o.get('rocks', 14)): a = rng.uniform(0, 2*pi); r = rng.uniform(5, 26); x, y = r*cos(a), r*sin(a)+6; rock((x, y, P.z(x, y)), rng.uniform(.12, .55), st, rng)
    if k in ('salt', 'dirt'):      # cracked mud: raised plates
        V, F = [], []
        for i in range(-20, 21):
            for j in range(-10, 34):
                cx, cy = i*.62+(j % 2)*.31+rng.uniform(-.07, .07), j*.54+rng.uniform(-.07, .07); q = 7; c = len(V); R = rng.uniform(.27, .325); z = P.z(cx, cy); ph = rng.uniform(0, 6)
                for rr, zz in ((R, -.02), (R*.95, .018), (.01, .012)): V += [(cx+rr*cos(ph+a*2*pi/q), cy+rr*sin(ph+a*2*pi/q), z+zz) for a in range(q)]
                F += [(c+r*q+a, c+r*q+(a+1) % q, c+(r+1)*q+(a+1) % q, c+(r+1)*q+a) for r in (0, 1) for a in range(q)]
        obj('plates', V, F, MATS['ground_'+k], smooth=False)
    for i in range(6):             # far mountains
        x = -90+i*36; X, Y = np.meshgrid(np.linspace(-26, 26, 34), np.linspace(-12, 12, 16)); Z = (9+4*sin(i*2.3))*np.clip(1-(X/26)**2, 0, 1)*np.clip(1-(Y/12)**2, 0, 1)*(1+.35*noise2(X*.22+i*3, Y*.3))-1; obj('hill', np.stack([X, Y, Z], -1).reshape(-1, 3), gridf(16, 34), MATS['ground_'+k], loc=(x, 96, 0))
def place_shore(P):
    k = P.o.get('ground', 'sand'); h = ground(P, k, 80, shape=lambda x, y: -np.clip((y-4.5-.5*np.sin(x*.4))/9, 0, 1)*4.5+np.clip((-y-6)/16, 0, 1)*2.0, amp=.12, flat=30); a = rough(P); S = sea(60, 5, 8, a[0]*.62, a[1], a[2], loc=(-150, 4.5, -.55), foam=(.35, 1.0, (.55, .68, .74))); outdoors(P)
    P.ticks.append(lambda t: seatime(S, t*1.2+6)); P.marks.update(centre=(0, 0.), near=(0, -3.), water=(.6, 4.2), far=(5, 2.)); rng = np.random.default_rng(3); st = mat('slab', (.10, .10, .10), .8, col2=(.16, .16, .155), scale=4, bump=.8)
    for _ in range(16): x = rng.choice((-1, 1))*rng.uniform(2.4, 12); y = rng.uniform(-2, 7); rock((x, y, P.z(x, y)), rng.uniform(.15, .7), st, rng)
def place_cliff(P):
    landing(); a = rough(P); S = sea(46, 4, 8, a[0]*1.1, a[1], a[2], loc=(-90, 2, -6.4), foam=(.3, 1.6, (.50, .60, .64))); outdoors(P); P.ticks.append(lambda t: seatime(S, t*1.6)); P.z = lambda x, y: .02; P.marks.update(centre=(-.4, .1), edge=(.6, .9), steps=(-1.9, -.9))
    if P.o.get('rails', True): rails(P.o.get('bent', False))
def place_village(P):
    h = ground(P, P.o.get('ground', 'grass'), path=True, flat=20); P.marks.update(centre=(float(path_x(1)), 1.), near=(float(path_x(-2)), -2.), far=(float(path_x(10)), 10.), door=(-3.1, 6.2), well=(2.0, 5.2)); outdoors(P); lit = P.o.get('lit', (0, 3))
    for i, (x, y, a) in enumerate(((-5.2, 6.4, .95), (5.6, 8.6, -.95), (-6.2, 14, .8), (4.6, 17, -.6), (-2.6, 22, .15), (11, 15, -1), (-12, 20, .7))): cottage((x, y, P.z(x, y)), a, i in lit, i)
    w = PROPS['well']({}); w.location = (2.9, 5.8, P.z(2.9, 5.8)); trees(P, P.o.get('trees', 'bare'), 26, near=24, lane=4, far=46, front=False)
    if P.o.get('ground', 'grass') == 'grass': blades(h, 'grass', 6000)
def place_bedroom(P):
    wl = mat('wallp', (.085, .115, .135), .9, col2=(.105, .14, .16), scale=2, bump=.2); fl = mat('floor', (.085, .050, .028), .55, col2=(.145, .088, .048), scale=2.6, stretch=(8, .7, 1), bump=.45); wd = wood(); tr = mat('trimw', (.36, .35, .32), .7)
    for i in range(20): box(.268, 6.4, .05, fl, bevel=.006, loc=(-2.6+i*.275, 0, -.05))
    for x, w, z, hh in ((-1.95, 1.5, 0, 2.7), (1.25, 2.9, 0, 2.7), (-.7, 1.0, 0, .9), (-.7, 1.0, 2.15, .55)): box(w, .1, hh, wl, bevel=0, loc=(x, 3.05, z))
    for y, w, z, hh in ((-1.1, 3.9, 0, 2.7), (2.4, 1.2, 0, 2.7), (1.35, .9, 2.05, .65)): box(.1, w, hh, wl, bevel=0, loc=(2.65, y, z))
    box(.1, 6.4, 2.7, wl, loc=(-2.65, 0, 0)); box(5.4, 6.4, .08, tr, loc=(0, 0, 2.7)); box(5.4, .06, .12, tr, loc=(0, 2.98, 0)); box(1.12, .06, 1.36, tr, bevel=0, loc=(-.7, 3.12, .85)); box(1.0, .02, 1.25, mat('nightsky', (.05, .11, .24), emit=1.1), bevel=0, loc=(-.7, 3.08, .9))
    for a in ((.04, 1.25, -.7, .9), (1.0, .04, -.7, 1.52)): box(a[0], .05, a[1], tr, bevel=0, loc=(a[2], 3.03, a[3]))
    cu = mat('curtain', (.16, .055, .05), .95, col2=(.22, .08, .07), scale=8, bump=.3)
    for s in (-1, 1): X = np.linspace(-.22, .22, 30); obj('cur', [(-.7+s*.62+x, 2.93+.035*sin(x*70), z) for z in (.65, 2.35) for x in X], gridf(2, 30), cu, solid=.01)
    tube([(-1.65, 2.93, 2.36), (.25, 2.93, 2.36)], .018, brass(), 8); P.void = [box(*q, mat('hallvoid', (.003, .003, .005), 1), bevel=0, loc=l) for q, l in (((.05, 5, 3.4), (4.6, 1.35, -.3)), ((2, .05, 3.4), (3.65, 3.3, -.3)), ((2, .05, 3.4), (3.65, -.9, -.3)), ((2, 5, .05), (3.7, 1.35, 2.75)))]; box(2, 4.2, .05, fl, bevel=0, loc=(3.68, 1.2, -.05))
    h = empty('bdoor', None, (2.62, 1.79, 0)); box(.05, .86, 2.0, mat('door', (.30, .28, .25), .6, bump=.2, scale=20, col2=(.25, .235, .21)), parent=h, loc=(0, -.43, .01)); ball(.035, brass(), 10, parent=h, loc=(-.06, -.78, 1.0))
    b = P.bed = empty('bed', None, (-1.35, 1.35, 0)); box(1.25, 2.1, .30, wd, parent=b); box(1.18, 2.0, .24, mat('linen', (.50, .47, .40), .95, col2=(.42, .39, .33), scale=8, bump=.3), bevel=.07, parent=b, loc=(0, 0, .30)); box(1.3, .08, 1.15, wd, parent=b, loc=(0, 1.06, 0)); ball(.28, MATS['linen'], 20, sq=(1.5, .75, .42), parent=b, loc=(0, .72, .62))
    X, Y = np.meshgrid(np.linspace(-.66, .66, 40), np.linspace(-1.02, .42, 44)); lump = P.o.get('sleeper', True); Z = .57+.02*np.sin(X*9+Y*13)+.02*np.sin(X*21-Y*8)+(.20*np.exp(-(X/.24)**2)*np.clip((Y+1.1)*3, 0, 1) if lump else 0)-.30*np.clip((np.abs(X)-.56)/.10, 0, 1)**1.3
    obj('blanket', np.stack([X, Y, Z], -1).reshape(-1, 3), gridf(44, 40), mat('blanket', (.05, .085, .16), .95, col2=(.075, .12, .21), scale=20, bump=.5), solid=.015, sub=1, parent=b)
    if lump: ball(.125, mat('skin2', (.52, .29, .19), .55), 20, sq=(.92, 1.1, .95), parent=b, loc=(0, .66, .80)); ball(.135, mat('hairp', (.05, .028, .016), .8), 20, sq=(.98, 1.0, .8), parent=b, loc=(0, .74, .82))
    n = empty('stand', None, (-.35, 2.35, 0)); box(.45, .42, .55, wd, parent=n); q = PROPS['tablelamp']({'on': P.mood == 'lamp'}); q.parent = n; q.location = (0, .05, .55)
    box(1.0, .5, 1.95, wd, loc=(1.35, 2.72, 0)); box(.46, .03, 1.8, wood('wood2', (.15, .085, .045), (.23, .13, .07)), loc=(1.11, 2.46, .08)); box(.46, .03, 1.8, MATS['wood2'], loc=(1.59, 2.46, .08)); ball(.02, brass(), 8, loc=(1.31, 2.43, 1.0)); ball(.02, brass(), 8, loc=(1.39, 2.43, 1.0)); box(2.0, 1.4, .02, mat('rug', (.14, .045, .04), 1, col2=(.20, .075, .06), scale=14, bump=.5), loc=(.7, .6, 0))
    indoors(P, [(26, False, (-.7, 2.7, 1.9), .9, (.5, -.5, .3)), (18, False, (2.0, -2.4, 2.4), 1.6, (-1, 1.5, .7)), (22, True, (-.3, 2.0, 1.5), .5, (-1.3, 1.0, .6))]); P.bounds = (-2.45, 2.45, -3.0, 2.8, 2.5); P.marks.update(centre=(.7, .5), door=(2.1, 1.35), hall=(3.0, 1.35), bed=(-.35, .9), window=(-.7, 2.5), foot=(-1.3, -.35)); P.focus = {'bed': (-1.35, 1.9, .85), 'door': (2.62, 1.35, 1.2), 'window': (-.7, 3.0, 1.5)}
    P.ticks.append(lambda t: setattr(h, 'rotation_euler', (0, 0, -1.4*P.o.get('door', .25))))
def place_hall(P):
    wl = mat('wallp', (.16, .13, .085), .9, col2=(.20, .165, .11), scale=2, bump=.2); dd = mat('dado', (.060, .036, .022), .6, col2=(.085, .052, .032), scale=4, bump=.3); fl = mat('floor', (.085, .050, .028), .55, col2=(.145, .088, .048), scale=2.6, stretch=(8, .7, 1), bump=.45); L = 17
    for i in range(9): box(.268, L, .05, fl, bevel=.006, loc=(-1.1+i*.275, 4.5, -.05))
    for s in (-1, 1): box(.1, L, 2.7, wl, loc=(s*1.25, 4.5, 0)); box(.13, L, 1.0, dd, loc=(s*1.25, 4.5, 0)); box(.17, L, .06, wood(), loc=(s*1.24, 4.5, 1.0))
    box(2.6, .1, 2.7, wl, loc=(0, 13, 0)); box(2.6, L, .08, wl, loc=(0, 4.5, 2.7)); box(1.1, L-.6, .015, mat('rug', (.14, .030, .028), 1, col2=(.19, .050, .042), scale=14, bump=.5), loc=(0, 4.5, 0)); dm = mat('door', (.11, .060, .032), .5, bump=.3, scale=8, col2=(.16, .09, .05), stretch=(9, 9, 1)); tr = wood(); P.doors = []
    def dr(x, y, a):
        r = empty('d', None, (x, y, 0)); r.rotation_euler = (0, 0, a); box(1.04, .10, 2.12, tr, parent=r); box(.86, .12, 2.02, mat('hallvoid', (.003, .003, .005), 1), bevel=0, parent=r); h = empty('dh', r, (-.43, -.07, 0)); box(.86, .05, 2.0, dm, parent=h, loc=(.43, 0, .01))
        for z in (.2, 1.1): box(.56, .02, .74, tr, parent=h, loc=(.43, -.03, z))
        ball(.034, brass(), 10, parent=h, loc=(.78, -.07, 1.0)); P.doors.append(h)
    dr(0, 12.95, 0)
    for y in (1.6, 5.2, 8.8): dr(-1.21, y, -pi/2+pi); dr(1.21, y+1.6, -pi/2)
    for y in (3.4, 7.0, 10.6): box(.03, .50, .66, brass(), loc=(-1.19, y, 1.42)); box(.035, .42, .58, mat('pic', (.02, .025, .03), .3, col2=(.07, .055, .04), scale=4), bevel=0, loc=(-1.185, y, 1.46))
    P.lampsL = []; indoors(P, [(10, False, (0, -2.6, 2.5), 1.4, (0, 2, 1))])
    for i, y in enumerate((1.0, 6.0, 11.0)): b = ball(.09, mat('bulb%d' % i, (1, .70, .36), emit=9), 14, loc=(0, y, 2.42)); tube([(0, y, 2.7), (0, y, 2.5)], .01, iron(), 6); q = light('POINT', 34, (1, .62, .32), (0, y, 2.28), .12); b.visible_shadow = False; P.lampsL.append((q, 'bulb%d' % i))
    k = P.o.get('lights_out', 0); on = {'lamp': 1, 'cold': .35, 'dark': .06}.get(P.mood, .7)
    def tick(t):
        for i, (q, m) in enumerate(P.lampsL): v = on*(0.004 if i >= 3-k else 1)*(1-.5*(sin(t*31+i*4)*sin(t*7.3+i) > .72)); q.data.energy = 34*v; setmat(m, emit=9*v+.01)
        P.doors[0].rotation_euler = (0, 0, -1.25*P.o.get('door', 0))
    P.ticks.append(tick); P.bounds = (-1.0, 1.0, -3.4, 12.5, 2.4); P.marks.update(centre=(0, 1.), near=(0, -.6), far=(0, 8.), end=(0, 12.2)); P.focus = {'door': (0, 12.9, 1.1)}
def place_map(P):
    wd = wood(); box(3.4, 2.3, .09, wd, loc=(0, .5, .80), bevel=.02); box(9, 9, .05, mat('dark', (.02, .017, .015), .9), loc=(0, 0, -.05)); box(9, .1, 5, mat('plaster', (.055, .050, .045), .9, col2=(.08, .072, .06), scale=1.6, bump=.4), loc=(0, 3.6, 0))
    m = mat('parch', (.52, .40, .23), .9, col2=(.36, .27, .16), scale=1.9, bump=.15); rng = np.random.default_rng(P.o.get('seed', 7)); n = 90; X, Y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-.72, .72, n)); Z = .905+.10*np.clip(np.abs(X)-.90, 0, 1)**1.3*6*.35+.004*np.sin(X*9+Y*4)
    obj('map', np.stack([X*1.35, .45+Y*1.25, Z], -1).reshape(-1, 3), gridf(n, n), m); ink = mat('ink', (.05, .028, .015), .9); s0 = P.o.get('seed', 7)*1.7
    F = noise2(X*2.3+s0, Y*2.6+s0*.7, 2)                     # an invented coastline: never a claim about real geography
    V, Q = [], []
    for i in range(n-1):
        for j in range(n-1):
            a = F[i, j] > .12
            if a != (F[i, j+1] > .12) or a != (F[i+1, j] > .12): c = len(V); x, y = X[i, j]*1.35, .45+Y[i, j]*1.25; z = float(Z[i, j])+.004; r = .011; V += [(x-r, y-r, z), (x+r, y-r, z), (x+r, y+r, z), (x-r, y+r, z)]; Q.append((c, c+1, c+2, c+3))
    if V: obj('coast', V, Q, ink, smooth=False)
    for q in ([(x, .45-.82, .912) for x in np.linspace(-1.2, 1.2, 20)], [(x, .45+.82, .912) for x in np.linspace(-1.2, 1.2, 20)]): tube(q, .006, ink, 5)
    c = PROPS['candle']({}); c.location = (-1.45, 1.25, .89); b = PROPS['book']({}); b.location = (1.45, 1.1, .89); route = P.o.get('route')
    if route:                                                # [[x, y], ...] from -1 to 1: a red line that draws itself
        p = np.array([(x*1.2, .45+y*.8, .918) for x, y in route]); q = np.linspace(0, len(p)-1, 60); pts = np.stack([np.interp(q, range(len(p)), p[:, i]) for i in range(3)], 1); rm = mat('route', (.65, .035, .02), .7); dots = [box(.030, .030, .006, rm, bevel=0, loc=tuple(v)) for v in pts]; pin = ball(.045, mat('pin', (.75, .05, .03), .25, coat=1), 16)
        def tick(t):
            u = clamp(P.u*1.25)*(len(pts)-1)
            for i, d in enumerate(dots): d.hide_render = i > u or i % 2 == 1
            pin.location = tuple(pts[int(u)]+np.array([0, 0, .07]))
        P.ticks.append(tick)
    indoors(P, [(46, True, (-1.0, .2, 2.6), .9, (0, .5, .9)), (26, False, (2.2, -1.2, 2.6), 1.4, (0, .8, .9))]); P.z = lambda x, y: 0.; P.marks.update(centre=(0, 2.05), side=(1.2, 2.1)); P.focus = {'map': (0, .45, .92)}; P.bounds = (-4, 4, -4, 3.2, 4)
def globe(P, r=2., land=(.045, .10, .035), sea_=(.010, .045, .12), dry=(.30, .20, .10), clouds=.5, rings=False, loc=(0, 0, 0), dark=False):
    g = empty('earth', None, loc); m = mat('earth', sea_, .45, fogged=False); n, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); tc = n.new('ShaderNodeTexCoord'); z = n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = 1.15/r*1.6; z.inputs['Detail'].default_value = 9; l.new(tc.outputs['Object'], z.inputs['Vector']); c = n.new('ShaderNodeValToRGB'); e = c.color_ramp.elements
    e[0].position = .515; e[0].color = (*sea_, 1); e[1].position = .53; e[1].color = (*land, 1); q = e.new(.62); q.color = (*dry, 1); l.new(z.outputs[0], c.inputs[0]); l.new(c.outputs[0], b.inputs['Base Color']); ball(r, m, 96, parent=g)
    if clouds:
        k = mat('cloudsh', (.8, .82, .85), .9, alpha=.5, fogged=False); n, l = k.node_tree.nodes, k.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); tc = n.new('ShaderNodeTexCoord'); z = n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = 1.7/r*1.6; z.inputs['Detail'].default_value = 8; z.inputs['Distortion'].default_value = 1.2; l.new(tc.outputs['Object'], z.inputs['Vector']); mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .72-.3*clouds; mr.inputs[2].default_value = .86-.3*clouds; l.new(z.outputs[0], mr.inputs[0]); l.new(mr.outputs[0], b.inputs['Alpha']); P.clouds = ball(r*1.012, k, 80, parent=g)
    a = mat('air', (.20, .48, 1), emit=.9, alpha=.2, fogged=False); n, l = a.node_tree.nodes, a.node_tree.links; lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .25; pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2; l.new(lw.outputs['Facing'], pw.inputs[0]); mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = .55; l.new(pw.outputs[0], mu.inputs[0]); l.new(mu.outputs[0], n['A'].inputs[0]); s = ball(r*1.03, a, 80, parent=g); s.visible_shadow = s.visible_diffuse = False
    if rings:
        for i in range(26): x = r*(1.35+.045*i); c = .16+.22*abs(sin(i*2.1)); lathe([(x, 0), (x+r*.036, .0)], 128, mat('ring%d' % (i % 5), (c, c*.88, c*.70), .9, fogged=False), cap=False, parent=g)
    return g
def place_space(P):
    P.mood = 'space'; outdoors(P); o = P.o; g = globe(P, 2., tuple(o.get('land', (.045, .10, .035))), tuple(o.get('sea', (.010, .045, .12))), tuple(o.get('dry', (.30, .20, .10))), o.get('clouds', .5), o.get('rings', False)); g.rotation_euler = (.35, .2, 0); mo = ball(.54, mat('moonrock', (.13, .13, .135), .95, col2=(.26, .26, .26), scale=2.4, bump=.6, fogged=False), 48); hide = o.get('moon') is False; mo.hide_render = hide
    def tick(t): g.rotation_euler = (.35, .2, t*.05); mo.location = (6.0*sin(.5+t*.02), 9*cos(.5+t*.02), 1.9)
    P.ticks.append(tick); P.z = lambda x, y: 2.; P.focus = {'earth': (0, 0, 0), 'moon': (2.9, 7.9, 1.9)}; P.marks['centre'] = (0, 0); P.default = 'earth'
def place_moon(P):
    P.mood = 'space'; rng = np.random.default_rng(4); cr = [(rng.uniform(-40, 40), rng.uniform(4, 55), rng.uniform(1.2, 6)) for _ in range(34)]
    def sh(x, y):
        z = 0.*x
        for a, b, r in cr: d = np.hypot(x-a, y-b)/r; z = z+np.where(d < 1, (d*d-1)*r*.20, 0)+r*.09*np.exp(-((d-1)/.16)**2)
        return z
    ground(P, 'moon', 80, shape=sh, flat=3); outdoors(P); g = globe(P, 5.5, loc=(-13, 62, 20), rings=P.o.get('rings', False)); P.ticks.append(lambda t: setattr(g, 'rotation_euler', (.3, .2, t*.04))); P.marks.update(centre=(0, 0.), far=(1, 9.)); P.focus = {'earth': (-13, 62, 20)}
PLACES = {k[6:]: v for k, v in list(globals().items()) if k.startswith('place_')}

# ---------- people ----------
LOOKS = {   # coat, trousers, hair, hat, beard, dress, child, long coat
    'sailor': dict(coat=(.03, .042, .070), hat='cap', beard=True), 'sailor2': dict(coat=(.10, .085, .060), hat='wool', beard=False), 'captain': dict(coat=(.018, .022, .035), hat='cap', beard=True, long=True, hair=(.30, .29, .27)),
    'man': dict(coat=(.085, .055, .035), hat='brim', long=True), 'woman': dict(coat=(.13, .035, .040), dress=True, hair=(.075, .030, .014)), 'child': dict(coat=(.05, .10, .13), scale=.68, hair=(.16, .085, .03)), 'old man': dict(coat=(.07, .065, .055), beard=True, hair=(.42, .41, .39), long=True),
    'modern man': dict(coat=(.035, .075, .070), legs=(.030, .040, .070), hair=(.03, .018, .012)), 'modern woman': dict(coat=(.20, .115, .025), legs=(.020, .022, .030), hair=(.05, .022, .012), longhair=True), 'hiker': dict(coat=(.22, .055, .020), legs=(.045, .042, .035), hat='wool', pack=True),
    'villager': dict(coat=(.13, .10, .065), hat='brim', beard=True), 'scientist': dict(coat=(.42, .42, .40), long=True, hair=(.12, .075, .04)), 'figure': dict(shadow=True, scale=1.06)}
class Person:
    n = 0
    def __init__(s, look='sailor', parent=None):
        Person.n += 1; q = LOOKS[look]; s.r = empty('person', parent); s.r.scale = (q.get('scale', 1),)*3; s.h = 1.62*q.get('scale', 1); i = '_'+look.replace(' ', ''); dark = q.get('shadow')
        sh = mat('shadowm', (.0025, .003, .004), .95) if dark else None; tones = ((.52, .29, .19), (.36, .18, .11), (.60, .37, .26), (.22, .105, .062)); k = Person.n % 4
        c = sh or mat('coat'+i, q['coat'], .75, col2=tuple(x*1.5 for x in q['coat']), scale=12, bump=.3); sk = sh or mat('skin%d' % k, tones[k], .55); lg = sh or mat('legs'+i, q.get('legs', (.022, .024, .032)), .8, col2=tuple(x*1.4 for x in q.get('legs', (.022, .024, .032))), scale=14, bump=.3); bt = sh or mat('boot', (.035, .022, .016), .4); hr = sh or mat('hair%.2f' % q.get('hair', (.06, .032, .018))[0], q.get('hair', (.06, .032, .018)), .85, bump=.7, scale=28, col2=tuple(x*1.5 for x in q.get('hair', (.06, .032, .018))))
        s.b = b = empty('body', s.r); lathe([(.02, 1.47), (.10, 1.46), (.20, 1.41), (.245, 1.30), (.232, 1.05), (.235, .90), (.25, .74), (.24, .73)], 28, c, parent=b, scale=(1, .72, 1), sub=1)
        s.skirt = lathe([(.235, .92), (.27, .62), (.36 if q.get('dress') else .30, .10 if q.get('dress') else .42), (.35 if q.get('dress') else .29, .09 if q.get('dress') else .41)], 28, c, parent=b, scale=(1, .80, 1), sub=1) if q.get('dress') or q.get('long') else None
        if not dark:
            lathe([(.095, 1.44), (.10, 1.50), (.085, 1.51)], 20, mat('collar'+i, tuple(x*.6 for x in q['coat']), .8), cap=False, solid=.012, parent=b)
            for z in (1.28, 1.12, .96): ball(.013, brass(), 8, parent=b, loc=(0, -.182+.012*(z > 1.2), z))
        if q.get('pack'): box(.32, .18, .48, mat('pack', (.05, .06, .035), .8, bump=.3, scale=20, col2=(.075, .09, .05)), bevel=.05, parent=b, loc=(0, .25, .92))
        s.head = h = empty('phead', b, (0, 0, 1.62)); ball(.135, sk, 24, sq=(.92, .98, 1.12), parent=h); cyl(.055, .14, sk, 14, parent=h, loc=(0, .01, -.22))
        if not dark:
            ball(.026, sk, 12, parent=h, loc=(0, -.138, -.015))
            for sx in (-1, 1):
                ball(.023, mat('eyew', (.70, .64, .53), .25, coat=1), 14, sq=(1.05, .5, .95), parent=h, loc=(sx*.049, -.117, .026)); ball(.0145, mat('eyed', (.01, .008, .008), .2, coat=1), 12, parent=h, loc=(sx*.049, -.1255, .024)); lid = [(.0265*sin(a)*cos(b)*1.05, .0265*sin(a)*sin(b)*.62, .0265*cos(a)) for a in np.linspace(.001, pi/2, 8) for b in np.linspace(0, 2*pi, 20, endpoint=False)]; obj('plid', lid, gridf(8, 20, True), sk, solid=.002, parent=h, loc=(sx*.049, -.117, .030), rot=(-.06, 0, 0)); tube([(sx*.025, -.134, .068), (sx*.080, -.113, .070)], .008, hr, 6, parent=h); ball(.028, sk, 10, sq=(.5, 1, 1.2), parent=h, loc=(sx*.126, .0, .0))
            ball(.024, mat('mouthp', (.14, .045, .035), .6), 12, sq=(1, .3, .28), parent=h, loc=(0, -.124, -.068))
        else:
            if q.get('eyes', True):
                for sx in (-1, 1): e = ball(.0085, mat('eyeglow', (.75, .85, 1), emit=2.2), 10, parent=h, loc=(sx*.045, -.127, .025)); e.visible_diffuse = False
        if q.get('beard'): ball(.118, hr, 20, sq=(1, .85, .85), parent=h, loc=(0, -.045, -.085))
        if not dark:
            ball(.143, hr, 24, sq=(.95, .98, 1.0), parent=h, loc=(0, .030, .042))
            if q.get('dress') or q.get('longhair'): ball(.13, hr, 20, sq=(1.05, .62, 1.5), parent=h, loc=(0, .07, -.10))
        hat = q.get('hat'); dk = mat('hat'+i, tuple(x*.7 for x in q.get('coat', (0, 0, 0))), .85, bump=.3, scale=20, col2=tuple(x for x in q.get('coat', (0, 0, 0))))
        if hat == 'cap': lathe([(.140, .05), (.145, .10), (.172, .145), (.155, .18), (.01, .19)], 24, dk, parent=h); ball(.10, black(), 16, sq=(1, .8, .1), parent=h, loc=(0, -.120, .070))
        if hat == 'wool': lathe([(.146, .035), (.152, .05), (.150, .085), (.140, .13), (.10, .185), (.01, .205)], 24, dk, parent=h)
        if hat == 'brim': lathe([(.27, .075), (.275, .082), (.15, .092), (.142, .19), (.11, .215), (.01, .20)], 28, dk, parent=h)
        s.legs = [(obj('leg', np.zeros((9*12, 3)), gridf(9, 12, True), lg, parent=s.r), ball(.085, bt, sq=(.8, 1.5, .7), parent=s.r), sx) for sx in (-1, 1)]
        s.arms = [(obj('arm', np.zeros((9*12, 3)), gridf(9, 12, True), c, parent=b), ball(.05, sk, 14, parent=b), sx) for sx in (-1, 1)]
        for sx in (-1, 1): ball(.088, c, 16, parent=b, loc=(sx*.20, 0, 1.352))
        s.seed = Person.n*1.7
    def pose(s, t, loc, yaw=0, act='stand', gait=0, head=(0, 0), u=0, seat=.46, k=1.):
        w = act == 'walk'; sit = act in ('sit', 'row', 'sit scared'); kn = act == 'kneel'; dz = seat-.80 if sit else -.40 if kn else (.022*abs(sin(gait*pi)) if w else 0); br = .006*sin(t*1.6+s.seed)
        s.r.location = loc; s.r.rotation_euler = (0, 0, yaw); s.b.location = (0, 0, dz); lean = {'row': .16*sin(t*1.9), 'kneel': .20, 'sit': .05, 'scared': -.06, 'sit scared': .10, 'walk': .04}.get(act, 0); s.b.rotation_euler = (lean, .012*sin(t*.9+s.seed), 0)
        if act == 'lie': s.r.rotation_euler = (-pi/2, 0, yaw)
        if s.skirt: s.skirt.hide_render = sit or kn
        for o, f, sx in s.legs:
            hip = np.array([sx*.105, .0, .80+dz])
            if sit: kne = hip+(sx*.02, -.40, .03); ft = np.array([kne[0], kne[1]-.05, max(kne[2]-.42, .06)])
            elif kn: kne = np.array([sx*.11, -.16, .08]) if sx > 0 else np.array([sx*.12, -.36, .44]); ft = np.array([sx*.11, .26, .07]) if sx > 0 else np.array([sx*.12, -.36, .06])
            else:
                q = sin(gait*pi+(sx > 0)*pi) if w else 0; c = max(0, cos(gait*pi+(sx > 0)*pi)) if w else 0; ft = np.array([sx*.115, -.24*q, .06+.10*c]); kne = (hip+ft)/2+np.array([0, -.05-.13*c, .03*c])
            upd(o, tubev(bez(hip, kne*2-(hip+ft)/2 if not sit and not kn else kne+(kne-(hip+ft)/2)*.75, ft, 9), np.linspace(.092, .062, 9), 12)); f.location = tuple(ft-(0, .05, .0)); f.rotation_euler = (0, 0, 0)
        sw = .16*sin(gait*pi) if w else 0; H = [(-.30, -.02+sw, .84+br), (.30, -.02-sw, .84+br)]; e = ease(u)
        if act == 'sit': H = [(-.17, -.36, .90), (.17, -.36, .90)]
        if act == 'row': H = [(-.20, -.52+.14*sin(t*1.9), 1.05), (.20, -.52+.14*sin(t*1.9), 1.05)]
        if act in ('point', 'count'): a = .55*sin(t*2.2) if act == 'count' else 0; H[1] = lerp(H[1], (.26+.35*a, -.62, 1.36), e if act == 'point' else 1)
        if act == 'wave': H[1] = (.42+.10*sin(t*7), -.12, 1.80)
        if act == 'hold': H = [(-.09, -.40, 1.24), (.09, -.40, 1.24)]
        if act in ('scared', 'sit scared'): H = [(-.10, -.20, 1.50), (.10, -.20, 1.50)]
        if act == 'reach': H[1] = lerp(H[1], (.16, -.60, 1.18), e)
        if act == 'kneel': H = [(-.14, -.44, .90), (.16, -.50, .78)]
        for (a, b, sx), g in zip(s.arms, H):
            sh = np.array([sx*.21, 0, 1.36]); g = np.array(g, float); upd(a, tubev(bez(sh, (sh+g)/2+np.array([sx*.12, .06, -.12]), g), np.linspace(.085, .058, 9), 12)); b.location = tuple(g)
        s.head.rotation_euler = (-head[1]-lean+.015*sin(t*1.1+s.seed), 0, clamp(head[0], -1.15, 1.15)+.04*sin(t*.6+s.seed)); return s

# ---------- props: each returns one parent at its own floor point ----------
def P_(name): r = empty(name); return r
def prop_door(o):       # a door standing alone; "open" 0-1, "glow" for light behind it
    r = P_('door'); wd = wood(); box(1.14, .16, 2.16, wd, parent=r); box(.92, .18, 2.02, mat('doorglow', (1, .55, .22), emit=o.get('glow', 3)) if o.get('glow') else mat('hallvoid', (.003, .003, .005), 1), bevel=0, parent=r); h = empty('dh', r, (-.46, -.12, 0)); box(.92, .05, 2.0, mat('pdoor', (.14, .030, .022), .5, bump=.3, scale=8, col2=(.10, .022, .018), stretch=(9, 9, 1)), parent=h, loc=(.46, 0, .01)); ball(.036, brass(), 12, parent=h, loc=(.84, -.06, 1.0)); h.rotation_euler = (0, 0, -1.35*o.get('open', 0)); r['hinge'] = h.name
    if o.get('glow'): light('AREA', 14*o['glow'], (1, .55, .22), (0, -.15, 1.1), .8, look=(0, -3, .8), parent=r)
    return r
def prop_chair(o):
    r = P_('chair'); wd = wood(); box(.42, .40, .035, wd, parent=r, loc=(0, 0, .44))
    for p in (-.17, .17):
        for q in (-.16, .16): tube([(p, q, 0), (p, q, .45)], .017, wd, 8, parent=r)
        tube([(p, .17, .45), (p*1.04, .22, .95)], .016, wd, 8, parent=r)
    for z in (.62, .76, .90): box(.38, .02, .07, wd, parent=r, loc=(0, .20+.02*(z-.6)/.3, z))
    return r
def prop_table(o):
    r = P_('table'); wd = wood(); w = o.get('wide', 1.6); box(w, .95, .06, wd, parent=r, loc=(0, 0, .74)); [box(.08, .08, .74, wd, parent=r, loc=(x*(w/2-.1), y, 0)) for x in (-1, 1) for y in (-.38, .38)]; return r
def prop_bowls(o):      # "count" bowls in a row
    r = P_('bowls'); n = o.get('count', 1); cr = mat('crock', (.62, .60, .54), .25, coat=.6); so = mat('soup', (.20, .085, .03), .3, coat=.5)
    for i in range(n): x = (i-(n-1)/2)*.27; lathe([(.045, 0), (.09, .03), (.115, .075), (.108, .078), (.08, .035)], 28, cr, cap=False, parent=r, loc=(x, 0, 0)); cyl(.098, .004, so, 28, parent=r, loc=(x, 0, .055)); tube([(x+.05, -.02, .07), (x+.13, -.06, .13)], .007, mat('alu', (.45, .47, .5), .3, .9), 6, parent=r)
    return r
def prop_candle(o):
    r = P_('candle'); cyl(.075, .02, brass(), 24, parent=r); cyl(.028, .17, mat('wax', (.62, .54, .38), .5), 16, parent=r, loc=(0, 0, .02)); f = lathe([(.001, 0), (.011, .015), (.013, .03), (.007, .055), (.001, .085)], 10, mat('flame2', (1, .62, .22), emit=34), parent=r, loc=(0, 0, .19)); f.visible_shadow = False; light('POINT', 9*o.get('glow', 1), (1, .50, .18), (0, 0, .26), .03, parent=r); return r
def prop_tablelamp(o):
    r = P_('tl'); cyl(.07, .02, brass(), 20, parent=r); tube([(0, 0, 0), (0, 0, .26)], .012, brass(), 8, parent=r); on = o.get('on', True); lathe([(.14, .20), (.085, .40)], 24, mat('shadeon', (1, .60, .28), emit=2.0) if on else mat('shadeoff', (.30, .27, .22), .9), cap=False, solid=.004, parent=r)
    if on: q = light('POINT', 16, (1, .62, .32), (0, 0, .46), .08, parent=r)
    return r
def prop_book(o):
    r = P_('book'); pg = mat('page', (.55, .48, .34), .9, col2=(.47, .40, .28), scale=6); box(.62, .44, .025, mat('leather', (.10, .030, .018), .6, bump=.3, scale=20, col2=(.14, .045, .028)), parent=r)
    for s in (-1, 1): n = 14; X, Y = np.meshgrid(np.linspace(0, .29, n), np.linspace(-.20, .20, 2)); obj('pg', np.stack([s*X, Y, .035+.045*np.sin(np.clip(X/.29, 0, 1)*pi)**.7*(1-.5*X/.29)], -1).reshape(-1, 3), gridf(2, n), pg, solid=.02, parent=r)
    ink = mat('ink', (.05, .028, .015), .9)
    for s in (-1, 1): [box(.19+.03*sin(i*3), .006, .002, ink, bevel=0, parent=r, loc=(s*.145, .14-i*.036, .081)) for i in range(8)]
    return r
def prop_letter(o):
    r = P_('letter'); box(.22, .30, .004, mat('page', (.55, .48, .34), .9, col2=(.47, .40, .28), scale=6), bevel=0, parent=r); [box(.15+.02*sin(i*3), .005, .002, mat('ink', (.05, .028, .015), .9), bevel=0, parent=r, loc=(0, .11-i*.026, .004)) for i in range(8)]; return r
def prop_phone(o):      # a phone lying face up, or upright with "stand": true
    r = P_('phone'); q = empty('q', r, (0, 0, .08 if o.get('stand') else 0)); q.rotation_euler = (pi/2-.15, 0, 0) if o.get('stand') else (0, 0, 0); box(.078, .16, .010, black(), bevel=.004, parent=q); box(.070, .150, .002, mat('screen', tuple(o.get('colour', (.45, .68, 1))), emit=o.get('glow', 5)), bevel=0, parent=q, loc=(0, 0, .010)); light('AREA', 1.2*o.get('glow', 5), (.45, .68, 1), (0, 0, .03), .12, look=(0, 0, 1), parent=q); return r
def prop_radio(o):
    r = P_('radio'); box(.52, .22, .34, wood(), bevel=.04, parent=r); box(.24, .01, .22, mat('grille', (.30, .22, .12), .9, bump=.8, scale=60, col2=(.20, .15, .08)), parent=r, loc=(-.10, -.112, .06)); cyl(.055, .02, mat('dialglow', (1, .62, .25), emit=o.get('glow', 2.5)), 24, parent=r, loc=(.14, -.11, .21), rot=(pi/2, 0, 0)); [cyl(.022, .03, brass(), 14, parent=r, loc=(.09+i*.10, -.11, .08), rot=(pi/2, 0, 0)) for i in (0, 1)]; light('POINT', 1.5*o.get('glow', 2.5), (1, .6, .25), (.14, -.25, .21), .04, parent=r); return r
def prop_tv(o):
    r = P_('tv'); box(.80, .50, .62, wood(), bevel=.05, parent=r, loc=(0, 0, .40)); box(.54, .02, .42, mat('screen', tuple(o.get('colour', (.50, .68, .90))), emit=o.get('glow', 3)), bevel=.03, parent=r, loc=(-.09, -.25, .50)); [cyl(.03, .03, brass(), 14, parent=r, loc=(.30, -.25, .62+i*.13), rot=(pi/2, 0, 0)) for i in (0, 1)]; [tube([(s*.3, y, 0), (s*.28, y, .4)], .02, wood(), 8, parent=r) for s in (-1, 1) for y in (-.16, .16)]; light('AREA', 9*o.get('glow', 3), (.50, .68, 1), (-.09, -.30, .7), .4, look=(-.09, -3, .8), parent=r); return r
def prop_clock(o):      # a tall case clock, stops at "hour"
    r = P_('gclock'); wd = wood(); box(.52, .32, .5, wd, parent=r); box(.40, .26, 1.1, wd, parent=r, loc=(0, 0, .5)); box(.54, .32, .56, wd, parent=r, loc=(0, 0, 1.6)); box(.26, .02, .84, black(), parent=r, loc=(0, -.13, .62)); f = empty('f', r, (0, -.165, 1.88)); f.rotation_euler = (pi/2, 0, 0); cyl(.20, .012, brass(), 40, parent=f); cyl(.18, .016, mat('dial', (.72, .66, .50), .6, col2=(.62, .55, .40), scale=9), 40, parent=f)
    for i in range(12): a = i*pi/6; box(.012, .034, .002, black(), bevel=0, parent=f, loc=(.148*sin(a), .148*cos(a), .016), rot=(0, 0, -a))
    a = o.get('hour', 3)*pi/6; hh = empty('hh', f, (0, 0, .020)); box(.016, .095, .003, black(), bevel=0, parent=hh, loc=(0, .04, 0)); hh.rotation_euler = (0, 0, -a); mm = empty('mh', f, (0, 0, .025)); box(.010, .145, .003, black(), bevel=0, parent=mm, loc=(0, .062, 0)); mm.rotation_euler = (0, 0, -(o.get('hour', 3) % 1)*2*pi); p = empty('pend', r, (0, -.145, 1.42)); tube([(0, 0, 0), (0, 0, -.55)], .006, brass(), 6, parent=p); cyl(.075, .012, brass(), 28, parent=p, loc=(0, .006, -.58), rot=(pi/2, 0, 0)); r['swing'] = p.name; return r
def prop_mirror(o):
    r = P_('mirror'); wd = wood(); g = lathe([(.44, 0), (.44, .05)], 48, wd, parent=r, loc=(0, 0, 1.15), rot=(pi/2, 0, 0)); g.scale = (.8, 1.6, 1); q = lathe([(.39, 0), (.39, .056)], 48, mat('mirrorm', (.75, .78, .8), .03, 1), parent=r, loc=(0, 0, 1.15), rot=(pi/2, 0, 0)); q.scale = (.8, 1.62, 1); [tube([(s*.40, .0, 0), (s*.38, 0, 1.3)], .025, wd, 8, parent=r) for s in (-1, 1)]; [box(.08, .6, .05, wd, parent=r, loc=(s*.40, 0, 0)) for s in (-1, 1)]; return r
def prop_bell(o):
    r = P_('bell'); q = empty('bq', r, (0, 0, 1.75)); lathe([(.27, -.44), (.25, -.41), (.185, -.27), (.155, -.10), (.09, -.02), (.01, 0)], 32, brass(), cap=False, solid=.02, parent=q); ball(.045, iron(), 12, parent=q, loc=(0, 0, -.45)); [box(.12, .12, 1.95, wood(), parent=r, loc=(s*.55, 0, 0)) for s in (-1, 1)]; box(1.4, .14, .14, wood(), parent=r, loc=(0, 0, 1.85)); r['swing'] = q.name; return r
def prop_lantern(o):
    r = P_('lanternp'); l = lantern(r); l['root'].location = (0, 0, .33); l['root']['e'] = 14.*o.get('glow', 1); l['light'].data.energy = 14*o.get('glow', 1); return r
def prop_sign(o): r = P_('sign'); wd = wood(); box(.10, .10, 1.7, wd, parent=r); box(1.0, .05, .42, wd, parent=r, loc=(0, -.07, 1.2)); return r
def prop_mailbox(o): r = P_('mail'); box(.09, .09, 1.05, wood(), parent=r); m = mat('mailb', (.10, .13, .16), .35, .6); box(.22, .46, .16, m, parent=r, loc=(0, 0, 1.05)); cyl(.11, .46, m, 20, parent=r, loc=(0, .23, 1.21), rot=(pi/2, 0, 0)); box(.02, .12, .16, mat('flag', (.55, .03, .02), .5), parent=r, loc=(.13, -.05, 1.2)); return r
def prop_well(o):
    r = P_('well'); st = mat('stone', (.13, .125, .12), .9, col2=(.20, .19, .175), scale=5, bump=.7); lathe([(.85, -.1), (.85, .85), (.62, .86), (.60, -.1)], 28, st, cap=False, parent=r); cyl(.61, .02, mat('hallvoid', (.003, .003, .005), 1), 28, parent=r, loc=(0, 0, .35)); wd = wood(); [box(.10, .10, 2.1, wd, parent=r, loc=(s*.78, 0, 0)) for s in (-1, 1)]; gable(r, -.85, .85, -.7, .7, 2.05, .5, mat('shingle', (.040, .042, .050), .8, col2=(.075, .075, .085), scale=6, bump=.6), .12); tube([(-.8, 0, 1.6), (.8, 0, 1.6)], .05, wd, 10, parent=r); tube([(0, 0, 1.6), (0, 0, .7)], .012, mat('ropem', (.25, .18, .10), .9), 6, parent=r); return r
def prop_boulder(o): r = P_('boulder'); b = rock((0, 0, o.get('size', .4)*.45), o.get('size', .4), mat('slab', (.12, .10, .085), .9, col2=(.20, .17, .145), scale=4, bump=.8), np.random.default_rng(o.get('seed', 2))); b.parent = r; return r
def prop_footprints(o):  # a line of prints from here to "reach" [x, y]; they appear one by one with "walk_in": true
    r = P_('prints'); d = np.array(o.get('reach', (0, 6)), float); L = np.hypot(*d); a = math.atan2(d[1], d[0])-pi/2; m = mat('print', (.004, .005, .008), 1) if o.get('dark', True) else mat('printw', (.5, .55, .6), .8); n = int(L/.36); names = []
    for i in range(n): p = d*(i+.5)/n; s = -1 if i % 2 else 1; q = empty('fp', r, (p[0]+s*.12*cos(a), p[1]+s*.12*sin(a), .012)); q.rotation_euler = (0, 0, a); ball(.055, m, 16, sq=(.85, 1.35, .10), parent=q, loc=(0, .05, 0)); ball(.042, m, 14, sq=(.9, 1, .12), parent=q, loc=(0, -.085, 0)); q['i'] = i; names.append(q.name)
    r['prints'] = ','.join(names); return r
def prop_campfire(o):
    r = P_('fire'); wd = wood(); [tube([(.34*cos(a), .34*sin(a), .03), (0, 0, .22)], .04, wd, 8, parent=r) for a in np.linspace(0, 2*pi, 7)[:-1]]; f = empty('ff', r, (0, 0, .08)); m = mat('fireo', (1, .30, .06), emit=9); m2 = mat('firey', (1, .66, .22), emit=20); [setattr(lathe([(.001, 0), (.09*s, .08*s), (.07*s, .22*s), (.001, .46*s)], 12, mm, parent=f, loc=(x, y, 0)), 'visible_shadow', False) for x, y, s, mm in ((0, 0, 1.2, m), (.09, .02, .8, m), (-.08, -.02, .85, m), (0, -.03, .75, m2))]; light('POINT', 70*o.get('glow', 1), (1, .45, .14), (0, 0, .45), .12, parent=r); r['flicker'] = f.name; return r
def prop_tent(o): r = P_('tent'); m = mat('canvas', (.30, .25, .16), .95, col2=(.38, .32, .21), scale=6, bump=.3); obj('t', [(-1.1, -1.4, 0), (1.1, -1.4, 0), (0, -1.4, 1.6), (-1.1, 1.4, 0), (1.1, 1.4, 0), (0, 1.4, 1.6)], [(0, 2, 5, 3), (1, 4, 5, 2), (3, 5, 4)], m, smooth=False, solid=.02, parent=r); return r
def prop_barrel(o): r = P_('barrel'); lathe([(.24, 0), (.30, .22), (.32, .42), (.30, .62), (.24, .84)], 24, wood(), parent=r); [lathe([(q+.006, z), (q+.006, z+.05)], 24, iron(), cap=False, parent=r) for q, z in ((.268, .10), (.316, .30), (.316, .50), (.270, .69))]; return r
def prop_crate(o): s = o.get('size', .6); r = P_('crate'); wd = wood(); box(s*.94, s*.94, s, wd, parent=r); [box(s, s, s*.12, wood('wood2', (.15, .085, .045), (.23, .13, .07)), parent=r, loc=(0, 0, z)) for z in (0, s*.44, s*.88)]; return r
def prop_telescope(o): r = P_('tele'); [tube([(0, 0, 1.25), (.42*cos(a), .42*sin(a), 0)], .02, wood(), 8, parent=r) for a in (0, 2.1, 4.2)]; q = empty('q', r, (0, 0, 1.3)); q.rotation_euler = (-.9, 0, 0); cyl(.07, 1.1, brass(), 24, parent=q, loc=(0, 0, -.35)); cyl(.085, .10, black(), 24, parent=q, loc=(0, 0, .70)); return r
def prop_car(o): r = P_('carp'); car((0, 0, 0), 0, tuple(o.get('colour', (.12, .025, .02))), o.get('lights', False), r); return r
def prop_lamppost(o): r = P_('lp'); lamppost((0, 0, 0), r, o.get('on', True)); return r
def prop_house(o): r = P_('hs'); h = farmhouse((0, 0, 0), 0, tuple(o.get('lit', (4,)))); h.parent = r; return r
def prop_pillar(o): r = P_('pillar'); st = mat('stone', (.13, .125, .12), .9, col2=(.20, .19, .175), scale=5, bump=.7); H = o.get('height', 3.); box(1., 1., .25, st, parent=r); lathe([(.40, .25), (.36, .4), (.33, H-.3), (.42, H)], 24, st, parent=r); return r
def prop_orb(o): r = P_('orb'); b = ball(o.get('size', .25), mat('orbm%.1f' % o.get('size', .25), tuple(o.get('colour', (.6, .8, 1))), emit=o.get('glow', 6)), 24, parent=r); light('POINT', 12*o.get('glow', 6), tuple(o.get('colour', (.6, .8, 1))), (0, 0, 0), o.get('size', .25), parent=r); b.visible_shadow = False; return r
PROPS = {k[5:]: v for k, v in list(globals().items()) if k.startswith('prop_')}
