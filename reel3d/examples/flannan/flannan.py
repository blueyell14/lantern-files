"""The approved Flannan sample, shot by shot: the quality bar. python flannan.py <shot|all> <first> <last> [--step n] [--res w h] [--spp n]   (frames are global, 30 fps)"""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, HERE+'/../..')
from kit import *
from base_sets import *
FPS = 30; TL = json.load(open(HERE+'/tl.json')); ENV = json.load(open(HERE+'/mouth.json'))
def mouth(f): return ENV[min(max(f, 0), len(ENV)-1)]
W = {}
for a, b, w, k, li in TL['words']: W.setdefault((li, ''.join(c for c in w.lower() if c.isalnum())), a)
def at(li, w): return W[(li, w)]
def exterior(night=True, mod=True):
    n = sky(); island(); lh = lighthouse((0, 15.6, 1.75)); S = sea(70, 5, 7, 1.1, 8, loc=(-140, -120, -5.6)); m = modern() if mod else None
    return n, lh, S, m
def s1(cam):
    n, lh, S, m = exterior(); L = LanternMan(energy=22); B = beam((0, 15.6, 12.1)); fog((.022, .048, .080), .010)
    setsky(n, NIGHT, cover=.52); mo = moon((-13, 60, 34), 2.0)
    key = light('SUN', 1.15, (.42, .60, 1), size=.05, look=(.55, -.55, -.75)); fill = light('SUN', .22, (.35, .5, .9), size=1.2, look=(-.4, .8, -.5))
    win = light('POINT', 60, (1, .8, .5), (0, 15.6, 12.1), .3)
    def draw(t, f):
        y = lerp(6.4, 3.0, clamp(t/2.6)); d = 6.4-y; g = d/.62
        L.pose(t, loc=(float(px(y)), y, float(hgt(float(px(y)), y))+.06), yaw=-.0, walk=1, gait=g, vel=(0, -.35), hand=(-.42, -.26, 1.12), off=(.34, -.02, .88), mouth=mouth(f), blink=blinks(t), look=(0, -.05), brow=-.5, wind=.6, smile=.1)
        B.rotation_euler = (0, .03, 1.9+t*.62); setbeam(.42); setmat('lamp', emit=26); S and seatime(S, t*1.2+4)
        aim(cam, (.12+.03*sin(t*1.1), -1.05+t*.10, 2.45+.02*sin(t*1.7)), (.05, 9, 4.55-.12*t), 21, roll=.012*sin(t*.9))
    return draw
def s2(cam):
    n, lh, S, m = exterior(); L = LanternMan(energy=15); B = beam((0, 15.6, 12.1)); fog((.022, .048, .080), .010); setsky(n, NIGHT, cover=.52); moon((-13, 60, 34), 2.0)
    light('SUN', 1.15, (.42, .60, 1), size=.05, look=(.55, -.55, -.75)); light('SUN', .22, (.35, .5, .9), size=1.2, look=(-.4, .8, -.5))
    come, take = at(1, 'come'), at(1, 'take'); y = 2.6; x = float(px(y)); z = float(hgt(x, y))+.06
    def draw(t, f):
        b = ramp(t, come-.35, come+.15)*(1-ramp(t, take-.1, take+.4)); w = sin(clamp((t-come)/.9)*2*pi*1.5)*b
        up = ramp(t, take-.05, take+.75); st = 1-ramp(t, 2.3, 2.75)
        L.pose(t, loc=(x, y+.0*st, z), yaw=lerp(.10, -.22, ramp(t, come-.3, come+.4)), walk=st*.6, gait=t/.62, hand=lerp((-.42, -.30, 1.16), (-.36, -.46, 1.62), up), off=lerp((.32, -.06, .88), (.27, -.50, 1.34+.05*w), b), offcurl=lerp(.35, .30+.35*(1+w)/2, b), offrot=lerp(0, 1.4, b),
               head=(lerp(0, .16, ramp(t, come-.2, come+.3)), -.02+.05*up, .06*b), look=(0, .02), mouth=mouth(f), blink=blinks(t, (come-.45,)), brow=lerp(-.35, .5, b)-.3*up, smile=lerp(.15, .8, b), wind=.6, flamek=1+1.2*up)
        B.rotation_euler = (0, .03, 1.9+t*.62); setbeam(.40); setmat('lamp', emit=26); seatime(S, t*1.2+4); e = ramp(t, 2.2, 5.8)
        aim(cam, (x+lerp(.30, .10, e), y-lerp(3.2, 2.45, e), z+lerp(1.45, 1.52, e)), (x+lerp(-.05, -.08, e), y, z+lerp(1.36, 1.50, e)), 29, focus=lerp(3.2, 2.45, e)-.15, f=2.2)
    return draw
def s3(cam):   # the trip back: sun and moon race over the lighthouse while he stays still
    n, lh, S, m = exterior(); L = LanternMan(energy=20); B = beam((0, 15.6, 12.1)); mo = moon((0, 0, 0), 2.6); su = ball(3.6, mat('sun', (1, .72, .36), emit=26), 32); su.visible_diffuse = False
    key = light('SUN', 1, size=.04); fill = light('SUN', .3, (.5, .6, .9), size=1.2, look=(-.4, .8, -.5)); key.rotation_mode = 'QUATERNION'
    t0 = at(1, 'back')+.1; t1 = 8.05; y = 3.2; x = float(px(y)); z = float(hgt(x, y))+.06; parts = [c for c in m.children]
    def draw(t, f):
        u = clamp((t-t0)/(t1-t0)); s = ease(u)*.75+u*.25; days = s*3.0                    # three slow days and nights, under 2 a second
        a = days*2*pi; d = .5-.5*cos(a); dayk = ease(d)*(1-ramp(u, .8, 1)); fin = ramp(u, .74, 1)
        arc = (days % 1)*2*pi; sp = lambda q: (-34*cos(q), 62, 30*sin(q)+4)
        su.location = sp(arc-pi/2) if dayk > .02 else (0, 0, -90); mo.location = sp(arc+pi/2) if fin < .9 else (13, 60, 30)
        setsky(n, NIGHT, DAY, dayk*.62, spin=s*2.2, drift=s*9, cover=.47); fog(lerp((.022, .048, .080), (.32, .27, .24), dayk*.62), .010+.004*fin)
        key.data.color = lerp((.42, .60, 1), (1, .72, .45), dayk); key.data.energy = lerp(1.1, 3.2, dayk)*(1-.35*fin); ld = lerp((.55, -.55, -.75), (.9*cos(arc-pi/2)+.01, .35, -.6), dayk); key.rotation_quaternion = Vector(ld).to_track_quat('-Z', 'Y')
        g = 1-ease(clamp((u-.30)/.28)); m.scale = (1, 1, max(g, .001)); m.location = (0, 0, (1-g)*1.6); m.hide_render = g < .01
        lit = 1-ramp(u, .80, .93); B.rotation_euler = (0, .03, 1.9+t0*.62+s*5); setbeam(.36*(1-dayk*.8)*lit); setmat('lamp', emit=26*lit+.02); seatime(S, t0*1.2+4+s*14)
        tw = ramp(u, 0, .35)
        L.pose(t, loc=(x, y, z), yaw=lerp(-.22, 2.35, ramp(u, .12, .62)), hand=lerp((-.36, -.46, 1.62), (-.30, -.42, 1.86), tw), off=(.33, -.05, .90), walk=ramp(u, .55, .75), gait=(t-t0)/.55, vel=(.25*sin(u*pi), 0), head=(.35*sin(ramp(u, .05, .7)*pi), .22*sin(u*pi)), look=(.1, .1), mouth=mouth(f), blink=blinks(t), brow=.3, wind=.6+1.3*sin(u*pi), flamek=2.0+1.6*sin(u*pi), smile=.4)
        e = ease(u); q = lerp(-.10, .62, e); r = lerp(3.1, 4.6, e)
        aim(cam, (x+r*sin(q), y-r*cos(q), z+lerp(1.45, 1.0, e)), (x+lerp(.02, -.2, e), y+lerp(0, 3.4, e), z+lerp(1.62, 3.5, e)), lerp(27, 21, e))
    return draw
def s4(cam):
    n = sky(); setsky(n, NIGHT, cover=.44); fog((.020, .040, .062), .0085); r = ship(); S = sea(60, 5, 8, 1.7, 11, 1.2, loc=(-60, -150, -3.0)); L = LanternMan(energy=17); L.r.parent = r
    k = sailor((1.80, .95, .06), 2.15, name='s'); k['r'].parent = r; br = mat('brass', (.55, .30, .09), .28, 1)
    tel = empty('tel', k['r'], (.0, -.17, 1.655)); 
    for i, q in enumerate((.034, .029, .024)): c = cyl(q, .17, br, 16, parent=tel, loc=(0, -.17*(2-i), 0), rot=(pi/2, 0, 0))
    lh = lighthouse((60, 40, 5.2), 1.35, False); setmat('lamp', emit=.02)
    X, Y = np.meshgrid(np.linspace(-16, 16, 50), np.linspace(-26, 26, 70)); q = np.sqrt((X/14)**2+(Y/23)**2); Z = 9.5*(1-np.clip(q, 0, 1)**5)+1.2*noise2(X*.4, Y*.4)-4
    obj('isle', np.stack([X, Y, Z], -1).reshape(-1, 3), gridf(70, 50), mat('isle', (.020, .024, .026), .95, col2=(.032, .036, .034), scale=.6, bump=.5), loc=(60, 42, 0))
    moon((124, 112, 74), 5); light('SUN', 1.3, (.42, .60, 1), size=.05, look=(-.70, -.62, -.42)); light('SUN', .55, (.35, .5, .9), size=1.2, look=(.6, .5, -.6))
    def draw(t, f):
        u = (t-8.05)/2.6; ro = .035*sin(t*1.5); r.rotation_euler = (.016*sin(t*1.1), ro, 0); r.location = (0, 0, .16*sin(t*1.5+.6)); seatime(S, t*1.3+9)
        sweep = .16*sin(t*1.6); k['pose']([(-.055, -.50, 1.60), (.075, -.36, 1.60)], head=(sweep, .03)); tel.location = (.17*sin(sweep), -.17*cos(sweep), 1.655); tel.rotation_euler = (0, 0, sweep)
        L.pose(t, loc=(1.62, -.95, .06), yaw=lerp(-.80, 1.75, ramp(t, 9.0, 10.1)), hand=(-.36, -.40, 1.40), off=(.34, -.08, .95), head=(.35*ramp(t, 8.9, 9.4)-.1, .02), look=(.2*ramp(t, 8.8, 9.2), 0), mouth=mouth(f)*.9, blink=blinks(t, (8.7,)), brow=-.2, wind=.9, vel=(.1, .1))
        aim(cam, (lerp(-1.75, -1.35, u), lerp(-2.7, -2.2, u), 1.75+.05*sin(t*1.5)), (3.4, 1.1, 1.62), 24)
    return draw
def s5(cam):
    n = sky(); setsky(n, NIGHT, cover=.44, gain=1.25); fog((.030, .060, .092), .0050); island(False); lh = lighthouse((0, 15.6, 1.75)); S = sea(70, 5, 8, 1.7, 11, 1.2, loc=(-150, -170, -6.2)); setmat('lamp', emit=.015)
    mo = moon((7.5, 75, 33), 5.2); light('SUN', 2.6, (.42, .60, 1), size=.05, look=(-.55, .35, -.45)); light('SUN', 1.6, (.42, .60, 1), size=.05, look=(-.12, -.95, -.40))
    m = mat('steam', (.018, .02, .025), .6); w = empty('steamer', None, (-7, -24, -5.6)); lit = mat('port', (1, .6, .2), emit=9)
    v = []; 
    for i, xx in enumerate(np.linspace(-6, 6, 25)):
        b = 1.15*math.sqrt(max(1-abs(xx/6.05)**3.2, .001)); sh = .10*(xx/6)**2*6
        v += [(xx*.95, 0, -1), (xx*.97, -b*.8, -.4), (xx, -b, .9+sh), (xx, b, .9+sh), (xx*.97, b*.8, -.4)]
    obj('hull', v, gridf(25, 5, True), m, parent=w); wt = mat('paint', (.50, .47, .40), .6)
    box(3.4, 1.5, .85, wt, parent=w, loc=(-.4, 0, .85)); box(1.4, 1.3, .7, wt, parent=w, loc=(.5, 0, 1.7)); fu = lathe([(.34, 0), (.32, 2.3), (.36, 2.35)], 20, mat('funnel', (.35, .10, .04), .6), parent=w, loc=(-1, 0, 1.6))
    for x in (-3.9, 3.8): tube([(x, 0, .8), (x, 0, 5.4)], [.07, .04], m, 8, parent=w); tube([(x, 0, 5.2), (x*1.48, 0, 1.2)], .012, m, 5, parent=w)
    for i in range(6): ball(.085, lit, 10, parent=w, loc=(-1.7+i*.55, -.79, 1.28))
    pf = [ball(.5, mat('smoke', (.10, .11, .13), 1), 14) for _ in range(12)]
    def draw(t, f):
        u = (t-10.65)/2.4; w.location = (-9+u*4.2, -24, -5.3+.22*sin(t*1.5)); w.rotation_euler = (.05*sin(t*1.2), .035*sin(t*1.5), 0); seatime(S, t*1.3+9)
        for i, p in enumerate(pf):
            a = ((t*.42+i/12) % 1); p.location = (w.location[0]-1-a*7, -24+a*1.5, -1.4+w.location[2]+5.3+a*2.4+.25*sin(i*3+t)); p.scale = (.45+a*1.9,)*3
        e = ease(u)*.6+u*.4
        aim(cam, (lerp(-6.5, -3.6, e), lerp(-62, -54, e), lerp(-2.4, -1.4, e)), (lerp(-3.0, -1.6, e), 8, lerp(5.0, 6.0, e)), lerp(36, 43, e))
    return draw

def interior():
    n = sky(); setsky(n, NIGHT); fog((.02, .03, .04), .004); d = room(); return d
def s6(cam):
    d = interior(); L = LanternMan(energy=26); k = sailor((1.35, 3.9, 0), 0, coat=(.045, .05, .065), name='m'); MATS['void'].node_tree.nodes['E'].inputs[1].default_value = .0
    # outside the door: cold daylight and mist
    for o in [o for o in bpy.data.objects if o.data and getattr(o.data, 'materials', None) and MATS['void'] in list(o.data.materials)]: bpy.data.objects.remove(o)
    for o in list(bpy.data.objects):
        if o.name.startswith('box') and abs(o.location.y-3.4) < .05 and o.location.x == 0: o.hide_render = True
    pl, gr, wd = MATS['plaster'], MATS['dado'], MATS['wood']
    for x, w in ((-1.12, 3.96), (2.50, 1.30)): box(w, .1, 2.9, pl, loc=(x, 3.4, 0)); box(w, .13, .95, gr, loc=(x, 3.4, 0)); box(w, .18, .06, wd, loc=(x, 3.39, .95))
    box(.986, .1, .85, pl, bevel=0, loc=(1.355, 3.4, 2.07))
    for o in list(bpy.data.objects):
        if o.name.startswith('box') and abs(o.location.x-1.35) < .01 and abs(o.location.y-3.36) < .01: bpy.data.objects.remove(o)
    for x in (.83, 1.87): box(.10, .2, 2.12, wd, loc=(x, 3.36, 0))
    box(1.14, .2, .10, wd, loc=(1.35, 3.36, 2.03))
    bg = obj('mist', [(-3, 9, -1), (6, 9, -1), (6, 9, 5), (-3, 9, 5)], [(0, 1, 2, 3)], mat('mist', (.42, .60, .78), emit=1.5)); box(8, 6, .05, mat('g2', (.05, .06, .05), .9), loc=(1.35, 6.5, -.06))
    light('AREA', 230, (.60, .78, 1), (1.6, 6.2, 3.0), 1.4, look=(.6, 1.2, .3)); light('AREA', 60, (.40, .55, 1), (2.2, -2.5, 2.6), 2, look=(.4, 2.6, 1.2)); light('AREA', 26, (1, .62, .35), (-1.6, .2, 2.6), 1.5, look=(.6, 3, 1.2))
    t0 = 13.07; ins = at(3, 'steps')
    def draw(t, f):
        o = back((t-t0-.15)/1.0, .5) if t > t0+.15 else 0; d['door'].rotation_euler = (0, 0, -1.9*o); w = clamp((t-ins+.45)/1.7); st = (1-ramp(t, 15.4, 15.9))
        k['r'].location = (1.38, lerp(4.8, 2.75, w), .03*abs(sin(t*5))*st*(w > 0)); k['r'].rotation_euler = (0, .03*sin(t*5)*st, 0); g = .10*sin(t*5)*st; k['pose']([(-.30, -.05+g, .84), (.30, -.05-g, .84)], head=(.45*sin((t-15)*1.5), .05))
        L.pose(t, loc=(-.42, -.68, 0), yaw=lerp(.20, .62, ramp(t, t0+.45, t0+1.5)), hand=(-.12, -.52, 1.28), off=(.30, -.16, .95), head=(lerp(.0, .75, ramp(t, t0+.15, t0+.8)), .02), look=(.3*ramp(t, t0+.1, t0+.5), 0), mouth=mouth(f), blink=blinks(t, (t0+.2,)), brow=.1, wind=.12+.5*o)
        u = (t-t0)/2.96; aim(cam, (lerp(.10, .35, ease(u)), lerp(-3.3, -2.9, ease(u)), 1.45), (lerp(-.05, .06, ease(u)), 2.2, 1.32), 20); seamless = 0
    return draw
def s7(cam):
    d = interior(); L = LanternMan(energy=12); light('AREA', 26, (.38, .55, 1), (2.6, -1.5, 2.6), 1.6, look=(-1, 1.5, .8)); light('AREA', 14, (1, .62, .35), (-.4, -1.6, 2.5), 1.8, look=(-1, 1.6, .9))
    light('AREA', 16, (.45, .6, 1), (-1.2, .4, 2.6), 1.2, look=(-2.5, 2, .8)); ck = light('SPOT', 60, (1, .72, .42), (-.1, 1.3, 2.3), .12, look=(-.75, 3.3, 1.9)); ck.data.spot_size = .75
    a, b, c = at(4, 'kitchen')-.25, at(4, 'beds')-.12, at(4, 'clock')-.15; stop = at(4, 'stopped')+.12
    def draw(t, f):
        ck.data.energy = 60 if t >= c else 0
        ph = min(t, stop); sw = .20*sin(ph*2*pi*.95)*(1 if t < stop else 1); d['pend'].rotation_euler = (0, sw if t < stop else .20*sin(stop*2*pi*.95)*math.exp(-(t-stop)*2.2)*cos((t-stop)*6), 0)
        mm = 2.1+ph*.05; d['m'].rotation_euler = (0, 0, -mm); d['h'].rotation_euler = (0, 0, -4.9)
        if t < b:
            u = (t-16.03)/(b-16.03); y = lerp(1.75, 2.25, u); L.pose(t, loc=(lerp(-.35, -.75, u), 2.05, 0), yaw=lerp(.1, -.15, u), walk=.8, gait=t/.55, hand=(-.38, -.42, 1.30), off=(.32, -.12, .92), head=(-.1, -.28), look=(-.1, -.25), mouth=mouth(f), blink=blinks(t), brow=.2, wind=.1)
            e = ease(u)*.5+u*.5; aim(cam, (lerp(.55, -.05, e), lerp(-1.15, -.85, e), lerp(1.55, 1.38, e)), (lerp(-.60, -.78, e), 1.1, lerp(.98, 1.05, e)), 27)
        elif t < c:
            u = (t-b)/(c-b); L.pose(t, loc=(lerp(-.80, -.98, u), 1.78, 0), yaw=-1.35, hand=(-.30, -.56, lerp(1.25, 1.42, ease(u))), off=(.30, -.1, .92), head=(-.1, -.1), look=(0, -.1), mouth=mouth(f), blink=blinks(t), wind=.1, walk=.3*(1-u), gait=t/.6)
            aim(cam, (lerp(-.30, -.62, u), lerp(-.55, -.15, u), lerp(1.80, 1.62, u)), (-1.74, 1.95, lerp(1.0, 1.08, u)), 20)
        else:
            u = (t-c)/(20.91-c); L.pose(t, loc=(.12, 2.72, 0), yaw=2.4, hand=(-.05, -.50, 1.58), off=(.30, -.1, .92), head=(-.5, .1), look=(-.2, .1), blink=blinks(t), mouth=mouth(f), wind=.08, flamek=.8)
            e = ease(u); aim(cam, (lerp(-.30, -.60, e), lerp(1.15, 1.95, e), lerp(1.80, 1.93, e)), (-.72, 3.3, lerp(1.90, 1.96, e)), 29)
    return draw
def coatset():
    d = interior(); c = pegs(-.35, -3.2+0); return d, c
def s8(cam):
    d = interior()
    for o in list(bpy.data.objects):   # clear the wall behind the pegs
        if o.parent == d['clock'] or o == d['clock']: pass
    # use the right-hand stretch of the front wall
    wl = box(6.2, .1, 2.9, MATS['plaster'], loc=(0, -3.4, 0)); box(6.2, .13, .95, MATS['dado'], loc=(0, -3.4, 0)); box(6.2, .18, .06, MATS['wood'], loc=(0, -3.39, .95))
    R = empty('R', None, (0, 0, 0)); c = pegs(0, 3.32-6.64); grp = [o for o in bpy.data.objects if o.name.startswith(('tube', 'ball', 'box')) and o.parent is None and abs(o.location.y+3.32) < .01]
    # the rail faces +Y here
    for o in list(bpy.data.objects):
        if o.name.startswith('tube') and o.parent is None and o.data and len(o.data.vertices) and abs(o.data.vertices[0].co.y+3.32) < .05 and o.data.vertices[0].co.z > 1.7: bpy.data.objects.remove(o)
        elif o.name.startswith('ball') and o.parent is None and abs(o.location.y+3.43) < .01: bpy.data.objects.remove(o)
    br = MATS['brass']; y0 = -3.32
    for i in (-1, 0, 1): tube([(i*.52, y0, 1.79), (i*.52, y0+.09, 1.79), (i*.52, y0+.11, 1.83)], .013, br, 8); ball(.02, br, 10, loc=(i*.52, y0+.11, 1.835))
    c.location = (-.52, y0+.13, 1.80); L = LanternMan(energy=12)
    light('AREA', 30, (.38, .55, 1), (-2.4, 0, 2.6), 1.4, look=(0, -3.3, 1.2)); light('AREA', 12, (1, .62, .35), (1.6, -.6, 2.5), 1.6, look=(0, -3.3, 1.2))
    thr = at(5, 'third')
    def draw(t, f):
        u = clamp((t-20.91)/3.75); q = ramp(t, thr-.35, thr+.55); tch = ramp(t, thr+.6, thr+1.1); c.rotation_euler = (.03*sin(t*2)*tch, .075*sin((t-thr-1)*3.4)*tch*math.exp(-max(0, t-thr-1.2)*.8), pi)
        x = lerp(1.05, .52, q); L.pose(t, loc=(x, -2.45, 0), yaw=lerp(-2.35, -1.38, q), hand=lerp((-.30, -.44, 1.26), (-.16, -.48, 1.24), q), off=lerp((.30, -.12, .92), (.12, -.62, 1.28), tch), offcurl=.25, walk=.7*sin(clamp((t-thr+.35)/.9)*pi), gait=t/.5, head=(-.35, .0), look=(-.25, .0), mouth=mouth(f), blink=blinks(t, (thr+.2,)), brow=lerp(.1, -.3, q), wind=.08)
        e = ease(u); aim(cam, (lerp(.80, -.30, e), lerp(.75, .05, e), 1.52), (lerp(.35, .02, e), -3.0, lerp(1.45, 1.40, e)), lerp(25, 26, e))
    return draw

def s9(cam):
    n, rk = landing(); rails(); L = LanternMan(energy=20); S = sea(46, 4, 8, 2.4, 14, 1.3, loc=(-90, 2, -6.4), foam=(.3, 1.6, (.50, .60, .64)))
    light('SUN', 2.4, (.55, .72, .95), size=.25, look=(-.5, -.75, -.6)); light('SUN', .9, (.4, .5, .7), size=1.5, look=(.5, .7, -.6))
    def draw(t, f):
        u = (t-24.66)/2.48; seatime(S, t*1.7); k = ramp(t, 25.2, 26.1)
        L.pose(t, loc=(lerp(-.95, -.50, ramp(t, 24.66, 25.5)), .22, .02), yaw=lerp(.8, 1.25, k), walk=(1-ramp(t, 25.2, 25.6)), gait=t/.5, hand=lerp((-.36, -.42, 1.25), (-.22, -.60, 1.30), k), off=(.32, -.05, .92), head=(.15, lerp(0, -.22, k)), look=(.1, -.2*k), mouth=mouth(f), blink=blinks(t), brow=.35, wind=1.5, vel=(-.15, .2))
        e = ease(u)*.6+u*.4; aim(cam, (lerp(2.35, 1.35, e), lerp(-2.4, -2.75, e), lerp(.95, 1.18, e)), (lerp(-.10, -.18, e), 1.0, lerp(1.0, 1.08, e)), 19)
    return draw
def s10(cam):
    n, rk = landing(); rails(); L = LanternMan(energy=26); S = sea(46, 4, 8, 2.0, 13, 1.3, loc=(-90, 6, -6.2), foam=(.3, 1.6, (.50, .60, .64)))
    light('SUN', 2.2, (.55, .72, .95), size=.25, look=(-.45, -.70, -.6)); light('SUN', 2.6, (.50, .68, .9), size=.8, look=(.45, .85, .10)); bl = light('AREA', 900, (.25, .75, .8), (0, 13, 3), 9, look=(0, 3, 4)); bl.visible_camera = bl.visible_glossy = False
    w = wave(1, 0); o = obj('wave', w.reshape(-1, 3), gridf(70, 240), wavemat(), sub=1); u = np.repeat(np.linspace(0, 1, 70), 240); fo = np.clip((u-.80)/.2, 0, 1)*1.9+np.exp(-((u-.53)/.06)**2)*.6+.10
    at_ = o.data.attributes.new('foam', 'FLOAT', 'POINT'); at_.data.foreach_set('value', fo.astype('f'))
    rng = np.random.default_rng(5); ND = 900; base = np.stack([rng.uniform(-9, 9, ND), rng.uniform(0, 1, ND), rng.uniform(0, 1, ND)], 1); sz = rng.uniform(.012, .055, ND)*(1+(rng.random(ND) > .93)*1.0); vel = np.stack([rng.normal(0, .8, ND), rng.uniform(-3.6, -.8, ND), rng.uniform(-.8, 3.2, ND)], 1)
    ico = [(0, 0, 1), (.94, 0, 0), (0, .94, 0), (-.94, 0, 0), (0, -.94, 0), (0, 0, -1)]; fi = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    dv = obj('drops', np.zeros((ND*6, 3)), [tuple(i*6+a for a in g) for i in range(ND) for g in fi], mat('drop', (.55, .72, .76), .08, coat=1), sub=1); ic = np.array(ico)
    fz = at(7, 'wave')+.42; t0 = 27.14                                              # time freezes here
    def draw(t, f):
        s = min(t, fz)+(1-math.exp(-max(0, t-fz)*3))*.10+max(0, t-fz)*.012; k = ease((s-t0+.25)/(fz-t0+.35)); w = wave(k, s*.8); w[:, :, 2] -= lerp(6.5, 1.0, k); w[:, :, 1] += lerp(9, 3.6, k); upd(o, w.reshape(-1, 3))
        lip = w[62]; ix = ((base[:, 0]+26)/52*239).astype(int); a = max(0, s-t0-.55); p = lip[ix]+vel*a*.75*(.4+base[:, 1:2])+np.array([0, 0, -1.])*(1.6*a*a*base[:, 2:3]*1.0); p[:, 0] += base[:, 1]*.4; p[:, 2] = np.maximum(p[:, 2], .1); p[:, 2] -= 90*((t >= 30.62) & (p[:, 1] < .7))
        upd(dv, (p[:, None]+ic[None]*(sz*clamp(a*2))[:, None, None]).reshape(-1, 3)); seatime(S, s*1.7)
        fr = ramp(t, fz-.1, fz+.35); L.pose(s if t < fz else t*.35+fz*.65, loc=(-.25, -.15, .02), yaw=lerp(2.75, 2.45, fr), hand=lerp((-.40, -.30, 1.22), (-.38, -.46, 1.80), ramp(t, 27.9, fz)), off=(.36, -.12, .95), head=(lerp(.0, .25, fr), lerp(.10, .34, ramp(t, 27.4, 28.6))), look=(0, .2), mouth=mouth(f), blink=blinks(t), brow=.6, wind=lerp(1.6, .5, fr), vel=(0, .30*(1-fr)), flamek=lerp(1, 1.8, ramp(t, 27.9, fz)))
        if t < 30.62:
            g = ramp(t, fz-.15, 30.75); e = ramp(t, t0, fz); an = lerp(-.18, -1.12, g); r = lerp(lerp(4.4, 4.0, e), 3.9, g); cx, cy = -.25, .25
            aim(cam, (cx+r*sin(-an)*1.0, cy-r*cos(an), lerp(.72, .95, g)), (cx-.1, 1.2, lerp(2.45, 2.55, max(e*.6, g))), lerp(20, 19, g))
        else:
            v = (t-30.62)/2.36; hd = ramp(t, 31.3, 32.2)
            L.pose(t, loc=(-.25, -.15, .02), yaw=lerp(-.35, -.18, v), hand=(-.42, -.40, 1.42), off=(.32, -.10, .92), head=(lerp(.35, .0, hd), lerp(.22, -.07, hd), .03), look=(lerp(.3, 0, hd), lerp(.2, .0, hd)), mouth=mouth(f), blink=blinks(t, (31.35,)), brow=lerp(.5, -.4, hd), smile=0, wind=.25, flamek=1.1)
            aim(cam, (lerp(.35, .12, v), lerp(-2.75, -2.25, v), 1.22), (lerp(-.12, -.18, v), .4, lerp(1.92, 1.82, v)), lerp(24, 26, v))
    return draw
def s11(cam):
    draw8 = s8(cam); L = [o for o in bpy.data.objects if o.name.startswith('LM')][0]; t0 = 32.98; end = TL['dur']; coatw = at(9, 'coat'); c = [o for o in bpy.data.objects if o.name == 'coat'][0]
    lm = S8['L']; warm = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'AREA' and o.parent is None]; e0 = [o.data.energy for o in warm]; ff = lm.face.data.energy
    def draw(t, f):
        u = clamp((t-t0)/(end-t0)); out = ramp(t, end-.52, end-.30); pt = ramp(t, coatw-.55, coatw-.05)*(1-ramp(t, coatw+.45, coatw+.7)); ln = ramp(t, end-.95, end-.55)
        for o, e in zip(warm, e0): o.data.energy = e*(1-.93*out)
        lm.face.data.energy = ff*1.5*(1-out)
        lm.pose(t, loc=(.10, -2.30, 0), yaw=pi-.10+.10*u, hand=lerp((-.16, -.50, 1.37), (-.10, -.46, 1.48), ln), off=lerp((.32, -.14, 1.0), (.62, -.02, 1.38), pt), offcurl=lerp(.4, .12, pt), head=(lerp(.05, .24*0, pt)+.10*pt-.08*ln, -.02-.14*ln, .05*sin(u*4)), look=(.22*pt, -.12*ln), mouth=max(mouth(f), .35*ln*(1-out)), blink=blinks(t, (t0+.5, coatw-.6)), brow=lerp(-.15, .55, ramp(t, t0+.8, t0+1.8))-.3*ln, smile=.15, wind=.1, flamek=max(1-out, .004)*(1+.4*sin(t*31)*ln))
        c.rotation_euler = (0, .012*sin(t*1.9), pi); e = ease(u)*.6+u*.4
        aim(cam, (lerp(-.28, -.02, e), lerp(-.02, -.62, e), lerp(1.60, 1.62, e)), (lerp(-.12, .04, e), -2.4, lerp(1.47, 1.54, e)), 27, focus=lerp(2.1, 1.55, e), f=3.2)
    return draw
S8 = {}
_s8 = s8
def s8(cam):
    d = _s8(cam); S8['L'] = d.__closure__ and next(c.cell_contents for c in d.__closure__ if isinstance(c.cell_contents, LanternMan)); return d
SHOTS = [(s1, 0, 2.45), (s2, 2.45, None), (s3, None, 8.05), (s4, 8.05, 10.65), (s5, 10.65, 13.07), (s6, 13.07, 16.03), (s7, 16.03, 20.91), (s8, 20.91, 24.66), (s9, 24.66, 27.14), (s10, 27.14, 32.98), (s11, 32.98, 99)]
b0 = at(1, 'back')+.1; SHOTS[1] = (s2, 2.45, b0); SHOTS[2] = (s3, b0, 8.05)
if __name__ == '__main__':
    A = sys.argv[1:]; opt = lambda k, n, d: [int(x) for x in A[A.index(k)+1:A.index(k)+1+n]] if k in A else d
    frames = [f for x in A[0].split(',') if x for f in (range(int(x.split('-')[0]), int(x.split('-')[1])) if '-' in x else [int(x)])]
    if '--part' in A: i, n = opt('--part', 2, None); frames = frames[i::n]                 # every n-th frame, so each machine gets an equal share
    w, h = opt('--res', 2, [720, 1280]); spp = opt('--spp', 1, [10])[0]; out = A[A.index('--out')+1] if '--out' in A else HERE+'/frames'; os.makedirs(out, exist_ok=True)
    for fn, a, b in SHOTS:
        fr = [f for f in frames if round(a*FPS) <= f < round(b*FPS) and not os.path.exists(f'{out}/{f:05}.png')]
        if not fr: continue
        cam = reset(w, h, spp); t = time.time(); draw = fn(cam); print(fn.__name__, 'built', round(time.time()-t, 1), flush=True)
        for f in fr:
            t = time.time(); draw(f/FPS, f); C.scene.render.filepath = f'{out}/{f:05}.png'; bpy.ops.render.render(write_still=True); print('F', f, round(time.time()-t, 1), flush=True)
