# 元の画像と 3D の比較表
from PIL import Image, ImageDraw, ImageFont
T="アナグマ突撃工兵車 ジャガー森林駆逐車 トナカイ雪上兵員車 スイギュウ重戦車 チーター高速偵察車 アリクイ対装甲工兵 ラクダ砂漠補給車 オオヤマネコ寒冷地偵察 バッファロー主力戦車 ヤマアラシ防空装甲車 ヌー突撃歩兵戦闘車 ユキヒョウ山岳狙撃車 アルマジロ防爆輸送車 シマウマ欺瞞電子戦車 ハイエナ戦場回収車 ラーテル強襲突撃車 ニホンザル山岳支援車 アフリカゾウ移動要塞 シベリアトラ重駆逐車 マストドン旗艦主力戦車".split()
F=ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",22); w,h=480,360; I=Image.new("RGB",(4*w+20,10*(h+36)),(18,20,22)); d=ImageDraw.Draw(I)
for i,t in enumerate(T):
    x,y=(i%2)*(2*w+20),i//2*(h+36)
    for k,f in enumerate((f"ref/{i+1:02d}.jpg",f"o/n0102_0{i+1:02d}_0.png")): I.paste(Image.open(f).convert("RGB").resize((w,h),Image.LANCZOS),(x+k*w,y))
    d.text((x+10,y+h+5),f"{i+1:02d} {t}　左＝元の画像　右＝3D",font=F,fill="white")
I.save("zoid_2027-01-02_hikaku.jpg",quality=90)
