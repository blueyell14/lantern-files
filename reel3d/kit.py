"""3D kit for The Lantern Files: materials, sky, sea, props and the Lantern Man. Blender (bpy), CPU only."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix, Euler
sin, cos, pi = math.sin, math.cos, math.pi
C = bpy.context
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(x): x = clamp(x); return x*x*x*(x*(x*6-15)+10)
def lerp(a, b, k):
    if isinstance(a, (tuple, list)): return tuple(p+(q-p)*k for p, q in zip(a, b))
    return a+(b-a)*k
def ramp(t, a, b): return ease((t-a)/(b-a))
def back(x, s=1.6): x = clamp(x)-1; return 1+x*x*((s+1)*x+s)      # overshoot and settle

def reset(w=720, h=1280, samples=10):
    for d in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.node_groups):
        for x in list(d): d.remove(x)
    MATS.clear(); s = C.scene
    s.render.engine = 'CYCLES'; c = s.cycles
    c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = False
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    for k, v in dict(denoising_quality='BALANCED', denoising_prefilter='FAST').items():
        try: setattr(c, k, v)
        except Exception as e: print(k, e)
    c.max_bounces = 3; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 2
    c.transparent_max_bounces = 10; c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 2; c.sample_clamp_direct = 12
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = w, h; s.render.resolution_percentage = 100
    s.view_settings.view_transform = 'AgX'
    try: s.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e: print(e)
    s.render.image_settings.file_format = 'PNG'
    cam = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', cam); link(o); s.camera = o
    cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24
    _fog(); return o
def link(o): C.scene.collection.objects.link(o); return o
def aim(cam, pos, look, lens=26, roll=0, focus=None, f=2.8):
    p, l = Vector(pos), Vector(look)
    cam.matrix_world = Matrix.LocRotScale(p, (l-p).to_track_quat('-Z', 'Y') @ Euler((0, 0, roll)).to_quaternion(), None)
    cam.data.lens = lens
    if focus is not None:
        cam.data.dof.use_dof = True; cam.data.dof.focus_distance = focus; cam.data.dof.aperture_fstop = f

# ---------- materials (every one fades into the same distance fog) ----------
MATS = {}
def _fog():
    g = bpy.data.node_groups.new('Fog', 'ShaderNodeTree')
    g.interface.new_socket('S', in_out='INPUT', socket_type='NodeSocketShader')
    g.interface.new_socket('O', in_out='OUTPUT', socket_type='NodeSocketShader')
    n, l = g.nodes, g.links
    i, o = n.new('NodeGroupInput'), n.new('NodeGroupOutput')
    cd = n.new('ShaderNodeCameraData'); m = n.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.name = 'dens'
    e = n.new('ShaderNodeMath'); e.operation = 'EXPONENT'; s = n.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1
    em = n.new('ShaderNodeEmission'); em.name = 'col'; mx = n.new('ShaderNodeMixShader')
    l.new(cd.outputs['View Distance'], m.inputs[0]); l.new(m.outputs[0], e.inputs[0]); l.new(e.outputs[0], s.inputs[1])
    l.new(s.outputs[0], mx.inputs[0]); l.new(i.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
def fog(col, dens):
    g = bpy.data.node_groups['Fog']; g.nodes['dens'].inputs[1].default_value = -dens
    g.nodes['col'].inputs[0].default_value = (*col, 1)
def mat(name, col=(.5, .5, .5), rough=.7, metal=0, emit=0, col2=None, scale=6, bump=0, stretch=(1, 1, 1), alpha=None,
        slope=None, sheen=0, foam=None, coat=0, fogged=True, sss=0):
    if name in MATS: return MATS[name]
    m = MATS[name] = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; out = next(x for x in n if x.type == 'OUTPUT_MATERIAL')
    if emit:
        for x in list(n):
            if x.type != 'OUTPUT_MATERIAL': n.remove(x)
        e = n.new('ShaderNodeEmission'); e.name = 'E'; e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = emit
        src = e.outputs[0]
        if alpha is not None:
            tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); mx.name = 'A'; mx.inputs[0].default_value = alpha
            l.new(tr.outputs[0], mx.inputs[1]); l.new(src, mx.inputs[2]); src = mx.outputs[0]
        l.new(src, out.inputs[0]); return m
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); I = b.inputs
    I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    if sheen: I['Sheen Weight'].default_value = sheen; I['Sheen Tint'].default_value = (.45, .6, 1, 1)
    if coat: I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .15
    if col2 or bump:
        tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
        nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 5
        l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], nz.inputs['Vector'])
        if col2:
            r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .36; r.color_ramp.elements[1].position = .64
            r.color_ramp.elements[0].color = (*col, 1); r.color_ramp.elements[1].color = (*col2, 1)
            l.new(nz.outputs[0], r.inputs[0]); cs = r.outputs[0]
            if slope or foam:
                ge = n.new('ShaderNodeNewGeometry'); sp = n.new('ShaderNodeSeparateXYZ')
                l.new(ge.outputs['Normal' if slope else 'Position'], sp.inputs[0])
                lo, hi, c3 = slope or foam
                mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = lo; mr.inputs[2].default_value = hi
                ad = n.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = (hi-lo)*2.2; l.new(nz.outputs[0], ad.inputs[0])
                ad.inputs[2].default_value = 0; a2 = n.new('ShaderNodeMath'); a2.operation = 'ADD'; l.new(sp.outputs[2], a2.inputs[0]); l.new(ad.outputs[0], a2.inputs[1])
                s2 = n.new('ShaderNodeMath'); s2.operation = 'SUBTRACT'; s2.inputs[1].default_value = (hi-lo)*1.1; l.new(a2.outputs[0], s2.inputs[0]); l.new(s2.outputs[0], mr.inputs[0])
                mc = n.new('ShaderNodeMix'); mc.data_type = 'RGBA'; l.new(mr.outputs[0], mc.inputs[0]); l.new(cs, mc.inputs[6]); mc.inputs[7].default_value = (*c3, 1); cs = mc.outputs[2]
            l.new(cs, I['Base Color'])
        if bump:
            bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .02
            l.new(nz.outputs[0], bp.inputs['Height']); l.new(bp.outputs[0], I['Normal'])
    src = b.outputs[0]
    if alpha is not None: I['Alpha'].default_value = alpha
    if fogged:
        g = n.new('ShaderNodeGroup'); g.node_tree = bpy.data.node_groups['Fog']; l.new(src, g.inputs[0]); src = g.outputs[0]
    l.new(src, out.inputs[0]); return m
def setmat(name, emit=None, alpha=None, col=None):
    n = MATS[name].node_tree.nodes
    if emit is not None: n['E'].inputs[1].default_value = emit
    if col is not None: n['E'].inputs[0].default_value = (*col, 1)
    if alpha is not None: n['A'].inputs[0].default_value = alpha

# ---------- meshes ----------
def obj(name, v, f, m=None, smooth=True, sub=0, solid=0, bevel=0, parent=None, loc=None, rot=None, scale=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], f); me.update()
    o = link(bpy.data.objects.new(name, me))
    if m: me.materials.append(m)
    if smooth: me.shade_smooth()
    if solid: k = o.modifiers.new('s', 'SOLIDIFY'); k.thickness = solid; k.offset = -1
    if bevel: k = o.modifiers.new('b', 'BEVEL'); k.width = bevel; k.segments = 2; k.limit_method = 'ANGLE'
    if sub: k = o.modifiers.new('u', 'SUBSURF'); k.levels = k.render_levels = sub
    if parent: o.parent = parent
    if loc: o.location = loc
    if rot: o.rotation_euler = rot
    if scale: o.scale = scale if hasattr(scale, '__len__') else (scale,)*3
    return o
def upd(o, v): o.data.vertices.foreach_set('co', np.asarray(v, 'f').ravel()); o.data.update()
def empty(name='e', parent=None, loc=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None)); o.parent = parent; o.location = loc; return o
def gridf(nu, nv, close=False):
    f = []
    for i in range(nu-1):
        for j in range(nv if close else nv-1):
            k = (j+1) % nv; f.append((i*nv+j, i*nv+k, (i+1)*nv+k, (i+1)*nv+j))
    return f
def lathe(prof, seg=24, m=None, cap=True, **k):
    v = [(r*cos(a), r*sin(a), z) for r, z in prof for a in np.linspace(0, 2*pi, seg, endpoint=False)]
    f = gridf(len(prof), seg, True)
    if cap: f += [tuple(range(seg))[::-1], tuple(range((len(prof)-1)*seg, len(prof)*seg))]
    return obj('lathe', v, f, m, **k)
def cyl(r, h, m=None, seg=20, r2=None, **k):
    k.setdefault('smooth', True); o = lathe([(r, 0), (r2 or r, h)], seg, m, **k)
    try: o.data.set_sharp_from_angle(angle=.7)
    except Exception: pass
    return o
def box(sx, sy, sz, m=None, bevel=.012, **k):
    x, y = sx/2, sy/2
    v = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, sz), (x, -y, sz), (x, y, sz), (-x, y, sz)]
    return obj('box', v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, smooth=False, bevel=bevel, **k)
def ball(r, m=None, seg=20, sq=(1, 1, 1), **k):
    n = seg//2+1
    prof = [(max(r*sin(a), 1e-4), -r*cos(a)) for a in np.linspace(0, pi, n)]
    v = [(p*cos(a)*sq[0], p*sin(a)*sq[1], z*sq[2]) for p, z in prof for a in np.linspace(0, 2*pi, seg, endpoint=False)]
    return obj('ball', v, gridf(n, seg, True), m, **k)
def tubev(pts, rad, seg=10):
    pts = np.asarray(pts, float); n = len(pts); rad = np.broadcast_to(rad, n)
    T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]+1e-9
    up = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0])
    v = []
    for p, t, r in zip(pts, T, rad):
        a = np.cross(t, up); a /= np.linalg.norm(a)+1e-9; b = np.cross(a, t); up = b
        for q in np.linspace(0, 2*pi, seg, endpoint=False): v.append(p+r*(a*cos(q)+b*sin(q)))
    return np.array(v)
def tube(pts, rad, m=None, seg=10, **k):
    n = len(pts); return obj('tube', tubev(pts, rad, seg), gridf(n, seg, True)+[tuple(range(seg))[::-1], tuple(range((n-1)*seg, n*seg))], m, **k)
def bez(a, b, c, n=9): return [tuple((1-t)**2*np.array(a)+2*t*(1-t)*np.array(b)+t*t*np.array(c)) for t in np.linspace(0, 1, n)]
def light(kind, energy, col=(1, 1, 1), loc=(0, 0, 0), size=.1, look=None, parent=None, **k):
    d = bpy.data.lights.new('L', kind); d.energy = energy; d.color = col
    if kind == 'AREA': d.size = size
    elif kind == 'SUN': d.angle = size
    else: d.shadow_soft_size = size
    for a, b in k.items(): setattr(d, a, b)
    o = link(bpy.data.objects.new('L', d)); o.location = loc
    if look: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y')
    if parent: o.parent = parent
    return o

# ---------- sky ----------
def sky():
    w = C.scene.world or bpy.data.worlds.new('W'); C.scene.world = w; w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links; n.clear()
    out, bg = n.new('ShaderNodeOutputWorld'), n.new('ShaderNodeBackground'); l.new(bg.outputs[0], out.inputs[0])
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.name = 'spin'; l.new(tc.outputs['Generated'], mp.inputs[0])
    sp = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'], sp.inputs[0])
    r = n.new('ShaderNodeValToRGB'); r.name = 'grad'; l.new(sp.outputs[2], r.inputs[0]); r.color_ramp.elements[0].position = .0; r.color_ramp.elements[1].position = .62
    e = r.color_ramp.elements.new(.2)
    vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 95; l.new(mp.outputs[0], vo.inputs['Vector'])
    lt = n.new('ShaderNodeMapRange'); lt.inputs[1].default_value = .10; lt.inputs[2].default_value = .02; l.new(vo.outputs['Distance'], lt.inputs[0])
    sc = n.new('ShaderNodeSeparateColor'); l.new(vo.outputs['Color'], sc.inputs[0])
    pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5; l.new(sc.outputs[0], pw.inputs[0])
    m1 = n.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; l.new(lt.outputs[0], m1.inputs[0]); l.new(pw.outputs[0], m1.inputs[1])
    st = n.new('ShaderNodeMath'); st.name = 'stars'; st.operation = 'MULTIPLY'; l.new(m1.outputs[0], st.inputs[0]); st.inputs[1].default_value = 3
    cm = n.new('ShaderNodeMapping'); cm.name = 'cloud'; cm.inputs['Scale'].default_value = (2.2, 2.2, 7); l.new(tc.outputs['Generated'], cm.inputs[0])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.4; nz.inputs['Detail'].default_value = 6; l.new(cm.outputs[0], nz.inputs['Vector'])
    cr = n.new('ShaderNodeMapRange'); cr.name = 'cover'; cr.inputs[1].default_value = .5; cr.inputs[2].default_value = .72; l.new(nz.outputs[0], cr.inputs[0])
    a = n.new('ShaderNodeMix'); a.data_type = 'RGBA'; a.blend_type = 'ADD'; a.inputs[0].default_value = 1; l.new(r.outputs[0], a.inputs[6]); l.new(st.outputs[0], a.inputs[7])
    b = n.new('ShaderNodeMix'); b.name = 'clouds'; b.data_type = 'RGBA'; l.new(cr.outputs[0], b.inputs[0]); l.new(a.outputs[2], b.inputs[6]); l.new(b.outputs[2], bg.inputs[0])
    return n
NIGHT = dict(low=(.035, .075, .13), mid=(.010, .026, .060), top=(.003, .008, .024), cloud=(.030, .050, .085), stars=3)
DAY = dict(low=(.75, .55, .42), mid=(.28, .42, .58), top=(.10, .20, .38), cloud=(.85, .72, .62), stars=0)
STORM = dict(low=(.045, .075, .095), mid=(.022, .036, .052), top=(.007, .012, .020), cloud=(.050, .070, .088), stars=0)
def setsky(n, a, b=None, k=0, spin=0, drift=0, gain=1, cover=.5):
    b = b or a; q = {x: lerp(a[x], b[x], k) for x in a}
    e = n['grad'].color_ramp.elements
    for el, x in zip(e, ('low', 'mid', 'top')): el.color = (*[c*gain for c in q[x]], 1)
    n['clouds'].inputs[7].default_value = (*[c*gain for c in q['cloud']], 1); n['stars'].inputs[1].default_value = q['stars']
    n['spin'].inputs['Rotation'].default_value = (spin*.5, spin, 0); n['cloud'].inputs['Location'].default_value = (drift, drift*.4, 0)
    n['cover'].inputs[1].default_value = cover; n['cover'].inputs[2].default_value = cover+.22
def moon(loc, r=2.2):
    m = mat('moon', (1, .93, .78), emit=3.2); N, l = m.node_tree.nodes, m.node_tree.links
    if 'mn' not in N:
        tc = N.new('ShaderNodeTexCoord'); z = N.new('ShaderNodeTexNoise'); z.name = 'mn'; z.inputs['Scale'].default_value = 1.1/r*2; z.inputs['Detail'].default_value = 6; c = N.new('ShaderNodeValToRGB')
        c.color_ramp.elements[0].position = .38; c.color_ramp.elements[1].position = .60; c.color_ramp.elements[0].color = (.40, .39, .40, 1); c.color_ramp.elements[1].color = (1, .93, .78, 1)
        l.new(tc.outputs['Object'], z.inputs['Vector']); l.new(z.outputs[0], c.inputs[0]); l.new(c.outputs[0], N['E'].inputs[0])
    o = ball(r, m, seg=32, loc=loc); o.visible_diffuse = False; return o

# ---------- sea ----------
def sea(size=60, rep=3, res=9, scale=1.0, wind=9, chop=1.1, loc=(0, 0, 0), foam=(.55, 1.1, (.55, .68, .74)), seed=2):
    me = bpy.data.meshes.new('sea'); o = link(bpy.data.objects.new('sea', me)); o.location = loc
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    k = o.modifiers.new('o', 'OCEAN'); k.geometry_mode = 'GENERATE'; k.repeat_x = k.repeat_y = rep; k.spatial_size = size; k.size = 1
    k.resolution = k.viewport_resolution = res; k.wave_scale = scale; k.wind_velocity = wind; k.choppiness = chop; k.random_seed = seed; k.wave_alignment = .3
    me.materials.append(mat('water', (.004, .022, .032), .13, col2=(.008, .045, .055), scale=.5, bump=.25, foam=foam))
    k.time = 0
    return o
def seatime(o, t): o.modifiers['o'].time = t

# ---------- lantern ----------
def lantern(parent=None):
    r = empty('lantern', parent); br = mat('brass', (.55, .30, .09), .28, 1); ir = mat('iron', (.03, .032, .038), .45, .8)
    lathe([(.062, -.33), (.07, -.325), (.07, -.30), (.055, -.285), (.055, -.275)], 20, br, parent=r)
    lathe([(.062, -.125), (.072, -.12), (.05, -.09), (.03, -.07), (.03, -.05), (.012, -.04)], 20, br, parent=r)
    g = lathe([(.044, -.275), (.056, -.23), (.056, -.17), (.044, -.125)], 20, mat('glow', (1, .55, .18), emit=1.6, alpha=.22), cap=False, parent=r); g.visible_shadow = False
    for a in (0, 1, 2, 3):
        x, y = .062*cos(a*pi/2+.78), .062*sin(a*pi/2+.78); tube([(x, y, -.30), (x*1.08, y*1.08, -.2), (x, y, -.12)], .0045, ir, 6, parent=r)
    tube([(.05*cos(a), 0, -.045+.05*sin(a)) for a in np.linspace(-.2, pi+.2, 13)], .005, ir, 6, parent=r)
    fl = lathe([(.001, -.275), (.014, -.262), (.018, -.245), (.011, -.22), (.001, -.19)], 12, mat('flame', (1, .62, .22), emit=38), parent=r); fl.visible_shadow = False
    L = light('POINT', 30, (1, .47, .15), (0, 0, -.225), .035, parent=r)
    r['e'] = 30.; return dict(root=r, light=L, flame=fl)
def flame(L, t, k=1.):
    f = 1+.05*sin(t*11.3)+.04*sin(t*17.9+1)+.03*sin(t*29)
    L['light'].data.energy = L['root']['e']*f*k; q = min(max(k, .01), 1.5); L['flame'].scale = (q**.4,)*2+(q**.5*f,); L['flame'].location[2] = -.275*(1-q**.5*f)
    if 'glow' in MATS: setmat('glow', emit=1.6*k+.01); setmat('flame', emit=38*min(k, 1.6)+.01)

# ---------- the Lantern Man ----------
SEG = 72
class LanternMan:
    def __init__(s, scale=1.0, energy=15):
        s.r = empty('LM'); s.r.scale = (scale,)*3
        cl = mat('cloak', (.018, .034, .085), .82, col2=(.030, .052, .115), scale=14, bump=.35, sheen=.7)
        cl2 = mat('cloak2', (.022, .042, .10), .8, col2=(.036, .062, .135), scale=14, bump=.35, sheen=.8)
        lin = mat('lining', (.012, .014, .024), .9); trim = mat('trim', (.45, .24, .07), .35, .9)
        sk = mat('skin', (.36, .155, .085), .5, col2=(.40, .18, .10), scale=5); s.sk = sk
        dk = mat('hair', (.022, .012, .010), .7); boot = mat('boot', (.035, .022, .016), .4)
        z = np.zeros((26*SEG, 3)); s.cloak = obj('cloak', z, gridf(26, SEG, True), cl, solid=.012, parent=s.r)
        s.cape = obj('cape', np.zeros((14*SEG, 3)), gridf(14, SEG, True), cl2, solid=.012, parent=s.r)
        s.hem = obj('hem', np.zeros((SEG*6, 3)), [(i*6+j, ((i+1) % SEG)*6+j, ((i+1) % SEG)*6+(j+1) % 6, i*6+(j+1) % 6) for i in range(SEG) for j in range(6)], trim, parent=s.r)
        s.boots = [ball(.075, boot, sq=(.85, 1.6, .8), parent=s.r) for _ in (0, 1)]
        # head
        h = s.head = empty('head', s.r)
        n, sg = 21, 32; v = []
        for a in np.linspace(0.001, pi-.001, n):
            for b in np.linspace(0, 2*pi, sg, endpoint=False):
                zz = -cos(a); x, y = sin(a)*cos(b), sin(a)*sin(b)
                j = 1-.30*clamp(-zz)**1.4; v.append((x*.150*j, y*.150*(1-.12*clamp(-zz))-(.012*clamp(-zz) if y < 0 else 0), zz*.195))
        obj('face', v, gridf(n, sg, True), sk, parent=h)
        # cowl under the hood, so the face sits in shadow like the old art
        s._hood(h, cl2, lin)
        s.eyes = []; wh = mat('eye', (.92, .84, .66), .18, coat=1); ir = mat('iris', (.16, .060, .018), .2, coat=1); pu = mat('pupil', (.004, .003, .003), .1, coat=1)
        gl = mat('glint', (1, .85, .6), emit=6)
        for sx in (-1, 1):
            e = empty('eye', h, (sx*.056, -.112, .030)); ball(.037, wh, 24, parent=e)
            ball(.0215, ir, 20, sq=(1, .45, 1), parent=e, loc=(0, -.0305, 0)); ball(.0115, pu, 16, sq=(1, .45, 1), parent=e, loc=(0, -.0385, 0))
            g = ball(.0042, gl, 10, parent=e, loc=(-.008, -.042, .009)); g.visible_diffuse = False
            lids = []
            for top in (1, -1):
                hv = [(.0405*sin(a)*cos(b), .0405*sin(a)*sin(b), .0405*cos(a)*top) for a in np.linspace(.001, pi/2, 9) for b in np.linspace(0, 2*pi, 24, endpoint=False)]
                lids.append(obj('lid', hv, gridf(9, 24, True), sk, solid=.002, parent=h, loc=(sx*.056, -.112, .030)))
            br = tube([(sx*.022, -.150, .077), (sx*.054, -.149, .090), (sx*.092, -.126, .090)], [.0115, .0125, .006], dk, 8, sub=1, parent=empty('brow', h))
            s.eyes.append((e, lids, br.parent))
        ball(.024, sk, 16, sq=(.95, 1.05, .85), parent=h, loc=(0, -.158, -.028)); tube([(0, -.142, .035), (0, -.156, .005), (0, -.162, -.026)], [.010, .014, .018], sk, 10, sub=1, parent=h)
        for sx in (-1, 1): ball(.0125, sk, 12, parent=h, loc=(sx*.014, -.149, -.034))
        s.mouth = ball(.032, mat('mouth', (.035, .006, .006), .5), 20, sq=(1, .35, 1), parent=h)
        lip = mat('lip', (.27, .085, .055), .45)
        s.lips = obj('lips', np.zeros((24*8, 3)), [(i*8+j, ((i+1) % 24)*8+j, ((i+1) % 24)*8+(j+1) % 8, i*8+(j+1) % 8) for i in range(24) for j in range(8)], lip, parent=h)
        ball(.032, sk, 16, sq=(1.3, .6, .7), parent=h, loc=(0, -.098, -.150))
        # arms
        s.arm = [obj('sleeve', np.zeros((12*18, 3)), gridf(12, 18, True), cl2, solid=.008, parent=s.r) for _ in (0, 1)]
        s.hand = [s._hand(sk, sx) for sx in (-1, 1)]
        ball(.028, trim, 16, sq=(1, .5, 1), parent=s.r, loc=(0, -.262, 1.335))
        s.face = light('AREA', 1.6, (1, .66, .40), (-.25, -.75, 1.45), .35, look=(0, -.1, 1.70), parent=s.r)
        s.lan = lantern(s.r); s.lan['root']['e'] = float(energy)
    def _hood(s, h, m, lin):
        n = 20; v = []
        for i in range(n):
            u = i/(n-1); w = u
            rx = .186*(1+.16*sin(min(w*2.2, 1)*pi*.8))*math.sqrt(max(1-w**2.6, .000004)); rz = .232*(.95+.20*sin(min(w*1.9, 1)*pi*.72))*math.sqrt(max(1-w**2.4, .000004))
            cy = -.135+.38*w; cz = .012-.13*w**2.2+.03*sin(w*pi)
            for b in np.linspace(0, 2*pi, 40, endpoint=False):
                x, zz = cos(b), sin(b); pk = 1+.13*max(zz, 0)**6
                fr = (.015*max(zz, 0)-.055*max(-zz, 0))*(1-w)**2                      # brim leans forward at the top
                fold = 1+.018*sin(b*9+w*6)*w
                v.append((x*rx*fold, cy-fr, cz+zz*rz*pk*fold))
        o = obj('hood', v, gridf(n, 40, True), m, solid=.016, sub=1, parent=h); o.data.materials.append(lin)
        o.modifiers['s'].material_offset = 1
        rim = np.array(v[:40]); pts = np.vstack([rim, rim[:1]])
        obj('rim', tubev(pts, .009, 8), gridf(41, 8, True), MATS['trim'], parent=h)
    def _hand(s, sk, sx):
        r = empty('hand', s.r); r.rotation_mode = 'QUATERNION'
        ball(.042, sk, 16, sq=(.62, .9, 1.05), parent=r)
        f = []
        for i in range(4):
            y = -.030+i*.019; e = empty('f', r, (0, y, -.030)); L = (.050, .058, .055, .044)[i]
            tube([(0, 0, 0), (sx*-.004, 0, -L*.5), (sx*-.010, 0, -L)], [.0125, .0118, .0095], sk, 8, sub=1, parent=e)
            e2 = empty('f2', e, (sx*-.010, 0, -L)); tube([(0, 0, .004), (0, 0, -L*.4), (0, 0, -L*.62)], [.0105, .0100, .006], sk, 8, sub=1, parent=e2); f.append((e, e2))
        th = empty('th', r, (0, -.034, .012)); tube([(0, 0, 0), (0, -.022, -.022), (0, -.026, -.050)], [.0135, .0125, .008], sk, 8, sub=1, parent=th)
        return dict(r=r, f=f, th=th, sx=sx)
    def pose(s, t, loc=(0, 0, 0), yaw=0, walk=0., gait=0., vel=(0, 0), lean=0, head=(0, 0, 0), look=(0, 0), hand=(-.36, -.30, 1.02), off=(.30, -.10, .86),
             offcurl=.5, offrot=0, mouth=0., blink=0., brow=0., smile=.3, wind=.35, swing=None, flamek=1., crouch=0.):
        """walk 0-1, gait = phase in steps, vel = local cloth drag, head = (yaw, pitch, roll), hand/off = targets in local space."""
        head = tuple(head)+(0,)*(3-len(head))
        bob = walk*.028*abs(sin(gait*pi))-crouch; swayx = walk*.022*sin(gait*pi)
        s.r.location = (loc[0], loc[1], loc[2]); s.r.rotation_euler = (lean, 0, yaw)
        th = np.linspace(0, 2*pi, SEG, endpoint=False)
        def sheet(n, prof, folds, amp, drag, ph):
            out = []
            for i in range(n):
                u = i/(n-1); rx, ry, z = prof(u); w = u**1.6
                fl = wind*(.035*np.sin(th*2+t*2.3+u*3+ph)+.018*np.sin(th*5-t*3.7+u*5))*w
                r = 1+amp*w*(np.sin(th*folds+.6*np.sin(t*.9+th)+ph)*.6+.4*np.sin(th*(folds*2-3)+1.3*ph))+fl
                kick = walk*.075*w*np.maximum(0, -np.sin(th))**3*np.where(np.cos(th)*sin(gait*pi) > 0, 1, .15)*abs(sin(gait*pi))
                out.append(np.stack([np.cos(th)*rx*r+swayx*(1-u*.4)-vel[0]*w*drag+wind*.05*w*sin(t*1.7+u*2), np.sin(th)*ry*r-kick+.02*u-vel[1]*w*drag, np.full(SEG, z+bob*(1-.7*u))+.010*w*np.sin(th*3+t*2)*wind], 1))
            return np.vstack(out)
        def pc(u):
            z = 1.40-1.365*u; sh = clamp(u/.10); r = .10+.17*math.sqrt(sh*(2-sh)); r += .055*(u-.1)*(u > .1)+.20*max(0, u-.35)**1.35*1.5
            return r*1.10, r*.84, z
        def pk(u):
            z = 1.455-.42*u**1.15; r = .115+.185*math.sqrt(clamp(u*2.1)*(2-clamp(u*2.1)))+.045*u; return r*1.16, r*.90, z
        cv = sheet(26, pc, 11, .105, .30, 0); upd(s.cloak, cv); upd(s.cape, sheet(14, pk, 9, .060, .10, 1.7))
        ring = cv[-SEG:]; ang = np.linspace(0, 2*pi, 6, endpoint=False)
        cen = ring.mean(0); rad = ring-cen; rad[:, 2] = 0; rad /= np.linalg.norm(rad, axis=1)[:, None]
        upd(s.hem, (ring[:, None]+.010*(rad[:, None]*np.cos(ang)[None, :, None]+np.array([0, 0, 1.])*np.sin(ang)[None, :, None])).reshape(-1, 3))
        for i, b in enumerate(s.boots):
            q = sin(gait*pi+i*pi); c = cos(gait*pi+i*pi); b.location = ((-.10, .10)[i], -.16-walk*.20*q, .062+walk*.07*max(0, c)); b.rotation_euler = (walk*-.35*max(0, c), 0, 0)
        # head: follows the body with its own small life
        s.head.location = (swayx, -.035-.02*lean, 1.675+bob); s.head.scale = (1.22,)*3
        s.head.rotation_euler = (-head[1]+.012*sin(t*1.3), head[2]+walk*.03*sin(gait*pi), head[0]+.015*sin(t*.8))
        for e, lids, br in s.eyes:
            e.rotation_euler = (look[1]*-1, 0, look[0])
            up, lo = lerp(.42, -.10, blink)-.10*clamp(-brow), lerp(.62, .12, blink)-.12*smile
            lids[0].rotation_euler = (up*-1+look[1]*-.4, 0, 0) if False else (-(pi/2-.95)+lerp(0, 1.02, blink)+.12*clamp(-brow)-look[1]*.3-.1, 0, 0)
            lids[1].rotation_euler = ((pi/2-.86)-lerp(0, .52, blink)-.10*smile, 0, 0)
            br.location = (0, 0, .012*brow-.004*blink); 
        s.eyes[0][2].rotation_euler = (0, .10*brow, 0); s.eyes[1][2].rotation_euler = (0, -.10*brow, 0)
        # mouth
        o = clamp(mouth); wd = .037+.007*smile-.006*o; hh = .0025+.016*o; mz = -.093-.006*o
        s.mouth.location = (0, -.1275, mz); s.mouth.scale = (wd/.032, 1, hh/.032)
        a = np.linspace(0, 2*pi, 24, endpoint=False); L = []
        for q in a:
            x = wd*1.02*cos(q); zc = mz+(hh+.003)*sin(q)+.10*smile*x*x/.04*1.6; y = -.1405+x*x*4.0
            rr = .0042*(1+.35*(sin(q) < 0)); nx, nz = cos(q), sin(q)
            for j in np.linspace(0, 2*pi, 8, endpoint=False): L.append((x+rr*cos(j)*nx, y+rr*sin(j), zc+rr*cos(j)*nz))
        upd(s.lips, L)
        # arms
        for i, (hnd, tgt) in enumerate(zip(s.hand, (hand, off))):
            sx = (-1, 1)[i]; sh = np.array([sx*.23+swayx, -.02, 1.33+bob]); tg = np.array(tgt, float)+(0, 0, bob*.6)
            mid = (sh+tg)/2+np.array([sx*.12, .05, -.13]); P = np.array(bez(sh, mid, tg, 12)); u = np.linspace(0, 1, 12)
            rad = .082-.030*np.sin(u*pi*.55)+.055*u**3; end = P[-1]-(P[-1]-P[-2])*.6; P[-1] = end
            upd(s.arm[i], tubev(P, rad, 18)); d = Vector(P[-1]-P[-3]).normalized()
            hnd['r'].location = tuple(tg)
            if i == 0:   # lantern hand: fist over the ring
                hnd['r'].rotation_quaternion = Euler((0, 0, .15)).to_quaternion()
                for e, e2 in hnd['f']: e.rotation_euler = (0, -1.15, 0); e2.rotation_euler = (0, -1.9, 0)
            else:
                hnd['r'].rotation_quaternion = d.to_track_quat('-Z', 'Y') @ Euler((0, 0, offrot)).to_quaternion()
                for k, (e, e2) in enumerate(hnd['f']):
                    c = clamp(offcurl+.08*k*offcurl); e.rotation_euler = ((k-1.5)*.10*(1-c), .9*c, 0); e2.rotation_euler = (0, 1.5*c+.1, 0)
        sw = swing if swing is not None else (.10*walk*sin(gait*pi+.6)+.035*sin(t*2.1), .08*walk*sin(gait*2*pi)+.02*sin(t*1.7))
        s.lan['root'].location = (hand[0]-.022, hand[1], hand[2]+bob*.6-.043); s.lan['root'].rotation_euler = (sw[1]-lean, sw[0], .4)
        flame(s.lan, t, flamek)
def blinks(t, times=()):
    b = 0
    for x in list(times)+[1.7+3.1*i+.7*sin(i*5) for i in range(20)]: b = max(b, 1-abs(t-x)/.085)
    return clamp(b)
