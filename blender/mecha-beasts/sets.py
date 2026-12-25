"""カットごとの背景セット：格納庫・前線基地・砂漠の戦場・夜の市街・海中"""
from military import *


def begin(theme):
    c = bpy.data.collections.new("ENV"); bpy.context.scene.collection.children.link(c); ENV[0] = c; basics(theme); return c


# ------------------------------------------------------------------ 船・潜水艦・廃墟
def k_ship(p, m="steelp", m2="iron", L=90.0):
    """灰色の軍艦（架空の形）。前 = -X、喫水線 = z 0"""
    X = A(0, .06, .2, .5, .8, 1.0) * L - L / 2; S = Loft(X, [[(0, t), (w * .98, t), (w, t - .2), (w * .82, 0), (w * .45, -4), (0, -5)] for w, t in zip((.1, 1.7, 4.6, 6.2, 6.0, 5.2), (8.0, 7.2, 6.0, 5.0, 4.7, 4.7))], .0); p.skin(S, X[0], X[-1], -5, 5, m, 60, 41, cap=True)
    p.box((-6, 0, 7.6), (24, 9.0, 5.2), m, bev=.1, taper=.86); p.box((-12, 0, 11.4), (10, 7.4, 3.0), m, bev=.1, taper=.84); p.box((-13.2, 0, 12.0), (8.4, 7.3, .7), "winglass", taper=.98); p.box((16, 0, 7.2), (14, 8.6, 4.6), m, bev=.1, taper=.9); p.box((5.5, 0, 8.6), (5, 4.4, 6.0), m, taper=.75); p.box((5.5, 0, 11.8), (3.6, 3.2, .7), m2)
    for x, h in ((-9, 13.5), (13, 10.5)): p.box((x, 0, h + 3), (1.3, 1.3, 8), m, taper=.35); [p.box((x, 0, h + z), (.25, w, .2), m) for z, w in ((3, 6), (4.6, 4.6), (6, 2.6))]; p.cyl((x, 0, h + 6), (x, 0, h + 12), .07, m2); p.box((x - 1.2, 0, h + 4.0), (.3, 2.6, 1.1), m)
    for x, z in ((-27, 5.6), (30, 4.9)): p.lathe([(2.0, 0), (2.0, .5), (1.8, .6)], (x, 0, z), (0, 0, 1), m, 24); p.prism([(-2.2, .3), (-1.6, 2.1), (1.9, 2.2), (2.3, .3)], 3.0, trans((x, 1.5, z + .3)) @ rot("X", 90), m, .1); k = -1 if x < 0 else 1; p.cyl((x + k * 1.6, 0, z + 1.6), (x + k * 7.5, 0, z + 2.6), .16, m2)
    for s in (-1, 1):
        for x in np.linspace(-20, 24, 6): p.box((x, s * 5.0, 6.3), (1.6, .8, .8), m2 if int(x) % 2 else m)
        for x in np.linspace(-40, 42, 42): w = float(np.interp(x, X, (.1, 1.7, 4.6, 6.2, 6.0, 5.2))) * .97; z = float(np.interp(x, X, (8.0, 7.2, 6.0, 5.0, 4.7, 4.7))); p.cyl((x, s * w, z), (x, s * w, z + 1.0), .035, m, 5)
def k_sub(p, L=70.0):
    pr = [(.01, 0), (1.6, .5), (2.8, 1.8), (3.6, 4.0), (4.0, 7.5), (4.05, 12), (4.05, 46), (3.8, 52), (2.9, 60), (1.5, 67), (.5, 70), (.01, 70.4)]; p.lathe(pr, (-L / 2, 0, 0), (1, 0, 0), "hull", 56); p.box((2, 0, 3.7), (34, 3.4, .8), "hull", bev=.2, taper=.9)
    p.prism([(-2.6, 3.4), (-2.2, 8.4), (4.2, 8.4), (5.4, 3.4)], 1.7, trans((-12, .85, 0)) @ rot("X", 90), "hull", .3); [p.cyl((-11 + 1.2 * i, 0, 8), (-11 + 1.2 * i, 0, 9.6 + .8 * (i % 2)), .16, "hull") for i in range(4)]
    for s in (-1, 1): p.box((-11.5, s * 2.6, 6.8), (2.2, 3.8, .22), "hull", bev=.06); p.box((30.5, s * 3.6, 0), (3.2, 4.6, .3), "hull", bev=.08); p.box((30.5, 0, s * 3.6), (3.2, .3, 4.6), "hull", bev=.08)
    for i in range(7): p.box((35.2, 1.6 * math.cos(i * .9), 1.6 * math.sin(i * .9)), (.25, .75, 2.8), "bronze", rot("X", math.degrees(i * .9) - 90) @ rot("Z", 35), .04)
    for i in range(8): x = -8 + 4.2 * i; [p.cyl((x, s * .8, 4.05), (x, s * .8, 4.14), .62, "hull", 24) for s in (-1, 1)]
def ruin(x, y, rz, w=14, fl=3, seed=0, m="concd", d=9):
    """壊れた建物。階ごとに柱・壁・床を抜いていく"""
    r = np.random.default_rng(seed); p = Part("ruin%d" % seed); del PARTS[p.name]; n = int(w / 2.4); H = 3.2
    top = np.clip(fl * H * (.72 + .45 * np.cumsum(r.normal(0, .32, n * 2 + 1))), H * .9, fl * H)
    for sd, (y0, cnt) in enumerate(((0, n), (d, n))):
        for i in range(cnt):
            for f in range(fl):
                x0 = -w / 2 + (i + .5) * w / n; z = f * H; hh = top[i]
                if z > hh: continue
                k = min(1, (hh - z) / H); p.box((x0 - w / n / 2, y0, z + H * k / 2), (.45, .45, H * k), m, bev=.03)
                if k > .9: p.box((x0, y0, z + H - .25), (w / n, .4, .5), m, bev=.03)
                if r.random() < .82: p.box((x0, y0, z + .5), (w / n - .4, .22, 1.0 * min(1, k * 2)), m, rot("Y", r.normal(0, 1)), .02)
                if r.random() < .35 and k > .9: p.box((x0, y0 + .03, z + 1.9), (w / n - .5, .18, 1.9), m, bev=.02)
    for f in range(1, fl + 1):
        a, b = r.uniform(-w / 2, 0), r.uniform(0, w / 2)
        if f < fl or r.random() < .5: p.box(((a + b) / 2 - .5, d / 2, f * H), (b - a + 3, d, .28), m, rot("X", r.normal(0, 2)), .03)
    for s in (-w / 2, w / 2):
        for f in range(max(1, fl - 1)): p.box((s, d / 2, f * H + H / 2), (.3, d, H), m, bev=.03)
    for i in range(26): a = A(r.uniform(-w / 2, w / 2), r.choice([0, d]), r.uniform(2, fl * H * .8)); p.tube([a, a + A(r.normal(0, .3), -.4, .5), a + A(r.normal(0, .6), -.9, .4)], .016, "wreck", 5, 3)
    o = p.build(ENV[0]); o.location = (x, y, 0); o.rotation_euler = (0, 0, math.radians(rz)); q = kit("rubble%d" % (seed % 2), k_rubble, 90, 1.0, m)
    for i in range(5): v = rot("Z", rz) @ A(r.uniform(-w / 2, w / 2), r.uniform(-2, 0), 0, 1); put(q, (x + v[0], y + v[1], -.05), r.uniform(0, 360), r.uniform(.7, 1.5))
    return o


# ------------------------------------------------------------------ 格納庫
def ibeam(p, a, b, h=.4, w=.3, m="struct"):
    a, b = A(*a), A(*b); L = np.linalg.norm(b - a); M = frame(a, b - a, (1, 0, 0) if abs((b - a)[0]) < L * .9 else (0, 0, 1)); p.prism([(-h / 2, -.012), (h / 2, -.012), (h / 2, .012), (-h / 2, .012)], L, M, m, .003)
    for s in (-1, 1): q = s * h / 2; p.prism([(q - .014, -w / 2), (q + .014, -w / 2), (q + .014, w / 2), (q - .014, w / 2)], L, M, m, .003)


def hangar(door=(2, 18), outside=True, wall="70766f", band="4d5440", floorc="64625c", num="03", lamps=True, wet=.35, lampk=1.0, dark=False, name="HANGAR 03", lampcol=(1, .93, .82)):
    x0, x1, y1, H = -24.0, 27.0, 18.0, 11.5; rusty("wallm", wall, .5, .28, .1); rusty("struct", "5d625e", .55, .4, .2); rusty("struct2", "a37c1c", .5, .4)
    def fp(d, P, s):
        def ln(a, b, w, c=0): d[c].line([P(*a), P(*b)], fill=255, width=int(w * s))
        for a, b in (((-7.5, -3.6), (7.5, -3.6)), ((7.5, -3.6), (7.5, 4.2)), ((7.5, 4.2), (-7.5, 4.2)), ((-7.5, 4.2), (-7.5, -3.6))): ln(a, b, .14)
        ln((-24, 8.2), (27, 8.2), .12, 1); ln((-24, 9.8), (27, 9.8), .12, 1); ln((12.2, -20), (12.2, 8.2), .12, 1)
        for i in range(int((door[1] - door[0]) / .8) if outside else 0): X = door[0] + i * .8; d[0].polygon([P(X, 16.6), P(X + .4, 16.6), P(X + .8, 17.4), P(X + .4, 17.4)], fill=255)
        f = ImageFont.truetype(FONT, int(2.6 * s)); d[1].text(P(-5.6, 6.2), num, font=f, fill=255, anchor="mm"); f = ImageFont.truetype(FONT, int(.62 * s)); d[1].text(P(3.2, 6.3), "KEEP CLEAR", font=f, fill=255, anchor="mm"); d[1].text(P(0, -4.3), "MAINTENANCE BAY " + num, font=ImageFont.truetype(FONT, int(.42 * s)), fill=255, anchor="mm")
    floormap(TMP + "floor_%s.png" % bpy.context.scene["shot"], 60, fp, seed=int(num)); floor("floorm", TMP + "floor_%s.png" % bpy.context.scene["shot"], 60, floorc, 5.0, wet); sheet("floor", [(x0, -22, 0), (x1, -22, 0), (x1, y1 + .3, 0), (x0, y1 + .3, 0)], [(0, 1, 2, 3)], "floorm")
    p = Part("hall"); del PARTS["hall"]; segs = [(x0, door[0]), (door[1], x1)] if outside else [(x0, x1)]
    for a, b in segs: corr(p, b - a, H + .3, trans(((a + b) / 2, y1, 1.3)), "wallm", .32, .06); p.box(((a + b) / 2, y1 + .05, .65), (b - a, .35, 1.3), "conc", bev=.03)
    if outside: corr(p, door[1] - door[0], H - 6.6, trans(((door[0] + door[1]) / 2, y1, 8.2)), "wallm", .32, .06); p.box(((door[0] + door[1]) / 2, y1 - .2, 8.2), (door[1] - door[0] + 1, .5, .5), "struct2", bev=.02)
    corr(p, y1 + 22, H + .3, trans((x1, (y1 - 22) / 2, 1.3)) @ rot("Z", -90), "wallm", .32, .06); p.box((x1 + .05, (y1 - 22) / 2, .65), (.35, y1 + 22, 1.3), "conc", bev=.03); corr(p, y1 + 22, H + 1.6, trans((x0, (y1 - 22) / 2, 0)) @ rot("Z", 90), "wallm", .32, .06)
    corr(p, x1 - x0, y1 + 22, trans(((x0 + x1) / 2, y1, H + 1.4)) @ rot("X", 90), "wallm", .32, .06)
    cx = [q for q in np.arange(x0 + 3, x1, 6.0) if not outside or q < door[0] - .2 or q > door[1] + .2]
    if outside: cx += [door[0] - .25, door[1] + .25]
    for x in cx: ibeam(p, (x, y1 - .32, 0), (x, y1 - .32, H + 1), .5, .32); p.box((x, y1 - .35, .3), (.62, .62, .6), "struct2", bev=.02)
    for y in np.arange(-18, y1, 6.0): ibeam(p, (x1 - .32, y, 0), (x1 - .32, y, H + 1), .5, .32); p.box((x1 - .35, y, .3), (.62, .62, .6), "struct2", bev=.02)
    for x in np.arange(x0 + 3, x1, 6.0):                             # 屋根トラス
        ibeam(p, (x, -22, H - .6), (x, y1, H - .6), .22, .2); ibeam(p, (x, -22, H + 1.0), (x, y1, H + 1.0), .22, .2)
        for i, y in enumerate(np.arange(-20, y1 - 1, 2.0)): p.cyl((x, y, H - .6), (x, y + 2, H + 1.0) if i % 2 else (x, y, H + 1.0), .045, "struct", 6); p.cyl((x, y, H + 1.0), (x, y + 2, H - .6), .045, "struct", 6)
    ibeam(p, (x0, 6.8, 9.6), (x1, 6.8, 9.6), .7, .4, "struct2"); p.box((5.2, 6.8, 9.0), (1.4, 1.0, .7), "struct2"); p.cyl((5.2, 6.8, 9), (5.2, 6.8, 7.1), .02, "iron", 6); p.box((5.2, 6.8, 6.95), (.3, .25, .4), "yel"); p.tube([(5.2, 6.8, 6.75), (5.2, 6.8, 6.5), (5.35, 6.8, 6.35), (5.45, 6.8, 6.5)], .04, "iron")   # 天井クレーン
    for z, r, m in ((3.5, .09, "steelp"), (3.8, .06, "redp"), (4.05, .05, "steelp")):  # 配管
        for a, b in segs: p.cyl((a, y1 - .22, z), (b, y1 - .22, z), r, m, 10)
        p.cyl((x1 - .22, -22, z), (x1 - .22, y1, z), r, m, 10)
    for x in ((-9, -3.5) if outside else (-9, -2.5, 3.5, 9, 14)): p.box((x, y1 - .22, 1.9), (.9, .35, 1.5), "steelp", bev=.02); p.box((x, y1 - .42, 2.2), (.35, .02, .3), "yel"); p.tube([(x, y1 - .2, 2.6), (x, y1 - .2, 3.4)], .04, "steelp")
    for y in (-2, 4.5, 11): p.box((x1 - .3, y, 5.8), (.12, 3.4, 1.5), "struct", bev=.02); p.box((x1 - .36, y, 5.8), (.04, 3.1, 1.25), "winday", bev=.004); [p.box((x1 - .39, y + q, 5.8), (.05, .06, 1.3), "struct", bev=.004) for q in (-1, 0, 1)]
    p.build(ENV[0]); b = -6.0 if outside else 0.0
    sign(name, trans((b, y1 - .1, 6.6)) @ rot("X", 90), 1.0); sign("NO SMOKING", trans((b + 1.8, y1 - .16, 2.75)) @ rot("X", 90), .36, "c23a28"); sign("AUTHORIZED\nPERSONNEL ONLY", trans((x1 - .16, 1.2, 2.5)) @ rot("Z", -90) @ rot("X", 90), .8, "c9b23a"); sign("DANGER\nHIGH VOLTAGE", trans((b - 1.5 if outside else -2.5, y1 - .46, 2.75)) @ rot("X", 90), .34, "e8d9a8", "8a1c12", False, .2)
    if outside: sign("////", trans(((door[0] + door[1]) / 2, y1 - .47, 8.2)) @ rot("X", 90), .42, "c79a18", "17150f", False, .2)
    if lamps:
        k = Part("lamp"); del PARTS["lamp"]; k.lathe([(.12, .5), (.2, .3), (.42, 0), (.4, 0), (.18, .28)], (0, 0, 0), (0, 0, 1), "iron", 24); k.lathe([(.01, .02), (.3, .02), (.3, .05)], (0, 0, 0), (0, 0, 1), "lampw", 20); k.cyl((0, 0, .5), (0, 0, 2.6), .015, "iron", 6); o = k.build(ENV[0]); me = o.data; bpy.data.objects.remove(o)
        for x in (-14, -5, 4, 13, 22):
            for y in (-4, 4, 12): put(me, (x, y, 9.2)); beam((x, y, 9.1), (x, y, 2.5), .3, 3.4, lampcol, .045 * lampk)
    return p


def hangar_props(side="right", seed=1, vehicle="truck", door=(1, 17)):
    put(kit("cart", k_cart), (9.6, 2.4, 0), 14); put(kit("cabinet", k_cabinet), (-9.6, 5.2, 0), 8); put(kit("cabinet2", k_cabinet, "od2"), (-11.1, 5.4, 0), -4); crates(12.0, 6.4, 6, 5); crates(-12.5, 13.4, 9, 0); crates(-9.8, 15.0, 6, 90); drums(20.4, 13.6, 7); drums(-6.2, 15.6, 4); put(kit("stair", k_stair), (-1.0 if side == "left" else 5.8, 5.6, 0), 180)
    for i in range(5): put(kit("jerry" + str(i % 2), k_jerry, ("olive", "od")[i % 2]), (10.6 + .42 * i, 4.9 + R.normal(0, .04), 0), 90 + R.normal(0, 6))
    if vehicle: put(kit(vehicle, k_truck if vehicle == "truck" else k_apc), (20.0, 5.6, 0), 118)
    put(kit("cont", k_cont, "cont1"), (-16.5, 14.8, 0), 0); p = Part("cables"); del PARTS["cables"]
    for i in range(5): y = 4.6 + .5 * i; p.tube([(R.uniform(-12, -8), y + 1.5, .03), (R.uniform(-7, -4), y - R.uniform(1, 2.4), .03), (R.uniform(-3, 0), y - R.uniform(0, 1), .03), (R.uniform(2, 6), y + R.uniform(-1, 1), .03), (9, 5.4, .03)], .028, "rubber", 8, 8)
    p.build(ENV[0]); put(kit("jersey", k_jersey), (23.5, 0.2, 0), 80); put(kit("jersey", k_jersey), (23.9, -3.2, 0), 88)
    for x, y in ((-7.9, 4.6), (7.9, 4.6), (12.2, 9), (-7.9, -3.9)): c = kit("cone", lambda p: (p.box((0, 0, .02), (.4, .4, .04), "rubber"), p.lathe([(.15, .04), (.03, .66), (.01, .66)], (0, 0, 0), (0, 0, 1), "conem", 20), p.lathe([(.098, .28), (.07, .42)], (0, 0, 0), (0, 0, 1), "whitep", 20))); put(c, (x, y, 0))


def pedestal(top, base=(0, 0), hexm="yel"):
    """飾り台の代わりの油圧式整備台"""
    p = Part("pedestal"); del PARTS["pedestal"]; x, y, z = top; b = A(*base, 0)
    for a in (45, 135, 225, 315): d = A(math.cos(math.radians(a)) * 1.25, math.sin(math.radians(a)), 0); p.box(b + d * .95 + A(0, 0, .16), (2.0, .3, .22), "od2", rot("Z", math.degrees(math.atan2(d[1], d[0]))), .03); p.cyl(b + d * 1.75, b + d * 1.75 + A(0, 0, .12), .24, "iron", 18); p.cyl(b + d * 1.75 + A(0, 0, .1), b + d * 1.75 + A(0, 0, .5), .05, "steelp", 10); p.cyl(b + d * .9 + A(0, 0, .28), b + A(0, 0, z * .42), .055, hexm, 10)
    p.cyl(b, b + A(0, 0, z * .5), .34, hexm, 28); p.lathe([(.36, 0), (.4, .03), (.4, .14), (.36, .17)], b + A(0, 0, z * .5 - .16), (0, 0, 1), "iron", 28); p.cyl(b + A(0, 0, z * .5), (x, y, z - .22), .2, "chrome", 24); p.box((x, y, z - .14), (1.5, .8, .16), "od2", bev=.03); [p.box((x, y + s * .42, z - .02), (1.4, .16, .3), "rubber", rot("X", s * 25), .04) for s in (-1, 1)]; p.box(b + A(.9, -.7, .5), (.5, .4, .7), hexm)
    [p.tube([b + A(.75, -.6 + .1 * i, .75), b + A(.6, -.5, 1.0 + .1 * i), b + A(.33, -.12 + .08 * i, z * .4)], .022, "rubber", 8) for i in range(3)]; p.build(ENV[0])


def airfield(kind="base"):
    """格納庫の扉の外"""
    if kind == "sea":
        t = newmat("seaw"); co = world(t); h = t.math("ADD", noise(t, co, .35, 8.0, .6), t.math("MULTIPLY", noise(t, co, 2.2, 5.0), .25)); t.out(bsdf(t, L3("0f2126"), .08, bump(t, h, .5, .8))); sheet("water", [(-60, 26, -2.2), (500, 26, -2.2), (500, 600, -2.2), (-60, 600, -2.2)], [(0, 1, 2, 3)], "seaw"); sheet("quay", [(-30, 18.3, -.02), (60, 18.3, -.02), (60, 27, -.02), (-30, 27, -.02)], [(0, 1, 2, 3)], "floorm")
        put(kit("ship", k_ship), (66, 118, -2.2), 12); put(kit("ship", k_ship), (215, 270, -2.2), -8)
        for x in (5, 9, 13, 17): put(kit("bollard", lambda p: p.lathe([(.3, 0), (.25, .1), (.2, .5), (.32, .6), (.3, .75), (.01, .8)], (0, 0, 0), (0, 0, 1), "iron", 20)), (x, 26, 0))
        put(kit("crane", k_crane), (40, 30, 0), 60)
    else:
        sheet("apron", [(-60, 18.3, -.02), (160, 18.3, -.02), (160, 130, -.02), (-60, 130, -.02)], [(0, 1, 2, 3)], "floorm"); sheet("dirtout", [(-200, 120, -.05), (600, 120, -.05), (600, 500, -.05), (-200, 500, -.05)], [(0, 1, 2, 3)], "soilm"); put(kit("heli", k_heli), (20, 41, 1.95), 40); put(kit("rotor", k_rotor), (20 - .3, 41 - .26, 4.3), 10); put(kit("apc", k_apc), (34, 38, 0), 140); put(kit("cont2", k_cont, "cont2"), (48, 60, 0), 20); put(kit("cont3", k_cont, "cont3"), (55, 63, 0), 20); put(kit("cont2", k_cont, "cont2"), (50, 61, 2.6), 22); put(kit("tower", k_tower), (62, 74, 0), 30)
        for i in range(12): put(kit("twall", k_twall), (40 + i * 1.5, 78, 0))
def k_crane(p):
    lattice(p, 22, 3.6, 2.8, 7, "yel", .12); p.box((0, 0, 23), (3.4, 3.4, 2.4), "yel"); [p.cyl((0, s * .7, 24), (-26, s * .4, 34), .12, "yel", 8) for s in (-1, 1)]; [p.cyl((-26 * i / 14, -.7 + .02 * i, 24 + 10 * i / 14), (-26 * (i + 1) / 14, .7 - .02 * i, 24 + 10 * (i + 1) / 14), .06, "yel", 6) for i in range(14)]; p.cyl((-26, 0, 34), (-26, 0, 12), .05, "iron", 6); p.box((6, 0, 23), (6, 3, 2), "iron")


# ------------------------------------------------------------------ 海中
def underwater(deep, lit, sund, cx, level=-5.0, sandc=("6f7a6a", "3a4640", "8f9a86"), dens=.045, seed=5, wreckship=True, shafts=9):
    FOG.clear(); FOG.update(col=L3(deep), scol=L3(lit, .75), sun=unit(A(*sund)), dens=dens, pow=3.0, start=1.0, max=1.0, up=L3(lit, 1.0)); env = begin("navy"); soil("sand", *sandc, 1.1, ripple=2.2); rockmat("rock", "56655c", "26302c"); rusty("hull", "20272b", .45, .25, .1); rusty("shipw", "4a4c44", .8, .7); rusty("wreck", "2b2a26", .85, .45)
    s = bpy.context.scene; w = bpy.data.worlds.new("sea"); w.use_nodes = True; t = NT(w); g = t.n("ShaderNodeTexCoord").outputs["Generated"]; z = t.n("ShaderNodeSeparateXYZ", None, Vector=g).outputs[2]; d = t.n("ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), i0=g, i1=tuple(FOG["sun"])).outputs["Value"]
    c = t.mix(t.math("POWER", t.math("MAXIMUM", d, 0.0), 3.0), FOG["col"], FOG["scol"]); c = t.mix(t.ramp(z, -.15, .7), c, FOG["up"]); bg = t.n("ShaderNodeBackground", None, Color=c, Strength=1.0); t.t.links.new(bg.outputs[0], t.n("ShaderNodeOutputWorld").inputs[0]); s.world = w
    hg = terrain("sand", (-30, 34), (-16, 46), .11, .55, 1.0, .03, seed, craters=((2, 9, 3.2, .7), (-9, 7, 2.0, .4)), level=level); stones("rock", 2600, (-20, 14, -8, 18), hg, .025, .22, seed); r = np.random.default_rng(seed)
    import bmesh
    from mathutils import noise as mn
    for i in range(22):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1); P = np.array([v.co for v in bm.verts]); o = r.uniform(0, 50, 3); k = np.array([1 + .5 * mn.fractal(Vector(p * 1.1 + o), .8, 2.1, 7) for p in P]); F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); y = r.uniform(7, 34); sc = r.uniform(.6, 2.4) * (1 + y / 30); x = r.uniform(-16, 30); mesh_obj("rock%d" % i, P * k[:, None] * A(1.3, 1, .9) * sc + A(x, y, level + .1), F, "rock", env)
    glow("mote", "a9c8c6", .5); nm = 2600; q = r.uniform((cx - 20, -9, level + .2), (cx + 24, 18, level + 11), (nm, 3)); rad = r.uniform(.003, .012, nm); oc = A([1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]); fc = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]; mesh_obj("motes", (q[:, None] + oc[None] * rad[:, None, None]).reshape(-1, 3), [tuple(6 * i + a for a in f) for i in range(nm) for f in fc], "mote", env)
    for i in range(shafts): x, y = cx - 4 + 30 * (i + r.uniform(0, .8)) / shafts, r.uniform(5, 20); beam((x + 11, y + 9, 40), (x - 3, y, level), r.uniform(.3, .7), r.uniform(1.0, 2.6), srgb(lit)[:3], r.uniform(.25, .5), fade=.8)
    return hg


def minefield(pts, level):
    for i, (x, y, z) in enumerate(pts):
        me, ch = kit("mine", k_mine), kit("chain", k_chain); o = put(me, (x, y, z), R.uniform(0, 360), 1.0, R.normal(0, 7), R.normal(0, 7)); c = put(ch, (x, y, z)); c.scale = (1, 1, 1)
        for f in range(1, 81, 8): a = .8 * math.sin(f / 24 * 1.3 + i); o.location = (x + .1 * a, y, z + .05 * a); o.keyframe_insert("location", frame=f)
