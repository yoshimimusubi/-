"""python scenes.py shark_a …… カットを 1 つ組み立てて scenes/ に保存する（a = 参考写真と同じ構図のスタジオ、b = 動きまわる場面）"""
import sys, importlib
from mechlib import *

FPS, N = 24, 78                                                     # 1 カット 3.25 秒
name, shot = sys.argv[1].split("_"); reset(FPS); M = importlib.import_module(name); mech = M.build()
env = bpy.data.collections.new("ENV"); bpy.context.scene.collection.children.link(env); F = range(0, N + 2); T = lambda f: (f - 1) / FPS
sm = lambda f, a, b: float(ss(f, a, b))


def studio(bg, k=1.0, key_=(-5, -8, 10), at=(0, 0, 2.4), world=(.05, .055, .065), rough=.55):
    studio_world(world); cyclorama(bg, rough, env); area("key", key_, at, (5, 4), 1700 * k, (1, .97, .93), env); area("rim", (6, 7, 8), at, (6, 3), 1500 * k, (.82, .9, 1), env); area("rimL", (-9, 5, 5), at, (2, 6), 550 * k, (.85, .92, 1), env); area("fill", (-1, -13, 2.5), at, (8, 5), 420 * k, (1, 1, 1), env); area("back", (1, 2, 11), (2.5, 16, 3.5), (22, 3), 2600 * k, (.94, .97, 1), env)


def sharkish(H, hexagon, eye0, eye1, at, lens, bg):
    """飾り台の模型が目を覚ます → 泳ぎだすようにくねる → かみつく"""
    studio(bg, .95); acrylic(env, (.35, 0, H - (1.2 if name == "shark" else .95)), (.35 if hexagon else -.05, 0, 0), 1.9 if hexagon else 2.1, hexagon); c = camera("CAM", lens, True, 5.6)
    for f in F:
        t = T(f); w = sm(f, 8, 30); b = sm(f, 34, 48) - sm(f, 54, 59) + .85 * (sm(f, 64, 74)); b = max(b, .55 * (1 - sm(f, 10, 24)))
        pose(f, trans((-5, 0, H)), M.swim(t, w, .62, bite=b)); e = sm(f, -20, N + 20); look(c, f, A(*eye0) + (A(*eye1) - A(*eye0)) * e, at, focus=float(np.linalg.norm(A(*eye0) - A(-2.6, -.8, H))))
    return c


def sea(cx, power=17000):
    wild(env); caustic_light(env, (cx, -3, 15), power, nframes=N); area("teal", (cx - 9, -9, 3), (cx, 0, 0), (9, 6), 1100, (.55, .9, 1), env); area("top", (cx + 5, 6, 9), (cx, 0, 0), (12, 5), 1500, (.6, .92, 1), env); area("warm", (cx - 4, -7, -3), (cx, 0, 0), (6, 3), 260, (.6, 1, .95), env)


if name == "shark" and shot == "a": c = sharkish(3.35, False, (-6.6, -10.9, 4.3), (-8.0, -9.6, 3.5), (-.05, 0, 2.72), 32, "4b515a")
if name == "hammer" and shot == "a": c = sharkish(3.6, True, (-6.4, -10.8, 2.5), (-8.2, -9.2, 2.1), (-.1, 0, 2.95), 35, "454c55")

if name == "shark" and shot == "b":                                 # 海中：正面から迫り、カメラの横でかみつく
    sea(-7); c = camera("CAM", 30, True, 4.0); V = 3.3
    P = lambda f: A(-1.5 - V * T(f), .55 - .5 * sm(f, 20, 78), .2 + .15 * math.sin(T(f) * 1.5))
    for f in F:
        t = T(f); b = sm(f, 26, 40) - sm(f, 45, 49); r = trans(P(f)) @ rot("Z", 3 * math.sin(t * 1.4)) @ rot("X", -7 * sm(f, 10, 50) + 5 * math.sin(t * 2)) @ rot("Y", 2.5 * math.sin(t * 1.5))
        pose(f, r, M.swim(t + 1, 1.25, .75, bite=b)); eye = A(-14.6 + 2.3 * sm(f, 40, 90), -4.3 - .5 * T(f), -.55 + .25 * T(f)); look(c, f, eye, P(f) + A(1.3 + 2.7 * sm(f, 25, 75), 0, -.05), focus=max(2.5, float(np.linalg.norm(P(f) + A(1.2, -.8, 0) - eye))))
    bubbles(env, lambda f: P(f) + A(2.7, rng.choice([-1, 1]) * .95, .1), 110, N)
if name == "hammer" and shot == "b":                                # 海中：ハンマーの裏を見せながら頭上を通りすぎる
    sea(-5); c = camera("CAM", 27, True, 4.0); V = 4.3
    P = lambda f: A(2.2 - V * T(f), .9 - 1.0 * sm(f, 0, 70), 1.2 + .35 * T(f))
    for f in F:
        t = T(f); r = trans(P(f)) @ rot("Z", -4 + 6 * sm(f, 10, 70)) @ rot("X", 10 * math.sin(t * 1.5 + .4)) @ rot("Y", 5)
        pose(f, r, M.swim(t + .4, 1.3, .8, bite=sm(f, 18, 30) - sm(f, 38, 43))); eye = A(-8.2 - 1.5 * T(f), -5.3, -1.0); look(c, f, eye, P(f) + A(1.6 + 1.2 * sm(f, 25, 70), 0, .1), focus=max(2.5, float(np.linalg.norm(P(f) + A(1.5, -1, 0) - eye))))
    bubbles(env, lambda f: P(f) + A(9.6, 0, 0), 130, N, 2)

if name == "croc" and shot == "a":                                  # スタジオ：写真と同じ見下ろしで歩きだす
    studio("8b8f93", .62, at=(0, 0, 1.4), world=(.1, .105, .11)); c = camera("CAM", 38, True, 7)
    for f in F:
        t = T(f); M.walk(f, t + .25, 1, roar=sm(f, 44, 56) - .8 * sm(f, 68, 78), look_=-13 * sm(f, 10, 40), x0=-3.2); x = -.93 * t; e = sm(f, -15, N + 15); look(c, f, (-7.2 - .6 * e + x, -9.4 + .7 * e, 6.6 - 1.2 * e), (.25 + x, .1, 1.35), focus=9.6)
if name == "croc" and shot == "b":                                  # 荒野：低い位置から、向かってくる足取り
    wild(env, "a8764e", "6d7d8c", "8a6b4c", "6b4b38", .028, 0.0, 3.2, "f2cf9a", 1500, 11, -.05, .5); area("sun", (9, 9, 14), (-4, 0, 1), 1.6, 12000, (1, .74, .48), env); area("sky", (-10, -8, 9), (-5, 0, 1), (12, 8), 1500, (.72, .84, 1), env); area("low", (-14, -5, 1.5), (-5, 0, 1.2), (5, 3), 330, (1, .85, .7), env); c = camera("CAM", 32, True, 4.5)
    for f in F:
        t = T(f); M.walk(f, t + .9, 1.1, roar=sm(f, 38, 50) - sm(f, 72, 80), look_=-10 + 4 * math.sin(t * 2), x0=-3.2); x = -.97 * t; look(c, f, (-9.4 + .55 * x, -4.1 - .2 * t, .85 + .1 * t), (-2.4 + x, -.25, 1.62), focus=max(3.0, float(np.linalg.norm(A(-9.4 + .55 * x, -4.1, .8) - A(-3.4 + x, -.3, 1.7)))))

if name == "cobra" and shot == "a":                                 # スタジオ：フードを広げて威嚇し、飛びかかる
    studio("3c3d40", 1.35, key_=(-7, -7, 8), at=(-.3, 0, 2.3), world=(.035, .035, .04), rough=.42); c = camera("CAM", 37, True, 5.6); yaw = math.radians(30)
    for f in F:
        t = T(f); s = sm(f, 58, 65) - .8 * sm(f, 68, 80); wind = sm(f, 46, 57) - sm(f, 58, 62); sw = math.sin(t * 2.6); P = M.REAR.copy(); q = np.clip((P[:7, 2] - .43) / 3.6, 0, 1); up = np.append(q, np.zeros(len(P) - 7)); d = A(-math.cos(yaw), -math.sin(yaw), 0); l = A(math.sin(yaw), -math.cos(yaw), 0)
        P[:7] = P[:7] - P[6]; x = P[:7, 0].copy(); P[:7, 0], P[:7, 1] = x * math.cos(yaw), x * math.sin(yaw) + P[:7, 1] * .3; P[:7] = P[:7] + M.REAR[6]
        P = P + up[:, None] ** 1.3 * (d * (1.9 * s - .45 * wind) + l * .2 * sw + A(0, 0, -.75 * s + .12 * wind + .06 * math.sin(t * 3.1))); P[8:, 1] += .1 * np.sin(np.arange(len(P) - 8) * 1.1 - 3 * t)
        M.place(f, P + A(-.9, -.3, 0), 5.2, yaw, hood=sm(f, 6, 30), jaw=.25 + .3 * sm(f, 20, 36) + .45 * wind + .45 * s, headpitch=-4 - 7 * wind + 6 * s, headyaw=5 * sw); e = sm(f, -15, N + 15); look(c, f, (-5.4 - 1.6 * e, -11.0 + 1.2 * e, 3.5 - .5 * e), (.0, 0, 2.25), focus=10.2)
if name == "cobra" and shot == "b":                                 # 夜の荒野：蛇行して近づく
    wild(env, "28323f", "0b1220", "5c5a58", "3f3d40", .035, 0.0, 3.4, "ffb070", 700, 23, -.05, .45); area("moon", (6, 9, 10), (-4, 0, .8), 2.5, 5200, (.62, .78, 1), env); area("ember", (-10, -7, 3.5), (-4, 0, 1), (5, 4), 1100, (1, .72, .5), env); area("top", (-6, -3, 9), (-4, 0, 0), (6, 6), 700, (.8, .88, 1), env); c = camera("CAM", 28, True, 4.0); V = 1.9
    yy = lambda x: .95 * np.sin(1.05 * x)
    for f in F:
        t = T(f); x0 = 1.0 - V * t; xs = x0 + np.arange(0, 17, .5); g = np.column_stack([xs, yy(xs), np.full(len(xs), .42) - .012 * np.arange(len(xs))]); sl = (yy(x0 + .3) - yy(x0 - .3)) / .6; h = math.atan(sl) * .55; d = A(-math.cos(h), -math.sin(h), 0); s = sm(f, 56, 66)
        nk = [(1.6 + .9 * s, 3.45 - .75 * s), (1.0 + .5 * s, 3.35 - .6 * s), (.55, 2.9 - .3 * s), (.4, 2.05), (.36, 1.15)]; P = np.concatenate([[g[0] * A(1, 1, 0) + d * a + A(0, 0, b + .05 * math.sin(3 * t))] if 1 else 0 for a, b in nk] + [g])
        M.place(f, P, 4.3, h, hood=.25 + .75 * sm(f, 30, 54), jaw=.1 + .85 * sm(f, 48, 62), headpitch=-3 + 3 * math.sin(2 * t), headyaw=-math.degrees(h) * .7, hood_i=2.9); hx = P[0]; look(c, f, (-9.6 + .25 * (x0 - 1), -3.3, 1.5), (hx[0] + 1.9 - .5 * s, .1, 1.8), focus=max(1.8, float(np.linalg.norm(A(-9.6 + .25 * (x0 - 1), -3.3, 1.5) - hx - A(.6, 0, 0)))))

os.makedirs("scenes", exist_ok=True); finish(HERE + "/scenes/%s_%s.blend" % (name, shot), [(1, c)], N)
