"""Draws a 3D script. Needs work/<id>/ from prepare.py (narration, timings).
python director.py <scripts/id.json> <frames> [--part i n | --job i] [--res w h] [--spp n] [--out dir]
frames: "all", "0-60,300", or "shots" for one picture in the middle of every shot, "strip" for three per shot."""
import sys, os, json, time, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from world import *
import world
BIG, SMALL, SIZE = 20, 40, 4        # jobs in render3d.yml: 20 big ones first, then 40 small ones a quarter of the size
def share(i):
    """The frames job i draws, as slices of every UNITS-th frame. GitHub's machines differ up to 2x in speed: each starts
    on a big job, and the fast ones then pick up the small ones, so nobody waits long for the slowest machine."""
    units = BIG*SIZE+SMALL; step = units//SIZE; big = [u for u in range(units) if u % step < BIG]; small = [u for u in range(units) if u % step >= BIG]
    return units, [u for u in big if u % step == i] if i < BIG else [small[i-BIG]]
FPS = 30; UP = np.array([0, 0, 1.])
def facing(a, b): return math.atan2(b[0]-a[0], -(b[1]-a[1]))
def near(a, ref): return ref+(a-ref+pi) % (2*pi)-pi

class Shot:
    def __init__(s, spec, start, end, words, hook=None):
        s.q, s.t0, s.t1, s.words, s.hook = spec, start, end, words, hook; s.Tr = spec.get('travel')
    def when(s, p, d=0.):      # the moment an action starts: on a word, or a share of the shot (0-1)
        if p.get('when'):
            k = ''.join(c for c in str(p['when']).lower() if c.isalnum()); return next((a for a, b, w in s.words if ''.join(c for c in w.lower() if c.isalnum()) == k), s.t0)-.25
        return s.t0+(s.t1-s.t0)*p.get('from', d)
    def spot(s, v):            # a mark's name, [x, y] or [x, y, z]
        P = s.P
        if isinstance(v, str):
            if v not in P.marks: raise SystemExit(f"place '{s.q['place']}' has no mark '{v}'; it has {sorted(P.marks)}")
            v = P.marks[v]
        return np.array([v[0], v[1], v[2] if len(v) > 2 else P.z(v[0], v[1])], float)
    def build(s, cam):
        q = s.q; s.cam = cam; mood = q.get('mood', 'night'); s.P = P = Place({**q.get('place_options', {}), 'era': 'now' if s.Tr else q.get('era', 'then')}, mood); P.u = 0; Person.n = 0
        if s.Tr: P.moon = (0, 0, -90)
        world.PLACES[q['place']](P); C.view_layer.update()
        s.people = []
        for i, p in enumerate(q.get('people', [])):
            m = Person(p.get('look', 'sailor'), P.root); a = s.spot(p.get('at', 'centre')); b = s.spot(p['to']) if p.get('to') else a; s.people.append((m, p, a, b, s.when(p)))
        s.props = []
        for p in q.get('props', []):
            r = world.PROPS[p['prop']](p); r.parent = P.root; a = s.spot(p.get('at', 'centre')); a[2] += p.get('lift', 0); b = s.spot(p['to'])+np.array([0, 0, p.get('lift', 0)]) if p.get('to') else a; r.rotation_euler = (0, 0, math.radians(p.get('turn', 0))); r.scale = (p.get('scale', 1),)*3; s.props.append((r, p, a, b, s.when(p)))
        k = s.k = q.get('keeper')
        if k:
            s.L = LanternMan(k.get('scale', 1), 17 if P.indoor else 21); s.L.r.parent = P.root; s.ka = s.spot(k.get('at', 'centre')); s.kb = s.spot(k['to']) if k.get('to') else s.ka
        if s.Tr:               # sun and moon for the race through the years
            s.sun = ball(3.6, mat('sun', (1, .72, .36), emit=26), 32); s.sun.visible_diffuse = False; s.mo = P.moonball or moon((0, 0, -90), 2.6); P.key.rotation_mode = 'QUATERNION'
        s.front = light('AREA', 0, (.80, .88, 1) if not P.indoor else (1, .85, .70), size=.7); s.front.rotation_mode = 'QUATERNION'; s.front.visible_glossy = False; s.camera_plan(); s.free = [o for o in P.now]
        if s.hook: s.after = s.hook(s)
        else: s.after = None
        if k and k.get('do') == 'blowout':      # the lights he dims, as they are when the shot starts: the same on every machine
            s.camera(s.t0); [tick(s.t0) for tick in P.ticks]; s.e0 = [(o, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT' and o.parent is None]
        return s
    # ---------- where things are at time t ----------
    def keeper_at(s, t):
        k = s.k; a = s.when(k) if k.get('do') == 'walk' or k.get('to') else s.t0; e = max(a+.6, s.t1+.4 if not k.get('arrive') else s.t0+(s.t1-s.t0)*k['arrive']); u = clamp((t-a)/(e-a)); v = ease(u) if k.get('arrive') else u; return lerp(tuple(s.ka), tuple(s.kb), v), u
    def person_at(s, i, t): m, p, a, b, t0 = s.people[i]; u = clamp((t-t0)/max(.6, s.t1+.3-t0)); return lerp(tuple(a), tuple(b), u), u
    def where(s, on, t):       # (point to look at, height of a head there)
        P = s.P
        if not isinstance(on, str): p = np.array(on, float); return (p if len(p) > 2 else np.array([p[0], p[1], P.z(p[0], p[1])+1.2])), None
        if on == 'keeper' and s.k: p, _ = s.keeper_at(t); return np.array(p), 1.72
        if on == 'people' and s.people: ps = [s.person_at(i, t)[0] for i in range(len(s.people))]; return np.mean(ps, 0), 1.45
        for i, (m, p, *_r) in enumerate(s.people):
            if on in (f'person{i+1}', p.get('look')) : return np.array(s.person_at(i, t)[0]), (m.h if 'sit' not in p.get('do', '') and p.get('do') != 'row' else m.h-.34)
        for r, p, a, b, t0 in s.props:
            if on == p['prop']: return np.array(lerp(tuple(a), tuple(b), ease((t-t0)/max(.4, s.t1-t0))))+np.array([0, 0, p.get('look_at', .35)]), None
        f = getattr(P, 'focus', {})
        if on in f: return np.array(f[on], float), None
        if on in P.marks: return s.spot(on)+np.array([0, 0, 1.2]), None
        raise SystemExit(f"camera cannot find '{on}' in place '{s.q['place']}': use keeper, people, person1, a prop's name, {sorted(P.marks)} or {sorted(f)}")
    # ---------- camera ----------
    def camera_plan(s):
        c = s.q.get('cam', {}); c = dict(c) if isinstance(c, dict) else {'move': c}; s.c = c
        c.setdefault('move', 'push'); c.setdefault('on', getattr(s.P, 'default', None) or ('keeper' if s.k else 'person1' if s.people else s.q['props'][0]['prop'] if s.q.get('props') else 'centre'))
        p, h = s.where(c['on'], s.t0); size = c.get('size', 'full' if h else 'wide' if s.q['place'] not in ('space', 'map') else 'full'); s.h = h
        d, hh, aimz, lens = {'face': (1.5, 1.62, 1.60, 32), 'waist': (2.35, 1.50, 1.36, 28), 'full': (3.9, 1.35, 1.10, 27), 'wide': (7.5, 1.9, 1.35, 25), 'far': (15, 3.0, 2.2, 26)}[size]
        if h: k = h/1.72; hh *= k; aimz *= k
        else: d, hh, aimz = {'face': (1.0, .38, 0, 0), 'waist': (1.7, .62, 0, 0), 'full': (3.0, .9, 0, 0), 'wide': (6.5, 1.4, .3, 0), 'far': (15, 2.6, .8, 0)}[size][:3]
        if s.q['place'] == 'space': d, hh, aimz = {'face': 3.4, 'waist': 5, 'full': 7.5, 'wide': 11, 'far': 18}[size], .6, 0
        if s.q['place'] == 'ghostship' and c['on'] == 'ship': d, hh, aimz = {'wide': 34, 'far': 46}.get(size, 24), 1.7, 1.5
        if s.q['place'] == 'map' and c['on'] == 'map': hh = max(hh, d*.95)
        s.d, s.hh, s.az, s.lens = c.get('dist', d), c.get('height', hh), c.get('aim', aimz), c.get('lens', lens or 28)
        s.an = math.radians(c.get('angle', 14 if h else 0)); s.am = c.get('amount', 1.)
    def camera(s, t):
        c, m, P = s.c, s.c['move'], s.P; u = clamp((t-s.t0)/(s.t1-s.t0)); e = ease(u)*.55+u*.45; a = s.am
        d = s.d*{'push': lerp(1.14, 1-.16*a, e), 'pull': lerp(.88, .88+.38*a, e)}.get(m, 1.); an = s.an+math.radians({'orbit': lerp(-20, 20, e)*a, 'still': 1.5*(e-.5)}.get(m, lerp(-3, 3, e))); hh = s.hh+{'rise': lerp(-.55, 1.0, e)*a, 'fall': lerp(1.4, 0, e)*a}.get(m, 0)
        ref = t if m == 'follow' else (s.t0+s.t1)/2; base, _ = s.where(c['on'], ref); tgt, _ = s.where(c['on'], t); tgt = base*.25+tgt*.75; side = {'left': lerp(.55, -.55, e), 'right': lerp(-.55, .55, e)}.get(m, 0)*a*s.d*.32
        px_, py_ = cos(an), sin(an); pos = np.array([base[0]+d*sin(an)+side*px_, base[1]-d*cos(an)+side*py_, base[2]+hh]); look = tgt+np.array([side*.45*px_, side*.45*py_, s.az])
        pos += np.array([.010*sin(t*.9), 0, .008*sin(t*1.3)])
        b = P.bounds
        if b:                  # keep out of the walls: widen the lens instead of the distance
            w = np.array([clamp(pos[0], b[0], b[1]), clamp(pos[1], b[2], b[3]), min(pos[2], b[4])]); r = np.linalg.norm(w-look)/max(np.linalg.norm(pos-look), .1); pos = w; lens = max(17, s.lens*max(r, .55))
        else: lens = s.lens
        if s.q['place'] not in ('space',): pos[2] = max(pos[2], P.z(pos[0], pos[1])+.28)
        fo = c.get('blur'); g = Vector((pos[0]-.45*d*px_, pos[1]-.45*d*py_, pos[2]+.35*d)); s.front.location = g; s.front.rotation_quaternion = (Vector(look)-g).to_track_quat('-Z', 'Y')
        s.front.data.energy = {'night': 2.4, 'mist': 2.6, 'storm': 3, 'dusk': 7, 'day': 5, 'space': 1.5, 'cold': .8, 'lamp': 1.2, 'dark': .25}.get(P.mood, 1)*min(d, 9)**2*c.get('fill', 1)      # a soft light by the camera so faces read on a phone
        aim(s.cam, pos, look, lens, focus=float(np.linalg.norm(pos-tgt-np.array([0, 0, s.az]))) if fo else None, f=2.4); s.pos = pos; return pos
    # ---------- the picture at time t ----------
    def draw(s, t, f, mouth):
        P, q = s.P, s.q; u = P.u = clamp((t-s.t0)/(s.t1-s.t0)); pos = s.camera(t)
        if P.sky and not s.Tr: m = MOODS[P.mood]; setsky(P.sky, m[0], cover=m[1], gain=m[2], drift=t*.012)
        for k in P.ticks: k(t)
        if s.Tr: s.trip(t, u)
        for i, (m, p, a, b, t0) in enumerate(s.people):
            at_, w = s.person_at(i, t); do = p.get('do', 'stand'); moving = p.get('to') and t > t0 and w < 1; d = np.hypot(*(b-a)[:2]); act = 'walk' if moving else 'stand' if do == 'walk' else do
            y = math.radians(p['turn']) if 'turn' in p else facing(a, b) if p.get('to') else s.face(p.get('face', 'camera'), at_, pos); hd = (0, 0)
            if p.get('look_to'): z, h = s.where(p['look_to'], t) if p['look_to'] != 'camera' else (pos, None); hd = (near(facing(at_, z), y)-y, clamp(math.atan2(z[2]+(h or 0)-at_[2]-m.h, max(.5, np.hypot(z[0]-at_[0], z[1]-at_[1]))), -.5, .5)); g = ramp(t, t0, t0+.7) if p.get('when') else 1; hd = (hd[0]*g, hd[1]*g)
            m.pose(t, at_, y, act, gait=w*d/.62, head=hd, u=clamp((t-t0)/.7), seat=p.get('seat', .46)); hide = (p.get('appear') and t < t0+.25) or (p.get('vanish') and t >= t0+.25); m.r.scale = (.0001,)*3 if hide else (LOOKS[p.get('look', 'sailor')].get('scale', 1)*p.get('scale', 1),)*3
        for r, p, a, b, t0 in s.props:
            v = ease((t-t0)/max(.4, s.t1-t0)); r.location = lerp(tuple(a), tuple(b), v); on = not (p.get('appear') and t < t0+.25) and not (p.get('vanish') and t >= t0+.25); r.scale = (p.get('scale', 1)*(1 if on else .0001),)*3
            if 'swing' in r: bpy.data.objects[r['swing']].rotation_euler = (0, .16*sin(t*3.1) if p['prop'] == 'clock' else 0, 0) if p['prop'] == 'clock' else (.32*sin(t*3.4)*(1 if p.get('ring') else .04), 0, 0)
            if 'hinge' in r and p.get('opens') is not None: bpy.data.objects[r['hinge']].rotation_euler = (0, 0, -1.35*lerp(p.get('open', 0), p['opens'], ramp(t, t0, t0+1.2)))
            if 'flicker' in r: bpy.data.objects[r['flicker']].scale = (1+.08*sin(t*13), 1+.08*sin(t*11+1), 1+.16*sin(t*9))
            if 'prints' in r and p.get('walk_in'):
                ns = r['prints'].split(','); m = clamp((t-t0)/max(.5, s.t1-t0-.2))*len(ns)
                for i, n in enumerate(ns): bpy.data.objects[n].scale = (1 if i < m else .0001,)*3
        if s.k: s.keeper(t, f, u, pos, mouth)
        if s.after: s.after(t, u)
    def face(s, v, a, pos):
        if isinstance(v, (int, float)): return math.radians(v)
        return facing(a, pos if v == 'camera' else s.where(v, s.t1)[0])
    def keeper(s, t, f, u, pos, mouth):
        k = s.k; at_, w = s.keeper_at(t); do = k.get('do', 'stand'); T = s.when(k, .25 if do not in ('walk', 'stand') else 0); d = np.hypot(*(s.kb-s.ka)[:2]); go = k.get('to') and 0 < w < 1; walk = (ramp(w, 0, .06)*(1-ramp(w, .93, 1)) if k.get('arrive') else 1.) if k.get('to') and t >= s.when(k) else 0.
        fc = s.face(k.get('face', 'camera'), at_, pos); wy = facing(s.ka, s.kb) if k.get('to') else fc
        yaw = wy if k.get('to') and 'face' not in k else fc
        if k.get('to') and 'face' in k and k.get('arrive'): yaw = lerp(wy, near(fc, wy), ramp(w, .8, 1))
        ind = s.P.indoor; hand = (-.38, -.34, 1.18); off = (.32, -.08, .90); curl = .45; rot = 0.; hd = [0., 0., 0.]; look = [0., .0]; brow = .0; smile = .2; fl = 1.; v = ramp(t, T, T+.65)
        cy = near(facing(at_, pos), yaw)-yaw; toc = clamp(cy, -1.05, 1.05); pit = clamp(math.atan2(pos[2]-at_[2]-1.72, max(.4, np.hypot(pos[0]-at_[0], pos[1]-at_[1]))), -.35, .35)
        if do in ('stand', 'beckon', 'raise', 'blowout'): hd = [toc*.75, pit*.7, 0]; look = [clamp(toc*.35, -.3, .3), pit*.3]
        if do == 'beckon': b = v*(1-ramp(t, T+1.7, T+2.3)); g = sin(clamp((t-T-.3)/.9)*3*pi)*b; off = lerp(off, (.27, -.50, 1.34+.05*g), b); curl = lerp(.4, .3+.3*(1+g)/2, b); rot = 1.4*b; brow = .4*b; smile = .2+.5*b; hd[2] = .06*b
        if do == 'raise': hand = lerp(hand, (-.36, -.44, 1.66), v); fl = 1+1.1*v; brow = .35*v; hd[1] += .07*v
        if do == 'point': tp = s.where(k.get('target', 'centre'), t)[0]; ay = clamp(near(facing(at_, tp), yaw)-yaw, -.5, 1.5); off = lerp(off, (.16+.52*sin(ay), -.10-.56*max(cos(ay), 0), 1.40), v); curl = lerp(.45, .12, v); hd = [lerp(toc*.6, ay*.7, ramp(t, T, T+.5)*(1-.7*ramp(t, T+1.5, T+2.1))), 0, 0]; look = [.2*v*np.sign(ay), 0]
        if do == 'look': z, h = s.where(k.get('target', 'centre'), t); a_ = clamp(near(facing(at_, z), yaw)-yaw, -1.1, 1.1); hd = [lerp(toc*.6, a_, v), lerp(0, clamp(math.atan2(z[2]+(h or 0)-at_[2]-1.7, max(.5, np.hypot(z[0]-at_[0], z[1]-at_[1]))), -.4, .4), v), 0]; look = [.25*v*np.sign(a_), 0]; brow = -.2*v; hand = lerp(hand, (-.30, -.50, 1.34), v)
        if do == 'lookback': hd = [lerp(0, clamp(cy, -1.35, 1.35), v), .02, 0]; look = [.28*v*np.sign(cy), 0]; brow = .25*v
        if do == 'blowout': o = ramp(t, s.t1-.52, s.t1-.30); g = ramp(t, s.t1-1.0, s.t1-.55); hand = lerp((-.18, -.50, 1.36), (-.10, -.46, 1.50), g); hd[1] = lerp(hd[1], -.14, g); fl = max(1-o, .004); s.L.face.data.energy = 2.4*(1-o)+.02; smile = .1; mouth = max(mouth, .35*g*(1-o)); brow = -.3*g; s.dim(1-.93*o); s.moonlit(at_, pos, o)
        if do == 'walk': hd = [clamp(cy, -.5, .5)*.35, .0, 0]; brow = -.3
        if k.get('mood') == 'grave': brow = min(brow, -.35); smile = 0.
        dr = {'storm': 1.5, 'dusk': .5, 'day': .4, 'mist': .3, 'night': .6}.get(s.P.mood, .1); dr = .10 if ind else dr
        if s.Tr: x = sin(u*pi); dr = .6+1.2*x; fl = 1.6+1.8*x; hand = lerp(hand, (-.30, -.42, 1.86), ramp(u, 0, .3)); hd = [.35*sin(ramp(u, .05, .7)*pi)+toc*.4*(1-ramp(u, .1, .4)), .20*x, 0]; yaw = lerp(yaw, yaw+2.5, ramp(u, .15, .65)) if not k.get('to') else yaw
        s.L.pose(t, loc=at_, yaw=yaw, walk=walk*(1 if go else 0), gait=w*d/.62, vel=(0, -.30*walk), hand=hand, off=off, offcurl=curl, offrot=rot, head=hd, look=look, mouth=mouth, blink=blinks(t), brow=brow, smile=smile, wind=dr, flamek=fl)
    def dim(s, k):
        for o, e in s.e0: o.data.energy = e*k
    def moonlit(s, k, pos, o):  # the flame is out: cold moonlight from the side keeps his outline readable (never a black screen)
        if not hasattr(s, 'ml'):
            d = bpy.data.lights.new('moonlit', 'AREA'); d.color = (.42, .60, 1); d.size = .9; s.ml = bpy.data.objects.new('moonlit', d); C.scene.collection.objects.link(s.ml); s.ml.rotation_mode = 'QUATERNION'
        k = Vector(k); v = Vector((pos[0]-k.x, pos[1]-k.y, 0)).normalized(); p = k+v*.55+Vector((-v.y, v.x, 0))*1.15+Vector((0, 0, 2.05))
        s.ml.location = p; s.ml.rotation_quaternion = (k+Vector((0, 0, 1.35))-p).to_track_quat('-Z', 'Y'); s.ml.data.energy = 9*o
    def trip(s, t, u):         # the years run back: sun and moon race over a scene that stays still
        P = s.P; n = P.sky; v = ease(u)*.75+u*.25; days = v*3.; dk = ease(.5-.5*cos(days*2*pi))*(1-ramp(u, .8, 1)); fin = ramp(u, .74, 1); arc = (days % 1)*2*pi; m = MOODS[P.mood if P.mood != 'day' else 'night']
        L = s.cam.matrix_world.to_quaternion() @ Vector((0, 0, -1)); h = math.atan2(L.x, L.y); sp = lambda a: Vector((-30*cos(a), 62, 30*sin(a)+6)); R = Matrix.Rotation(-h, 3, 'Z'); c = Vector((s.pos[0], s.pos[1], 0)); s.sun.location = R @ sp(arc-pi/2)+c if dk > .02 else (0, 0, -90); s.mo.location = R @ (sp(arc+pi/2) if fin < .9 else Vector((13, 60, 32)))+c
        setsky(n, m[0], DAY, dk*.62, spin=v*2.2, drift=v*9, gain=lerp(m[2], 1, dk), cover=.47); fog(lerp(m[3], (.32, .27, .24), dk*.62), m[4])
        P.key.data.color = lerp(m[5][1], (1, .72, .45), dk); P.key.data.energy = lerp(m[5][0], 3.2, dk); P.key.rotation_quaternion = Vector(lerp(m[5][2], (.9*cos(arc-pi/2)+.01, .35, -.6), dk)).to_track_quat('-Z', 'Y')
        g = 1-ease(clamp((u-.30)/.28))
        for i, o in enumerate(P.now): o.scale = (1, 1, max(g, .001)); [setattr(x, 'hide_render', g < .01) for x in [o]+list(o.children_recursive)]

def load(path):
    path = os.path.abspath(path); sid = os.path.splitext(os.path.basename(path))[0]; W = os.path.join(HERE, '..', 'work', sid+'-3d'); D = json.load(open(path)); T = json.load(open(W+'/tl.json')); own = os.path.join(HERE, 'stories', sid+'.py'); H = {}
    if os.path.exists(own):    # a story can add its own places, props and per-shot extras
        sp = importlib.util.spec_from_file_location('story', own); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); H = getattr(m, 'SHOTS', {})
    S = [Shot(x, x['start'], x['end'], [(w[0], w[1], w[2]) for w in T['words'] if w[4] == x['line']], H.get(i+1)) for i, x in enumerate(T['shots'])]
    return D, T, S, W
def main(A):
    opt = lambda k, n, d: [int(x) for x in A[A.index(k)+1:A.index(k)+1+n]] if k in A else d
    D, T, S, W = load(A[0]); N = int(T['dur']*FPS); mid = lambda s, v: min(N-1, int((s.t0+(s.t1-s.t0)*v)*FPS))
    only = [int(x) for x in A[A.index('--only')+1].split(',')] if '--only' in A else None
    if only: fr = [mid(S[i-1], v) for i in only for v in (.12, .5, .92)]
    else: fr = {'all': lambda: range(N), 'shots': lambda: [mid(s, .5) for s in S], 'strip': lambda: [mid(s, v) for s in S for v in (.12, .5, .92)]}.get(A[1], lambda: [f for x in A[1].split(',') if x for f in (range(int(x.split('-')[0]), int(x.split('-')[1])) if '-' in x else [int(x)])])()
    fr = sorted(set(fr))
    if '--part' in A: i, n = opt('--part', 2, None); fr = fr[i::n]
    if '--job' in A: units, mine = share(opt('--job', 1, None)[0]); fr = sorted(f for u in mine for f in fr[u::units])
    w, h = opt('--res', 2, [270, 480]); spp = opt('--spp', 1, [6])[0]; out = A[A.index('--out')+1] if '--out' in A else W+'/frames'; os.makedirs(out, exist_ok=True)
    for i, s in enumerate(S):
        q = [f for f in fr if round(s.t0*FPS) <= f < (round(s.t1*FPS) if i+1 < len(S) else N+1) and not os.path.exists(f'{out}/{f:05}.png')]
        if not q: continue
        t = time.time(); s.build(reset(w, h, spp)); print(f"shot {i+1} {s.q['place']} built", round(time.time()-t, 1), flush=True)
        for f in q:
            t = time.time(); s.draw(f/FPS, f, T['mouth'][min(f, len(T['mouth'])-1)]); C.scene.render.filepath = f'{out}/.{f:05}.png'; bpy.ops.render.render(write_still=True); os.replace(f'{out}/.{f:05}.png', f'{out}/{f:05}.png'); print('F', f, round(time.time()-t, 1), flush=True)
if __name__ == '__main__': main(sys.argv[1:])
