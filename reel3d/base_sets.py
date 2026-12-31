"""Places and people first built for the Flannan sample; world.py builds on them."""
from kit import *
def noise2(x, y, s=0):
    return (np.sin(x*1.3+s)*np.cos(y*1.7-s*2)+.5*np.sin(x*2.9+y*1.1+s*3)+.25*np.sin(x*6.1-y*5.3+s)+.12*np.sin(x*13.7+y*11.9))/1.87

# ---------- sets ----------
def lighthouse(loc, scale=1., house=True):
    r = empty('lh', None, loc); r.scale = (scale,)*3
    wh = mat('white', (.62, .60, .55), .75, col2=(.50, .49, .46), scale=3, bump=.35); oc = mat('ochre', (.36, .20, .055), .6); bk = mat('black', (.018, .02, .025), .4)
    cyl(1.75, .5, mat('stone', (.13, .125, .12), .9, col2=(.20, .19, .175), scale=5, bump=.7), 40, parent=r)
    lathe([(1.42, .5), (1.36, 1.2), (1.18, 4), (1.06, 7), (1.03, 8.1), (1.2, 8.5), (1.5, 8.75), (1.55, 8.8), (1.55, 9.0)], 48, wh, parent=r)
    lathe([(1.44, .5), (1.40, .95)], 48, oc, cap=False, parent=r, scale=1.01)
    cyl(.95, .75, wh, 32, parent=r, loc=(0, 0, 9.0))
    for i in range(20):
        a = i*pi/10; tube([(1.45*cos(a), 1.45*sin(a), 9), (1.45*cos(a), 1.45*sin(a), 9.75)], .018, bk, 6, parent=r)
    for z in (9.4, 9.75): tube([(1.45*cos(a), 1.45*sin(a), z) for a in np.linspace(0, 2*pi, 41)], .02, bk, 6, parent=r)
    for i in range(12):
        a = i*pi/6; tube([(.85*cos(a), .85*sin(a), 9.7), (.85*cos(a), .85*sin(a), 11)], .025, bk, 6, parent=r)
    for z in (10.1, 10.55): tube([(.85*cos(a), .85*sin(a), z) for a in np.linspace(0, 2*pi, 25)], .018, bk, 6, parent=r)
    lathe([(1.0, 11), (1.02, 11.08), (.8, 11.35), (.45, 11.65), (.12, 11.8), (.12, 11.95), (.17, 12.03), (.1, 12.15), (.02, 12.6)], 32, bk, parent=r)
    lamp = lathe([(.25, 9.8), (.42, 10.1), (.45, 10.35), (.42, 10.6), (.25, 10.9)], 20, mat('lamp', (1, .82, .5), emit=20), parent=r)
    dr = mat('door', (.045, .10, .085), .5, bump=.3, scale=20, col2=(.03, .075, .065)); st = MATS['stone']
    box(.95, .22, 1.95, st, parent=r, loc=(0, -1.40, .45)); box(.72, .22, 1.7, dr, parent=r, loc=(0, -1.46, .5)); ball(.04, mat('brass', (.55, .30, .09), .28, 1), parent=r, loc=(.26, -1.60, 1.25))
    for z in (3.2, 5.8): box(.42, .3, .75, wh, parent=r, loc=(0, -1.17+.03*z, z)); box(.28, .34, .58, bk, parent=r, loc=(0, -1.18+.03*z, z+.08))
    if house:
        box(4.6, 3.2, 2.0, wh, parent=r, loc=(3.7, .6, .1)); sl = mat('slate', (.055, .06, .07), .6, col2=(.085, .09, .10), scale=9, bump=.4)
        obj('roof', [(1.3, -1.2, 2.1), (6.1, -1.2, 2.1), (6.1, 2.4, 2.1), (1.3, 2.4, 2.1), (1.3, .6, 3.2), (6.1, .6, 3.2)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], sl, smooth=False, solid=.08, parent=r)
        for x in (2.9, 4.7): box(.72, .1, .85, bk, parent=r, loc=(x, -1.02, .95)); box(.86, .08, .08, wh, parent=r, loc=(x, -1.05, .88)); box(.04, .12, .85, wh, parent=r, loc=(x, -1.03, .95)); box(.72, .12, .04, wh, parent=r, loc=(x, -1.03, 1.36))
        for x in (1.9, 5.6): box(.45, .45, .9, wh, parent=r, loc=(x, .6, 2.8)); cyl(.1, .3, oc, 12, parent=r, loc=(x, .6, 3.7))
    return r
def beam(loc, L=60, r1=3.6):
    m = mat('beam', (1, .85, .55), emit=1.1, alpha=.0); b = empty('beam', None, loc); o = []
    n = 24
    for s in (1, -1):
        me = obj('b', [(s*(.3+(L-.3)*i/9), (.3+(r1-.3)*i/9)*cos(q), (.3+(r1-.3)*i/9)*sin(q)) for i in range(10) for q in np.linspace(0, 2*pi, n, endpoint=False)], gridf(10, n, True), m, parent=b); me.visible_shadow = me.visible_diffuse = me.visible_glossy = False; o.append(me)
    t = m.node_tree; N, l = t.nodes, t.links       # brightest near the lamp, soft edges
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sp.inputs[0])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; l.new(sp.outputs[0], ab.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHERSTEP'; mr.inputs[1].default_value = 0; mr.inputs[2].default_value = L*.75; mr.inputs[3].default_value = 1; mr.inputs[4].default_value = 0; l.new(ab.outputs[0], mr.inputs[0])
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; iv = N.new('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; l.new(lw.outputs['Facing'], iv.inputs[1])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6; l.new(iv.outputs[0], pw.inputs[0])
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; l.new(mr.outputs[0], a.inputs[0]); l.new(pw.outputs[0], a.inputs[1])
    c = N.new('ShaderNodeMath'); c.operation = 'MULTIPLY'; c.name = 'K'; c.inputs[1].default_value = .3; l.new(a.outputs[0], c.inputs[0]); l.new(c.outputs[0], N['A'].inputs[0])
    return b
def setbeam(k): MATS['beam'].node_tree.nodes['K'].inputs[1].default_value = k

def hgt(x, y):
    r = np.sqrt((x/17)**2+((y-9)/20)**2)*(1+.075*noise2(x*.42, y*.42, 7)+.03*noise2(x*1.5, y*1.5, 1)); h = 1.4+.055*np.maximum(y, -4)+.28*noise2(x*.35, y*.35)+.05*noise2(x*1.9, y*1.9, 3)
    path = np.exp(-(np.abs(x-px(y))/.9)**4); h = h*(1-path*.0)-.10*path
    fl = np.exp(-(((x-2)/6)**2+((y-15)/5)**2)**2); h = h*(1-fl)+1.95*fl
    edge = np.clip((r-.92)/.16, 0, 1); return h-(edge*edge*(3-2*edge))*(9+1.4*noise2(x*.8, y*.8, 2))+.5*edge*noise2(x*1.2, y*1.2, 5)
def px(y): return .9*np.sin(np.asarray(y)*.30)*np.clip((13-np.asarray(y))/8, 0, 1)
def island(tufts=True, seed=4):
    n = 200; xs = np.linspace(-24, 24, n); ys = np.linspace(-16, 34, n); X, Y = np.meshgrid(xs, ys); Z = hgt(X, Y)
    g = mat('grass', (.030, .050, .018), .95, col2=(.060, .082, .030), scale=2.2, bump=.6, slope=(.80, .62, (.050, .048, .046)))
    obj('land', np.stack([X, Y, Z], -1).reshape(-1, 3), gridf(n, n), g)
    rng = np.random.default_rng(seed); st = mat('slab', (.17, .165, .155), .85, col2=(.25, .24, .22), scale=4, bump=.8)
    for i, y in enumerate(np.arange(-3.2, 13.0, .74)):
        x = float(px(y)); o = box(1.05+rng.uniform(-.12, .12), .60, .14, st, bevel=.03, loc=(x+rng.uniform(-.05, .05), y, float(hgt(x, y))-.02), rot=(rng.uniform(-.03, .03), rng.uniform(-.03, .03), rng.uniform(-.12, .12)))
    if tufts:
        V, F = [], []
        for _ in range(9000):
            y = rng.uniform(-3.5, 13)**1; x = float(px(y))+rng.choice((-1, 1))*(.62+abs(rng.normal(0, 2.4))); z = float(hgt(x, y))
            h = rng.uniform(.08, .26); a = rng.uniform(0, 2*pi); b = (cos(a)*.012, sin(a)*.012); q = rng.uniform(-.09, .09)+.05; k = len(V)
            V += [(x-b[0], y-b[1], z-.02), (x+b[0], y+b[1], z-.02), (x+q, y+rng.uniform(-.05, .05), z+h)]; F.append((k, k+1, k+2))
        obj('tufts', V, F, mat('blade', (.055, .085, .028), .9, col2=(.12, .125, .05), scale=.7), smooth=False)
    for _ in range(26):
        y = rng.uniform(-2, 14); x = float(px(y))+rng.choice((-1, 1))*rng.uniform(1.0, 6); s = rng.uniform(.10, .38)
        rock((x, y, float(hgt(x, y))), s, st, rng)
def rock(loc, s, m, rng):
    n, k = 9, 12; ph = rng.uniform(0, 9)
    v = [((s*sin(a)*cos(b))*(1+.28*sin(b*3+ph)*cos(a*2+ph)), s*sin(a)*sin(b)*(1+.2*cos(b*2+ph*2)), -s*.7*cos(a)*(1+.2*sin(b*2+ph))) for a in np.linspace(.01, pi-.01, n) for b in np.linspace(0, 2*pi, k, endpoint=False)]
    return obj('rock', v, gridf(n, k, True), m, loc=loc, rot=(0, 0, ph))
def modern():
    r = empty('modern', None, (0, 0, 0)); al = mat('alu', (.45, .47, .5), .3, .9); pv = mat('pv', (.010, .022, .075), .12, coat=1)
    for i, x in enumerate((-2.6, -4.2)):
        o = empty('p', r, (x, 12.2, 1.95)); 
        for sx in (-.5, .5): box(.06, .06, 1.1, al, parent=o, loc=(sx, .2, 0))
        q = empty('t', o, (0, 0, 1.05)); q.rotation_euler = (.75, 0, 0); box(1.45, 1.0, .05, al, parent=q); 
        for a in range(4):
            for b in range(3): box(.32, .30, .02, pv, bevel=0, parent=q, loc=(-.52+a*.35, -.32+b*.32, .045))
    tube([(5.6, 14, 2), (5.6, 14, 6.6)], .035, al, 8, parent=r)
    for z in (5.4, 6.0): cyl(.09, .5, mat('plastic', (.7, .7, .7), .4), 12, parent=r, loc=(5.75, 14, z))
    red = ball(.09, mat('redled', (1, .05, .03), emit=30), 12, parent=r, loc=(5.6, 14, 6.7)); return r

# ---------- people ----------
def sailor(loc, yaw=0, coat=(.05, .055, .06), cap=True, name='a'):
    r = empty('man', None, loc); r.rotation_euler = (0, 0, yaw)
    c = mat('coat'+name, coat, .7, col2=tuple(x*1.5 for x in coat), scale=12, bump=.3); sk = mat('skin2', (.52, .29, .19), .55); bt = mat('boot', (.035, .022, .016), .4); dk = mat('capm', (.012, .016, .03), .7)
    lathe([(.02, 1.47), (.10, 1.46), (.20, 1.41), (.245, 1.30), (.235, 1.05), (.25, .85), (.30, .52), (.305, .50)], 28, c, parent=r, scale=(1, .72, 1), sub=1)
    for sx in (-1, 1): tube([(sx*.11, 0, .6), (sx*.115, 0, .1)], .085, dk, 12, parent=r); ball(.085, bt, sq=(.8, 1.5, .7), parent=r, loc=(sx*.115, -.05, .055))
    h = empty('h', r, (0, 0, 1.62)); ball(.135, sk, 24, sq=(.92, .98, 1.12), parent=h); ball(.026, sk, 12, parent=h, loc=(0, -.138, -.015))
    ball(.118, mat('beard', (.075, .035, .018), .9, bump=.8, scale=30), 20, sq=(1, .85, .85), parent=h, loc=(0, -.045, -.075))
    for sx in (-1, 1): ball(.016, mat('eyed', (.01, .008, .008), .2), 12, parent=h, loc=(sx*.05, -.122, .03)); tube([(sx*.025, -.133, .065), (sx*.08, -.112, .068)], .008, MATS['beard'], 6, parent=h)
    if cap: lathe([(.135, .03), (.14, .09), (.165, .14), (.15, .175), (.01, .185)], 24, dk, parent=h); ball(.10, MATS['black'] if 'black' in MATS else dk, 16, sq=(1, .8, .1), parent=h, loc=(0, -.115, .055))
    arms = []
    for sx in (-1, 1):
        arms.append((obj('arm', np.zeros((9*12, 3)), gridf(9, 12, True), c, parent=r), ball(.05, sk, 14, parent=r), sx)); ball(.088, c, 16, parent=r, loc=(sx*.20, 0, 1.352))
    def pose(hands, head=(0, 0)):
        h.rotation_euler = (-head[1], 0, head[0])
        for (a, b, sx), g in zip(arms, hands):
            sh = np.array([sx*.21, 0, 1.36]); g = np.array(g, float); m = (sh+g)/2+np.array([sx*.12, .06, -.12]); upd(a, tubev(bez(sh, m, g), np.linspace(.085, .058, 9), 12)); b.location = tuple(g)
    pose([(-.30, -.02, .82), (.30, -.02, .82)]); return dict(r=r, pose=pose, head=h)

# ---------- shots: each builds its set once and returns draw(t, f) ----------

def ship():
    r = empty('ship'); hu = mat('hull', (.030, .034, .040), .5, col2=(.055, .045, .038), scale=3, bump=.3); wd = mat('deckwood', (.16, .095, .05), .6, col2=(.23, .14, .075), scale=3, stretch=(9, .7, 1), bump=.4)
    wh = mat('paint', (.50, .47, .40), .6, col2=(.42, .39, .33), scale=4, bump=.2); ir = mat('iron', (.03, .032, .038), .45, .8)
    for i in range(16): box(.27, 9, .06, wd, bevel=.006, parent=r, loc=(-2.1+i*.28, -1, 0))
    for y in np.arange(-3, 3.6, .8): tube([(2.35, y, 0), (2.35, y, 1.02)], .024, ir, 8, parent=r); ball(.042, ir, 10, parent=r, loc=(2.35, y, 1.02))
    for z, a in ((1.02, .034), (.66, .016), (.34, .016)): tube([(2.35, -5, z), (2.35, 4, z)], a, wd if z > 1 else ir, 10, parent=r)
    box(.12, 9, .16, hu, parent=r, loc=(2.35, -1, -.04)); return r
# ---------- the keepers' room ----------
def room(stop=True):
    pl = mat('plaster', (.30, .27, .21), .9, col2=(.38, .345, .27), scale=1.6, bump=.4); wd = mat('wood', (.115, .062, .030), .6, col2=(.19, .108, .054), scale=3.2, stretch=(1, 9, 9), bump=.35); fl = mat('floor', (.085, .050, .028), .55, col2=(.145, .088, .048), scale=2.6, stretch=(8, .7, 1), bump=.45)
    gr = mat('dado', (.040, .085, .075), .6, col2=(.055, .105, .09), scale=4, bump=.3); ir = mat('iron', (.03, .032, .038), .45, .8); br = mat('brass', (.55, .30, .09), .28, 1); bk = mat('black', (.018, .02, .025), .4)
    for i in range(22): box(.268, 7, .05, fl, bevel=.006, loc=(-2.95+i*.275, 0, -.05))
    box(6.2, .1, 2.9, pl, loc=(0, 3.4, 0)); box(6.2, .13, .95, gr, loc=(0, 3.4, 0)); box(6.2, .18, .06, wd, loc=(0, 3.39, .95))                      # back wall
    for sx in (-1, 1):
        box(.1, 7, 2.9, pl, loc=(sx*3.05, 0, 0)); box(.13, 7, .95, gr, loc=(sx*3.05, 0, 0)); box(.18, 7, .06, wd, loc=(sx*3.04, 0, .95))
    box(6.2, 7, .08, pl, loc=(0, 0, 2.9))
    for y in (-2, 0, 2): box(6.2, .16, .18, wd, loc=(0, y, 2.74))
    d = {}
    # door in the back wall, hinged on its left
    box(1.14, .2, 2.12, wd, loc=(1.35, 3.36, 0)); box(.94, .22, 2.0, mat('void', (.02, .045, .075), emit=.8), bevel=0, loc=(1.35, 3.36, 0))
    h = d['door'] = empty('door', None, (.89, 3.24, 0))
    for i in range(5): box(.18, .05, 1.97, mat('door', (.045, .10, .085), .5, bump=.3, scale=20, col2=(.03, .075, .065)), parent=h, loc=(.095+i*.184, 0, .01))
    for z in (.4, 1.5): box(.9, .03, .1, ir, parent=h, loc=(.46, -.035, z))
    ball(.035, br, parent=h, loc=(.84, -.07, 1.0))
    # table, plates, chairs, stove
    T = empty('table', None, (-.75, .9, 0)); box(1.7, .95, .06, wd, parent=T, loc=(0, 0, .74))
    for x in (-.75, .75):
        for y in (-.38, .38): box(.08, .08, .74, wd, parent=T, loc=(x, y, 0))
    cr = mat('crock', (.62, .60, .54), .25, coat=.6); bl = mat('crockb', (.06, .12, .26), .3, coat=.6)
    for i in range(3): lathe([(.05, 0), (.12, .012), (.135, .022)], 28, cr, parent=T, loc=(-.45, .12, .80+i*.018))
    for i in range(3): lathe([(.028, 0), (.042, .03), (.046, .085)], 20, cr, cap=False, solid=.004, parent=T, loc=(-.08+.14*i, .20, .80)); tube([(.044+.03*sin(a), 0, .045+.028*cos(a)) for a in np.linspace(0, pi, 7)], .006, cr, 6, parent=T, loc=(-.08+.14*i, .20, .80))
    lathe([(.07, 0), (.10, .05), (.09, .13), (.05, .17), (.02, .19), (.018, .21)], 24, bl, parent=T, loc=(.50, .14, .80)); tube([(.09, 0, .06), (.15, 0, .10), (.17, 0, .15)], [.018, .013, .011], bl, 8, parent=T, loc=(.50, .14, .80))
    box(.40, .26, .012, mat('cloth', (.35, .33, .28), .9, bump=.4, scale=30), parent=T, loc=(-.02, -.18, .80), rot=(0, 0, .1))
    for x, y, a in ((-1.35, .02, .05), (-.55, .00, -.04), (.42, .95, pi/2)):
        c = empty('chair', None, (x, y, 0)); c.rotation_euler = (0, 0, a+pi); box(.42, .40, .035, wd, parent=c, loc=(0, 0, .44))
        for p in (-.17, .17):
            for q in (-.16, .16): tube([(p, q, 0), (p, q, .45)], .017, wd, 8, parent=c)
            tube([(p, .17, .45), (p*1.04, .22, .95)], .016, wd, 8, parent=c)
        for z in (.62, .76, .90): box(.38, .02, .07, wd, parent=c, loc=(0, .20+.02*(z-.6)/.3, z))
    # wall clock
    K = d['clock'] = empty('clock', None, (-.75, 3.30, 1.45)); box(.44, .16, .95, wd, bevel=.02, parent=K); obj('ped', [(-.27, -.1, .95), (.27, -.1, .95), (0, -.1, 1.14), (-.27, .08, .95), (.27, .08, .95), (0, .08, 1.14)], [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5), (1, 0, 3, 4)], wd, smooth=False, bevel=.01, parent=K)
    f = empty('face', K, (0, -.085, .67)); f.rotation_euler = (pi/2, 0, 0); cyl(.175, .012, br, 40, parent=f); cyl(.158, .016, mat('dial', (.72, .66, .50), .6, col2=(.62, .55, .40), scale=9), 40, parent=f)
    for i in range(12): a = i*pi/6; box(.010 if i % 3 else .018, .030, .002, bk, bevel=0, parent=f, loc=(.130*sin(a), .130*cos(a), .016), rot=(0, 0, -a))
    d['h'] = empty('hh', f, (0, 0, .020)); box(.014, .085, .003, bk, bevel=0, parent=d['h'], loc=(0, .036, 0)); d['m'] = empty('mh', f, (0, 0, .025)); box(.009, .125, .003, bk, bevel=0, parent=d['m'], loc=(0, .055, 0)); cyl(.011, .012, br, 12, parent=f, loc=(0, 0, .018))
    box(.26, .02, .36, bk, parent=K, loc=(0, -.075, .06)); P = d['pend'] = empty('pend', K, (0, -.095, .42)); tube([(0, 0, 0), (0, 0, -.26)], .005, br, 6, parent=P); cyl(.05, .012, br, 24, parent=P, loc=(0, .006, -.27), rot=(pi/2, 0, 0))
    # bunks on the left
    li = mat('linen', (.50, .47, .40), .95, col2=(.42, .39, .33), scale=8, bump=.3); bk2 = mat('blanket', (.20, .055, .045), .95, col2=(.27, .080, .06), scale=20, bump=.5); tk = mat('blanket2', (.05, .085, .12), .95, col2=(.075, .12, .16), scale=20, bump=.5)
    rng = np.random.default_rng(3)
    for j, (z0, m) in enumerate(((.38, bk2), (1.42, tk))):
        box(.95, 2.05, .10, wd, loc=(-2.48, 1.9, z0)); box(.06, 2.05, .22, wd, loc=(-2.02, 1.9, z0)); box(.86, 1.95, .14, li, bevel=.05, loc=(-2.52, 1.9, z0+.10))
        ball(.22, li, 20, sq=(1.35, .8, .42), loc=(-2.5, 2.62, z0+.30), rot=(.15, .1, .2))
        X, Y = np.meshgrid(np.linspace(-.50, .56, 46), np.linspace(-.95, .35, 54)); top = .285+.045*np.sin(X*9+Y*13)+.035*np.sin(X*21-Y*8)+.07*np.exp(-((X-.12)/.2)**2-((Y-.1)/.22)**2)+.025*np.sin(Y*31+X*5)
        ed = np.clip((X-.42)/.10, 0, 1); top = top-ed**1.3*(.32+.16*np.sin(Y*5+j)); XX = X+.05*np.sin(Y*7)*(1-ed)+.02*np.sin(Y*16)*ed
        obj('blanket', np.stack([XX, Y+.10*np.sin(X*5), top], -1).reshape(-1, 3), gridf(54, 46), m, solid=.012, sub=1, loc=(-2.52, 1.85, z0))
    for y in (.86, 2.94): box(.08, .08, 2.45, wd, loc=(-2.02, y, 0)) if y < 1 or True else None
    # pegs, right wall end: two empty, one coat
    return d
def pegs(x0, y0):   # a rail on the back wall with the one coat left
    wd = MATS['wood']; br = MATS['brass']; box(1.6, .05, .13, wd, loc=(x0, y0, 1.74))
    for i in (-1, 0, 1): tube([(x0+i*.52, y0, 1.79), (x0+i*.52, y0-.09, 1.79), (x0+i*.52, y0-.11, 1.83)], .013, br, 8); ball(.02, br, 10, loc=(x0+i*.52, y0-.11, 1.835))
    oil = mat('oilskin', (.42, .235, .030), .26, col2=(.52, .30, .045), scale=4, bump=.35, coat=.7); c = empty('coat', None, (x0+.52, y0-.11, 1.80)); n, k = 24, 48; v = []
    for i in range(n):
        u = i/(n-1); w = lerp(.035, .27, clamp(u/.14)**.55)+.055*u; dp = lerp(.03, .085, clamp(u/.2))+.02*u
        for a in np.linspace(0, 2*pi, k, endpoint=False):
            fo = 1+.12*u*sin(a*7+u*2)+.05*sin(a*13+u*5)*u; v.append((w*cos(a)*fo, dp*sin(a)*fo-.02*u, .02-1.05*u-.02*abs(cos(a))*u))
    obj('coat', v, gridf(n, k, True), oil, solid=.008, parent=c)
    for sx in (-1, 1): tube(bez((sx*.19, -.01, -.12), (sx*.33, -.03, -.35), (sx*.30, -.05, -.72), 10), np.linspace(.075, .068, 10), oil, 14, parent=c, solid=.006)
    lathe([(.09, -.10), (.10, -.03), (.075, .0)], 24, oil, cap=False, solid=.012, parent=c, scale=(1, .7, 1))
    for i in range(4): ball(.014, br, 10, sq=(1, .5, 1), parent=c, loc=(.0, -.135-.006*i, -.22-.19*i))
    tube([(0, -.095, -.10), (.005, -.125, -.4), (0, -.14, -1.0)], .006, mat('seam', (.20, .10, .015), .5), 6, parent=c)
    # sou'wester above it
    return c
# ---------- the west landing ----------
def landing(seed=8):
    n = sky(); setsky(n, STORM, cover=.36, gain=1.9); fog((.070, .115, .145), .012); rng = np.random.default_rng(seed); rk = mat('cliff', (.050, .048, .046), .85, col2=(.105, .098, .088), scale=1.7, bump=1.0, stretch=(1, 1, 2.4))
    X, Y = np.meshgrid(np.linspace(-9, 9, 130), np.linspace(-6, 7, 100)); led = 1/(1+np.exp((Y-1.75-.5*noise2(X*.9, X*.3))*7)); Z = -7+7*led+.16*noise2(X*1.1, Y*1.3)+.05*noise2(X*4, Y*4, 2)+np.clip((-Y-5.0), 0, 9)*1.0+np.clip(-X-3.4, 0, 9)*1.2*led
    fl = np.exp(-((X-.2)/2.6)**6-((Y-.1)/1.35)**6); Z = Z*(1-fl)+fl*(.02*noise2(X*4, Y*4)); obj('ledge', np.stack([X, Y, Z], -1).reshape(-1, 3), gridf(100, 130), rk)
    for _ in range(26): s = rng.uniform(.12, .42); x = rng.choice((-1, 1))*rng.uniform(2.3, 5); rock((x, rng.uniform(-2.4, 1.6), .08), s, rk, rng)
    con = mat('concrete', (.17, .165, .155), .8, col2=(.24, .23, .21), scale=3, bump=.6)
    for i in range(9): box(1.15, .36, .19, con, bevel=.02, loc=(-1.9, -1.2-.34*i, .0+.18*i))
    return n, rk
def rails(bent=True):
    ir = mat('rust', (.075, .040, .026), .55, .55, col2=(.16, .070, .030), scale=12, bump=.6); X = np.linspace(-2.6, 2.9, 60); y = 1.05
    def bend(x, z):
        k = np.exp(-((x-.75)/.85)**2) if bent else 0; return (x+.35*k*z*np.sin(x*2.2), y-.95*k*z**1.3*.8, .06+z*(1-.50*k)+.10*k*np.sin(x*8)*z)
    for x in np.arange(-2.6, 3.0, .69): tube([bend(x, z) for z in np.linspace(0, 1.05, 9)], .026, ir, 10); 
    for z, r in ((1.05, .028), (.70, .019), (.36, .019)): tube([bend(x, z) for x in X], r, ir, 10)
    # one bar torn free, curling into the air
    if bent: tube([(1.25+.55*sin(a*1.1), 1.0-.50*a*.5, .62+.30*a-.10*a*a) for a in np.linspace(0, 2.6, 24)], .019, ir, 10)
def wave(k, t):   # a curling breaker as a bent sheet: k 0..1 = how far it has risen
    nx, nu = 240, 70; X = np.linspace(-26, 26, nx); u = np.linspace(0, 1, nu); H = lerp(1.5, 10.5, k); P = []
    amp = np.exp(-(X/17)**2)*.35+.65+.05*np.sin(X*.5+t); curl = lerp(.15, 1, k)
    for i, a in enumerate(u):
        # back slope, crest, then the lip folding toward the viewer
        if a < .55: q = a/.55; y = lerp(16, 1.8, q); z = H*(q*q*(3-2*q))
        else: q = (a-.55)/.45; an = q*pi*(.70*curl+.10)*(1+.10*np.sin(X*2.3+.8)+.07*np.sin(X*5.9)); R = H*.40; y = 1.8-R*1.15*np.sin(np.minimum(an, pi*.62))*(.75+.25*curl)+(q*q)*1.4*(1-curl); z = H-R*(1-np.cos(an))*.80
        s = .16*np.sin(X*1.3+a*9+t*1.4)+.09*np.sin(X*3.1-a*17+t*2.1)+.05*np.sin(X*7.3+a*31)
        P.append(np.stack([X+.25*np.sin(a*8+X*.6), y+s*.8+.35*np.sin(X*.33+.8), z*amp+s], 1))
    return np.array(P)
def wavemat():
    m = mat('wave', (.010, .085, .100), .16, col2=(.020, .150, .165), scale=.8, bump=.5, stretch=(1, 1, .25), coat=.5); N, l = m.node_tree.nodes, m.node_tree.links
    at_ = N.new('ShaderNodeAttribute'); at_.attribute_name = 'foam'; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); old = b.inputs['Base Color'].links[0].from_socket
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.9; nz.inputs['Detail'].default_value = 7; tc = N.new('ShaderNodeTexCoord'); l.new(tc.outputs['Object'], nz.inputs['Vector'])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 1.6; ad.inputs[2].default_value = -1.25; l.new(nz.outputs[0], ad.inputs[0]); a2 = N.new('ShaderNodeMath'); a2.operation = 'ADD'; l.new(ad.outputs[0], a2.inputs[0]); l.new(at_.outputs['Fac'], a2.inputs[1])
    mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0; mr.inputs[2].default_value = .35; l.new(a2.outputs[0], mr.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(mr.outputs[0], mx.inputs[0]); l.new(old, mx.inputs[6]); fr = N.new('ShaderNodeValToRGB'); fr.color_ramp.elements[0].position = .40; fr.color_ramp.elements[1].position = .60; fr.color_ramp.elements[0].color = (.20, .36, .40, 1); fr.color_ramp.elements[1].color = (.66, .74, .76, 1); n3 = N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 3.6; n3.inputs['Detail'].default_value = 8; l.new(tc.outputs['Object'], n3.inputs['Vector']); l.new(n3.outputs[0], fr.inputs[0]); l.new(fr.outputs[0], mx.inputs[7]); l.new(mx.outputs[2], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs[3].default_value = .10; rr.inputs[4].default_value = .8; l.new(mr.outputs[0], rr.inputs[0]); l.new(rr.outputs[0], b.inputs['Roughness']); return m
