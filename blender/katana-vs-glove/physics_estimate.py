"""
動画の内容の根拠にした「ざっくり計算」。実験データではなく、桁を確かめるための見積もり。

    python3 physics_estimate.py
"""
# --- パンチ（一般に報告されている範囲の代表値を仮定）
V = 9.0            # 拳の速さ [m/s]（約 32 km/h）
M_EFF = 3.0        # 有効質量 [kg]（拳＋腕の一部）
E = 0.5 * M_EFF * V ** 2
print(f"パンチ: {V * 3.6:.0f} km/h, エネルギー {E:.0f} J")

# --- 実験1: 刃。切断に使うエネルギー = 破壊靱性 × 切断面積
WIDTH, DEPTH, HEIGHT = 0.16, 0.22, 0.13       # グローブの幅・切り込み深さ・高さ [m]
T_LEATHER = 0.0015                            # 革の厚さ
for label, r_leather, r_foam in (("小さめ", 8e3, 0.3e3), ("大きめ", 25e3, 1.0e3)):
    perimeter = 2 * DEPTH + WIDTH             # 上下 2 枚に分けるときに切る革の長さ
    e_leather = r_leather * perimeter * T_LEATHER
    e_foam = r_foam * WIDTH * DEPTH
    used = e_leather + e_foam
    print(f"刃（靱性{label}）: 革 {e_leather:.0f} J + ウレタン {e_foam:.0f} J = {used:.0f} J"
          f" → 残り {100 * (1 - used / E):.0f} %")

# --- 実験2・3: 両端で支えた刀の中央にパンチが当たる（長方形断面で近似）
W, T, SPAN, PAD = 0.030, 0.0065, 0.76, 0.12   # 身幅・重ね・支点間・荷重の幅 [m]
EY = 205e9
F = 2500.0                                    # グローブ越しのピーク荷重の代表値 [N]
Mb = F * (SPAN / 4 - PAD / 8)
for label, b, h in (("平（横の面）", W, T), ("峰（背）", T, W)):
    I = b * h ** 3 / 12
    sigma = Mb * (h / 2) / I
    k = 48 * EY * I / SPAN ** 3
    print(f"{label}: 曲げ応力 {sigma / 1e6:.0f} MPa, 弾性たわみ {F / k * 1000:.0f} mm")
print(f"曲がりにくさの比（峰方向 / 平方向） = (身幅/重ね)^2 = {(W / T) ** 2:.0f} 倍")
print("目安: 刀の軟らかい鋼（心鉄・棟側）の降伏応力は およそ 400〜900 MPa")
