"""簡単な 3D を元の画像に自動で合わせる：カメラ探し → 輪郭に沿った変形。
python fit.py 元.blend 元の画像 切り抜き.png 出力.npz [確認.jpg]"""
import sys, os, math, numpy as np, cv2
from scipy.optimize import minimize
from scipy.spatial import cKDTree
W, H = 1152, 864
def axes(az, el, ro=0.0):
    V = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)]); R = np.array([math.cos(az), math.sin(az), 0]); U = np.cross(V, R); c, s = math.cos(ro), math.sin(ro); return R * c + U * s, U * c - R * s, V
def proj(P, q, c0):
    """q = 方位, 仰角, 傾き, 距離の対数, 1 の長さの画素数, 中心 x, y（中心は画面上）"""
    R, U, V = axes(*q[:3]); g = P - c0; D = math.exp(q[3]); k = q[4] * D / (D - g @ V); return np.column_stack([q[5] + k * (g @ R), q[6] - k * (g @ U)]), D - g @ V
def splat(p, s, k=3):
    w, h = W // s, H // s; i = (p / s).astype(int); ok = (i[:, 0] >= 0) & (i[:, 0] < w) & (i[:, 1] >= 0) & (i[:, 1] < h); m = np.zeros((h, w), np.uint8); m[i[ok, 1], i[ok, 0]] = 1; return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
def sample(V, T, n, r):
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); i = r.choice(len(T), n, p=a / a.sum()); u, v = r.uniform(0, 1, (2, n)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; return i, np.column_stack([1 - u - v, u, v])
def fit_camera(P, M, c0, AZ=None):
    off = lambda a: abs((a - math.radians(AZ if AZ is not None else 270) + math.pi) % (2 * math.pi) - math.pi)
    pen = lambda q: (.6 * max(0, off(q[0]) - .35) if AZ is not None else .5 * max(0, off(q[0]) - 1.35) + .03 * (off(q[0]) < .3)) + .4 * max(0, -q[1] + .02) + (1.5 * max(0, abs(q[1] - math.radians(float(os.environ['EL']))) - .03) if os.environ.get('EL') else 0)
    s = 8; m8 = cv2.resize(M.astype(np.float32), (W // s, H // s), interpolation=cv2.INTER_AREA) > .4; ys, xs = np.nonzero(m8); bx = np.array([xs.min(), ys.min(), xs.max(), ys.max()]) * s; rad = np.abs(P - c0).max()
    def init(az, el, ro=0.0, D=None):
        D = D or rad * 5.5; q = [az, el, ro, math.log(D), 50., 0., 0.]; p, _ = proj(P[::6], q, c0); a, b = p.min(0), p.max(0); k = min((bx[2] - bx[0]) / (b[0] - a[0]), (bx[3] - bx[1]) / (b[1] - a[1])) * .5 + max((bx[2] - bx[0]) / (b[0] - a[0]), (bx[3] - bx[1]) / (b[1] - a[1])) * .5; q[4] *= k; p, _ = proj(P[::6], q, c0); m = (p.min(0) + p.max(0)) / 2; q[5] = (bx[0] + bx[2]) / 2 - m[0]; q[6] = (bx[1] + bx[3]) / 2 - m[1]; return q
    def iou(q, P=P[::3], k=3): a = splat(proj(P, q, c0)[0], s, k) > 0; return (a & m8).sum() / max(1, (a | m8).sum())
    C = [(iou(q) - pen(q), q) for az in np.radians(np.arange(0, 360, 10)) for el in np.radians((4, 14, 28)) for q in [init(az, el)]]; C.sort(key=lambda x: -x[0]); best, seen = [], []
    for v, q in C:
        if all(abs((q[0] - z + math.pi) % (2 * math.pi) - math.pi) > .3 for z in seen): seen.append(q[0]); best.append(q)
        if len(best) == 6: break
    sc = np.array([.25, .15, .06, .25, 0, 0, 0]); out = []
    for q0 in best:
        sc[4:] = q0[4] * .1, 25, 25; f = lambda x: -iou(np.array(q0) + x * sc) + pen(np.array(q0) + x * sc) + .15 * max(0, abs(q0[1] + x[1] * sc[1] - .2) - .5) + .3 * max(0, 1.1 - math.exp(q0[3] + x[3] * sc[3]) / (rad * 2.6)) + .4 * abs(x[2] * sc[2])
        S = np.vstack([np.zeros(7), np.eye(7)]); r = minimize(f, np.zeros(7), method="Nelder-Mead", options=dict(maxfev=420, initial_simplex=S, xatol=.01, fatol=1e-4)); out.append((-r.fun, np.array(q0) + r.x * sc))
    out.sort(key=lambda x: -x[0]); return out
def contour(m, step=5):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); P, N = [], []
    g = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    for c in cs:
        if len(c) < 40: continue
        c = c[::step, 0]; P.append(c); N.append(np.column_stack([gx[c[:, 1], c[:, 0]], gy[c[:, 1], c[:, 0]]]))
    P, N = np.vstack(P).astype(float), np.vstack(N); return P, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
def warp(p, M):
    """輪郭どうしを結び、なめらかな変形を少しずつ重ねる。p = 表面の点の画素位置"""
    s = 2; q = p.copy(); steps = []; cb, nb = contour(cv2.resize(M.astype(np.uint8), (W // s, H // s), interpolation=cv2.INTER_NEAREST)); cb = cb * s
    for it in range(16):
        u = it / 15; sg = 150 * (1 - u) + 28 * u; cap = 70 * (1 - u) + 26 * u; a = splat(q, s, 5); ca, na = contour(a); ca = ca * s; W_ = 35.
        ta, tb = cKDTree(np.c_[ca, na * W_]), cKDTree(np.c_[cb, nb * W_]); d1, i1 = tb.query(np.c_[ca, na * W_]); d2, i2 = ta.query(np.c_[cb, nb * W_]); src = np.vstack([ca, ca[i2]]); dst = np.vstack([cb[i1], cb]); d = np.r_[d1, d2]; ok = d < cap; src, dst, d = src[ok], dst[ok], d[ok]; wt = np.exp(-(d / cap) ** 2)
        gx, gy = np.meshgrid(np.arange(0, W + 1, 24), np.arange(0, H + 1, 24)); G = np.column_stack([gx.ravel(), gy.ravel()]).astype(float); K = np.exp(-((G[:, None] - src[None]) ** 2).sum(2) / (2 * sg * sg)) * wt; D = (K @ (dst - src)) / (K.sum(1, keepdims=True) + 1.2); F = D.reshape(*gx.shape, 2).astype(np.float32)
        steps.append(F); q = q + .7 * bil(F, q)
    return steps
def bil(F, p):
    x = np.clip(p[:, 0] / 24, 0, F.shape[1] - 1.001); y = np.clip(p[:, 1] / 24, 0, F.shape[0] - 1.001); a, b = x.astype(int), y.astype(int); u, v = (x - a)[:, None], (y - b)[:, None]
    return (F[b, a] * (1 - u) + F[b, a + 1] * u) * (1 - v) + (F[b + 1, a] * (1 - u) + F[b + 1, a + 1] * u) * v
def apply(steps, p):
    for F in steps: p = p + .7 * bil(F, p)
    return p
if __name__ == "__main__":
    import bpy; bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); o = bpy.data.objects["body"]; me = o.data; bpy.context.scene.frame_set(1); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    im = cv2.imread(sys.argv[2])[:, :, :3]; h0, w0 = im.shape[:2]; im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA if w0 > W else cv2.INTER_CUBIC); a = cv2.imread(sys.argv[3], cv2.IMREAD_UNCHANGED); a = cv2.resize(a[..., 3] if a.ndim == 3 and a.shape[2] == 4 else a if a.ndim == 2 else a[..., 0], (W, H)); M = (a > 110).astype(np.uint8); n, L, st, _ = cv2.connectedComponentsWithStats(M); M = np.isin(L, [i for i in range(1, n) if st[i, 4] > .01 * M.sum()]).astype(np.uint8)
    FLY = V[:, 2].min() > .6
    if FLY:
        o_ = cv2.morphologyEx(M, cv2.MORPH_OPEN, np.ones((17, 17), np.uint8)); n, L, st, _ = cv2.connectedComponentsWithStats(o_); j = 1 + np.argmax(st[1:, 4]); main = (L == j).astype(np.uint8); bot = st[j, 1] + st[j, 3]; n, L, st, _ = cv2.connectedComponentsWithStats(((M > 0) & (main == 0)).astype(np.uint8))
        drop = [i for i in range(1, n) if st[i, 1] + st[i, 3] > bot + 25]; M = (M > 0) & ~np.isin(L, drop); M = M.astype(np.uint8); n, L, st, _ = cv2.connectedComponentsWithStats(M); M = np.isin(L, [i for i in range(1, n) if st[i, 4] > .01 * M.sum()]).astype(np.uint8)
    r = np.random.default_rng(0); i, b = sample(V, T, 60000, r); P = (V[T[i]] * b[..., None]).sum(1); c0 = (V.min(0) + V.max(0)) / 2; C = fit_camera(P, M, c0, float(os.environ['AZ']) if os.environ.get('AZ') else None); sc, q = C[0]; p, dz = proj(P, q, c0); steps = warp(p, M); p2 = apply(steps, p); f = lambda x: (lambda a, b: (a & b).sum() / (a | b).sum())(splat(x, 4, 5) > 0, cv2.resize(M, (W // 4, H // 4), interpolation=cv2.INTER_NEAREST) > 0)
    # 変形した画素位置を、奥行きはそのままで 3D へ戻す
    Vm = V * np.array([1, -1, 1]); pm, zm = proj(Vm, q, c0); pm = apply(steps, pm); pv, zv = proj(V, q, c0); pn = apply(steps, pv); R, U, Vv = axes(*q[:3]); D = math.exp(q[3]); k = q[4] * D / zv; d = (pn - pv) / k[:, None]; V2 = V + d[:, :1] * R - d[:, 1:] * U
    print("FIT", "FLY" if FLY else "GND", sys.argv[1].split("/")[-1], "cam %.3f -> warp %.3f" % (f(p), f(p2)), "az %.0f el %.0f" % (math.degrees(q[0]) % 360, math.degrees(q[1])), "cands", [(round(float(v), 3), round(math.degrees(x[0]) % 360)) for v, x in C[:4]]); np.savez_compressed(sys.argv[4], V=V, V2=V2, q=q, c0=c0, M=M, B=np.c_[pm, zm], fly=FLY)
    if len(sys.argv) > 5:
        o_ = [im]
        for x in (p, p2): m = cv2.resize(splat(x, 2, 5), (W, H), interpolation=cv2.INTER_NEAREST); y = im.copy(); y[m > 0] = (y[m > 0] * .5 + np.array([60, 200, 60]) * .5); cv2.drawContours(y, cv2.findContours(M, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (0, 0, 255), 3); o_.append(y)
        cv2.imwrite(sys.argv[5], cv2.resize(np.hstack(o_), (1536, 384), interpolation=cv2.INTER_AREA))
