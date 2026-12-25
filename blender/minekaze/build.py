"""HY-07 MINEKAZE - original alpine rescue quadruped. Model + rig.  X=forward, Y=left, Z=up, metres."""
import bpy, bmesh, math, random
from mathutils import Vector as V, Matrix as M
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = bpy.data.collections.new("MINEKAZE"); sc.collection.children.link(COL)

# ------------------------------------------------------------------ materials
def material(name, color, metal=0., rough=.4, worn=0., grime=.35, emit=0, coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.diffuse_color = (*color, 1); m.metallic = metal; m.roughness = rough
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .12
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
        return m
    tc = n.new('ShaderNodeTexCoord')
    def noise(scale, detail=6, stretch=None):
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail
        if stretch:
            mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
            l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], t.inputs['Vector'])
        else: l.new(tc.outputs['Object'], t.inputs['Vector'])
        return t.outputs[0]
    def ramp(src, a, z, lo=0., hi=1.):
        r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value = a; r.inputs[2].default_value = z
        r.inputs[3].default_value = lo; r.inputs[4].default_value = hi; l.new(src, r.inputs[0]); return r.outputs[0]
    def mix(f, a, bcol):
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; l.new(f, x.inputs[0])
        c = [i for i in x.inputs if i.type == 'RGBA']
        for i, v in zip(c, (a, bcol)):
            if hasattr(v, 'links'): l.new(v, i)
            else: i.default_value = (*v, 1)
        return next(o for o in x.outputs if o.type == 'RGBA')
    # dirt clouds + vertical streaks
    dirt = tuple(c*.32+.012 for c in color)
    col = mix(ramp(noise(2.3, 8), .48, .78, 0, grime), color, dirt)
    col = mix(ramp(noise(5, 5, (3.5, 3.5, .35)), .56, .8, 0, grime), col, tuple(c*.45+.01 for c in color))
    rgh = ramp(noise(9, 8), .3, .7, max(.05, rough-.1), min(1, rough+.16))
    l.new(rgh, b.inputs['Roughness'])
    if worn:
        w = ramp(noise(16, 10), .62-worn*.25, .66-worn*.25)
        col = mix(w, col, (.42, .42, .41)); l.new(w, b.inputs['Metallic'])
    l.new(col, b.inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .06; bp.inputs['Distance'].default_value = .01
    l.new(noise(70, 3), bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m
P = dict(
 ivory=((.66,.65,.60),0,.36,1), teal=((.012,.125,.145),0,.32,1), coral=((.72,.105,.045),0,.38,1),
 frame=((.055,.058,.063),.75,.42,0), steel=((.34,.34,.335),1.,.33,0), chrome=((.78,.78,.78),1.,.09,0),
 bronze=((.36,.215,.09),1.,.34,0), rubber=((.014,.014,.015),0,.62,0))
MAT = {}
for k,(c,mt,r,w) in P.items():
    MAT[k] = material(k, c, mt, r, coat=.35 if w else 0, grime=.55 if w else .4)
    MAT[k+'_edge'] = material(k+'_edge', c if w else tuple(min(1,x*1.9) for x in c), mt, r, worn=.42 if w else 0)
MAT['visor'] = material('visor', (.006,.010,.012), 0, .06, coat=1., grime=.05)
MAT['glow'] = material('glow', (.12,.85,1.), emit=9)
MAT['lamp'] = material('lamp', (1.,.86,.62), emit=7)
MAT['ink'] = material('ink', (.03,.035,.04), 0, .5, grime=.1)
MAT['inkw'] = material('inkw', (.75,.75,.7), 0, .5, grime=.1)

# ------------------------------------------------------------------ geometry -> one bmesh per (bone, material)
BM = {}
def bm_of(bone, mat, bev=.008):
    k = (bone, mat, bev)
    if k not in BM: BM[k] = bmesh.new()
    return BM[k]
def add(bone, mat, verts, faces, bev=.008, groove=()):
    b = bm_of(bone, mat, bev); vs = [b.verts.new(v) for v in verts]
    fs = [b.faces.new([vs[i] for i in f]) for f in faces]
    bmesh.ops.recalc_face_normals(b, faces=fs)
    for gi, inset in groove:                    # engraved panel line
        f = [fs[i] for i in gi]
        bmesh.ops.inset_region(b, faces=f, thickness=inset, use_even_offset=True)
        bmesh.ops.inset_region(b, faces=f, thickness=.006, depth=-.012, use_even_offset=True)
        bmesh.ops.inset_region(b, faces=f, thickness=.006, depth=.012, use_even_offset=True)
def prism(bone, mat, poly, y0, y1, s=1, cham=.0, bev=.008, groove=0., taper=1., to3=None):
    """extrude an XZ polygon from y0 (inner) to y1 (outer); taper scales the outer cap"""
    n = len(poly); cx = sum(p[0] for p in poly)/n; cz = sum(p[1] for p in poly)/n
    to3 = to3 or (lambda a, z, y: V((a, y*s, z)))
    ring = lambda y, k: [to3(cx+(a-cx)*k, cz+(z-cz)*k, y) for a, z in poly]
    vs = ring(y0, 1) + ring(y1, 1 if taper == 1 else taper)
    fs = [tuple(range(n)), tuple(range(n, 2*n))] + [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    add(bone, mat, vs, fs, bev, [((1,), groove)] if groove else ())
def cyl(bone, mat, p0, p1, r, r1=None, seg=28, bev=.006):
    p0, p1 = V(p0), V(p1); d = (p1-p0).normalized(); q = d.to_track_quat('Z', 'Y'); r1 = r if r1 is None else r1
    vs = [p0+q@V((math.cos(a)*r, math.sin(a)*r, 0)) for a in [i*math.tau/seg for i in range(seg)]]
    vs += [p1+q@V((math.cos(a)*r1, math.sin(a)*r1, 0)) for a in [i*math.tau/seg for i in range(seg)]]
    add(bone, mat, vs, [tuple(range(seg)), tuple(range(seg, 2*seg))]+[(i,(i+1)%seg,seg+(i+1)%seg,seg+i) for i in range(seg)], bev)
def box(bone, mat, c, size, rot=None, bev=.008):
    c = V(c); h = V(size)/2; r = rot or M.Identity(3)
    vs = [c+r@V((x*h.x, y*h.y, z*h.z)) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
    add(bone, mat, vs, [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)], bev)
def loft(bone, mat, secs, bev=.012, groove=0., rows=None):
    """secs: [(x, [(y,z) top-centre -> bottom-centre half outline])], mirrored in Y"""
    rings = []
    for x, h in secs:
        pts = [(x if not isinstance(x, tuple) else 0, y, z) for y, z in h]
        rings.append(pts + [(a, -y, z) for a, y, z in reversed(pts) if y > 1e-6])
    n = len(rings[0]); vs = [p for r in rings for p in r]; fs = [tuple(range(n)), tuple(range(len(vs)-n, len(vs)))]
    for i in range(len(rings)-1):
        for j in range(n): fs.append((i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j))
    g = [((k,), groove) for k in range(2, len(fs)) if rows is None or (k-2) % n in rows] if groove else ()
    add(bone, mat, vs, fs, bev, g)
def hub(bone, c, r, y0, y1, s, cap='steel', bolts=8):
    """stacked rotary joint, axis Y"""
    x, z = c; P3 = lambda y: (x, y*s, z)
    cyl(bone, 'frame', P3(y0), P3(y1), r); w = y1-y0
    cyl(bone, cap, P3(y1), P3(y1+.03), r*.84); cyl(bone, 'frame', P3(y1+.03), P3(y1+.042), r*.58)
    cyl(bone, 'bronze', P3(y1+.03), P3(y1+.062), r*.34)
    for i in range(bolts):
        a = i*math.tau/bolts; q = (x+math.cos(a)*r*.71, z+math.sin(a)*r*.71)
        cyl(bone, 'chrome', (q[0], (y1+.03)*s, q[1]), (q[0], (y1+.042)*s, q[1]), r*.06, seg=6, bev=.002)
class Limb:
    """local frame of a leg segment: u = along (0..1), v = metres toward the front"""
    def __init__(s, bone, a, b, y, side):
        s.b, s.a, s.y, s.s = bone, V((a[0], a[1])), y, side
        d = V((b[0], b[1]))-s.a; s.L = d.length; s.d = d/s.L
        s.n = V((s.d.y, -s.d.x)); s.n = s.n if s.n.x > 0 else -s.n
    def at(s, u, v): return s.a+s.d*u*s.L+s.n*v
    def p3(s, u, v, y=0): q = s.at(u, v); return V((q.x, (s.y+y)*s.s, q.y))
    def plate(s, mat, prof, y0, y1, **k):
        prism(s.b, mat, [tuple(s.at(u, v)) for u, v in prof], s.y+y0, s.y+y1, s.s, **k)
    def cyl(s, mat, a, b, r, **k): cyl(s.b, mat, s.p3(*a), s.p3(*b), r, **k)
    def bolt(s, u, v, y, r=.014): cyl(s.b, 'steel', s.p3(u, v, y-.01), s.p3(u, v, y+.009), r, seg=6, bev=.002)

# ------------------------------------------------------------------ joint layout
Y = .80
F = dict(sc=(1.42,2.78), sh=(1.84,2.16), el=(1.44,1.46), wr=(1.60,.64), ba=(1.72,.17))
R = dict(hp=(-1.35,2.12), kn=(-1.00,1.42), hk=(-1.62,.78), ba=(-1.46,.17))
bones = {}      # name: (head, tail, parent, deform/ctrl)
def bone(n, h, t, p=None, conn=False): bones[n] = (V(h), V(t), p)
bone('root', (0,0,0), (0,.9,0)); bone('body', (0,0,2.2), (0,.6,2.2), 'root')
bone('chest', (.25,0,2.28), (1.75,0,2.3), 'body'); bone('pelvis', (-.35,0,2.28), (-1.6,0,2.28), 'body')
bone('waist', (-.35,0,2.28), (.25,0,2.28), 'body')
bone('neck', (1.92,0,2.45), (2.42,0,2.86), 'chest'); bone('head', (2.42,0,2.86), (3.3,0,2.76), 'neck')
bone('jaw', (2.62,0,2.66), (3.18,0,2.55), 'head')
TAIL = [V((-1.86,0,2.40))]; ang = [200,205,205,196,184,170,156,144,134]
for a in ang: TAIL.append(TAIL[-1]+V((math.cos(math.radians(a)),0,math.sin(math.radians(a))))*.30)
for i in range(len(ang)): bone(f'tail{i+1}', TAIL[i], TAIL[i+1], f'tail{i}' if i else 'pelvis')
pistons = []; legs = {}
def piston(name, pa, a, pb, b, r=.035, mat='steel'):
    a, b = V(a), V(b)
    bone('A_'+name, a, a+V((0,.05,0)), pa); bone('B_'+name, b, b+V((0,.05,0)), pb)
    bone('cyl_'+name, a, b, pa); bone('rod_'+name, b, a, pb); pistons.append(name)
    d = (b-a); L = d.length; d /= L; c, k = 'cyl_'+name, 'rod_'+name
    cyl(c, mat, a+d*.03, a+d*L*.56, r); cyl(c, 'frame', a+d*L*.53, a+d*L*.585, r*1.22); cyl(c, 'bronze', a+d*.05, a+d*.09, r*1.18)
    cyl(k, 'chrome', b-d*.02, a+d*L*.35, r*.52, seg=20)
    for bn, q in ((c, a), (k, b)): cyl(bn, 'frame', q+V((0,-r*1.1,0)), q+V((0,r*1.1,0)), r*1.15, seg=20)
    # hydraulic feed line
    side = V((0, r*1.35, 0)); cyl(c, 'rubber', a+d*.08+side, a+d*L*.54+side, r*.2, seg=10, bev=0)

for s, S in ((1,'L'), (-1,'R')):
    y3 = lambda p, y=Y: (p[0], y*s, p[1])
    for kind, J, ch, par in (('F', F, ('sh','el','wr','ba'), 'scapula_'), ('H', R, ('hp','kn','hk','ba'), None)):
        t = kind+S
        if kind == 'F': bone('scapula_'+t, y3(J['sc'], .62), y3(J['sh']), 'chest')
        a, b, c, d = (y3(J[k]) for k in ch)
        bone('upper_'+t, a, b, 'scapula_'+t if kind == 'F' else 'pelvis'); bone('lower_'+t, b, c, 'upper_'+t)
        bone('meta_'+t, c, d, 'lower_'+t)
        bone('foot_'+t, d, (d[0], d[1]+.35, d[2]), 'root'); bone('heel_'+t, d, c, 'foot_'+t)
        bone('paw_'+t, d, (d[0]+.4, d[1], d[2]), 'foot_'+t); legs[t] = ch

# ------------------------------------------------------------------ LEGS
def paw(t, bx, s, w):
    b = 'paw_'+t; y = Y
    X = lambda dx, z: (bx+dx, z)
    hub(b, (bx, .17), .088, y-.17, y+.17, s, bolts=6)
    prism(b, 'frame', [X(-.16,.03),X(.17,.03),X(.2,.10),X(.10,.20),X(-.10,.20),X(-.17,.11)], y-.15, y+.15, s)
    prism(b, 'rubber', [X(-.15,0),X(.14,0),X(.16,.035),X(-.17,.035)], y-.15, y+.15, s)
    prism(b, 'ivory', [X(-.02,.20),X(.13,.185),X(.23,.125),X(.21,.105),X(.02,.15)], y-.165, y+.165, s, groove=0)
    for i, o in enumerate((-1.5,-.5,.5,1.5)):               # broad snow paw: four splayed toes
        ln = .30-.05*(abs(o) > 1); yy = o*w/3.5; sp = o*.085
        rot = M.Rotation(sp*s, 3, 'Z'); org = V((bx+.13, (y+yy*.86)*s, 0))
        f = lambda a, z, q: org+rot@V((a, q*s, z))
        h = w/8.4
        prism(b, 'frame', [(0,.03),(ln*.8,.03),(ln*.8,.08),(0,.13)], -h*.85, h*.85, to3=f)
        prism(b, 'rubber', [(.02,0),(ln*.84,0),(ln*.92,.035),(0,.035)], -h, h, to3=f)
        prism(b, 'ivory', [(.0,.10),(.02,.165),(ln*.42,.158),(ln*.45,.075),(.03,.06)], -h, h, to3=f, bev=.012)
        prism(b, 'teal', [(ln*.50,.055),(ln*.49,.152),(ln*.78,.128),(ln*1.0,.07),(ln*.98,.045)], -h, h, to3=f, bev=.014)
        prism(b, 'steel', [(ln*.9,.055),(ln*1.0,.066),(ln*1.2,.004),(ln*1.12,.004)], -h*.28, h*.28, to3=f, bev=.004)

for s, S in ((1,'L'), (-1,'R')):
    # ===== FRONT
    t = 'F'+S; scap = 'scapula_'+t
    sc3, sh = F['sc'], F['sh']
    G = Limb(scap, sc3, sh, .70, s)
    G.plate('frame', [(-.05,-.10),(-.05,.10),(.7,.13),(1.05,.09),(1.05,-.09),(.6,-.12)], -.10, .02)
    G.plate('ivory', [(-.20,-.20),(-.27,.02),(-.12,.21),(.52,.27),(.80,.15),(.74,-.12),(.45,-.25)], .02, .13, taper=.86, groove=.035, bev=.014)
    G.plate('teal', [(-.02,-.08),(-.06,.07),(.44,.13),(.56,.03),(.42,-.12)], .12, .155, taper=.92, groove=.02)
    for u, v in ((-.12,-.10),(-.13,.09),(.55,.16),(.62,-.09)): G.bolt(u, v, .133)
    hub(scap, sh, .165, .62, .74, s)
    U = Limb('upper_'+t, sh, F['el'], Y, s)
    hub(U.b, sh, .15, Y-.05, Y+.15, s, bolts=10)
    U.plate('frame', [(-.05,-.07),(-.05,.08),(.5,.085),(1.02,.07),(1.02,-.07),(.5,-.075)], -.075, .075)
    U.plate('ivory', [(.16,.03),(.12,.17),(.30,.215),(.62,.165),(.83,.10),(.80,.02)], -.125, .125, groove=.025, bev=.016)
    U.plate('ivory', [(.20,-.12),(.17,.06),(.36,.13),(.70,.08),(.80,-.01),(.66,-.10)], .08, .165, taper=.84, groove=.025, bev=.012)
    U.plate('teal', [(.30,-.055),(.29,.04),(.42,.07),(.62,.03),(.62,-.045)], .163, .182, taper=.9)
    for i in range(4): U.plate('frame', [(.66+i*.03,-.03),(.66+i*.03,.03),(.675+i*.03,.03),(.675+i*.03,-.03)], .12, .150-i*.006, bev=.002)
    U.bolt(.25,-.07,.165); U.bolt(.26,.05,.165)
    L = Limb('lower_'+t, F['el'], F['wr'], Y, s)
    hub(L.b, F['el'], .125, Y-.15, Y+.15, s); 
    L.plate('frame', [(-.08,-.10),(-.12,-.02),(-.02,.07),(.5,.06),(1.0,.055),(1.0,-.055),(.5,-.05),(.05,-.13)], -.07, .07)
    L.plate('ivory', [(.14,.03),(.10,.12),(.26,.165),(.70,.125),(.92,.095),(.92,.02)], -.115, .115, groove=.022, bev=.016)
    L.plate('teal', [(.24,.15),(.28,.19),(.58,.165),(.66,.12),(.60,.10),(.3,.12)], -.07, .07)
    L.plate('ivory', [(.18,-.075),(.16,.05),(.30,.09),(.74,.06),(.84,-.02),(.70,-.075)], .072, .142, taper=.86, groove=.018)
    L.plate('coral', [(.30,-.03),(.30,.035),(.36,.035),(.36,-.03)], .141, .150, bev=.002)
    L.plate('frame', [(.46,-.03),(.46,.03),(.66,.02),(.66,-.03)], .139, .148, bev=.003)
    ME = Limb('meta_'+t, F['wr'], F['ba'], Y, s)
    hub(ME.b, F['wr'], .10, Y-.135, Y+.135, s)
    ME.plate('frame', [(-.1,-.06),(-.1,.06),(1,.05),(1,-.05)], -.06, .06)
    ME.plate('ivory', [(.10,.05),(.12,.115),(.40,.13),(.78,.09),(.80,.02),(.2,.0)], -.125, .125, groove=.02, bev=.014)
    ME.plate('steel', [(.2,-.09),(.2,-.03),(.72,-.03),(.66,-.075)], -.09, .09)
    paw(t, F['ba'][0], s, .42)
    # hydraulics (upper beam rear -> forearm rear etc.)
    piston('elbow_'+t, U.b, U.p3(.12,-.15,.04), L.b, L.p3(.10,-.17,.04), .046)
    piston('elbow2_'+t, U.b, U.p3(.12,-.15,-.07), L.b, L.p3(.10,-.17,-.07), .032, 'bronze')
    piston('wrist_'+t, L.b, L.p3(.30,-.10,0), ME.b, ME.p3(.34,-.105,0), .036)
    piston('scap_'+t, 'chest', (.86,.60*s,2.36), U.b, U.p3(.34,-.10,-.10), .042)
    # ===== HIND
    t = 'H'+S
    U = Limb('upper_'+t, R['hp'], R['kn'], Y, s)
    hub('pelvis', R['hp'], .20, .46, .70, s)
    hub(U.b, R['hp'], .17, Y-.08, Y+.16, s, bolts=12)
    U.plate('frame', [(-.08,-.09),(-.08,.10),(.5,.11),(1.03,.07),(1.03,-.07),(.5,-.10)], -.08, .08)
    # big thigh shell with cut-out ring around the hip hub
    U.plate('ivory', [(.27,-.27),(.24,.17),(.40,.24),(.70,.20),(.92,.10),(.90,-.02),(.62,-.20)], .075, .185, taper=.86, groove=.03, bev=.016)
    U.plate('teal', [(.36,-.17),(.35,.10),(.47,.15),(.66,.10),(.66,-.06),(.52,-.16)], .183, .208, taper=.9, groove=.018)
    U.plate('ivory', [(.18,.10),(.20,.25),(.45,.275),(.78,.20),(.92,.12),(.85,.05)], -.12, .10, groove=.03, bev=.016)
    U.plate('ivory', [(-.20,-.22),(-.32,-.02),(-.27,.16),(-.18,.20),(-.17,-.0),(-.10,-.19)], .02, .17, bev=.012)
    for u, v in ((.33,-.21),(.31,.13),(.80,.07),(.62,-.13)): U.bolt(u, v, .186)
    L = Limb('lower_'+t, R['kn'], R['hk'], Y, s)
    hub(L.b, R['kn'], .13, Y-.15, Y+.15, s)
    L.plate('frame', [(-.06,-.07),(-.08,.07),(.4,.07),(1.0,.05),(1.0,-.05),(.4,-.07)], -.07, .07)
    L.plate('ivory', [(-.16,.04),(-.10,.15),(.10,.185),(.55,.125),(.84,.08),(.84,.0),(.2,.02)], -.115, .115, groove=.022, bev=.016)
    L.plate('teal', [(-.06,.15),(-.01,.205),(.12,.21),(.36,.165),(.34,.12)], -.07, .07)
    L.plate('ivory', [(.20,-.12),(.17,.05),(.32,.09),(.70,.05),(.82,-.02),(.60,-.09)], .072, .148, taper=.86, groove=.018)
    L.plate('coral', [(.33,-.045),(.33,.035),(.38,.035),(.38,-.045)], .147, .156, bev=.002)
    ME = Limb('meta_'+t, R['hk'], R['ba'], Y, s)
    hub(ME.b, R['hk'], .11, Y-.135, Y+.135, s)
    ME.plate('frame', [(-.16,-.13),(-.22,-.05),(-.08,.06),(1,.05),(1,-.05),(.1,-.09)], -.06, .06)
    ME.plate('ivory', [(.18,.03),(.18,.095),(.40,.12),(.82,.09),(.84,.02)], -.125, .125, groove=.02, bev=.014)
    ME.plate('ivory', [(.18,-.08),(.18,.03),(.80,.03),(.74,-.05)], .062, .125, taper=.85, groove=.015)
    paw(t, R['ba'][0], s, .42)
    piston('knee_'+t, U.b, U.p3(.22,-.20,-.02), L.b, L.p3(.24,-.13,-.02), .046)
    piston('hock_'+t, L.b, L.p3(.26,-.12,.05), ME.b, ME.p3(-.10,-.13,.05), .040)
    piston('hock2_'+t, L.b, L.p3(.26,-.12,-.05), ME.b, ME.p3(-.10,-.13,-.05), .030, 'bronze')
    piston('hip_'+t, 'pelvis', (-.62,.44*s,2.02), U.b, U.p3(.50,.12,-.12), .044)
    piston('belly_'+S, 'chest', (.42,.30*s,2.02), 'pelvis', (-.62,.30*s,2.04), .040)
    piston('spine_'+S, 'chest', (.40,.20*s,2.56), 'pelvis', (-.60,.20*s,2.56), .030, 'bronze')

# ------------------------------------------------------------------ CHEST (deep keel, narrow top)
def sec(x, zt, zb, wt, wm, wb, zm=None):
    zm = zm if zm is not None else zb+(zt-zb)*.62
    return (x, [(0,zt),(wt,zt-.02),(wm*.93,zm+(zt-zm)*.52),(wm,zm),(wm*.90,zb+(zm-zb)*.42),(wb,zb+.03),(0,zb)])
loft('chest','frame',[sec(.28,2.62,1.92,.16,.34,.16),sec(.7,2.72,1.78,.2,.45,.2),sec(1.5,2.74,1.70,.2,.50,.2),sec(1.95,2.62,1.86,.16,.38,.14)])
loft('chest','ivory',[sec(.40,2.80,2.36,.15,.40,.38,2.52),sec(.80,2.93,2.34,.19,.52,.49,2.54),sec(1.35,2.95,2.36,.19,.56,.52,2.56),sec(1.80,2.84,2.40,.16,.47,.42,2.56)],
     .016, .035, rows={1,2,9,10})
loft('chest','ivory',[sec(.62,1.90,1.70,.38,.42,.15,1.84),sec(1.10,1.88,1.58,.44,.47,.17,1.80),sec(1.70,1.92,1.60,.40,.44,.15,1.82),sec(1.98,2.02,1.76,.28,.31,.10,1.94)],.014,.03,rows={3,4,7,8})
# brisket + collar
loft('chest','teal',[sec(1.86,2.50,1.86,.20,.40,.12,2.24),sec(2.08,2.40,1.94,.17,.32,.10,2.22),sec(2.17,2.30,2.04,.10,.20,.06,2.18)],.016,.03,rows={2,3,8,9})
for s in (1,-1):
    # side intake with louvres
    prism('chest','ivory',[(.50,1.98),(.44,2.30),(.60,2.36),(.66,2.27),(.62,2.08),(.70,1.98)],.40,.55,s,bev=.01)
    prism('chest','rubber',[(.60,1.96),(.58,2.34),(1.24,2.34),(1.24,1.96)],.40,.47,s)
    for i in range(7):
        z = 1.99+i*.052; box('chest','steel',(.92,.485*s,z),(.60,.075,.012),M.Rotation(-.55*s,3,'X'),.003)
    cyl('chest','frame',(2.02,.225*s,2.12),(2.115,.235*s,2.12),.072); cyl('chest','steel',(2.10,.235*s,2.12),(2.125,.235*s,2.12),.066); cyl('chest','lamp',(2.12,.235*s,2.12),(2.132,.235*s,2.12),.047)
    prism('chest','coral',[(1.02,2.60),(1.06,2.66),(1.32,2.67),(1.36,2.61)],.50,.557,s,bev=.004)
# dorsal radiator crest: swept thin fins
for i in range(9):
    x = .52+i*.135; h = .16+.13*math.sin((i+1)/10*math.pi); zb = 2.88
    for s in (1,-1):
        prism('chest','frame' if i%2 else 'teal',[(x,zb-.06),(x+.09,zb-.06),(x+.03-h*.35,zb+h),(x-.035-h*.35,zb+h-.02)],.045,.062,s,bev=.004)
box('chest','frame',(1.05,0,2.93),(1.2,.17,.05)); 
cyl('chest','bronze',(.46,0,2.96),(1.62,0,2.96),.022)
# lidar mast behind the neck
cyl('chest','frame',(1.70,0,2.80),(1.70,0,2.97),.085); cyl('chest','visor',(1.70,0,2.97),(1.70,0,3.05),.092); cyl('chest','ivory',(1.70,0,3.05),(1.70,0,3.085),.095,.07)
# ------------------------------------------------------------------ WAIST: vertebrae + bellows
for i in range(6):
    x = -.30+i*.115; r = .30-.02*abs(i-2.5)
    loft('waist','frame' if i%2 else 'steel',[sec(x-.03,2.28+r,2.28-r,.12,r*.98,.12),sec(x+.03,2.28+r,2.28-r,.12,r*.98,.12)],.01)
    prism('waist','ivory',[(x-.05,2.28+r-.02),(x+.05,2.28+r-.02),(x+.03,2.28+r+.10),(x-.07,2.28+r+.10)],-.09,.09,bev=.01)
cyl('waist','rubber',(-.55,0,2.28),(.45,0,2.28),.235)
# ------------------------------------------------------------------ PELVIS
loft('pelvis','frame',[sec(-.45,2.58,1.98,.15,.31,.14),sec(-.9,2.66,1.90,.18,.40,.16),sec(-1.6,2.60,1.94,.16,.40,.14),sec(-1.90,2.50,2.18,.10,.20,.08)])
loft('pelvis','ivory',[sec(-.50,2.72,2.38,.14,.36,.33,2.50),sec(-.90,2.80,2.36,.17,.45,.42,2.52),sec(-1.50,2.76,2.38,.16,.46,.42,2.52),sec(-1.92,2.60,2.42,.10,.25,.22,2.50)],.016,.032,rows={1,2,9,10})
loft('pelvis','teal',[sec(-.95,1.97,1.80,.26,.30,.10,1.92),sec(-1.45,2.00,1.82,.28,.32,.10,1.94),sec(-1.80,2.16,2.0,.18,.22,.08,2.1)],.014,.03,rows={3,8})
for s in (1,-1):
    for i in range(5): box('pelvis','steel',(-.62-i*.055,.405*s,2.26),(.018,.05,.20),M.Rotation(.45,3,'Y'),.003)
    prism('pelvis','coral',[(-1.10,2.57),(-1.06,2.63),(-.84,2.64),(-.86,2.58)],.38,.462,s,bev=.004)
    cyl('pelvis','frame',(-1.78,.15*s,2.36),(-1.96,.17*s,2.33),.06); cyl('pelvis','lamp',(-1.94,.168*s,2.333),(-1.965,.17*s,2.33),.04)
# winch drum on the croup
cyl('pelvis','frame',(-1.22,-.15,2.83),(-1.22,.15,2.83),.085); cyl('pelvis','coral',(-1.22,-.10,2.83),(-1.22,.10,2.83),.098)
for s in (1,-1): prism('pelvis','steel',[(-1.36,2.72),(-1.08,2.72),(-1.14,2.92),(-1.30,2.92)],.13,.155,s)
# ------------------------------------------------------------------ TAIL
for i in range(len(ang)):
    b = f'tail{i+1}'; a, z = TAIL[i], TAIL[i+1]; d = (z-a).normalized(); r = .125-.0085*i
    cyl(b,'rubber',a,z,r*.55); cyl(b,'steel',a-d*.02,a+d*.03,r*.80)
    cyl(b,'ivory' if i<6 else 'teal',a+d*.055,a+d*.245,r,r*.90,seg=10,bev=.012); cyl(b,'frame',a+d*.235,a+d*.262,r*.78)
    n = V((-d.z,0,d.x)); n = n if n.z>0 else -n
    cyl(b,'bronze',a+n*r*.72,z+n*r*.66,.012,seg=10,bev=0)
b='tail9'; e=TAIL[-1]; d=(TAIL[-1]-TAIL[-2]).normalized()
cyl(b,'frame',e-d*.03,e+d*.10,.062,.05); cyl(b,'glow',e+d*.10,e+d*.125,.040); cyl(b,'frame',e+d*.125,e+d*.20,.05,.02)
# ------------------------------------------------------------------ NECK
nd = V((.5,0,.41)).normalized()
cyl('neck','rubber',V((1.72,0,2.30)),V((2.52,0,2.90)),.165)
for i in range(5):
    p = V((1.92,0,2.45))+nd*(.02+i*.115); cyl('neck','frame' if i%2 else 'steel',p,p+nd*.05,.215-.008*i,seg=12)
for s in (1,-1): cyl('neck','bronze',(1.86,.17*s,2.55),(2.44,.15*s,3.0),.02,seg=12)
prism('neck','ivory',[(1.84,2.74),(1.94,2.82),(2.34,3.10),(2.44,3.08),(2.40,3.0),(1.98,2.66)],-.13,.13,groove=.02,bev=.014)
# ------------------------------------------------------------------ HEAD: lynx wedge, ruff, wrap-around sensor visor
hs = lambda x,zt,zb,wt,wm,wb,zm: sec(x,zt,zb,wt,wm,wb,zm)
loft('head','frame',[hs(2.42,3.02,2.66,.13,.24,.16,2.86),hs(2.80,3.02,2.66,.12,.26,.15,2.86),hs(3.18,2.84,2.66,.08,.15,.09,2.76)])
loft('head','ivory',[hs(2.40,3.13,2.95,.12,.25,.22,3.03),hs(2.62,3.17,2.94,.13,.285,.26,3.03),hs(2.86,3.11,2.925,.11,.265,.24,2.99),hs(2.99,3.02,2.915,.09,.215,.20,2.955)],.014,.022,rows={0,1,10,11})
loft('head','visor',[hs(2.66,2.99,2.83,.15,.292,.27,2.91),hs(2.88,2.97,2.825,.13,.268,.25,2.90),hs(3.06,2.93,2.82,.09,.19,.17,2.875)],.01)
loft('head','ivory',[hs(2.70,2.85,2.68,.20,.285,.20,2.77),hs(2.98,2.84,2.67,.16,.225,.17,2.76),hs(3.20,2.835,2.665,.09,.150,.12,2.76),hs(3.32,2.80,2.68,.06,.095,.07,2.75)],.014,.018,rows={2,3,8,9})
prism('head','teal',[(2.96,2.925),(3.05,2.95),(3.28,2.845),(3.345,2.79),(3.33,2.76),(3.18,2.82)],-.052,.052,bev=.012)
prism('head','rubber',[(3.31,2.79),(3.36,2.785),(3.365,2.745),(3.32,2.735)],-.04,.04)
prism('head','teal',[(2.46,3.12),(2.62,3.195),(2.90,3.12),(2.96,3.06),(2.6,3.12)],-.045,.045,bev=.01)
for s in (1,-1):
    # eyes: slim double light bars set into the visor
    for (x0,y0,x1,y1,z,h) in ((2.90,.268,3.045,.202,2.905,.011),(2.80,.288,2.875,.272,2.915,.008)):
        a, c = V((x0,y0*s,z+.012)), V((x1,y1*s,z-.012)); d = c-a
        box('head','glow',(a+c)/2,(d.length,.014,h*2),d.to_track_quat('X','Z').to_matrix(),.003)
    # layered cheek ruff
    for i,(dx,dz,L_) in enumerate(((0,0,.40),(-.10,-.07,.38),(-.19,-.155,.34))):
        prism('head','ivory' if i!=1 else 'teal',[(2.72+dx,2.90+dz),(2.78+dx,2.79+dz),(2.72+dx-L_*.55,2.66+dz*1.0),(2.72+dx-L_,2.63+dz),(2.72+dx-L_*.62,2.80+dz)],.225-.018*i,.262-.018*i+.012,s,bev=.008)
    hub('head',(2.60,2.72),.062,.15,.262,s,bolts=6)
    for i in range(3): box('head','frame',(3.13+i*.035,(.148-.016*i)*s,2.755),(.012,.03,.045),None,.002)
    # ears with whip-antenna tufts
    e = 'ear_'+('L' if s>0 else 'R'); bone(e,(2.50,.185*s,3.08),(2.40,.265*s,3.44),'head')
    tilt = M.Rotation(-.22*s,3,'X'); org = V((2.50,.185*s,3.08))
    f = lambda a,z,q: org+tilt@V((a,q*s,z))
    prism(e,'ivory',[(-.10,0),(.11,0),(.03,.22),(-.10,.37),(-.135,.16)],.02,.055,to3=f,bev=.01,groove=.02)
    prism(e,'frame',[(-.07,.0),(.09,.0),(.015,.20),(-.09,.31),(-.10,.15)],-.012,.022,to3=f,bev=.004)
    cyl(e,'steel',f(-.11,0,.02),f(.11,0,.02),.032,seg=16)
    cyl(e,'rubber',f(-.095,.33,.035),f(-.17,.56,.035),.013,.004,seg=10,bev=0)
# jaw
loft('jaw','frame',[hs(2.60,2.69,2.58,.12,.18,.14,2.64),hs(3.24,2.665,2.60,.05,.085,.06,2.64)])
loft('jaw','ivory',[hs(2.68,2.645,2.535,.17,.20,.13,2.60),hs(3.02,2.635,2.525,.12,.15,.09,2.59),hs(3.27,2.65,2.56,.055,.08,.05,2.61)],.012,.016,rows={3,8})

# ------------------------------------------------------------------ feline proportions: short low neck, broad skull
N0, H0, H1 = V((1.92,0,2.45)), V((2.42,0,2.86)), V((2.31,0,2.69))
ndn = V((-nd.z,0,nd.x)); n2 = (H1-N0).normalized(); n2n = V((-n2.z,0,n2.x)); KL = (H1-N0).length/(H0-N0).length
def neck_map(p): d = V(p)-N0; return N0+n2*d.dot(nd)*KL+n2n*d.dot(ndn)*1.12+V((0,d.y*1.2,0))
def head_map(p):
    d = V(p)-H0; ear = max(0, d.z-.27)
    return H1+V((d.x*(1.12 if d.x < .4 else 1)+(.048 if d.x >= .4 else 0) if d.x < .55 else .598+(d.x-.55)*.62, d.y*1.52, (d.z-ear)*1.42+ear*1.0))
for (bn,_,_), b in BM.items():
    m_ = neck_map if bn == 'neck' else head_map if bn in ('head','jaw') or bn[:4] == 'ear_' else None
    if m_:
        for v in b.verts: v.co = m_(v.co)
for n in list(bones):
    if n in ('head','jaw') or n[:4] == 'ear_': h,t,p = bones[n]; bones[n] = (head_map(h), head_map(t), p)
bones['neck'] = (N0, H1.copy(), 'chest')

# ------------------------------------------------------------------ armature
ad = bpy.data.armatures.new("MINEKAZE_rig"); rig = bpy.data.objects.new("MINEKAZE_rig", ad); COL.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
for n,(h,t,p) in bones.items():
    e = ad.edit_bones.new(n); e.head, e.tail = h, t
for n,(h,t,p) in bones.items():
    if p: ad.edit_bones[n].parent = ad.edit_bones[p]
    e = ad.edit_bones[n]; d = (t-h).normalized()
    e.align_roll(V((0,0,1)) if abs(d.y) > .9 else d.cross(V((0,1,0))))   # local X = world Y axis (hinge axis)
bpy.ops.object.mode_set(mode='OBJECT')
CTRL = [n for n in bones if n in('root','body','chest','pelvis','neck','head','jaw') or n[:4] in('tail','ear_','foot','heel','scap')]
g1 = ad.collections.new('Controls'); g2 = ad.collections.new('Mechanism')
for b in ad.bones: (g1 if b.name in CTRL else g2).assign(b)
g2.is_visible = False; ad.display_type = 'WIRE'; rig.show_in_front = True
pb = rig.pose.bones
def ring(name, r):
    me = bpy.data.meshes.new(name); n=32
    me.from_pydata([(math.cos(i*math.tau/n)*r, math.sin(i*math.tau/n)*r, 0) for i in range(n)], [(i,(i+1)%n) for i in range(n)], [])
    return bpy.data.objects.new(name, me)
W = {k: ring('WGT_'+k, r) for k,r in (('root',1.),('foot',1.),('body',1.))}
for n,w,sz in [('root',W['root'],2.6),('body',W['body'],1.3)]+[('foot_'+t,W['foot'],.42) for t in legs]:
    pb[n].custom_shape = w; pb[n].use_custom_shape_bone_size = False; pb[n].custom_shape_scale_xyz = (sz,)*3
for n in CTRL: pb[n].color.palette = 'THEME04' if n.endswith('R') else 'THEME01' if n.endswith('L') else 'THEME09'
for b in pb: b.rotation_mode = 'QUATERNION'
for t in legs:
    c = pb['lower_'+t].constraints.new('IK'); c.target = rig; c.subtarget = 'heel_'+t; c.chain_count = 2; c.use_tail = True
    c.iterations = 200
    lo = pb['lower_'+t]; lo.lock_ik_y = lo.lock_ik_z = True; pb['upper_'+t].lock_ik_y = True
    # IK goal is the heel bone's TAIL -> helper bone below
def track(b, target):
    c = pb[b].constraints.new('DAMPED_TRACK'); c.target = rig; c.subtarget = target; c.track_axis = 'TRACK_Y'
for t in legs: track('meta_'+t, 'foot_'+t)
for n in pistons: track('cyl_'+n, 'B_'+n); track('rod_'+n, 'A_'+n)
bpy.ops.object.mode_set(mode='EDIT')
for t in legs:
    h = ad.edit_bones['heel_'+t]; e = ad.edit_bones.new('goal_'+t); e.head = h.tail; e.tail = h.tail+V((0,.1,0)); e.parent = h
bpy.ops.object.mode_set(mode='OBJECT')
for t in legs: g2.assign(ad.bones['goal_'+t]); pb['lower_'+t].constraints[0].subtarget = 'goal_'+t
bpy.context.view_layer.update()

# ------------------------------------------------------------------ meshes -> objects
def finish(ob, bone_name):
    COL.objects.link(ob); ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = bone_name
    B = ad.bones[bone_name]; ob.matrix_parent_inverse = (B.matrix_local @ M.Translation((0, B.length, 0))).inverted()
for (bn, mt, bev), b in BM.items():
    me = bpy.data.meshes.new(f'{bn}.{mt}'); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces: f.smooth = True
    for e in b.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(28))
    b.to_mesh(me); b.free(); me.materials.append(MAT[mt])
    if mt+'_edge' in MAT: me.materials.append(MAT[mt+'_edge'])
    ob = bpy.data.objects.new(me.name, me); finish(ob, bn)
    if bev:
        m = ob.modifiers.new('Bevel','BEVEL'); m.width = bev; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(28)
        m.harden_normals = True; m.use_clamp_overlap = True
        if mt+'_edge' in MAT: m.material = 1
# markings
def text(bone_name, body, loc, size, s, mat, rotz=0, tilt=0):
    c = bpy.data.curves.new('txt','FONT'); c.body = body; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0008
    o = bpy.data.objects.new('txt', c); sc.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    # reads left-to-right when seen from that side
    r = M.Rotation(math.pi if s > 0 else 0, 4, 'Z') @ M.Rotation(math.pi/2, 4, 'X')
    me.transform(M.Translation(V(loc)) @ M.Rotation(tilt, 4, 'Y') @ r); me.materials.clear(); me.materials.append(MAT[mat])
    finish(bpy.data.objects.new('mark_'+body[:8], me), bone_name)
for s,S in ((1,'L'),(-1,'R')):
    text('scapula_F'+S,'07',(1.56,(.70+.158)*s,2.62),.15,s,'inkw')
    text('upper_H'+S,'HY-07',(-1.20,(Y+.211)*s,1.76),.085,s,'inkw')
    text('upper_H'+S,'MINEKAZE',(-1.20,(Y+.211)*s,1.70),.032,s,'inkw')
# flexible hoses: skinned between two bones
def hose(name, b0, p0, b1, p1, sag, r=.018, n=22, k=8):
    p0, p1, sag = V(p0), V(p1), V(sag); pts = [p0*(1-u)**2+(p0+p1+sag*2)*u*(1-u)+p1*u*u for u in [i/n for i in range(n+1)]]
    vs=[]; fs=[]
    for i,p in enumerate(pts):
        d = (pts[min(i+1,n)]-pts[max(i-1,0)]).normalized(); q = d.to_track_quat('Z','Y')
        vs += [p+q@V((math.cos(j*math.tau/k)*r*(1.13 if i%2 else 1), math.sin(j*math.tau/k)*r*(1.13 if i%2 else 1), 0)) for j in range(k)]
        if i: fs += [((i-1)*k+j,(i-1)*k+(j+1)%k,i*k+(j+1)%k,i*k+j) for j in range(k)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); me.materials.append(MAT['rubber']); me.polygons.foreach_set('use_smooth',[True]*len(fs))
    o = bpy.data.objects.new(name, me); COL.objects.link(o); o.parent = rig
    a, z = o.vertex_groups.new(name=b0), o.vertex_groups.new(name=b1)
    for i in range(n+1):
        u = i/n; w = u*u*(3-2*u)
        for j in range(k): a.add([i*k+j],1-w,'ADD'); z.add([i*k+j],w,'ADD')
    m = o.modifiers.new('Armature','ARMATURE'); m.object = rig
for s,S in ((1,'L'),(-1,'R')):
    for i in range(2):
        hose(f'hose_neck{i}_{S}','chest',(1.84,(.24+.05*i)*s,2.52-.07*i),'head',head_map((2.50,(.17+.02*i)*s,2.77-.04*i)),(.0,.08*s,-.10-.04*i))
        hose(f'hose_waist{i}_{S}','chest',(.40,(.30-.03*i)*s,2.36-.1*i),'pelvis',(-.58,(.30-.03*i)*s,2.38-.1*i),(0,.10*s,-.10),.02)
        hose(f'hose_hip{i}_{S}','pelvis',(-1.0,.38*s,2.30-.06*i),f'upper_H{S}',(-1.18,(.70)*s,1.86-.06*i),(.14,.0,.02))
        hose(f'hose_sh{i}_{S}','chest',(1.30,.46*s,2.02-.05*i),f'upper_F{S}',(1.62,.70*s,1.84-.06*i),(-.02,0,-.12))
rig['legs'] = list(legs)
if __name__ == '__main__':
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import stage, animate
    stage.setup(); animate.bake(rig)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'minekaze.blend'), compress=True)
    print('objects', len(COL.objects), 'faces', sum(len(o.data.polygons) for o in COL.objects if o.type=='MESH'))
