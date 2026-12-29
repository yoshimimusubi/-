"""イラスト部品 js/icons.js を作る。

使い方: python tools/build_icons.py <fluent-emoji-3d の assets> <lucide-static の icons>
  立体イラスト: @lobehub/fluent-emoji-3d 1.1.0（中身は Microsoft Fluent Emoji、MIT）
  線画: lucide-static 1.96.0（ISC）
"""
import base64, io, json, re, sys
from pathlib import Path
from PIL import Image

# キー | 名前 | 絵文字 | 線画 | 自動で選ぶときの言葉
LIST = """
hello|あいさつ|1f44b|hand|あいさつ 挨拶 おはよう いらっしゃい
talk|声をかける|1f4ac|message-circle|声をかけ 声かけ 話す 聞く たずねる 伝える 報告 相談 返信 コメント 会話
person|担当の人|1f64b|user-round|担当 職員 スタッフ 自分 名前
people|みんな|1f465|users|みんな 全員 チーム お客 利用者 グループ
meet|打ち合わせ|1f91d|handshake|打ち合わせ 会議 ミーティング 面談 商談 契約
call|電話|1f4de|phone|電話 内線 かけ直
mobile|スマホ|1f4f1|smartphone|スマホ アプリ 携帯 LINE タップ
mail|メール|1f4e7|mail|メール 送信 送る 連絡 案内状
badge|名札|1faaa|id-card|名札 身分証 社員証 会員証 免許
calendar|予定|1f4c5|calendar|予定 予約 日付 日程 カレンダー 期限 締切
clock|時間|23f0|alarm-clock|時間 時刻 分前 待つ 待ち 出勤 退勤 タイマー
bell|お知らせ|1f514|bell|お知らせ 通知 ベル チャイム
speaker|アナウンス|1f4e2|megaphone|アナウンス 放送 告知 宣伝 呼びかけ
broom|そうじ|1f9f9|broom|そうじ 掃除 ほうき 掃く 清掃
soap|手を洗う|1f9fc|droplets|手を洗 手洗 石けん 石鹸 泡
sponge|洗う|1f9fd|waves|洗う 洗い スポンジ こする 拭く ふく 磨く ふきん
spray|消毒|1f9f4|spray-can|消毒 アルコール 除菌 洗剤 スプレー
bucket|バケツ|1faa3|paint-bucket|バケツ モップ ぞうきん
window|窓|1fa9f|grid-2x2|窓 換気 ガラス カーテン
trash|ごみ|1f5d1|trash-2|ごみ ゴミ 捨て 廃棄 分別
shirt|服・タオル|1f455|shirt|服 タオル たたむ たたみ 着替え 制服 エプロン 洗濯
basket|かご|1f9fa|shopping-basket|かご カゴ しまう 棚 収納 片づけ 片付け
toilet|トイレ|1f6bd|toilet|トイレ 便器
bath|おふろ|1f6c1|bath|風呂 入浴 浴室 シャワー
teeth|歯みがき|1faa5|sparkles|歯みがき 歯磨 歯ブラシ 口の中
chair|いす|1fa91|armchair|椅子 いす イス 席 座 腰かけ
bed|ベッド|1f6cf|bed-double|ベッド シーツ 布団 寝
sparkle|きれい|2728|sparkles|きれい 仕上げ 整える 完成 ととのえ
plant|水やり|1fab4|sprout|水やり 植物 花 庭
gloves|手袋|1f9e4|hand-heart|手袋 軍手
cook|料理|1f373|egg-fried|料理 焼く 炒め 調理 フライパン 卵
pot|なべ|1f372|cooking-pot|鍋 なべ 煮 ゆで 温め 汁
knife|切る|1f52a|utensils-crossed|包丁 刻む 食材を切
meal|食事|1f37d|utensils|食事 配膳 下膳 皿 食器 昼食 盛り付け
coffee|飲み物|2615|coffee|コーヒー 飲み物 カップ 紅茶 ドリッパー
tea|お茶|1f375|cup-soda|お茶 湯のみ 茶
water|水|1f4a7|glass-water|水を 水分 ぬれ 給水
cold|冷やす|1f9ca|refrigerator|冷蔵 冷凍 冷やす 氷
veg|野菜|1f955|carrot|野菜 食材 材料 仕込み
cake|お菓子|1f370|cake-slice|お菓子 ケーキ おやつ
door|入口|1f6aa|door-open|入口 玄関 ドア 扉 開店 閉店 部屋 入る
key|かぎ|1f511|key-round|鍵 かぎ カギ 施錠 解錠 戸締
cash|お金|1f4b4|banknote|お金 現金 つり銭 釣銭 レジ 会計 集金
card|カード|1f4b3|credit-card|カード 決済 支払
receipt|レシート|1f9fe|receipt-text|レシート 領収 請求 伝票 精算 経費
shop|お店|1f3ea|store|お店 店舗 売り場 看板
cart|品出し|1f6d2|shopping-cart|品出し 買い出し カート 発注 在庫 台車
bag|買い物|1f6cd|shopping-bag|袋 買い物 商品 販売
box|荷物|1f4e6|package|荷物 箱 梱包 段ボール 宅配 納品 開封
truck|配送|1f69a|truck|配送 発送 搬入 トラック 出荷
gift|贈り物|1f381|gift|プレゼント 贈り物 景品 ラッピング
light|あかり|1f4a1|lightbulb|電気 照明 あかり 明かり ひらめ コツ アイデア
plug|電源|1f50c|plug|電源 コンセント 充電 コード スイッチ
pin|場所|1f4cd|map-pin|場所 住所 地図 集合 会場
pc|パソコン|1f4bb|laptop|パソコン PC ログイン 画面 入力 ブラウザ サイト
print|印刷|1f5a8|printer|印刷 プリンタ コピー機 複合機
camera|写真|1f4f7|camera|写真 撮影 撮る カメラ
video|動画|1f3ac|clapperboard|動画 編集 録画 収録 配信
image|画像|1f5bc|image|画像 デザイン バナー イラスト サムネ
write|書く|270f|pencil|書く 記入 書き 下書き 文章
memo|メモ|1f4dd|notebook-pen|メモ 記録 日報 議事録 ノート
list|確認表|1f4cb|clipboard-list|確認 チェック 点検 一覧 リスト 予約表 受け取り表
folder|ファイル|1f4c1|folder|ファイル フォルダ 資料 書類 整理
search|さがす|1f50d|search|探す さがす 検索 調べ
chart|集計|1f4ca|chart-column|集計 数字 分析 レポート 売上
lock|パスワード|1f512|lock|パスワード 暗証 個人情報 ロック 秘密
save|保存|1f4be|save|保存 バックアップ
mic|マイク|1f3a4|mic|マイク 録音 声を録
headphones|音を聞く|1f3a7|headphones|イヤホン ヘッドホン 音声 音を
book|読む|1f4d6|book-open|読む 本 説明書 台本
done|できた|2705|circle-check|できた 完了 終わったら 終了 終える
tack|とめる|1f4cc|pin|貼る 掲示 とめる ピン 固定
cut|はさみ|2702|scissors|はさみ ハサミ 切り取 カット
gear|設定|2699|settings|設定 機械 起動 装置 調整
star|だいじ|2b50|star|大事 重要 ポイント 星
flag|ゴール|1f3c1|flag|ゴール 目標 スタート
party|おつかれさま|1f389|party-popper|お祝い イベント お疲れ おつかれ 誕生
tool|工具|1f527|wrench|工具 修理 ねじ ネジ 組み立て 取り付け
hammer|組み立て|1f528|hammer|くぎ 釘 工作 大工
warn|注意|26a0|triangle-alert|注意 危険 気をつけ
stop|しない|1f6ab|ban|禁止 しない だめ 触らない
helmet|安全|1f9ba|hard-hat|安全 ヘルメット 作業着
fire|火|1f525|flame|火 ガス コンロ 熱い
extinguisher|消火器|1f9ef|fire-extinguisher|消火 火災 避難 防災
aid|手当て|1fa79|bandage|けが ケガ 手当 救急
mask|マスク|1f637|shield-plus|マスク 感染 体調 熱が
temp|温度|1f321|thermometer|温度 体温 検温 室温
pill|くすり|1f48a|pill|薬 くすり
heart|気持ち|2764|heart|気持ち やさしく 思いやり 感謝 いいね
wheelchair|車いす|1f9bd|accessibility|車いす 車椅子 バリアフリー
eye|見る|1f440|eye|見る 見守 観察 目で
steps|移動|1f463|footprints|移動 歩く 向かう 案内する 誘導
car|車|1f697|car|車 運転 送迎 駐車
bike|自転車|1f6b2|bike|自転車
house|家|1f3e0|house|家 自宅 訪問
sun|朝・晴れ|2600|sun|朝 日中 晴れ
moon|夜|1f319|moon|夜 夕方 帰り
umbrella|雨|2602|umbrella|雨 傘
music|音楽|1f3b5|music|音楽 歌 曲 BGM
toy|おもちゃ|1f9f8|toy-brick|おもちゃ 子ども 子供 お子さん 遊
puzzle|組み合わせ|1f9e9|puzzle|パズル 組み合わせ つなげ
palette|色ぬり|1f3a8|palette|塗る 色 絵の具 ペンキ
clap|拍手|1f44f|hand-metal|拍手 ほめる
ok|オーケー|1f44c|thumbs-up|OK 大丈夫 合格
point|ここ|1f446|pointer|押す クリック ボタン 選ぶ 指さ
drink|冷たい飲み物|1f964|cup-soda|炭酸 ジュース ソーダ ストロー シロップ
icecream|アイス|1f368|ice-cream-bowl|アイス
fruit|くだもの|1f352|cherry|さくらんぼ 果物 くだもの フルーツ いちご
pen|ペン|1f58a|pen|ペン えんぴつ 鉛筆
paper|紙・ペーパー|1f9fb|scroll|ペーパー 紙 ティッシュ
scale|はかる|2696|scale|はかり 量る 計る 重さ
teapot|お湯|1fad6|cooking-pot|お湯 ポット 急須 やかん 沸か
count|かぞえる|1f522|hash|数える 枚数 個数 数を
""".strip()

def paths(svg):
    """lucide の図形を、canvas の Path2D で描ける 1 本の線にまとめる"""
    out = []
    f = lambda t, k, d=0: float(m.group(1)) if (m := re.search(rf'\b{k}="([^"]+)"', t)) else d
    n = lambda x: f"{x:.3f}".rstrip("0").rstrip(".")
    for tag, attrs in re.findall(r"<(path|circle|ellipse|line|rect|polyline|polygon)\b([^>]*)/?>", svg):
        a = " " + attrs
        if tag == "path":
            d = re.search(r'\bd="([^"]+)"', a).group(1)
            # 先頭の m（相対）は、つなぐと前の線の終わりから始まってしまうので絶対の位置に直す
            if q := re.match(r"m\s*(-?[\d.]+)[\s,]*(-?(?:\d+\.?\d*|\.\d+))\s*,?(?=(.?))", d):
                d = f"M{q.group(1)} {q.group(2)}" + ("l" if re.match(r"[-.\d]", q.group(3)) else "") + d[q.end():]
            out.append(d)
        elif tag in ("circle", "ellipse"):
            cx, cy = f(a, "cx"), f(a, "cy")
            rx = f(a, "r") if tag == "circle" else f(a, "rx")
            ry = rx if tag == "circle" else f(a, "ry")
            out.append(f"M{n(cx-rx)} {n(cy)}a{n(rx)} {n(ry)} 0 1 0 {n(rx*2)} 0a{n(rx)} {n(ry)} 0 1 0 {n(-rx*2)} 0")
        elif tag == "line":
            out.append(f"M{n(f(a,'x1'))} {n(f(a,'y1'))}L{n(f(a,'x2'))} {n(f(a,'y2'))}")
        elif tag == "rect":
            x, y, w, h = (f(a, k) for k in ("x", "y", "width", "height"))
            r = min(f(a, "rx", f(a, "ry")), w / 2, h / 2)
            out.append(f"M{n(x+r)} {n(y)}h{n(w-2*r)}a{n(r)} {n(r)} 0 0 1 {n(r)} {n(r)}v{n(h-2*r)}a{n(r)} {n(r)} 0 0 1 {n(-r)} {n(r)}h{n(-(w-2*r))}a{n(r)} {n(r)} 0 0 1 {n(-r)} {n(-r)}v{n(-(h-2*r))}a{n(r)} {n(r)} 0 0 1 {n(r)} {n(-r)}z")
        else:
            p = re.findall(r"[-\d.]+", re.search(r'points="([^"]+)"', a).group(1))
            out.append("M" + "L".join(f"{p[i]} {p[i+1]}" for i in range(0, len(p), 2)) + ("z" if tag == "polygon" else ""))
    return "".join(out)

def main():
    emo, luc = Path(sys.argv[1]), Path(sys.argv[2])
    out, bad = {}, []
    for line in LIST.splitlines():
        key, label, code, icon, words = line.split("|")
        src = next((p for p in (emo / f"{code}-fe0f.webp", emo / f"{code}.webp") if p.exists()), None)
        svg = luc / f"{icon}.svg"
        if not src or not svg.exists():
            bad.append((key, code if not src else "", icon if not svg.exists() else ""))
            continue
        im = Image.open(src).convert("RGBA").resize((208, 208), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, "WEBP", quality=80, method=6)
        out[key] = {"n": label, "w": words, "p": paths(svg.read_text()), "i": base64.b64encode(b.getvalue()).decode()}
    if bad:
        sys.exit(f"見つからない素材: {bad}")
    dst = Path(__file__).resolve().parent.parent / "js" / "icons.js"
    rows = ",\n".join(f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, separators=(',', ':'))}" for k, v in out.items())
    dst.write_text("// tools/build_icons.py が作る。手で直さない。\n// 立体イラスト: Microsoft Fluent Emoji (MIT) / 線画: Lucide (ISC)。詳しくは LICENSES.md\nconst ICONS={\n" + rows + "\n};\n")
    print(len(out), "個", dst.stat().st_size // 1024, "KB")

main()
