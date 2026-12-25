"""python scenes.py shark_a …… カットを 1 つ組み立てて scenes/ に保存する（a = 基地の中、b = 戦場・海中）"""
import sys, importlib
from sets import *

FPS, N = 24, 78                                                     # 1 カット 3.25 秒
name, shot = sys.argv[1].split("_"); reset(FPS); S = bpy.context.scene; S["shot"] = sys.argv[1]; M = importlib.import_module(name); F = range(0, N + 2); T = lambda f: (f - 1) / FPS
sm = lambda f, a, b: float(ss(f, a, b))
NAVY = dict(a="3f4f5e", b="8494a0", k=1.5, metallic=0.0, rough=.5, dirt=.75, wear=.6)
CAM = {"shark": {"blue": dict(NAVY, hex="617485"), "blue2": dict(NAVY, hex="4b5b69"), "cream": dict(hex="b4b5aa", dirt=.9)},
       "croc": {"dark": dict(hex="444a40", a="2c3028", b="5f5a45", k=1.0, dirt=.8, wear=.75), "dark2": dict(hex="363b34", a="25281f", b="4f4b3a", k=1.0, dirt=.8, wear=.75), "green": dict(hex="6fa829", dirt=.8), "lime": dict(hex="6fa829", dirt=.8)},
       "cobra": {"blk": dict(hex="2b2c2b", metallic=.35, rough=.45, a="1b1c1b", b="46443a", k=.8, dirt=.7), "cop": dict(rough=.42, dirt=.75), "brz": dict(dirt=.85)},
       "hammer": {"blue": dict(hex="34506f", a="1c2b3d", b="5d7894", k=.9, digi=True, metallic=.15, rough=.45, coat=0.0, dirt=.7, wear=.55), "blue2": dict(hex="26394f", a="172230", b="47607a", k=.9, digi=True, metallic=.15, rough=.45, coat=0.0, dirt=.7, wear=.55), "silver": dict(metallic=.35, rough=.45, dirt=.7), "cream": dict(hex="b9bbb6", dirt=.8)}}


def mech():
    CAMO.update(CAM[name]); c = M.build()
    return c


def marks():
    """部隊番号・注意書き（架空のもの）"""
    c = bpy.data.collections[MC.name]; q = lambda *a, **k: stencil(*a, coll=c, **k)
    if name == "shark": [(q("dorsal", 5.12, 1.95, s, .42, "07"), q("s1", 5.85, -.02, s, .16, "NO STEP", "b7b9b4"), q("head", 1.95, .42, s, .2, "SH-07"), q("s2", 6.75, .1, s, .13, "CAUTION\nINTAKE", "c8a53a")) for s in (-1, 1)]
    if name == "hammer": [(q("dorsal", 3.95, 1.75, s, .36, "12"), q("s1", 5.6, .1, s, .15, "NO STEP", "c9ccc8"), q("s2", 6.4, .1, s, .13, "HH-12", "c9ccc8")) for s in (-1, 1)]
    if name == "croc": [(q("chest", 3.3, 2.3, s, .2, "CR-21", "b9b49d"), q("hips", 6.1, 2.35, s, .15, "DANGER", "b8902a")) for s in (-1, 1)]


def sharkish(H, eye0, eye1, at, lens):
    """整備台の上で目を覚ます → 泳ぎだすようにくねる → かみつく"""
    pedestal((.35, 0, H - (1.2 if name == "shark" else .95)), (.35, 0)); c = camera("CAM", lens, True, 5.6)
    for f in F:
        t = T(f); w = sm(f, 8, 30); b = sm(f, 34, 48) - sm(f, 54, 59) + .85 * (sm(f, 64, 74)); b = max(b, .55 * (1 - sm(f, 10, 24)))
        pose(f, trans((-5, 0, H)), M.swim(t, w, .62, bite=b)); e = sm(f, -20, N + 20); look(c, f, A(*eye0) + (A(*eye1) - A(*eye0)) * e, at, focus=float(np.linalg.norm(A(*eye0) - A(-2.6, -.8, H))))
    return c


def bay_light(k=1.0, col=(1, .93, .83), door=(9, 17.6, 4.4), doorcol=(.86, .93, 1), doorp=2600, w=(14, 7)):
    """格納庫の中の灯り：天井灯・扉からの光・整備用の投光器"""
    env = ENV[0]; area("bay", (-3, -3, 9.0), (0, 0, 2), (9, 5), 1500 * k, col, env); area("bay2", (9, 6, 9.0), (6, 6, 0), (12, 8), 1300 * k, col, env); area("door", door, (0, 0, 2), w, doorp, doorcol, env); area("work", (-9.5, -7.5, 5.2), (-1, 0, 2.4), (1.8, 1.8), 620 * k, (1, .95, .88), env); area("wall", (-10, 9, 9.0), (-10, 17, 2), (10, 3), 500 * k, col, env)


if shot == "a" and name in ("shark", "hammer", "cobra"):
    fg = {"shark": ("b9b5a6", "f3e3c4", 24, 70), "hammer": ("8fa0ac", "f0b98a", 7, 62), "cobra": ("101216", "101216", 30, 60)}[name]; fog(fg[0], fg[1], fg[2], fg[3], .0032, 4.0, 1.0 if name != "cobra" else .6, 1.15, 26.0)
    env = begin("desert" if name == "shark" else "navy" if name == "hammer" else "wood"); rusty("conem", "c5501a", .6, .2); soil("soilm"); glow("winday", {"shark": "eaf2ff", "hammer": "ffd2a6", "cobra": "1a2230"}[name], 3.2 if name != "cobra" else .25)

if name == "shark" and shot == "a":                                 # 昼の格納庫：開いた扉の向こうに滑走路
    MC = mech(); hangar((2, 18), True, num="07", name="HANGAR 07"); hangar_props(vehicle="truck"); airfield(); rockmat("mtn", "8f8371", "655a4c"); mountains("mtn", 420, 62); sky(38, 70, .075, .5, sunp=1.9, suncol=(1, .94, .84)); bay_light(1.0, doorp=3000)
    c = sharkish(3.35, (-6.6, -10.9, 3.5), (-8.0, -9.6, 2.7), (.35, 0, 2.95), 30)
if name == "hammer" and shot == "a":                                # 夕暮れの軍港：扉の外に艦艇
    MC = mech(); hangar((2, 18), True, wall="5f6b70", band="3d4a52", num="12", name="DOCK 12", wet=.8, lampk=1.2); hangar_props(vehicle=None); put(kit("cont3", k_cont, "cont3"), (21.5, 7, 0), 95); airfield("sea"); sky(6, 62, .10, .62, sunp=2.4, suncol=(1, .66, .38), cdark=(.32, .33, .40), clight=(1.0, .72, .5)); bay_light(.95, (1, .95, .88), doorcol=(1, .78, .6), doorp=2600)
    c = sharkish(3.6, (-6.4, -10.8, 2.3), (-8.2, -9.2, 1.9), (.25, 0, 3.15), 33)
if name == "cobra" and shot == "a":                                 # 非常灯の回る夜の地下格納庫
    MC = mech(); hangar(outside=False, wall="55594f", num="09", name="BUNKER 09", wet=.95, lampk=.5, lampcol=(.75, .85, 1)); hangar_props(vehicle="apc", side="left"); env = ENV[0]
    area("key", (-7, -7, 8), (-.3, 0, 2.3), (3, 3), 1500, (1, .95, .88), env); area("rim", (6, 8, 7.5), (-.5, 0, 2.6), (4, 2), 1300, (.66, .82, 1), env); area("fill", (-2, -13, 3), (0, 0, 2), (7, 4), 230, (.8, .88, 1), env); area("bg", (4, 9, 9), (6, 17, 2), (22, 3), 900, (.72, .84, 1), env); area("side", (20, 2, 9), (24, 6, 1), (6, 6), 420, (.8, .9, 1), env)
    for i, (x, y, z) in enumerate(((-7.5, 17.3, 5.4), (10.5, 17.3, 5.4), (26.2, 3, 7.4))):                        # 回転灯
        b = kit("beacon", lambda p: (p.cyl((0, 0, -.1), (0, 0, 0), .2, "iron"), p.lathe([(.15, 0), (.15, .22), (.1, .3), (.01, .32)], (0, 0, 0), (0, 0, 1), "lampr", 20))); put(b, (x, y, z)); l = spot((x, y - .5, z + .1), (x, y - 5, z - 2), 5200, 75, (1, .07, .03), .15); l.rotation_mode = "XYZ"; bm_ = beam((0, 0, 0), (0, 0, -9), .1, 3.2, (1, .06, .03), .16)
        for q in (l, bm_):
            q.rotation_mode = "XYZ"; q.location = (x, y - .5, z + .1)
            for f in (1, 1 + N): q.rotation_euler = (math.radians(74), 0, 2 * math.pi * (f - 1) / 24 / 1.1 + i * 1.9); q.keyframe_insert("rotation_euler", frame=f)
            for ly in q.animation_data.action.layers:
                for st in ly.strips:
                    for bag in st.channelbags: [setattr(kp, "interpolation", "LINEAR") for fc in bag.fcurves for kp in fc.keyframe_points]
    world_ = bpy.data.worlds.new("w"); world_.use_nodes = True; world_.node_tree.nodes["Background"].inputs[0].default_value = (.012, .014, .018, 1); S.world = world_; c = camera("CAM", 35, True, 5.6); yaw = math.radians(30)
    for f in F:
        t = T(f); s = sm(f, 58, 65) - .8 * sm(f, 68, 80); wind = sm(f, 46, 57) - sm(f, 58, 62); sw = math.sin(t * 2.6); P = M.REAR.copy(); q = np.clip((P[:7, 2] - .43) / 3.6, 0, 1); up = np.append(q, np.zeros(len(P) - 7)); d = A(-math.cos(yaw), -math.sin(yaw), 0); l = A(math.sin(yaw), -math.cos(yaw), 0)
        P[:7] = P[:7] - P[6]; x = P[:7, 0].copy(); P[:7, 0], P[:7, 1] = x * math.cos(yaw), x * math.sin(yaw) + P[:7, 1] * .3; P[:7] = P[:7] + M.REAR[6]
        P = P + up[:, None] ** 1.3 * (d * (1.9 * s - .45 * wind) + l * .2 * sw + A(0, 0, -.75 * s + .12 * wind + .06 * math.sin(t * 3.1))); P[8:, 1] += .1 * np.sin(np.arange(len(P) - 8) * 1.1 - 3 * t)
        M.place(f, P + A(-.9, -.3, 0), 5.2, yaw, hood=sm(f, 6, 30), jaw=.25 + .3 * sm(f, 20, 36) + .45 * wind + .45 * s, headpitch=-4 - 7 * wind + 6 * s, headyaw=5 * sw); e = sm(f, -15, N + 15); look(c, f, (-5.4 - 1.6 * e, -11.0 + 1.2 * e, 2.9 - .5 * e), (.0, 0, 2.35), focus=10.2)


def feet_dust(eye, tm, hexc, a=.8):
    """足が着くたびに土ぼこりを上げる"""
    puffmat("puff", hexc, .8, .6); off, per = tm
    for leg, ph in M.PH.items():
        for k in range(-1, 5):
            f0 = 1 + ((k - ph) * per - off) * 24
            if -30 < f0 < N:
                p = M.walk(None, (k - ph) * per + .01, x0=-3.2)[1][leg][1]
                for i in range(3): puff((p[0] + R.normal(0, .15), p[1] + R.normal(0, .15) - .1, .06), f0 + i, eye, .15, R.uniform(.7, 1.2), 40, (R.normal(.3, .2), R.normal(0, .15), .16), "puff", a, .55)
def fly(o, r, p0, v, rz, yaw_, tilt=6):
    """ヘリを飛ばす"""
    for f in (1, 1 + N): t = T(f); o.location = A(*p0) + A(*v) * t; o.keyframe_insert("location", frame=f)
    o.rotation_euler = (0, math.radians(-tilt), math.radians(yaw_)); r.parent = o; r.location = (-.4, 0, 2.35)
    for f in range(1, N + 2): r.rotation_euler = (0, 0, f * 1.31); r.keyframe_insert("rotation_euler", frame=f)


if name == "croc" and shot == "a":                                  # 前線基地：土のう・テント・車両のあいだを歩く
    fog("b8b0a0", "e6d9bf", 40, 200, .0034, 3.0, .95, 1.0, 14); DUST.update(hex="9a8261", top=.9, amt=.75); env = begin("desert"); rusty("conem", "c5501a", .6, .2); soil("dirt", "94805f", "66533c", "b29d78"); soil("ground", "94805f", "66533c", "b29d78", wet=0); rockmat("mtn", "94897a", "6b6256"); rockmat("rock"); MC = mech()
    hg = terrain("ground", (-24, 46), (-14, 48), .1, .16, 4.5, .03, 4, tracks=((-10, 6.6, 6, .32, .1), (4, 9.4, -4, .3, .09), (-6, -4.2, 3, .3, .06)), craters=()); stones("rock", 5200, (-14, 26, -7, 24), hg, .012, .08, 2); grass(130, (-12, 30, 6, 26), hg, "8f7d52", .3, 1)
    put(kit("tent", k_tent), (3.5, 19, .1), 8); put(kit("tent", k_tent), (14.5, 21.5, .1), 4); put(kit("truck", k_truck), (19.5, 4.6, 0), 168); put(kit("apc", k_apc), (-1.0, 10.4, 0), 12); put(kit("cont", k_cont, "cont1"), (30, 9.5, 0), 78); put(kit("cont2", k_cont, "cont2"), (33.5, 11.0, 0), 80); put(kit("tower", k_tower), (9.5, 28, 0), 20); put(kit("radar", k_radar), (23, 25, 0), -30); put(kit("flood", k_flood), (-6.5, 15, 0), 150)
    for i in range(20): put(kit("hesco", k_hesco), (-12 + i * 1.12, 32, 0), R.normal(0, 2)); i % 2 and put(kit("hesco", k_hesco), (-12 + i * 1.12, 32, 1.36), R.normal(0, 3))
    for i in range(14): put(kit("twall", k_twall), (12 + i * 1.5, 33 - i * .25, 0), -9)
    bags(4.6, 6.0, 9.4, 5.6, 6); bags(9.6, 5.8, 10.6, 8.6, 6); crates(7.6, 7.0, 7, 4); drums(11.9, 6.4, 5); drums(-6.6, 8.0, 4); crates(4.8, 13.6, 9, 80); put(kit("cart", k_cart), (11.6, 14.3, 0), 60); put(kit("wire", k_wire), (0, 31, 2.75), 0); put(kit("wire", k_wire), (6, 31, 2.75), 0)
    for i in range(4): put(kit("jerry" + str(i % 2), k_jerry, ("olive", "od")[i % 2]), (6.3 + .4 * i, 5.0, 0), 90 + R.normal(0, 8))
    mountains("mtn", 330, 44); sky(42, -165, .1, .55, sunp=4.4, suncol=(1, .93, .82), hazek=.95); area("skyfill", (3, 12, 9), (0, 0, 1.4), (10, 5), 900, (.8, .9, 1), env); smoke((60, 95, 0), 46, 60, .4, "3c3833", "8d867a", 0, .05, .8, seed=2)
    h = put(kit("heli", k_heli), (0, 0, 0)); fly(h, put(kit("rotor", k_rotor), (0, 0, 0)), (50, 54, 12), (-9, -2.5, .2), 0, 18); c = camera("CAM", 34, True, 7); feet_dust((-8, -9), (.25, 1.7), "a08a68", .55)
    for f in F:
        t = T(f); M.walk(f, t + .25, 1, roar=sm(f, 44, 56) - .8 * sm(f, 68, 78), look_=-13 * sm(f, 10, 40), x0=-3.2); x = -.93 * t; e = sm(f, -15, N + 15); look(c, f, (-7.4 - .6 * e + x, -9.2 + .7 * e, 3.4 - .9 * e), (.35 + x, .1, 1.75), focus=9.2)

if name == "croc" and shot == "b":                                  # 砂漠の戦場：煙と残骸のあいだを突き進む
    fog("bfa485", "f7dcb4", 11, 52, .0060, 6.0, .85, 1.1, 7); DUST.update(hex="a3835a", top=1.1, amt=.85); env = begin("desert"); soil("dirt", "a3845a", "6e5336", "c4a677"); soil("ground", "a3845a", "6e5336", "c4a677"); rockmat("mtn", "8a6d50", "5a4433"); rockmat("rock", "94795a", "57432f"); MC = mech()
    hg = terrain("ground", (-24, 46), (-12, 50), .1, .8, 3.4, .04, 13, tracks=((-10, -1.9, 2, .33, .11), (4, 8.0, 22, .3, .12)), craters=((6.5, 7.6, 2.6, .8), (-3.0, 9.2, 1.8, .5), (15, 14, 3.4, 1.0))); stones("rock", 6500, (-16, 24, -7, 24), hg, .014, .16, 3, keep=lambda x, y, s: s < .05 or abs(y) > 2.6); grass(150, (-12, 28, 3.6, 24), hg, "8a7044", .3, 4)
    G = lambda x, y, d=0: (x, y, float(hg([[x, y]])[0]) + d); a_ = put(kit("wrk", k_apc, "wreck"), G(9.6, 6.8, -.25), 200, 1, 9, 5); put(kit("wrk2", k_truck, "wreck", "wreck"), G(19, 15.5, -.3), 40, 1, 0, 7); [put(kit("hog", k_hedgehog), G(x, y, -.1), R.uniform(0, 360), 1.1) for x, y in ((1.2, 5.4), (4.4, 4.6), (-3.8, 6.2), (13.6, 5.2), (16.5, 9), (7.5, 12.6), (24, 11))]
    for x, y, a in ((5.2, 10.2, 12), (11.4, 10.6, 14), (17.2, 12.2, 16), (-1.5, 8.6, 20)): put(kit("wire", k_wire), G(x, y), a)
    for i in range(6): put(kit("hesco", k_hesco), G(20 + i * 1.12, 6.2 + i * .12, -.1), R.normal(3, 3))
    bags(-1.0, 4.4, 2.6, 4.9, 4, -.03); drums(13.2, 7.6, 3); put(kit("tower", k_tower), G(33, 20, -.2), 35); ruin(38, 30, -30, 16, 3, 3); ruin(24, 34, -14, 13, 2, 4); put(kit("jersey", k_jersey), G(6.8, 3.9), 20)
    smoke(G(9.4, 7.4, .9), 6.5, 15, .5, "14110f", "5d4a3a", 1.0, .16, 1.0, seed=1); smoke(G(19, 16, .6), 13, 28, .5, "1c1714", "6e5743", .7, .12, 1.0, seed=5); smoke((70, 45, 0), 34, 70, .5, "2a211b", "86684c", 0, .05, .95, seed=9); smoke((46, 62, 0), 36, 66, .45, "2a211b", "86684c", 0, .05, .9, seed=14)
    l = bpy.data.lights.new("fire", "POINT"); l.color = (1, .42, .12); l.shadow_soft_size = .6; o = bpy.data.objects.new("fire", l); env.objects.link(o); o.location = G(9.0, 6.2, 2.4)
    for f in range(1, N + 2, 2): l.energy = 900 * (.7 + .5 * R.random()); l.keyframe_insert("energy", frame=f)
    mountains("mtn", 260, 52, seed=12); sky(11, 52, .13, .55, sunp=4.6, suncol=(1, .70, .42), cdark=(.42, .33, .29), clight=(1.0, .78, .56)); area("skyfill", (-12, -8, 7), (-4, 0, 1.3), (9, 6), 1050, (.8, .86, 1), env); area("low", (-14, -5, 1.6), (-5, 0, 1.2), (5, 3), 260, (1, .85, .7), env)
    for i, (p0, v, yw) in enumerate((((56, 36, 16), (-9, -3, .2), 18), ((74, 54, 20), (-9, -3, .2), 18))): fly(put(kit("heli", k_heli), (0, 0, 0)), put(kit("rotor", k_rotor), (0, 0, 0)), p0, v, 0, yw)
    c = camera("CAM", 30, True, 4.5); feet_dust((-10, -4.3), (.9, 1.7), "b08a5c", .9)
    for i in range(26): puff((R.uniform(-9, 14), R.uniform(2.5, 9), .1), R.uniform(-30, 60), (-10, -4.3), .5, R.uniform(1.6, 3.2), 60, (1.0, .1, .12), "puff", .34, .4)
    for f in F:
        t = T(f); M.walk(f, t + .9, 1.1, roar=sm(f, 38, 50) - sm(f, 72, 80), look_=-10 + 4 * math.sin(t * 2), x0=-3.2); x = -.97 * t; look(c, f, (-9.6 + .55 * x, -4.1 - .2 * t, .95 + .1 * t), (-2.0 + x, -.15, 1.85), focus=max(3.0, float(np.linalg.norm(A(-9.4 + .55 * x, -4.1, .8) - A(-3.4 + x, -.3, 1.7)))))

if name == "cobra" and shot == "b":                                 # 夜の市街戦の跡：炎と投光器のあいだを蛇行する
    fog("1b222b", "4a3424", 6, 12, .012, 3.0, .75, 1.1, 8); env = begin("wood"); concrete("concd", "5f5c57", stain=.8); soil("dirt", "5a5148", "332d27", "6d655a")
    floormap(TMP + "road.png", 70, lambda d, P, s: [d[1].rectangle([*P(-34 + i * 4.2, 3.55), *P(-32 + i * 4.2, 3.4)], fill=255) for i in range(17)] + [d[0].line([P(-35, y), P(35, y)], fill=255, width=int(.14 * s)) for y in (-3.8, 10.8)], 5, cracks=60, tyres=12, oil=60); floor("road", TMP + "road.png", 70, "3b3a39", 50.0, 1.0, "3f3a36", rough=.8, spec=.12); sheet("road", [(-35, -14, 0), (60, -14, 0), (60, 60, 0), (-35, 60, 0)], [(0, 1, 2, 3)], "road"); rockmat("rock", "6b665e", "3a3733"); stones("rock", 3600, (-14, 26, -6, 22), None, .012, .12, 6, keep=lambda x, y, s: s < .03 or y > 2.2); MC = mech()
    ruin(5, 14, 6, 16, 3, 1); ruin(25, 13, -12, 15, 3, 2); ruin(27, 30, 10, 20, 5, 6); ruin(48, 22, -40, 18, 4, 7); put(kit("wrk2", k_truck, "wreck", "wreck"), (17.5, 4.6, -.15), 200, 1, 0, 3); put(kit("wrk", k_apc, "wreck"), (10.5, 7.4, 0), 172); put(kit("flood", k_flood, 7.5, "lampc"), (25.5, 2.9, 0), 100); ruin(47, 9, -62, 20, 4, 8); ruin(60, -6, -80, 22, 5, 9); put(kit("twall", k_twall), (30, 0, 0), 80); [put(kit("twall", k_twall), (30.2 + .2 * i, -1.5 * i, 0), 86) for i in range(1, 7)]
    for i in range(5): put(kit("jersey", k_jersey), (-.8 + i * 3.15, 4.7 + R.normal(0, .15), 0), R.normal(0, 5))
    put(kit("rubble1", k_rubble, 90, 1.0, "concd"), (-3.6, 7, -.05), 40, 1.3); put(kit("wire", k_wire), (2, 5.7, 0), 3); put(kit("wire", k_wire), (8, 5.2, .8), -2); [put(kit("hog", k_hedgehog), (x, y, -.05), a) for x, y, a in ((14.2, 3.6, 10), (17.4, 2.2, 70), (24, 3.5, 30))]; bags(11.6, 4.4, 14.0, 5.6, 5); drums(4.8, 8.4, 4)
    smoke((17.6, 4.9, 1.2), 7, 16, .4, "0d0b0a", "2a211c", 1.5, .18, 1.0, seed=3); smoke((44, 4, 1), 15, 36, .45, "0d0c0c", "2e2520", 1.4, .1, 1.0, seed=6); smoke((60, 40, 0), 30, 60, .4, "121215", "38302c", .9, .05, .95, seed=11)
    for p_, e_ in (((16.8, 3.6, 2.4), 3000), ((43, 3, 5), 9000)):
        l = bpy.data.lights.new("fire", "POINT"); l.color = (1, .40, .10); l.shadow_soft_size = .7; o = bpy.data.objects.new("fire", l); env.objects.link(o); o.location = p_
        for f in range(1, N + 2, 2): l.energy = e_ * (.7 + .55 * R.random()); l.keyframe_insert("energy", frame=f)
    spot((25.2, 2.6, 7.8), (2, .5, .5), 4200, 70, (.82, .92, 1), .3); beam((25.2, 2.6, 7.8), (4, .5, .2), .4, 5.0, (.75, .88, 1), .10)
    for i, (x, y, a0, a1) in enumerate(((40, 60, 62, 48), (75, 50, 100, 122))):                            # 夜空を探る光
        b = beam((0, 0, 0), (0, 0, 120), .7, 7.0, (.7, .85, 1), .10, fade=.9); b.location = (x, y, 0)
        for f, a in ((1, a0), (1 + N, a1)): b.rotation_euler = (math.radians(12), math.radians(90 - a), 0); b.keyframe_insert("rotation_euler", frame=f)
    glow("spark", "ff8a2a", 9); r = np.random.default_rng(8)                                                # 火の粉
    for i in range(70):
        o = put(kit("sp", lambda p: p.box((0, 0, 0), (1, 1, 1), "spark", bev=.1)), (0, 0, 0), 0, r.uniform(.008, .02)); p0 = A(r.uniform(-3, 10), r.uniform(2.5, 7), r.uniform(-1, 3)); v = A(r.uniform(-1.3, -.3), r.uniform(-.5, .1), r.uniform(.5, 1.4)); ph = r.uniform(0, 6)
        for f in range(1, N + 4, 6): t = T(f); o.location = p0 + v * t + .15 * A(math.sin(3 * t + ph), 0, math.cos(2.3 * t + ph)); o.keyframe_insert("location", frame=f)
    sky(30, 20, night=(L3("2a2a30", .55), L3("0a0f1a", .8)), clouds=.7, sunp=.22, suncol=(.6, .76, 1), cdark=(.012, .015, .022), clight=(.055, .058, .07)); area("moon", (6, 9, 10), (-4, 0, .8), 2.5, 2600, (.62, .78, 1), env); area("ember", (-10, -7, 3.5), (-4, 0, 1), (5, 4), 800, (1, .78, .6), env); area("top", (-6, -3, 9), (-4, 0, 0), (6, 6), 520, (.8, .88, 1), env); c = camera("CAM", 28, True, 4.0); V = 1.9
    yy = lambda x: .95 * np.sin(1.05 * x)
    for f in F:
        t = T(f); x0 = 1.0 - V * t; xs = x0 + np.arange(0, 17, .5); g = np.column_stack([xs, yy(xs), np.full(len(xs), .42) - .012 * np.arange(len(xs))]); sl = (yy(x0 + .3) - yy(x0 - .3)) / .6; h = math.atan(sl) * .55; d = A(-math.cos(h), -math.sin(h), 0); s = sm(f, 56, 66)
        nk = [(1.6 + .9 * s, 3.45 - .75 * s), (1.0 + .5 * s, 3.35 - .6 * s), (.55, 2.9 - .3 * s), (.4, 2.05), (.36, 1.15)]; P = np.concatenate([[g[0] * A(1, 1, 0) + d * a + A(0, 0, b + .05 * math.sin(3 * t))] for a, b in nk] + [g])
        M.place(f, P, 4.3, h, hood=.25 + .75 * sm(f, 30, 54), jaw=.1 + .85 * sm(f, 48, 62), headpitch=-3 + 3 * math.sin(2 * t), headyaw=-math.degrees(h) * .7, hood_i=2.9); hx = P[0]; look(c, f, (-9.6 + .25 * (x0 - 1), -3.3, 1.5), (hx[0] + 1.9 - .5 * s, .1, 2.0), focus=max(1.8, float(np.linalg.norm(A(-9.6 + .25 * (x0 - 1), -3.3, 1.5) - hx - A(.6, 0, 0)))))


def sealight(cx, power=17000):
    env = ENV[0]; caustic_light(env, (cx, -3, 15), power, nframes=N); area("teal", (cx - 9, -9, 3), (cx, 0, 0), (9, 6), 950, (.62, .9, 1), env); area("top", (cx + 5, 6, 9), (cx, 0, 0), (12, 5), 1500, (.68, .93, 1), env); area("low", (cx - 4, -7, -3), (cx, 0, 0), (6, 3), 200, (.7, 1, .95), env); caustic_light(env, (cx + 16, 12, 17), power * 1.6, nframes=N, scale=9.0)

if name == "shark" and shot == "b":                                 # 海中：沈んだ軍艦と機雷のあいだから迫る
    underwater("05191f", "3f8f97", (.5, .45, .74), -7, dens=.034); MC = mech(); sealight(-7); put(kit("shipw", k_ship, "shipw", "wreck"), (22, 27, -3.4), 24, .62, 17, -4); minefield(((1.5, 6.5, 1.6), (6.5, 11, 3.4), (-3.4, 9.5, -.6), (12, 9, .4), (17, 18, 4.2)), -5); drums(0, 0, 0); c = camera("CAM", 30, True, 4.0); V = 3.3
    for x, y, a in ((-6.5, 4.0, 70), (-4.0, 6.4, 20), (1.5, 3.8, 100)): put(kit("drum0", k_drum, "wreck"), (x, y, -4.8), a, 1, 82, 0)
    P = lambda f: A(-1.5 - V * T(f), .55 - .5 * sm(f, 20, 78), .2 + .15 * math.sin(T(f) * 1.5))
    for f in F:
        t = T(f); b = sm(f, 26, 40) - sm(f, 45, 49); r = trans(P(f)) @ rot("Z", 3 * math.sin(t * 1.4)) @ rot("X", -7 * sm(f, 10, 50) + 5 * math.sin(t * 2)) @ rot("Y", 2.5 * math.sin(t * 1.5))
        pose(f, r, M.swim(t + 1, 1.25, .75, bite=b)); eye = A(-14.6 + 2.3 * sm(f, 40, 90), -4.3 - .5 * T(f), -.55 + .25 * T(f)); look(c, f, eye, P(f) + A(1.3 + 2.7 * sm(f, 25, 75), 0, .15), focus=max(2.5, float(np.linalg.norm(P(f) + A(1.2, -.8, 0) - eye))))
    bubbles(ENV[0], lambda f: P(f) + A(2.7, rng.choice([-1, 1]) * .95, .1), 110, N)
if name == "hammer" and shot == "b":                                # 海中：潜水艦を従えて頭上を通りすぎる
    underwater("05202a", "35808e", (.45, .55, .7), -5, dens=.03, seed=8); MC = mech(); sealight(-5); sub = put(kit("sub", k_sub), (0, 0, 0), 8, .62); minefield(((3.5, 9, .4), (9, 13, 2.6), (-1.5, 11.5, -1.6), (15, 11, -.8)), -5); c = camera("CAM", 27, True, 4.0); V = 4.3
    for f in (1, 1 + N): sub.location = (27 - 2.2 * T(f), 25, 5.4); sub.keyframe_insert("location", frame=f)
    P = lambda f: A(2.2 - V * T(f), .9 - 1.0 * sm(f, 0, 70), 1.2 + .35 * T(f))
    for f in F:
        t = T(f); r = trans(P(f)) @ rot("Z", -4 + 6 * sm(f, 10, 70)) @ rot("X", 10 * math.sin(t * 1.5 + .4)) @ rot("Y", 5)
        pose(f, r, M.swim(t + .4, 1.3, .8, bite=sm(f, 18, 30) - sm(f, 38, 43))); eye = A(-8.2 - 1.5 * T(f), -5.3, -1.0); look(c, f, eye, P(f) + A(1.6 + 1.2 * sm(f, 25, 70), 0, .1), focus=max(2.5, float(np.linalg.norm(P(f) + A(1.5, -1, 0) - eye))))
    bubbles(ENV[0], lambda f: P(f) + A(9.6, 0, 0), 130, N, 2)

marks(); os.makedirs("scenes", exist_ok=True); finish(HERE + "/scenes/%s_%s.blend" % (name, shot), [(1, c)], N); print("saved", sys.argv[1], "objects", len(bpy.data.objects))
