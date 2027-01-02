"""The orphan tsunami of 1700: a Japanese fishing village, a flood that climbs the lane, cedars that sink, a ghost forest, a ring-marked tree slice."""
from world import *
import world
# this video only: plain robes for 1700 Japan (the usual coats have brass buttons, hidden in robes() below)
for k, c in (('man', (.030, .045, .085)), ('woman', (.10, .045, .050)), ('child', (.060, .075, .095)), ('villager', (.075, .060, .045))):
    LOOKS[k] = dict(coat=c, hair=(.012, .010, .010), dress=True, **({'scale': .68} if k == 'child' else {}))
def robes(s):
    for m, *_ in s.people:
        for c in m.b.children:
            if abs(c.location.x) < .001 and c.location.y < -.15 and .9 < c.location.z < 1.35: c.hide_render = True
def flood(x0=-16, x1=16, y0=-9, y1=30, nx=170, ny=260, foam=(.50, .95)):
    """A sheet of sea water. put(front, level, t, h): it reaches inland as far as y = front, with a crest h high; above foam[0] the water turns white."""
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)); o = obj('flood', np.stack([X, Y, 0*X-3], -1).reshape(-1, 3), gridf(ny, nx), mat('flood', (.006, .030, .042), .16, col2=(.012, .055, .066), scale=2.2, bump=.5, coat=.5, foam=(*foam, (.50, .62, .68))))
    def put(front, level, t, h=.6):
        edge = front+.55*np.sin(X*.8+t*.9)+.18*np.sin(X*2.1-t*1.7)+.10*np.sin(X*5.3+t*2)+.05*np.sin(X*11-t*3); d = Y-edge; k = np.clip(d/1.4, 0, 1)**.7
        wav = .05*np.sin(X*1.3+Y*.9+t*2.2)+.04*np.sin(Y*2.1+t*3.1-X*.5)+.02*np.sin(X*4+Y*3+t*4); cr = h*(1+.12*np.sin(X*1.7+t*2.3)+.10*np.sin(X*6.1-t*4))*(np.exp(-((d-1.1)/.75)**2)+.55*np.exp(-((d-3.8+.5*np.sin(X*.9))/.8)**2)+.4*np.exp(-((d-6.6+.6*np.sin(X*.7+2))/.8)**2))
        upd(o, np.stack([X, Y, np.where(d > 0, level*k+wav*k+cr*k, level-1.6)], -1).reshape(-1, 3))
    return put
def minka(loc, turn=0, lit=False):
    r = empty('minka', None, loc); r.rotation_euler = (0, 0, turn); w = mat('boards', (.060, .042, .030), .9, col2=(.105, .078, .056), scale=3, bump=.6, stretch=(7, 7, 1)); bm = wood('beam_', (.035, .024, .017), (.065, .044, .030)); th = mat('thatch', (.10, .078, .046), 1, col2=(.17, .135, .080), scale=4, bump=1, stretch=(9, 1, 1))
    box(5.2, 4.0, 2.7, w, bevel=.03, parent=r, loc=(0, 2, 0)); gable(r, -2.6, 2.6, 0, 4, 2.65, 2.3, th, .45, w); tube([(-3.2, 2, 5.02), (3.2, 2, 5.02)], .17, th, 10, parent=r)
    for x in np.linspace(-2.6, 2.6, 6): tube([(x-.05, 1.55, 4.75), (x+.05, 2.2, 5.35)], .05, bm, 6, parent=r); tube([(x-.05, 2.45, 4.75), (x+.05, 1.8, 5.35)], .05, bm, 6, parent=r)
    for x in (-2.55, -.95, .95, 2.55): box(.15, .12, 2.7, bm, parent=r, loc=(x, -.03, 0))
    pa = mat('paperlit', (1, .60, .26), emit=1.6) if lit else mat('paper', (.30, .28, .23), .9)
    box(1.75, .05, 1.65, pa, bevel=0, parent=r, loc=(0, -.03, .25))
    for x in np.linspace(-.86, .86, 7): box(.035, .05, 1.65, bm, bevel=0, parent=r, loc=(x, -.07, .25))
    for z in (.25, .8, 1.35, 1.87): box(1.75, .05, .035, bm, bevel=0, parent=r, loc=(0, -.07, z))
    if lit: light('AREA', 14, (1, .58, .26), (0, -.35, 1.1), 1.1, look=(0, -4, 0), parent=r)
    return r
HOUSES = ((-4.3, 6.2, .85, True), (4.3, 8.0, -.85, True), (-3.9, 13.0, .7, True), (4.6, 15.0, -.7, False))
def place_fishing(P):
    h = ground(P, 'dirt', amp=.06, flat=30, shape=lambda x, y: -np.clip((y-11)/10, 0, 1)*1.6+np.clip((-y-1)/9, 0, 1)*.9); S = sea(60, 5, 8, .75, 9, 1.1, loc=(-150, 17.5, -.55)); P.moon = (-4, 60, 19); outdoors(P); P.h = [minka((x, y, P.z(x, y)-.05), a, l) for x, y, a, l in HOUSES]
    P.marks.update(centre=(0, 1.), near=(0, -2.)); a, b = P.o.get('surge', [40, 40]); put = flood()
    def tick(t):
        seatime(S, t*1.2+5); u = P.u; put(a+(b-a)*(.25*u+.75*ease(u)), .35 if a < 30 else -3, t, h=.6 if a < 30 else 0)
        if P.o.get('wreck'): v = ease(clamp((u-.25)/.75)); r = P.h[0]; r.rotation_euler = (.07*v, -.17*v, .85+.20*v); r.location = (-4.3+.3*v, 6.2-1.2*v, P.z(-4.3, 6.2)-.05-.35*v)
    P.ticks.append(tick)
def place_bay(P):
    place_shore(P)
    if P.today: P.modern(lamppost((-1.9, 4.2, P.z(-1.9, 4.2)), e=110), car((2.1, 4.0, P.z(2.1, 4.0)), 1.1, (.05, .08, .12)))
def snag(seed, H):
    rng = np.random.default_rng(seed); n = 12; z = np.linspace(-.5, H, n); x = np.cumsum(rng.normal(0, .035, n)); y = np.cumsum(rng.normal(0, .035, n)); parts = [tubep(np.stack([x, y, z], 1), np.interp(z, [-.5, 0, .7, H], [.62, .50, .32, .09]), 12)]
    for _ in range(9): i = rng.integers(4, n-1); a = rng.uniform(0, 2*pi); L = rng.uniform(.35, 1.3); parts.append(tubep(np.array([(x[i], y[i], z[i]), (x[i]+cos(a)*L*.6, y[i]+sin(a)*L*.6, z[i]-.03), (x[i]+cos(a)*L, y[i]+sin(a)*L, z[i]+rng.uniform(-.15, .25))]), np.array([.07, .045, .012]), 6))
    v, f = merge(parts); return obj('snag', v, f, mat('deadwood', (.17, .165, .155), .95, col2=(.31, .30, .28), scale=4, bump=1, stretch=(4, 4, .4)))
def place_ghosttrees(P):
    P.marks.update(centre=(0, 1.), far=(0, 9)); h = ground(P, 'grass', amp=.10, flat=40); outdoors(P); blades(h, 'dry', 6000, 12, keep=.9); put = flood(-40, 40, 9, 60, 60, 60); P.ticks.append(lambda t: put(13, .12, t*.4, h=0))
    rng = np.random.default_rng(8); base = [snag(i, 5+i*.9) for i in range(5)]; [setattr(b, 'location', (0, 0, -99)) for b in base]
    spots = [(-2.6, 4.5), (2.5, 5.6), (-4.4, 8), (1.2, 10.5), (4.9, 9), (-1.6, 12.5), (-3.6, 1.8), (4.0, 2.4)]+[(rng.uniform(-18, 18), rng.uniform(13, 34)) for _ in range(34)]
    for i, (x, y) in enumerate(spots): c = clone(base[i % 5], (x, y, P.z(x, y)), rng.uniform(0, 6), rng.uniform(.8, 1.2)); c.rotation_euler = (rng.uniform(-.07, .07), rng.uniform(-.07, .07), rng.uniform(0, 6))
def place_cedars(P):
    """Living cedars by the sea. surge: water comes in. drop: the whole shore sinks by that many metres."""
    L = P.land = empty('sink'); old = set(bpy.data.objects); P.marks.update(centre=(0, 1.)); drop = P.o.get('drop', 0); ground(P, 'grass', amp=.10, flat=40, shape=lambda x, y: (-np.clip((6.5-y)/7, 0, 1)*2.4 if drop else 0*x))
    rng = np.random.default_rng(5); base = [pine(70+i, 7+i) for i in range(4)]; tr = [tubep([(0, 0, -.4), (0, 0, 3.2)], [.30, .20], 10) for _ in range(1)]; [setattr(b, 'location', (0, 0, -99)) for b in base]; bark = mat('bark2', (.085, .045, .030), .95, col2=(.14, .080, .055), scale=5, bump=1, stretch=(4, 4, .4)); P.t = []
    for i in range(54):
        y = rng.uniform(7 if drop else 4.5, 30); x = rng.uniform(-17, 17)
        if y < 12 and abs(x) < 1.5: continue
        z = P.z(x, y); c = clone(base[i % 4], (x, y, z+1.3), rng.uniform(0, 6), rng.uniform(.9, 1.2)); cyl(.24, 3.4, bark, 12, r2=.15, loc=(x, y, z-.2)); P.t.append((c, rng.uniform(0, 6)))
    for o in set(bpy.data.objects)-old:
        if o.parent is None and o.location.z > -50: o.parent = L
    outdoors(P); a, b = P.o.get('surge', [13, 0]); put = flood(-40, 40, -25, 40, 110, 150)
    def tick(t):
        u = P.u
        if drop:
            v = ease(clamp((u-.28)/.45)); L.location = (0, 0, .9-drop*v); q = .05*sin(pi*clamp((u-.25)/.6)); put(-60, -.25, t, h=0)
            for c, p in P.t: c.rotation_euler[0] = q*sin(t*9+p); c.rotation_euler[1] = q*cos(t*8+p)
        else: put(a+(b-a)*(.3*u+.7*ease(u)), .35, t)
    P.ticks.append(tick)
def place_swell(P):
    """Open ocean with long, low waves rolling towards the camera."""
    P.moon = (6, 70, 20); outdoors(P); n = 260; X, Y = np.meshgrid(np.linspace(-90, 90, 150), np.linspace(-25, 140, n)); o = obj('ocean', np.stack([X, Y, 0*X], -1).reshape(-1, 3), gridf(n, 150), mat('deep', (.008, .036, .050), .22, col2=(.016, .066, .080), scale=.9, bump=.6, coat=.4, foam=(1.9, 3.4, (.55, .62, .68)))); P.z = lambda x, y: 0.
    def tick(t):
        Z = .10*np.sin(X*.7+Y*.5+t*1.6)+.08*np.sin(Y*1.1-X*.3+t*2)
        for k in range(4): Z = Z+(3.0-.3*k)*np.exp(-((Y-(26+k*22)+P.u*15+1.6*np.sin(X*.05+k))/3.)**2)
        upd(o, np.stack([X, Y, Z], -1).reshape(-1, 3))
    P.ticks.append(tick)
PLACES['fishing'] = place_fishing; PLACES['bay'] = place_bay; PLACES['ghosttrees'] = place_ghosttrees; PLACES['cedars'] = place_cedars; PLACES['swell'] = place_swell
def tree_slice(o):
    r = P_('slice'); cyl(.36, .16, mat('bark2', (.085, .045, .030), .95, col2=(.14, .080, .055), scale=5, bump=1), 48, parent=r); cyl(.335, .004, mat('cutwood', (.36, .20, .11), .8, col2=(.44, .26, .15), scale=5), 48, parent=r, loc=(0, 0, .16)); dk = mat('ringd', (.13, .060, .030), .9); red = mat('lastring', (.80, .06, .03), .5, emit=.6)
    for i in range(19):
        R = .325*(1-(i/19)**1.15) if i else .325; w = .0055 if i == 0 else .0022; tube([(R*(1+.02*sin(a*3+1))*cos(a), R*(1+.02*sin(a*3+1))*sin(a), .1655) for a in np.linspace(0, 2*pi, 70)], w, red if i == 0 else dk, 5, parent=r)
    return r
PROPS['slice'] = tree_slice
def only_robes(s): robes(s); return lambda t, u: None
def wet_room(s):          # sea water creeps over the bedroom floor and lifts a book
    put = flood(-2.6, 5, -3.1, 3.0, 60, 60, foam=(2, 3))
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.visible_glossy = False
    b = PROPS['book']({}); b.parent = s.P.root; c = ball(.11, mat('toyball', (.55, .05, .03), .35, coat=1), 24, parent=s.P.root)
    def after(t, u):
        z = .14+.38*ease(u); put(-9, z, t, h=0); b.location = (.35-.25*u, .35+.1*sin(t), z+.02+.02*sin(t*2)); b.rotation_euler = (.07*sin(t*2.1), .06*sin(t*1.7), .5+.5*u); c.location = (-.15-.1*u, -.35, z+.05+.02*sin(t*2.4))
    return after
SHOTS = {4: only_robes, 6: only_robes, 15: wet_room}
